"""Vérifie les calculs spectraux indépendants de l'analyse complète."""

from __future__ import annotations

import numpy as np
import pytest

from synesthesia.Analysis import Spectral


# --------------------------------------------------
def test_a_weighting():
	"""Vérifie la pondération A (IEC 61672-1)."""
	frequencies = np.geomspace(1000, 5000, 10)
	gains = Spectral.a_weighting(frequencies)
	ref = [1.00001629, 1.05657125, 1.10023314, 1.13119676, 1.15008114, 1.15744748, 1.15344591, 1.13762867, 1.1089408, 1.06591287]
	np.testing.assert_allclose(gains, ref, atol=1e-8)


# --------------------------------------------------
def test_compute_power_spectrum():
	"""Vérifie la puissance de la composante continue et le zero-padding d'une fenêtre courte."""
	np.testing.assert_array_equal(Spectral.compute_power_spectrum(np.full((4, 1), 0.5), 4), [0.25, 0, 0])
	np.testing.assert_array_equal(Spectral.compute_power_spectrum(np.array([[1.0]]), 4), [0.25, 0.5, 0.25])


# --------------------------------------------------
def test_compute_spectral_moments():
	"""Vérifie les moments d'une répartition symétrique de puissance."""
	centroid, bandwidth = Spectral.compute_spectral_moments(np.array([0.5, 0, 0.5]), np.array([0.0, 100.0, 200.0]))
	assert centroid == bandwidth == 100.0


# --------------------------------------------------
def test_compute_spectral_rolloff():
	"""Vérifie que la fréquence est retenue dès que le seuil cumulé est atteint."""
	assert Spectral.compute_spectral_rolloff(np.array([0.5, 0.45, 0.05]), np.array([0.0, 100.0, 200.0])) == 100.0


# --------------------------------------------------
@pytest.mark.parametrize("power, expected", [
		pytest.param(np.ones(4), 1.0, id="flat"),
		pytest.param(np.array([1.0, 0, 0]), 0.0, id="zero-bin"),
		pytest.param(np.array([1.0, 4.0]), 0.8, id="unequal-bins")])
def test_compute_spectral_flatness(power: np.ndarray, expected: float):
	"""Vérifie la platitude de répartitions connues."""
	assert Spectral.compute_spectral_flatness(power) == pytest.approx(expected, rel=1e-14)


# --------------------------------------------------
@pytest.mark.parametrize("current, previous, expected", [
		pytest.param([0.0, 1.0], [1.0, 0.0], 1.0, id="new-frequency"),
		pytest.param([0.0, 0.0], [1.0, 0.0], 0.0, id="decay"),
		pytest.param([0.5, 0.5], [0.5, 0.5], 0.0, id="unchanged")])
def test_compute_spectral_flux(current: list[float], previous: list[float], expected: float):
	"""Vérifie que seules les hausses de puissance contribuent au flux."""
	assert Spectral.compute_spectral_flux(np.array(current), np.array(previous)) == expected
