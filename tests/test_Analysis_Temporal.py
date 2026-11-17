"""Vérifie les mesures temporelles et l'horodatage des fenêtres."""

from __future__ import annotations

import numpy as np
import pytest

from synesthesia.Analysis import Temporal


# --------------------------------------------------
@pytest.mark.parametrize("sample_count, expected", [
		pytest.param(0, [], id="empty"),
		pytest.param(1, [0.05], id="short"),
		pytest.param(4, [0.1, 0.3], id="complete"),
		pytest.param(5, [0.1, 0.3, 0.45], id="partial")])
def test_compute_times(sample_count: int, expected: list[float]):
	"""Vérifie les centres des fenêtres, y compris les fenêtres incomplètes."""
	np.testing.assert_allclose(Temporal.compute_times(sample_count, 10, 2), expected, rtol=0, atol=1e-15)


# --------------------------------------------------
def test_compute_window_rms():
	"""Vérifie le RMS d'une fenêtre stéréo en opposition de phase."""
	assert Temporal.compute_window_rms(np.array([[0.5, -0.5], [-0.5, 0.5]])) == 0.5


# --------------------------------------------------
@pytest.mark.parametrize("samples, expected", [
		pytest.param(np.empty((0, 1)), 0.0, id="empty"),
		pytest.param(np.array([[-1.0]]), 0.0, id="single-sample"),
		pytest.param(np.array([[-1.0], [0.0], [1.0]]), 0.5, id="zero-is-positive"),
		pytest.param(np.array([[-1.0, 1.0], [1.0, 1.0], [-1.0, 1.0]]), 0.5, id="channel-average")])
def test_compute_zero_crossing_rate(samples: np.ndarray, expected: float):
	"""Vérifie la convention des zéros et la moyenne des canaux."""
	assert Temporal.compute_zero_crossing_rate(samples) == expected


# --------------------------------------------------
@pytest.mark.parametrize("samples, expected", [
		pytest.param(np.zeros((4, 1)), 0.0, id="silence"),
		pytest.param(np.full((4, 1), -0.5), 0.5, id="constant-amplitude"),
		pytest.param(np.array([[1.0], [0.0], [-1.0], [0.0]]), np.sqrt(0.5), id="sampled-sine"),
		pytest.param(np.array([[0.5, -0.5], [-0.5, 0.5]]), 0.5, id="opposite-channels")])
def test_compute_rms(samples: np.ndarray, expected: float):
	"""Vérifie des RMS connus, y compris sur des canaux en opposition de phase."""
	times, rms = Temporal.compute_rms(samples, 8, len(samples))
	np.testing.assert_allclose(rms, [expected], rtol=1e-14, atol=1e-14)
	np.testing.assert_array_equal(times, [len(samples) / 16])


# --------------------------------------------------
def test_compute_rms_partial_window():
	"""Vérifie la datation et l'absence de dilution de la dernière fenêtre par des zéros."""
	times, rms = Temporal.compute_rms(np.array([[0.0], [0.0], [0.5], [-0.5], [1.0]]), 10, 2)
	np.testing.assert_allclose(times, [0.1, 0.3, 0.45], rtol=0, atol=1e-15)
	np.testing.assert_array_equal(rms, [0.0, 0.5, 1.0])


# --------------------------------------------------
def test_compute_rms_short_signal():
	"""Vérifie qu'un signal plus court que la fenêtre conserve son amplitude RMS."""
	times, rms = Temporal.compute_rms(np.full((2, 1), 0.5), 10, 20)
	np.testing.assert_array_equal(times, [0.1])
	np.testing.assert_array_equal(rms, [0.5])


# --------------------------------------------------
def test_compute_rms_empty():
	"""Vérifie que le calcul seul accepte un tableau vide avec un canal défini."""
	times, rms = Temporal.compute_rms(np.empty((0, 1)), 10, 2)
	assert times.size == rms.size == 0
