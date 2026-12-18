"""Calcule le tempo et la densité d'attaques du signal audio."""

from __future__ import annotations

from math import ceil, floor

import numpy as np
from numpy.typing import NDArray
from scipy.signal import find_peaks

MIN_BPM = 40
MAX_BPM = 180
TEMPO_WINDOW_SECONDS = 10.0
TEMPO_HOP_SECONDS = 1.0
TEMPO_SMOOTHING_SECONDS = 5.0

DENSITY_WINDOW_SECONDS = 2.0
MIN_ATTACK_INTERVAL_SECONDS = .075


# --------------------------------------------------
def compute_tempo_bpm(spectral_flux: NDArray[np.float64], rms: NDArray[np.float64], step: float, complete_windows: int,
					  *, smoothing_seconds: float = TEMPO_SMOOTHING_SECONDS) -> NDArray[np.float64]:
	"""
	Estime le tempo local et le projette sur la grille d'analyse.

	L'autocorrélation couvre jusqu'à dix secondes de mesures, avec un point d'estimation par seconde.
	La fenêtre est décalée aux extrémités pour conserver son support et seules les fenêtres audio complètes alimentent l'estimation.
	L'interpolation entre deux estimations valides conserve les variations lentes du tempo.

	:param spectral_flux: Flux spectral par fenêtre audio.
	:param rms: Niveau RMS par fenêtre audio, utilisé en repli.
	:param step: Pas des fenêtres audio, en secondes.
	:param complete_windows: Nombre de fenêtres audio complètes.
	:param smoothing_seconds: Largeur du filtre médian appliqué aux estimations locales, en secondes. Zéro désactive le filtre.
	:return: Tempo en BPM, aligné sur les mesures audio, avec ``NaN`` entre les estimations manquantes.
	"""
	if complete_windows == 0: return np.full_like(rms, np.nan)
	width = min(complete_windows, max(1, round(TEMPO_WINDOW_SECONDS / step)))
	hop = max(1, round(TEMPO_HOP_SECONDS / step))
	# Aux extrémités, plusieurs points d'estimation peuvent partager la même fenêtre. On calcule son tempo une seule fois.
	anchors = np.append(np.arange(0, complete_windows - 1, hop), complete_windows - 1)
	starts = np.clip(anchors - width // 2, 0, complete_windows - width)
	unique_starts, indices = np.unique(starts, return_inverse=True)
	estimates = np.full(len(unique_starts), np.nan)
	rms_attacks = _rms_attacks(rms[:complete_windows])
	for index, start in enumerate(unique_starts):
		window = slice(start, start + width)
		bpm = _periodic_tempo(spectral_flux[window], step)
		if bpm is None: bpm = _periodic_tempo(rms_attacks[window], step)
		if bpm is not None: estimates[index] = bpm
	estimates = estimates[indices]
	# Cinq estimations successives neutralisent jusqu'à deux valeurs isolées au milieu d'un passage stable.
	half_width = int(smoothing_seconds / (2 * hop * step))
	if half_width:
		valid = np.isfinite(estimates)
		# Repérer les segments de tempo défini pour appliquer la médiane de part et d'autre des lacunes, indépendamment.
		limits = np.flatnonzero(np.diff(valid, prepend=False, append=False))
		for start, end in zip(limits[::2], limits[1::2], strict=True):
			segment = estimates[start:end]
			radius = min(half_width, len(segment) - 1)
			padded = np.pad(segment, radius, mode="edge")
			windows = np.lib.stride_tricks.sliding_window_view(padded, 2 * radius + 1)
			segment[:] = np.median(windows, axis=1)
	return np.interp(np.arange(len(rms)), anchors, estimates)


# --------------------------------------------------
def compute_attack_density(spectrum: NDArray[np.float64], frequencies: NDArray[np.float64], times: NDArray[np.float64],
						   duration: float, step: float) -> NDArray[np.float64]:
	"""
	Compte les pics de nouveauté spectrale par seconde, autour de chaque horodatage.

	Les hausses de puissance logarithmique sont moyennées sur des bandes géométriques de 55 Hz à 9 kHz, limitées par la fréquence de Nyquist.
	Le niveau de compression est relatif à la piste. Un pic correspond à une attaque détectée, y compris si plusieurs instruments jouent ensemble.
	Le comptage couvre deux secondes, réduites en bordure de signal. Deux pics doivent être séparés d'au moins 75 ms.

	:param spectrum: Puissances par fenêtre et fréquence.
	:param frequencies: Axe fréquentiel en hertz.
	:param times: Centres des fenêtres audio, en secondes.
	:param duration: Durée exacte du signal, en secondes.
	:param step: Pas des fenêtres audio, en secondes.
	:return: Attaques détectées par seconde, alignées sur ``times``.
	"""
	if len(times) < 3 or len(frequencies) < 2: return np.zeros_like(times)
	# Des limites de bande peuvent tomber sur le même indice FFT, surtout avec une fenêtre courte.
	bins = np.unique(frequencies.searchsorted(np.geomspace(55, 9000, 25)))
	if len(bins) < 2: return np.zeros_like(times)

	bands = np.add.reduceat(spectrum[:, :bins[-1]], bins[:-1], axis=1)
	reference = float(np.percentile(bands.sum(axis=1), 90))
	floor_power = max(reference * .004, 1e-12)
	compressed = np.log1p(bands / floor_power)
	rises = np.diff(compressed, prepend=compressed[:1], axis=0)
	novelty = np.maximum(0, rises).mean(axis=1)
	peaks = find_peaks(novelty, prominence=.12, distance=max(1, ceil(MIN_ATTACK_INTERVAL_SECONDS / step)), wlen=max(3, ceil(.4 / step)), )[0]
	attacks = times[peaks]
	# Les deux recherches dans les attaques triées donnent le nombre de pics dans chaque voisinage.
	left = np.maximum(0, times - DENSITY_WINDOW_SECONDS / 2)
	right = np.minimum(duration, times + DENSITY_WINDOW_SECONDS / 2)
	counts = attacks.searchsorted(right) - attacks.searchsorted(left)
	return counts / (right - left)


# --------------------------------------------------
def _rms_attacks(rms: NDArray[np.float64]) -> NDArray[np.float64]:
	"""Extrait les hausses du niveau après compression de la dynamique."""
	level = np.log1p(100 * rms)
	return np.maximum(0, np.diff(level, prepend=level[0]))


# --------------------------------------------------
def _periodic_tempo(series: NDArray[np.float64], step: float) -> float | None:
	"""Détecte un maximum de l'autocorrélation dans la plage de tempos recherchée."""
	first = max(3, ceil(60 / (MAX_BPM * step)))
	# Limiter le retard au quart du segment pour disposer de plusieurs périodes dans la fenêtre.
	last = min(floor(60 / (MIN_BPM * step)), len(series) // 4)
	if first > last: return None
	# Atténuer le fond de l'enveloppe et supprimer sa composante constante avant la corrélation.
	novelty = np.maximum(0, series - np.median(series))
	novelty -= novelty.mean()
	energy = float(novelty @ novelty)
	if energy <= np.finfo(np.float64).eps: return None
	# Allonger par des zéros évite le repliement circulaire de l'autocorrélation par FFT.
	fft_size = 1 << (2 * len(novelty) - 1).bit_length()
	spectrum = np.fft.rfft(novelty, n=fft_size)
	autocorrelation = np.fft.irfft(np.abs(spectrum) ** 2, n=fft_size) / energy
	lags = np.arange(first, last + 1)
	candidates = autocorrelation[lags]
	is_peak = (candidates > autocorrelation[lags - 1]) & (candidates >= autocorrelation[lags + 1])
	peaks = lags[is_peak & (candidates >= max(.10, 3 / np.sqrt(len(series))))]
	if not len(peaks): return None
	peak = int(peaks[np.argmax(autocorrelation[peaks])])
	# L'interpolation parabolique réduit la quantification causée par le pas des fenêtres.
	left, middle, right = autocorrelation[peak - 1:peak + 2]
	lag = peak + .5 * (left - right) / (left - 2 * middle + right)
	return float(np.clip(60 / (lag * step), MIN_BPM, MAX_BPM))
