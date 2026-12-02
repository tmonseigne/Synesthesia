"""Calcule les spectres de puissance et leurs descripteurs."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray


# --------------------------------------------------
def a_weighting(frequencies: NDArray[np.float64]) -> NDArray[np.float64]:
	"""
	Calcule le gain d'amplitude de la pondération A (IEC 61672-1).

	:param frequencies: Fréquences non négatives, en hertz.
	:return: Gains linéaires, nuls à zéro hertz. Leur carré pondère une puissance spectrale.
	"""
	squared = frequencies ** 2
	return (10 ** (2 / 20) * (12194 ** 2 * squared ** 2)
			/ ((squared + 20.6 ** 2) * np.sqrt((squared + 107.7 ** 2) * (squared + 737.9 ** 2)) * (squared + 12194 ** 2)))


# --------------------------------------------------
def compute_power_spectrum(samples: NDArray[np.float64], fft_size: int) -> NDArray[np.float64]:
	"""
	Calcule le spectre de puissance unilatéral d'une fenêtre, sans mélange préalable des canaux.

	:param samples: Fenêtre non vide d'amplitudes finies, de forme (échantillons, canaux).
	:param fft_size: Taille de FFT au moins égale à la longueur de la fenêtre ; les échantillons manquants sont nuls.
	:return: Puissance par fréquence en pleine échelle au carré, dont la somme vaut le RMS au carré.
	"""
	transform = np.fft.rfft(samples, n=fft_size, axis=0)
	# Parseval, spectre unilatéral : les fréquences hors DC et Nyquist représentent aussi leur fréquence négative.
	power = np.mean(np.abs(transform) ** 2, axis=1) / (fft_size * len(samples))
	power[1:-1 if fft_size % 2 == 0 else None] *= 2
	return power


# --------------------------------------------------
def compute_spectral_moments(normalized_power: NDArray[np.float64], frequencies: NDArray[np.float64]) -> tuple[float, float]:
	"""
	Calcule le centroïde et la largeur spectrale à partir des mêmes pondérations.

	:param normalized_power: Spectre de puissance normalisé à somme 1.
	:param frequencies: Fréquences du spectre, en hertz.
	:return: Centroïde et écart-type pondérés par la puissance, en hertz.
	"""
	centroid = np.dot(frequencies, normalized_power)
	bandwidth = np.sqrt(np.dot((frequencies - centroid) ** 2, normalized_power))
	return float(centroid), float(bandwidth)


# --------------------------------------------------
def compute_spectral_rolloff(normalized_power: NDArray[np.float64], frequencies: NDArray[np.float64]) -> float:
	"""
	Recherche la première fréquence où la puissance cumulée atteint 95 %.

	:param normalized_power: Spectre de puissance normalisé à somme 1.
	:param frequencies: Fréquences croissantes du spectre, en hertz.
	:return: Fréquence de roll-off en hertz.
	"""
	return float(frequencies[np.searchsorted(np.cumsum(normalized_power), 0.95)])


# --------------------------------------------------
def compute_spectral_flatness(power: NDArray[np.float64]) -> float:
	"""
	Calcule la platitude d'un spectre de puissance non nul.

	:param power: Puissances non négatives, de somme strictement positive.
	:return: Rapport des moyennes géométrique et arithmétique, entre 0 et 1.
	"""
	return float(np.exp(np.mean(np.log(power))) / np.mean(power)) if np.all(power > 0) else 0.0


# --------------------------------------------------
def compute_spectral_flux(current: NDArray[np.float64], previous: NDArray[np.float64]) -> float:
	"""
	Calcule la norme des hausses de puissance entre deux spectres successifs.

	:param current: Spectre de puissance courant, normalisé à somme 1 ou nul au silence.
	:param previous: Spectre de puissance précédent, normalisé à somme 1 ou nul au silence.
	:return: Norme euclidienne des différences positives.
	"""
	return float(np.linalg.norm(np.maximum(current - previous, 0)))
