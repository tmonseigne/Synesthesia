"""Vérifie le contrat audio du démixeur sans charger de modèle."""

from unittest.mock import Mock

import numpy as np
import pytest
from numpy.typing import NDArray

from synesthesia.Analysis.AudioDemixer import AudioDemixer


# --------------------------------------------------
def test_invalid_model_rate():
	"""Refuse une fréquence nulle pour le modèle."""
	with pytest.raises(ValueError, match="Model sample rate must be positive"): AudioDemixer(Mock(), 0)


# --------------------------------------------------
@pytest.mark.parametrize(("cuda_available", "device", "expected_device"),
						 [(True, None, "cuda"), (False, None, "cpu"), (True, "cpu", "cpu"), (False, "cuda:1", "cuda:1")],
						 ids=["auto-cuda", "auto-cpu", "explicit-cpu", "explicit-cuda"])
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
@pytest.mark.parametrize(("mixture", "expected_waveform"),
						 [(np.array([[0.5, -0.25]]), np.array([[0.5, 0.0], [-0.25, 0.0]], dtype=np.float32)),
						  (np.array([[0.5, -0.25], [0.25, 0.75], [-0.5, 0.125]]), np.array([[0.5, 0.25, -0.5], [-0.25, 0.75, 0.125]], dtype=np.float32))],
						 ids=["single-sample", "multiple-samples"])
def test_for_vocals_stereo(monkeypatch, mixture: NDArray[np.float64], expected_waveform: NDArray[np.float32]):
	"""Vérifie les axes transmis au séparateur et le retrait du remplissage dans les pistes."""
	import torch

	waveform = torch.from_numpy(expected_waveform)
	separator = Mock(samplerate=44100)
	separator.separate_tensor.return_value = (waveform, {"vocals": waveform / 2})
	monkeypatch.setattr("demucs_infer.api.Separator", Mock(return_value=separator))

	stems = AudioDemixer.for_vocals(device="cpu").separate(mixture, 44100)

	separator.separate_tensor.assert_called_once()
	model_input = separator.separate_tensor.call_args.args[0]
	assert model_input.dtype == torch.float32
	np.testing.assert_array_equal(model_input.numpy(), expected_waveform)
	np.testing.assert_array_equal(stems["vocals"], mixture / 2)
	np.testing.assert_array_equal(stems["accompaniment"], mixture / 2)


# --------------------------------------------------
@pytest.mark.parametrize("samples", [np.zeros(2), np.zeros((2, 3)), np.empty((0, 2)), np.array([[np.nan, 0.0]])],
						 ids=["one-dimensional", "three-channels", "empty", "nonfinite"])
def test_invalid_audio_is_rejected(samples: NDArray[np.float64]):
	"""Refuse les signaux de forme invalide, vides ou non finis avant le démixage."""
	infer = Mock()
	with pytest.raises(ValueError, match="Audio must be nonempty, finite, and shaped"): AudioDemixer(infer, 44100).separate(samples, 44100)
	infer.assert_not_called()


# --------------------------------------------------
def test_invalid_input_rate():
	"""Refuse une fréquence nulle pour le signal d'entrée."""
	infer = Mock()
	with pytest.raises(ValueError, match="Sample rate must be positive"): AudioDemixer(infer, 44100).separate(np.zeros((2, 2)), 0)
	infer.assert_not_called()


# --------------------------------------------------
@pytest.mark.parametrize(("stem_names", "vocal_only"), [((), False), (("piano",), True)], ids=["empty-stems", "missing-vocals"])
def test_missing_sources(stem_names: tuple[str, ...], vocal_only: bool):
	"""Détecte l'absence de pistes ou l'absence de voix en mode vocal."""
	demixer = AudioDemixer(lambda samples: dict.fromkeys(stem_names, samples), 44100, vocal_only=vocal_only)
	with pytest.raises(ValueError, match="The model did not return the required audio sources"): demixer.separate(np.zeros((2, 2)), 44100)


# --------------------------------------------------
def test_mono_recombination() -> None:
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
def test_stereo_resampling_length() -> None:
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
def test_invalid_model_output() -> None:
	"""Détecte une piste de longueur incompatible avec le mélange."""
	demixer = AudioDemixer(lambda samples: {"vocals": samples[:-1]}, 48000, vocal_only=True)
	with pytest.raises(ValueError, match="Invalid model output"): demixer.separate(np.ones((10, 2)), 48000)
