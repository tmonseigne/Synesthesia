"""Trace la pondération fréquentielle utilisée par le SI-SDR pondéré A."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

from synesthesia.Analysis.Spectral import a_weighting


# --------------------------------------------------
def main() -> None:
	"""Enregistre la courbe interactive et les poids énergétiques en survol."""
	path = Path(__file__).resolve().parent
	parser = argparse.ArgumentParser(description="Write an interactive plot of the A-weighting curve.")
	parser.add_argument("--output", type=Path, default=path / "_output/a_weighting.html", help="Output HTML path.")
	parser.add_argument("--english-plots", action="store_true", help="Also export the English version of the plot.")
	args = parser.parse_args()

	frequencies = np.geomspace(20, 20000, 501)
	gains = a_weighting(frequencies)
	figure = go.Figure(go.Scatter(
			x=frequencies, y=20 * np.log10(gains), customdata=gains ** 2,
			line={"color": "#196b90", "width": 3},
			hovertemplate="%{x:.0f} Hz<br>Gain relatif : %{y:+.1f} dB<br>Poids énergétique : ×%{customdata:.3g}<extra></extra>",
			))
	figure.add_hline(y=0, line_dash="dot", line_color="#64748b")
	figure.update_xaxes(
			title_text="Fréquence (Hz)", type="log", range=[np.log10(20), np.log10(20000)],
			tickvals=[20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000],
			ticktext=["20", "50", "100", "200", "500", "1 k", "2 k", "5 k", "10 k", "20 k"],
			)
	figure.update_yaxes(title_text="Gain relatif (dB)", range=[-55, 4], zeroline=False)
	figure.update_layout(template="plotly_white", height=395, margin={"l": 60, "r": 15, "t": 15, "b": 50})
	args.output.parent.mkdir(parents=True, exist_ok=True)
	figure.write_html(args.output, include_plotlyjs="directory" if args.english_plots else True, config={"responsive": True})
	if args.english_plots:
		figure.update_xaxes(title_text="Frequency (Hz)")
		figure.update_yaxes(title_text="Relative gain (dB)")
		figure.update_traces(hovertemplate="%{x:.0f} Hz<br>Relative gain: %{y:+.1f} dB<br>Energy weight: ×%{customdata:.3g}<extra></extra>")
		figure.write_html(args.output.with_suffix(".en.html"), include_plotlyjs="directory", config={"responsive": True})


if __name__ == "__main__":
	main()
