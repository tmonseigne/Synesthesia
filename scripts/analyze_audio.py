"""
Produit un rapport des mesures temporelles et spectrales d'un court fichier audio.

Sans argument, analyse l'extrait partagé de Coin of the Realm et écrit le graphique dans ``scripts/_output/audio_analysis.html``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import soundfile as sf
from numpy.typing import NDArray
from plotly.subplots import make_subplots

from synesthesia.Analysis.AudioAnalysis import AudioAnalysis
from synesthesia.IO.Audio import read_audio


# --------------------------------------------------
def parse_arguments() -> tuple[argparse.ArgumentParser, argparse.Namespace]:
	"""
	Lit et valide les arguments de la commande.

	:return: Analyseur utilisé pour signaler les erreurs et arguments validés.
	"""
	# Les chemins par défaut restent valides lorsque PyCharm utilise le dossier du script comme répertoire de travail.
	path = Path(__file__).resolve().parent
	parser = argparse.ArgumentParser(description="Plot an audio waveform and its time-domain and spectral measurements.")
	parser.add_argument("audio", type=Path, nargs="?", default=path.parent / "samples/coin_of_the_realm/mixture.mp3",
						help="Input audio file (default: the shared Coin of the Realm mixture).")
	parser.add_argument("--window-ms", type=float, default=20.0, help="Non-overlapping analysis window duration in milliseconds (default: 20).")
	parser.add_argument("--output", type=Path, default=path / "_output/audio_analysis.html", help="Output HTML path.")
	args = parser.parse_args()
	if not np.isfinite(args.window_ms) or args.window_ms <= 0: parser.error("Window duration must be finite and positive.")
	return parser, args


# --------------------------------------------------
def generate_report(audio_path: Path, samples: NDArray[np.float64], sample_rate: int, analysis: AudioAnalysis, output_path: Path):
	"""
	Enregistre un rapport HTML autonome des mesures déjà calculées.

	:param audio_path: Chemin du fichier audio, utilisé pour le titre du graphique.
	:param samples: Amplitudes finies rapportées à la pleine échelle numérique, de forme (échantillons, canaux).
	:param sample_rate: Fréquence d'échantillonnage strictement positive, en hertz.
	:param analysis: Mesures alignées sur leur axe temporel commun.
	:param output_path: Chemin du fichier HTML, dont les dossiers parents sont créés si nécessaire.
	:raises OSError: Si le dossier ou le fichier de sortie ne peut pas être écrit.
	"""
	figure = make_subplots(
			rows=6, cols=1, shared_xaxes=True, vertical_spacing=0.025,
			subplot_titles=("Waveform", "Amplitude", "Spectral frequencies", "Spectral shape and zero crossings", "Spectral flux", "Spectrum"),
			)

	sample_times = np.arange(len(samples), dtype=np.float64) / sample_rate
	for channel in range(samples.shape[1]):
		figure.add_trace(go.Scattergl(x=sample_times, y=samples[:, channel], mode="lines", name=f"Channel {channel + 1}"), row=1, col=1)
	for values, name, row in (
				(analysis.rms, "RMS", 2), (analysis.peak_amplitude, "Peak", 2),
				(analysis.spectral_centroid, "Centroid", 3), (analysis.spectral_bandwidth, "Bandwidth", 3), (analysis.spectral_rolloff, "Roll-off (95%)", 3),
				(analysis.zero_crossing_rate, "Zero-crossing rate", 4), (analysis.spectral_flatness, "Flatness", 4), (analysis.spectral_flux, "Flux", 5),
			):
		figure.add_trace(go.Scatter(x=analysis.times, y=values, mode="lines", name=name), row=row, col=1)

	# Le plancher ne concerne que l'affichage logarithmique, sans modifier les mesures.
	power_db = 10 * np.log10(np.maximum(analysis.spectrum.T, np.finfo(np.float64).tiny))
	figure.add_trace(go.Heatmap(x=analysis.times, y=analysis.frequencies, z=power_db, zmin=-100, zmax=0,
								colorbar={"title": "dBFS/bin", "len": 0.13, "y": 0.07}, name="Spectrum"), row=6, col=1)
	figure.update_yaxes(title_text="Amplitude (full scale)", row=1, col=1)
	figure.update_yaxes(title_text="Amplitude (full scale)", rangemode="tozero", row=2, col=1)
	figure.update_yaxes(title_text="Frequency (Hz)", row=3, col=1)
	figure.update_yaxes(title_text="Ratio", row=4, col=1)
	figure.update_yaxes(title_text="Flux", rangemode="tozero", row=5, col=1)
	figure.update_yaxes(title_text="Frequency (Hz)", row=6, col=1)
	figure.update_xaxes(title_text="Time (s)", row=6, col=1)
	figure.update_layout(title=f"{audio_path.name} — {len(samples) / sample_rate} s — {sample_rate} Hz — {samples.shape[1]} channel(s)", height=1500)
	output_path.parent.mkdir(parents=True, exist_ok=True)
	figure.write_html(output_path, include_plotlyjs=True, auto_open=False)


if __name__ == "__main__":
	p, a = parse_arguments()
	try:
		s, sr = read_audio(a.audio)
		# Le nombre d'échantillons doit être entier ; la durée effective est affichée pour rendre cet arrondi visible.
		window_size = max(1, round(a.window_ms * sr / 1000))
		res = AudioAnalysis.analyze(s, sr, window_size)
		generate_report(a.audio, s, sr, res, a.output)
	except (OSError, ValueError, sf.LibsndfileError) as error: p.error(str(error))

	print(f"Audio: {a.audio}")
	print(f"Duration: {len(s) / sr:.3f} s; sample rate: {sr} Hz; channels: {s.shape[1]}")
	print(f"Analysis window: {window_size} samples ({1000 * window_size / sr:.3f} ms); windows: {len(res.times)}")
	print(f"Final window: {len(s) - (len(res.times) - 1) * window_size} samples; zero padding for FFT only")
	print(f"Report: {a.output.resolve()}")
