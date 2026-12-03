"""Vérifie le contrat audio du démixeur sans charger de modèle."""

from unittest.mock import Mock

import numpy as np
import pytest
from numpy.typing import NDArray

from synesthesia.Analysis.AudioDemixer import AudioDemixer


# --------------------------------------------------
@pytest.mark.parametrize(
		("cuda_available", "device", "expected_device"),
		[(True, None, "cuda"), (False, None, "cpu"), (True, "cpu", "cpu"), (False, "cuda:1", "cuda:1")],
		ids=["auto-cuda", "auto-cpu", "explicit-cpu", "explicit-cuda"],
		)
def test_for_vocals_selects_device(monkeypatch, cuda_available: bool, device: str | None, expected_device: str) -> None:
	"""Sélectionne le périphérique automatiquement ou respecte le choix explicite."""
	cuda_detection = Mock(return_value=cuda_available)
	separator = Mock(return_value=Mock(samplerate=44100))
	monkeypatch.setattr("torch.cuda.is_available", cuda_detection)
	monkeypatch.setattr("demucs_infer.api.Separator", separator)

	if device is None:
		AudioDemixer.for_vocals()
		cuda_detection.assert_called_once_with()
	else:
		AudioDemixer.for_vocals(device=device)
		cuda_detection.assert_not_called()
	assert separator.call_args.kwargs["device"] == expected_device


# --------------------------------------------------
def test_mono_vocals_and_accompaniment_recombine() -> None:
	"""Duplique le mono pour le modèle et restitue deux pistes mono complémentaires."""
	mixture = np.array([[0.25], [0.5], [-0.25]])

	# --------------------------------------------------
	def infer(samples: NDArray[np.float32]) -> dict[str, NDArray[np.float32]]:
		"""Simule un modèle qui estime deux canaux vocaux différents."""
		np.testing.assert_array_equal(samples[:, :1], mixture)
		np.testing.assert_array_equal(samples[:, 1:], mixture)
		return {"vocals": samples * np.array([0.25, 0.75], dtype=np.float32)}

	stems = AudioDemixer(infer, 48000, vocal_only=True).separate(mixture, 48000)
	assert set(stems) == {"vocals", "accompaniment"}
	np.testing.assert_array_equal(stems["vocals"], mixture / 2)
	np.testing.assert_array_equal(stems["vocals"] + stems["accompaniment"], mixture)


# --------------------------------------------------
def test_stereo_sources_keep_input_length_after_resampling() -> None:
	"""Conserve les canaux et la longueur exacte malgré les arrondis du rééchantillonnage."""
	pytest.importorskip("scipy.signal")
	mixture = np.zeros((101, 2))
	mixture[48, 0] = 1

	# --------------------------------------------------
	def infer(samples: NDArray[np.float32]) -> dict[str, NDArray[np.float32]]:
		"""Retourne une piste stéréo à la fréquence du modèle."""
		assert samples.shape == (93, 2)
		return {"piano": samples}

	stem = AudioDemixer(infer, 44100).separate(mixture, 48000)["piano"]
	assert stem.shape == mixture.shape
	assert np.argmax(stem[:, 0]) == 48
	np.testing.assert_array_equal(stem[:, 1], mixture[:, 1])


# --------------------------------------------------
def test_incompatible_model_output_is_rejected() -> None:
	"""Détecte une piste de longueur incompatible avec le mélange."""
	demixer = AudioDemixer(lambda samples: {"vocals": samples[:-1]}, 48000, vocal_only=True)
	with pytest.raises(ValueError, match="Invalid model output"):
		demixer.separate(np.ones((10, 2)), 48000)
