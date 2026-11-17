"""Vérifie le décodage des fichiers audio."""

from __future__ import annotations

import numpy as np
import pytest
import soundfile as sf

from synesthesia.IO import Audio


# --------------------------------------------------
@pytest.mark.parametrize("channels", [1, 2], ids=["mono", "stereo"])
def test_read_audio(tmp_path, channels: int):
	"""Vérifie la fréquence, la forme et l'amplitude après lecture d'un WAV sans perte."""
	expected = np.array([[0.0], [0.25], [-0.5]], dtype=np.float64).repeat(channels, axis=1)
	path = tmp_path / "audio.wav"
	sf.write(path, expected, 8000, subtype="PCM_16")
	samples, sample_rate = Audio.read_audio(path)
	assert sample_rate == 8000
	np.testing.assert_array_equal(samples, expected)


# --------------------------------------------------
def test_read_audio_empty(tmp_path):
	"""Vérifie qu'un fichier audio vide est refusé explicitement."""
	path = tmp_path / "empty.wav"
	sf.write(path, np.empty((0, 1)), 8000, subtype="PCM_16")
	with pytest.raises(ValueError, match="no samples"): Audio.read_audio(path)


# --------------------------------------------------
def test_read_audio_missing(tmp_path):
	"""Vérifie que l'erreur du décodeur est propagée pour un fichier absent."""
	with pytest.raises(sf.LibsndfileError): Audio.read_audio(tmp_path / "missing.wav")


# --------------------------------------------------
@pytest.mark.parametrize("samples", [
		pytest.param(np.zeros(4), id="missing-channel-axis"),
		pytest.param(np.empty((4, 0)), id="no-channels"),
		pytest.param(np.zeros((2, 1, 1)), id="extra-axis")])
def test_read_audio_invalid_shape(monkeypatch, samples: np.ndarray):
	"""Vérifie le rejet d'une sortie du décodeur incompatible avec le contrat du pipeline."""
	monkeypatch.setattr(sf, "read", lambda *args, **kwargs: (samples, 8000))
	with pytest.raises(ValueError, match="shape"): Audio.read_audio("audio.wav")


# --------------------------------------------------
@pytest.mark.parametrize("amplitude", [np.nan, np.inf, -np.inf], ids=["nan", "positive-infinity", "negative-infinity"])
def test_read_audio_nonfinite_samples(tmp_path, amplitude: float):
	"""Vérifie le rejet des valeurs non finies après décodage d'un WAV flottant."""
	path = tmp_path / "nonfinite.wav"
	sf.write(path, np.array([[0.0], [amplitude]], dtype=np.float64), 8000, subtype="DOUBLE")
	with pytest.raises(ValueError, match="finite"): Audio.read_audio(path)


# --------------------------------------------------
@pytest.mark.parametrize("sample_rate", [0, -8000], ids=["zero", "negative"])
def test_read_audio_invalid_sample_rate(monkeypatch, sample_rate: int):
	"""Vérifie que le chargement refuse une fréquence non positive fournie par le décodeur."""
	monkeypatch.setattr(sf, "read", lambda *args, **kwargs: (np.zeros((4, 1)), sample_rate))
	with pytest.raises(ValueError, match="positive"): Audio.read_audio("audio.wav")
