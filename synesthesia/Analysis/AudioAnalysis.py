"""Regroupe les mesures audio calculées sur des fenêtres communes."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from synesthesia.Analysis.Spectral import (
	compute_power_spectrum,
	compute_spectral_flatness,
	compute_spectral_flux,
	compute_spectral_moments,
	compute_spectral_rolloff,
	)
from synesthesia.Analysis.Temporal import compute_times, compute_window_rms, compute_zero_crossing_rate


# --------------------------------------------------
@dataclass(slots=True)
class AudioAnalysis:
	"""Contient les mesures par fenêtre et leur axe temporel commun."""

	times: NDArray[np.float64]
	"""Temps centraux des fenêtres, en secondes."""
	rms: NDArray[np.float64]
	"""RMS en pleine échelle."""
	peak_amplitude: NDArray[np.float64]
	"""Amplitude absolue maximale par fenêtre, tous canaux confondus."""
	zero_crossing_rate: NDArray[np.float64]
	"""Fraction de transitions de signe, moyennée sur les canaux ; zéro est traité comme positif."""
	frequencies: NDArray[np.float64]
	"""Fréquences du spectre, en hertz."""
	spectrum: NDArray[np.float64]
	"""Puissance par fréquence en pleine échelle au carré, de forme (fenêtres, fréquences)."""
	spectral_centroid: NDArray[np.float64]
	"""Centroïde pondéré par la puissance, en hertz."""
	spectral_bandwidth: NDArray[np.float64]
	"""Écart-type des fréquences pondéré par la puissance, en hertz."""
	spectral_rolloff: NDArray[np.float64]
	"""Fréquence en hertz où la puissance cumulée atteint 95 %."""
	spectral_flatness: NDArray[np.float64]
	"""Rapport des moyennes géométrique et arithmétique de la puissance, entre 0 et 1."""
	spectral_flux: NDArray[np.float64]
	"""Norme des hausses de puissance entre spectres normalisés à somme 1 ; zéro pour la première fenêtre."""

	# --------------------------------------------------
	@classmethod
	def analyze(cls, samples: NDArray[np.float64], sample_rate: int, window_size: int) -> AudioAnalysis:
		"""
		Calcule les mesures sur des fenêtres rectangulaires sans recouvrement, avec des entrées validées en amont.

		Les canaux sont combinés par leurs puissances, sans annulation de phase entre canaux.
		La somme du spectre retrouve le RMS au carré ; seule la FFT complète la dernière fenêtre par des zéros.
		Au silence, les descripteurs spectraux hors flux valent ``NaN`` ; le spectre et les mesures temporelles restent nuls.

		:param samples: Amplitudes finies rapportées à la pleine échelle numérique, de forme (échantillons, canaux).
		:param sample_rate: Fréquence d'échantillonnage strictement positive, en hertz.
		:param window_size: Nombre strictement positif d'échantillons par fenêtre et par canal.
		:return: Mesures alignées sur ``times`` ; l'axe ``frequencies`` décrit les colonnes de ``spectrum``.
		"""
		times = compute_times(len(samples), sample_rate, window_size)
		frequencies = np.fft.rfftfreq(window_size, d=1 / sample_rate)
		count = len(times)
		analysis = cls(
				times=times, rms=np.empty(count), peak_amplitude=np.empty(count), zero_crossing_rate=np.zeros(count),
				frequencies=frequencies, spectrum=np.empty((count, len(frequencies))),
				spectral_centroid=np.full(count, np.nan), spectral_bandwidth=np.full(count, np.nan),
				spectral_rolloff=np.full(count, np.nan), spectral_flatness=np.full(count, np.nan), spectral_flux=np.zeros(count),
				)
		previous = np.zeros(len(frequencies))
		for index in range(count):
			start = index * window_size
			window = samples[start:start + window_size]
			analysis.rms[index] = compute_window_rms(window)
			analysis.peak_amplitude[index] = np.max(np.abs(window))
			analysis.zero_crossing_rate[index] = compute_zero_crossing_rate(window)

			power = compute_power_spectrum(window, window_size)
			analysis.spectrum[index] = power
			total_power = np.sum(power)
			normalized = power / total_power if total_power > 0 else np.zeros(len(frequencies))
			if total_power > 0:
				analysis.spectral_centroid[index], analysis.spectral_bandwidth[index] = compute_spectral_moments(normalized, frequencies)
				analysis.spectral_rolloff[index] = compute_spectral_rolloff(normalized, frequencies)
				analysis.spectral_flatness[index] = compute_spectral_flatness(power)
			if index > 0: analysis.spectral_flux[index] = compute_spectral_flux(normalized, previous)
			previous = normalized
		return analysis
