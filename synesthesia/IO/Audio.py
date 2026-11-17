"""Décode les fichiers audio en échantillons numériques."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf
from numpy.typing import NDArray


# --------------------------------------------------
def read_audio(path: str | Path) -> tuple[NDArray[np.float64], int]:
	"""
	Décode et valide un fichier audio sans rééchantillonnage ni mélange des canaux.

	Les formats acceptés dépendent de la version et des options de compilation de libsndfile.

	:param path: Chemin du fichier audio à décoder.
	:return: Amplitudes finies rapportées à la pleine échelle numérique, de forme (échantillons, canaux), et fréquence positive en hertz.
	:raises soundfile.LibsndfileError: Si le fichier est inaccessible ou ne peut pas être décodé.
	:raises ValueError: Si les données décodées sont vides, mal dimensionnées, non finies ou si la fréquence n'est pas positive.
	"""
	samples, sample_rate = sf.read(str(path), dtype="float64", always_2d=True)
	if samples.ndim != 2 or samples.shape[1] == 0:
		raise ValueError("Audio samples must have shape (sample_count, channel_count), with at least one channel.")
	if len(samples) == 0:
		raise ValueError("Audio file contains no samples.")
	if not np.isfinite(samples).all():
		raise ValueError("Audio samples must be finite.")
	if sample_rate <= 0:
		raise ValueError("Sample rate must be positive.")
	return samples, sample_rate
