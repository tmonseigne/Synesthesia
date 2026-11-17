"""Vérifie l'alignement et les mesures de l'analyse audio."""

from __future__ import annotations

from dataclasses import fields

import numpy as np
import pytest

from synesthesia.Analysis.AudioAnalysis import AudioAnalysis


# --------------------------------------------------
@pytest.mark.parametrize("sample_count, window_size", [(0, 8), (1, 1), (3, 8), (16, 8), (19, 8), (19, 7)])
def test_analyze_alignment(sample_count: int, window_size: int):
	"""Vérifie l'alignement des tableaux et la conservation de la puissance sur les fenêtres paires, impaires et incomplètes."""
	samples = np.random.default_rng(42).uniform(-0.5, 0.5, (sample_count, 2))
	analysis = AudioAnalysis.analyze(samples, 8000, window_size)
	count = (sample_count + window_size - 1) // window_size
	for member in fields(analysis):
		values = getattr(analysis, member.name)
		assert values.dtype == np.float64
		if member.name == "frequencies": assert values.shape == (window_size // 2 + 1,)
		elif member.name == "spectrum": assert values.shape == (count, window_size // 2 + 1)
		else: assert values.shape == (count,)
	np.testing.assert_allclose(np.sum(analysis.spectrum, axis=1), analysis.rms ** 2, rtol=1e-12, atol=1e-15)
	assert np.all(analysis.peak_amplitude >= analysis.rms - 1e-15)


# --------------------------------------------------
def test_analyze_silence():
	"""Vérifie les valeurs absentes des descripteurs spectraux au silence."""
	analysis = AudioAnalysis.analyze(np.zeros((12, 2)), 8000, 8)
	for values in (analysis.rms, analysis.peak_amplitude, analysis.zero_crossing_rate, analysis.spectral_flux, analysis.spectrum):
		assert np.all(values == 0)
	for values in (analysis.spectral_centroid, analysis.spectral_bandwidth, analysis.spectral_rolloff, analysis.spectral_flatness):
		assert np.isnan(values).all()


# --------------------------------------------------
def test_analyze_single_frequency():
	"""Vérifie une sinusoïde exactement alignée sur une fréquence de la FFT."""
	samples = np.sin(2 * np.pi * 8 * np.arange(128) / 64).reshape(-1, 1)
	analysis = AudioAnalysis.analyze(samples, 64, 64)
	np.testing.assert_array_equal(analysis.times, [0.5, 1.5])
	np.testing.assert_allclose(analysis.rms, np.sqrt(0.5), rtol=1e-14)
	np.testing.assert_allclose(analysis.spectrum[:, 8], 0.5, rtol=1e-14)
	np.testing.assert_allclose(analysis.spectral_centroid, 8, atol=1e-12)
	np.testing.assert_allclose(analysis.spectral_bandwidth, 0, atol=1e-12)
	np.testing.assert_array_equal(analysis.spectral_rolloff, [8, 8])
	np.testing.assert_allclose(analysis.spectral_flux, 0, atol=1e-12)
	assert np.all(analysis.spectral_flatness < 1e-12)


# --------------------------------------------------
def test_analyze_opposite_channels():
	"""Vérifie que les canaux opposés ne s'annulent pas."""
	samples = np.tile([0.5, -0.5], 8).reshape(-1, 1)
	mono = AudioAnalysis.analyze(samples, 8000, 8)
	stereo = AudioAnalysis.analyze(np.column_stack((samples, -samples)), 8000, 8)
	for member in fields(mono):
		np.testing.assert_allclose(getattr(stereo, member.name), getattr(mono, member.name), rtol=1e-14, atol=1e-14, equal_nan=True)
	np.testing.assert_array_equal(stereo.zero_crossing_rate, [1, 1])


# --------------------------------------------------
def test_analyze_flux():
	"""Vérifie que le flux ignore un gain global et réagit à une nouvelle fréquence."""
	first = np.full(8, 0.25)
	second = np.full(8, 0.5)
	third = np.tile([0.5, -0.5], 4)
	analysis = AudioAnalysis.analyze(np.concatenate((first, second, third)).reshape(-1, 1), 8, 8)
	np.testing.assert_allclose(analysis.spectral_flux, [0, 0, 1], atol=1e-14)
	np.testing.assert_array_equal(analysis.spectral_centroid, [0, 0, 4])


# --------------------------------------------------
def test_analyze_zero_crossings():
	"""Vérifie la convention de signe des zéros et la fenêtre d'un seul échantillon."""
	analysis = AudioAnalysis.analyze(np.array([[-1.0], [0.0], [1.0], [0.0], [-1.0]]), 10, 4)
	np.testing.assert_allclose(analysis.zero_crossing_rate, [1 / 3, 0])


# --------------------------------------------------
def test_analyze_flatness():
	"""Vérifie un spectre plat en puissance après pondération unilatérale."""
	# Pour N=4, les coefficients internes doivent être divisés par racine(2) avant la symétrisation en puissance.
	samples = np.fft.irfft(np.array([1.0, 1 / np.sqrt(2), 1.0]), n=4).reshape(-1, 1)
	analysis = AudioAnalysis.analyze(samples, 4, 4)
	np.testing.assert_allclose(analysis.spectral_flatness, [1], rtol=1e-14)
