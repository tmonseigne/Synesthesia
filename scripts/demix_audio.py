"""Exporte les pistes démixées et compare leurs spectres aux références disponibles."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from math import gcd
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import soundfile as sf
from numpy.typing import NDArray
from plotly.subplots import make_subplots

from synesthesia.Analysis.AudioDemixer import AudioDemixer
from synesthesia.Analysis.Spectral import a_weighting, compute_power_spectrum
from synesthesia.IO.Audio import read_audio

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = {"coin": "coin_of_the_realm", "midnight": "midnight_serving_suggestion"}


@dataclass(frozen=True, slots=True)
class SpectralComparison:
	"""Mesures comparatives exportées pour une piste."""

	peak_hz: tuple[float, float] | None = None
	"""Fréquences des pics des spectres moyens, référence puis estimation."""
	centroid_hz: tuple[float, float] | None = None
	"""Centroïdes des spectres moyens, référence puis estimation."""
	median_peak_error_hz: float | None = None
	"""Médiane des écarts absolus de pic par fenêtre."""
	p90_peak_error_hz: float | None = None
	"""90ᵉ percentile des écarts absolus de pic par fenêtre."""
	level_difference_db: float | None = None
	"""Rapport d'énergie en dB entre l'estimation et la référence."""
	active_windows: tuple[int, int] | None = None
	"""Nombre de fenêtres actives dans les deux pistes puis dans la référence."""


# --------------------------------------------------
def parse_arguments() -> tuple[argparse.ArgumentParser, argparse.Namespace]:
	"""Lit les arguments et résout les chemins de l'exemple choisi."""
	parser = argparse.ArgumentParser(description="Separate an audio file into WAV stems and compare them with optional references.")
	inputs = parser.add_mutually_exclusive_group()
	inputs.add_argument("audio", nargs="?", type=Path, help="Input audio file. Defaults to the Coin of the Realm example.")
	inputs.add_argument("--example", choices=EXAMPLES, help="Use a bundled example and its reference stems.")
	parser.add_argument("--references", type=Path, help="Directory containing aligned MP3 references named after the output stems.")
	parser.add_argument("--models-dir", type=Path, default=ROOT / "_output/demixing_local", help="Directory with htdemucs/ and optional packages/.")
	parser.add_argument("--output", type=Path, help="Output directory for WAV tracks, spectra and metrics.json.")
	parser.add_argument("--english-plots", action="store_true", help="Also export English versions of the spectrum plots.")
	parser.add_argument("--device", default="auto", help="PyTorch device (default: auto, CUDA if available, otherwise CPU).")
	parser.add_argument("--threads", type=int, default=8, help="Number of PyTorch CPU threads (default: 8).")
	args = parser.parse_args()
	if args.threads < 1: parser.error("Thread count must be positive.")
	if args.audio is None:
		slug = EXAMPLES[args.example or "coin"]
		args.audio = ROOT / "samples" / slug / "mixture.mp3"
		if args.references is None: args.references = args.audio.parent
	else:
		slug = args.audio.stem
	args.output = args.output or ROOT / "_output/demix" / f"{slug}-vocals"
	if args.references is not None and not args.references.is_dir(): parser.error(f"Reference directory does not exist: {args.references}")
	return parser, args


# --------------------------------------------------
def load_reference(directory: Path, name: str, sample_rate: int) -> NDArray[np.float64] | None:
	"""
	Charge une référence de même origine temporelle que le mélange.

	:param directory: Dossier des références dont le nom de fichier identifie la source.
	:param name: Nom de la piste attendue, sans extension.
	:param sample_rate: Fréquence de comparaison, en hertz.
	:return: Référence rééchantillonnée, ou ``None`` si la piste est absente.
	"""
	path = directory / f"{name}.mp3"
	if not path.is_file(): return None
	waveform, rate = read_audio(path)
	if rate == sample_rate: return waveform
	from scipy.signal import resample_poly

	divisor = gcd(sample_rate, rate)
	return resample_poly(waveform, sample_rate // divisor, rate // divisor, axis=0)


# --------------------------------------------------
def load_accompaniment(directory: Path, sample_rate: int) -> NDArray[np.float64] | None:
	"""
	Reconstitue la référence instrumentale à partir des pistes alignées de l'échantillon.

	:param directory: Dossier de référence avec manifeste ou piste d'accompagnement explicite.
	:param sample_rate: Fréquence de comparaison, en hertz.
	:return: Référence complète ou ``None`` si une piste manque.
	"""
	reference = load_reference(directory, "accompaniment", sample_rate)
	manifest = directory / "manifest.json"
	if reference is not None or not manifest.is_file(): return reference
	source_names = json.loads(manifest.read_text(encoding="utf-8"))["sources"]
	for name in source_names:
		if name == "vocals": continue
		stem = load_reference(directory, name, sample_rate)
		if stem is None or (reference is not None and stem.shape != reference.shape): return None
		if reference is None: reference = stem
		else: reference += stem
	return reference


# --------------------------------------------------
def calculate_spectra(samples: NDArray[np.float64], window: NDArray[np.float64], starts: NDArray[np.int64]) -> NDArray[np.float64]:
	"""
	Calcule la puissance moyenne des canaux pour chaque fenêtre complète.

	:param samples: Amplitudes de forme (échantillons, canaux).
	:param window: Coefficients de la fenêtre de Hann périodique.
	:param starts: Indices de début des fenêtres complètes.
	:return: Puissance par fenêtre et par fréquence positive ou nulle.
	"""
	return np.stack([compute_power_spectrum(samples[start:start + len(window)] * window[:, None], len(window)) for start in starts])


# --------------------------------------------------
def compute_si_sdr(reference: NDArray[np.float64], estimate: NDArray[np.float64], *, a_weighted_rate: int | None = None) -> float | None:
	"""
	Mesure le rapport signal/distorsion après ajustement d'un gain commun à tous les canaux.

	:param reference: Piste de référence de forme (échantillons, canaux).
	:param estimate: Estimation de même forme.
	:param a_weighted_rate: Fréquence d'échantillonnage, en hertz, pour activer la pondération A.
	:return: SI-SDR en dB, ou ``None`` si une piste a une énergie nulle après centrage.
	"""
	centered_reference = reference - reference.mean(axis=0)
	centered_estimate = estimate - estimate.mean(axis=0)
	target: NDArray[np.float64] | NDArray[np.complex128] = centered_reference
	prediction: NDArray[np.float64] | NDArray[np.complex128] = centered_estimate
	if a_weighted_rate is not None:
		gain = a_weighting(np.fft.rfftfreq(len(reference), 1 / a_weighted_rate))
		# Parseval : chaque bin hors DC et Nyquist représente aussi sa fréquence négative.
		gain[1:-1 if len(reference) % 2 == 0 else None] *= np.sqrt(2)
		target = np.fft.rfft(centered_reference, axis=0) * gain[:, None]
		prediction = np.fft.rfft(centered_estimate, axis=0) * gain[:, None]
	target_energy = np.vdot(target, target).real
	if target_energy == 0 or np.vdot(prediction, prediction).real == 0: return None
	projection = target * (np.vdot(target, prediction).real / target_energy)
	error = prediction - projection
	projection_energy, error_energy = np.vdot(projection, projection).real, np.vdot(error, error).real
	if error_energy == 0: return float("inf")
	if projection_energy == 0: return float("-inf")
	return float(10 * np.log10(projection_energy / error_energy))


# --------------------------------------------------
def compare_stem(reference: NDArray[np.float64], estimate: NDArray[np.float64], sample_rate: int) -> tuple[go.Figure, SpectralComparison]:
	"""
	Compare une estimation à sa référence alignée, avec une FFT fenêtrée dans le temps.

	:param reference: Piste de référence de forme (échantillons, canaux).
	:param estimate: Piste estimée de même forme.
	:param sample_rate: Fréquence commune, en hertz.
	:return: Graphiques et mesures numériques de la comparaison spectrale.
	"""
	size = min(8192, len(reference))
	starts = np.arange(0, len(reference) - size + 1, max(1, size // 2))
	times = (starts + size / 2) / sample_rate
	window = np.hanning(size + 1)[:-1]
	frequencies = np.fft.rfftfreq(size, 1 / sample_rate)[1:]
	ref_power, estimate_power = (calculate_spectra(track, window, starts)[:, 1:] for track in (reference, estimate))
	ref_energy, estimate_energy = ref_power.sum(axis=1), estimate_power.sum(axis=1)
	floor = ref_energy.max() * 10 ** (-35 / 10)
	active = ref_energy > floor
	shared_active = active & (estimate_energy > floor)
	figure = make_subplots(rows=2, cols=1, subplot_titles=("Spectre moyen pendant l’activité de la référence", "Pic spectral au cours du temps"))
	peaks = []
	centroids = []
	for name, power, mask, color in (("Référence", ref_power, active, "#196b90"), ("Estimation", estimate_power, shared_active, "#b64e24")):
		mean_power = power[active].mean(axis=0) if active.any() else np.zeros_like(frequencies)
		if mean_power.sum() > 0:
			relative_db = 10 * np.log10(np.maximum(mean_power / mean_power.max(), 1e-9))
			figure.add_trace(go.Scatter(x=frequencies, y=relative_db, name=name, line={"color": color}, legendgroup=name), row=1, col=1)
			peaks.append(float(frequencies[np.argmax(mean_power)]))
			centroids.append(float(np.dot(frequencies, mean_power) / mean_power.sum()))
		dominant = np.where(mask, frequencies[power.argmax(axis=1)], np.nan)
		figure.add_trace(go.Scatter(x=times, y=dominant, name=name, line={"color": color}, legendgroup=name, showlegend=False), row=2, col=1)
	figure.update_xaxes(title_text="Fréquence (Hz)", type="log", row=1, col=1)
	figure.update_yaxes(title_text="dB relatifs au pic", range=[-85, 3], row=1, col=1)
	figure.update_xaxes(title_text="Temps (s)", row=2, col=1)
	figure.update_yaxes(title_text="Fréquence (Hz)", type="log", row=2, col=1)
	figure.update_layout(height=610, margin={"t": 65, "b": 40}, hovermode="x unified")
	if len(peaks) < 2 or not shared_active.any():
		return figure, SpectralComparison()
	deviations = np.abs(frequencies[ref_power[shared_active].argmax(axis=1)] - frequencies[estimate_power[shared_active].argmax(axis=1)])
	# Le changement de niveau est calculé séparément de la normalisation des spectres.
	level_db = 10 * np.log10(np.sum(estimate ** 2) / np.sum(reference ** 2))
	return figure, SpectralComparison(
			peak_hz=(peaks[0], peaks[1]), centroid_hz=(centroids[0], centroids[1]),
			median_peak_error_hz=float(np.median(deviations)), p90_peak_error_hz=float(np.percentile(deviations, 90)),
			level_difference_db=float(level_db), active_windows=(int(shared_active.sum()), int(active.sum())),
			)


# --------------------------------------------------
def translate_spectrum_plot(figure: go.Figure):
	"""
	Remplace en place les titres, les axes et les légendes du graphique par leurs libellés anglais.

	:param figure: Comparaison spectrale à deux panneaux produite par :func:`compare_stem`.
	"""
	figure.layout.annotations[0].text = "Mean spectrum during reference activity"
	figure.layout.annotations[1].text = "Spectral peak over time"
	figure.update_xaxes(title_text="Frequency (Hz)", row=1, col=1)
	figure.update_yaxes(title_text="dB relative to peak", row=1, col=1)
	figure.update_xaxes(title_text="Time (s)", row=2, col=1)
	figure.update_yaxes(title_text="Frequency (Hz)", row=2, col=1)
	for french, english in (("Référence", "Reference"), ("Estimation", "Estimate")):
		figure.update_traces(name=english, legendgroup=english, selector={"name": french})


# --------------------------------------------------
def write_artifacts(
		output: Path, audio: Path, mixture: NDArray[np.float64], stems: dict[str, NDArray[np.float64]], references: Path | None, sample_rate: int,
		*, english_plots: bool = False,
		) -> None:
	"""
	Exporte séparément les pistes WAV, les graphiques et les mesures de comparaison.

	:param output: Dossier de sortie.
	:param audio: Chemin du fichier audio d'entrée.
	:param mixture: Mélange décodé à exporter pour l'écoute.
	:param stems: Estimations à la fréquence et au format du mélange.
	:param references: Dossier facultatif des références MP3 alignées.
	:param sample_rate: Fréquence du mélange, en hertz.
	:param english_plots: Ajoute une version en anglais de chaque graphique.
	"""
	if references is not None and output.resolve() == references.resolve():
		raise ValueError("Output and reference directories must be different.")
	output_paths = [output / f"{prefix}{name}.wav" for name in stems for prefix in ("", "reference_")]
	output_paths.append(output / "mixture.wav")
	if any(path.resolve() == audio.resolve() for path in output_paths):
		raise ValueError("A stem would overwrite the input audio file.")
	output.mkdir(parents=True, exist_ok=True)
	sf.write(output / "mixture.wav", mixture, sample_rate, subtype="FLOAT")
	metrics: dict[str, dict[str, object] | None] = {}
	for name, estimate in stems.items():
		sf.write(output / f"{name}.wav", estimate, sample_rate, subtype="FLOAT")
		reference = None
		if references is not None:
			reference = load_accompaniment(references, sample_rate) if name == "accompaniment" else load_reference(references, name, sample_rate)
		metrics[name] = None
		if reference is None or reference.shape != estimate.shape or len(reference) < 2: continue
		sf.write(output / f"reference_{name}.wav", reference, sample_rate, subtype="FLOAT")
		figure, comparison = compare_stem(reference, estimate, sample_rate)
		plot_path = output / f"spectrum_{name}.html"
		figure.write_html(plot_path, include_plotlyjs="directory", config={"responsive": True})
		if english_plots:
			translate_spectrum_plot(figure)
			figure.write_html(plot_path.with_suffix(".en.html"), include_plotlyjs="directory", config={"responsive": True})
		scores = (compute_si_sdr(reference, estimate), compute_si_sdr(reference, estimate, a_weighted_rate=sample_rate))
		# Le format JSON représente les scores infinis par une chaîne et les mesures indéfinies par null.
		si_sdr, weighted_si_sdr = (score if score is None or np.isfinite(score) else str(score) for score in scores)
		metrics[name] = {"si_sdr_db": si_sdr, "a_weighted_si_sdr_db": weighted_si_sdr, **asdict(comparison)}
	(output / "metrics.json").write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n", encoding="utf-8")


# --------------------------------------------------
def main() -> None:
	"""Sépare la voix de l'accompagnement et exporte les résultats."""
	parser, args = parse_arguments()
	packages = args.models_dir / "packages"
	if packages.is_dir(): sys.path.insert(0, str(packages.resolve()))
	try:
		import torch

		mixture, rate = read_audio(args.audio)
		torch.set_num_threads(args.threads)
		torch.set_num_interop_threads(1)
		local = args.models_dir / "htdemucs"
		demixer = AudioDemixer.for_vocals(device=args.device, model_directory=local if local.is_dir() else None)
		stems = demixer.separate(mixture, rate)
		write_artifacts(args.output, args.audio, mixture, stems, args.references, rate, english_plots=args.english_plots)
	except (OSError, ValueError, ImportError, RuntimeError) as error:
		parser.error(str(error))
	print(f"Stems ({len(stems)}): {', '.join(stems)}")
	print(f"Artifacts: {args.output.resolve()}")


if __name__ == "__main__":
	main()
