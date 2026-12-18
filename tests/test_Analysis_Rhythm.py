"""Vérifie le calcul des mesures rythmiques à partir de tableaux NumPy."""

from __future__ import annotations

import numpy as np
import pytest

from synesthesia.Analysis import Rhythm


# --------------------------------------------------
@pytest.mark.parametrize("bpm", [60, 96, 120])
@pytest.mark.parametrize("metric", ["spectral_flux", "rms"])
def test_tempo_from_flux_or_rms(bpm: int, metric: str):
	"""Retrouve la période du flux spectral ou des attaques dans le RMS."""
	times, period = np.arange(1600) / 100, 60 / bpm
	phase = (times + period / 2) % period - period / 2
	envelope = np.exp(-.5 * (phase / .02) ** 2)
	silence = np.zeros_like(envelope)
	flux, rms = (envelope, silence) if metric == "spectral_flux" else (silence, envelope)
	tempo = Rhythm.compute_tempo_bpm(flux, rms, .01, len(times))

	assert tempo[len(times) // 2] == pytest.approx(bpm, abs=1.5)


# --------------------------------------------------
def test_tempo_silence():
	"""Le tempo reste indéfini au silence."""
	silence = np.zeros(1600)
	tempo = Rhythm.compute_tempo_bpm(silence, silence, .01, len(silence))

	np.testing.assert_array_equal(tempo, np.full_like(silence, np.nan))


# --------------------------------------------------
def test_tempo_without_full_window():
	"""Une fenêtre audio partielle seule ne permet pas d'estimer le tempo."""
	partial = np.array([.5])
	tempo = Rhythm.compute_tempo_bpm(partial, partial, .01, 0)

	np.testing.assert_array_equal(tempo, [np.nan])


# --------------------------------------------------
@pytest.mark.parametrize("count", [8, 1000], ids=["short", "isolated-attack"])
def test_tempo_without_period(count: int):
	"""Un extrait trop court ou une attaque isolée ne donne aucune période."""
	flux = np.zeros(count)
	flux[count // 2] = 1.
	tempo = Rhythm.compute_tempo_bpm(flux, np.zeros_like(flux), .01, count)

	np.testing.assert_array_equal(tempo, np.full_like(flux, np.nan))


# --------------------------------------------------
def test_tempo_changes():
	"""Retrouve deux tempos successifs sur une même grille d'analyse."""
	times = np.arange(1800) / 100
	# Les gaussiennes simulent une attaque toutes les secondes, puis toutes les demi-secondes.
	slow = np.exp(-.5 * (((times + .5) % 1 - .5) / .025) ** 2)
	fast = np.exp(-.5 * (((times + .25) % .5 - .25) / .025) ** 2)
	flux = np.concatenate((slow, fast))
	tempo = Rhythm.compute_tempo_bpm(flux, np.zeros_like(flux), .01, len(flux))

	assert tempo.shape == flux.shape
	# Les deux points de contrôle sont assez éloignés de la transition pour isoler chaque tempo.
	assert tempo[800] == pytest.approx(60, abs=1.5)
	assert tempo[2800] == pytest.approx(120, abs=1.5)


# --------------------------------------------------
def test_tempo_smoothing(monkeypatch):
	"""La médiane élimine deux estimations isolées et conserve les lacunes."""

	# --------------------------------------------------
	def estimate(window, _step):
		"""Injecte deux estimations à 60 BPM et une lacune dans une série à 120 BPM."""
		start = int(window[0])
		if not np.any(window) or start == 13: return None
		return 60.0 if start in (7, 8) else 120.0

	monkeypatch.setattr(Rhythm, "_periodic_tempo", estimate)
	flux = np.arange(30, dtype=float)
	raw = Rhythm.compute_tempo_bpm(flux, np.zeros_like(flux), 1, len(flux), smoothing_seconds=0)
	smooth = Rhythm.compute_tempo_bpm(flux, np.zeros_like(flux), 1, len(flux))

	np.testing.assert_array_equal(raw[12:14], [60, 60])
	np.testing.assert_array_equal(smooth[12:14], [120, 120])
	assert np.isnan(raw[18]) and np.isnan(smooth[18])


# --------------------------------------------------
def test_attack_density_gain():
	"""Deux transitoires par seconde donnent une densité stable en milieu de signal."""
	step = .05
	times = (np.arange(160, dtype=np.float64) + .5) * step
	frequencies = np.arange(64, dtype=np.float64) * 50.
	spectrum = np.full((len(times), len(frequencies)), .001)
	spectrum[5::10, :] = .050
	density = Rhythm.compute_attack_density(spectrum, frequencies, times, 8, step)
	quieter = Rhythm.compute_attack_density(spectrum * .01, frequencies, times, 8, step)

	assert density[70] == pytest.approx(2)
	np.testing.assert_array_equal(quieter, density)


# --------------------------------------------------
@pytest.mark.parametrize("count, sample_rate, window_size", [(2, 8000, 64), (4, 8000, 1), (4, 100, 16)],
						 ids=["short", "dc-only", "below-band"])
def test_attack_density_no_support(count: int, sample_rate: int, window_size: int):
	"""La densité est nulle si la grille temporelle ou fréquentielle ne permet pas la détection."""
	step = window_size / sample_rate
	times = (np.arange(count, dtype=np.float64) + .5) * step
	frequencies = np.fft.rfftfreq(window_size, d=1 / sample_rate)
	spectrum = np.ones((count, len(frequencies)))
	density = Rhythm.compute_attack_density(spectrum, frequencies, times, count * step, step)

	np.testing.assert_array_equal(density, np.zeros_like(times))
