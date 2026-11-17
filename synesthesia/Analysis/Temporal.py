"""Calcule des mesures temporelles sur les échantillons audio décodés."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray


# --------------------------------------------------
def compute_times(sample_count: int, sample_rate: int, window_size: int) -> NDArray[np.float64]:
	"""
	Calcule les temps centraux des fenêtres successives, dernière fenêtre incomplète comprise.

	:param sample_count: Nombre d'échantillons par canal.
	:param sample_rate: Fréquence d'échantillonnage strictement positive, en hertz.
	:param window_size: Nombre strictement positif d'échantillons par fenêtre et par canal.
	:return: Tableau 1D des temps centraux en secondes.
	"""
	starts = np.arange(0, sample_count, window_size)
	lengths = np.minimum(window_size, sample_count - starts)
	return (starts + lengths / 2) / sample_rate


# --------------------------------------------------
def compute_window_rms(samples: NDArray[np.float64]) -> float:
	"""
	Calcule le RMS d'une fenêtre non vide, sans mélange préalable des canaux.

	:param samples: Amplitudes finies rapportées à la pleine échelle numérique, de forme (échantillons, canaux).
	:return: RMS en pleine échelle.
	"""
	return float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))


# --------------------------------------------------
def compute_zero_crossing_rate(samples: NDArray[np.float64]) -> float:
	"""
	Calcule la fraction de transitions de signe, moyennée sur les canaux ; zéro est traité comme positif.

	:param samples: Amplitudes finies rapportées à la pleine échelle numérique, de forme (échantillons, canaux).
	:return: Taux entre 0 et 1, ou zéro si la fenêtre contient moins de deux échantillons.
	"""
	if len(samples) < 2: return 0.0
	return float(np.mean(np.signbit(samples[1:]) != np.signbit(samples[:-1])))


# --------------------------------------------------
def compute_rms(samples: NDArray[np.float64], sample_rate: int, window_size: int) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
	"""
	Calcule le RMS sur des fenêtres successives sans recouvrement.

	Le RMS porte sur les échantillons et canaux de chaque fenêtre, sans mélange préalable des canaux.
	La dernière fenêtre utilise les échantillons restants, sans ajout de zéros.
	Une fenêtre commençant à l'indice s et contenant n échantillons est datée à (s + n / 2) / sample_rate secondes.
	Les entrées sont supposées validées en amont.

	:param samples: Amplitudes finies rapportées à la pleine échelle numérique, de forme (échantillons, canaux).
	:param sample_rate: Fréquence d'échantillonnage strictement positive, en hertz.
	:param window_size: Nombre strictement positif d'échantillons par fenêtre et par canal.
	:return: Tableaux 1D des temps centraux en secondes et des RMS en pleine échelle ; vides si le signal est vide.
	"""
	times = compute_times(len(samples), sample_rate, window_size)
	rms = np.empty(len(times), dtype=np.float64)
	for index in range(len(times)):
		start = index * window_size
		window = samples[start:start + window_size]
		rms[index] = compute_window_rms(window)
	return times, rms
