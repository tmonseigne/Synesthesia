"""Sépare une piste audio à l'aide d'un modèle de démixage préentraîné."""

from __future__ import annotations

from collections.abc import Callable
from math import gcd
from pathlib import Path

import numpy as np
from numpy.typing import NDArray


class AudioDemixer:
	"""
	Réutilise un moteur de démixage pour des mélanges mono ou stéréo.

	Les moteurs sont importés à la création du démixeur correspondant.
	Le rééchantillonnage utilise SciPy lorsque la fréquence d'entrée diffère de celle du modèle.
	"""

	# --------------------------------------------------
	def __init__(self, infer: Callable[[NDArray[np.float32]], dict[str, NDArray[np.float32]]], model_rate: int, *, vocal_only: bool = False):
		"""
		Configure le démixeur autour d'un moteur stéréo.

		:param infer: Prédit les pistes sous forme de tableaux (échantillons, 2) à la fréquence du modèle.
		:param model_rate: Fréquence d'échantillonnage strictement positive du modèle, en hertz.
		:param vocal_only: Calcule l'accompagnement comme la différence entre le mélange et la voix estimée.
		"""
		if model_rate <= 0:
			raise ValueError("Model sample rate must be positive.")
		self._infer = infer
		self._model_rate = model_rate
		self._vocal_only = vocal_only

	# --------------------------------------------------
	@classmethod
	def for_vocals(cls, *, device: str = "auto", model_directory: Path | None = None) -> AudioDemixer:
		"""
		Charge HTDemucs pour séparer la voix et l'accompagnement.

		:param device: Périphérique PyTorch utilisé par le moteur. ``auto`` sélectionne CUDA si disponible, sinon le CPU.
		:param model_directory: Dossier facultatif contenant les poids HTDemucs officiels vérifiés, ``955717e8-8726e21a.th``.
		:return: Démixeur voix et accompagnement.
		"""
		import torch
		from demucs_infer.api import Separator

		if device == "auto": device = "cuda" if torch.cuda.is_available() else "cpu"
		separator = Separator(model="htdemucs" if model_directory is None else "955717e8", repo=model_directory, device=device, shifts=0)

		# --------------------------------------------------
		def infer(samples: NDArray[np.float32]) -> dict[str, NDArray[np.float32]]:
			"""Extrait la voix stéréo estimée par HTDemucs."""
			# La normalisation de Demucs estime un écart-type corrigé, qui exige au moins deux échantillons.
			waveform = torch.from_numpy(samples.T)
			if len(samples) == 1: waveform = torch.nn.functional.pad(waveform, (0, 1))
			_, stems = separator.separate_tensor(waveform)
			return {"vocals": stems["vocals"].cpu().numpy().T[:len(samples)]}

		return cls(infer, separator.samplerate, vocal_only=True)

	# --------------------------------------------------
	@staticmethod
	def _resample(samples: NDArray[np.float64], source_rate: int, target_rate: int) -> NDArray[np.float64]:
		"""
		Rééchantillonne avec un filtre polyphasé en conservant l'origine temporelle.

		:param samples: Signal de forme (échantillons, canaux).
		:param source_rate: Fréquence du signal, en hertz.
		:param target_rate: Fréquence souhaitée, en hertz.
		:return: Signal à la fréquence souhaitée.
		"""
		if source_rate == target_rate: return samples
		from scipy.signal import resample_poly

		divisor = gcd(source_rate, target_rate)
		return resample_poly(samples, target_rate // divisor, source_rate // divisor, axis=0)

	# --------------------------------------------------
	def separate(self, samples: NDArray[np.float64], sample_rate: int) -> dict[str, NDArray[np.float64]]:
		"""
		Estime les sources à partir du seul mélange audio.

		:param samples: Signal fini de forme (échantillons, canaux), mono ou stéréo, avec au moins un échantillon.
		:param sample_rate: Fréquence d'échantillonnage strictement positive du signal, en hertz.
		:return: Pistes estimées à la fréquence, à la longueur et au nombre de canaux du mélange.
		:raises ValueError: Si le signal, sa fréquence ou les sorties du modèle sont invalides.
		"""
		if samples.ndim != 2 or samples.shape[1] not in (1, 2) or len(samples) == 0 or not np.isfinite(samples).all():
			raise ValueError("Audio must be nonempty, finite, and shaped (sample_count, channels) with one or two channels.")
		if sample_rate <= 0:
			raise ValueError("Sample rate must be positive.")
		mono = samples.shape[1] == 1
		model_input = self._resample(samples, sample_rate, self._model_rate).astype(np.float32)
		if mono: model_input = np.repeat(model_input, 2, axis=1)
		stems = self._infer(model_input)
		if not stems or (self._vocal_only and "vocals" not in stems):
			raise ValueError("The model did not return the required audio sources.")
		result: dict[str, NDArray[np.float64]] = {}
		for name, stem in stems.items():
			if stem.shape != model_input.shape or not np.isfinite(stem).all():
				raise ValueError(f"Invalid model output for {name!r}.")
			waveform = stem.astype(np.float64)
			if mono: waveform = np.mean(waveform, axis=1, keepdims=True)
			result[name] = self._resample(waveform, self._model_rate, sample_rate)[:len(samples)]
		if self._vocal_only: result["accompaniment"] = samples - result["vocals"]
		return result
