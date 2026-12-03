"""Génère le fragment reStructuredText des résultats de démixage."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

EXAMPLES = {"coin": "Coin of the Realm", "midnight": "Midnight Serving Suggestion"}
STEM_LABELS = {"vocals": "Voix", "accompaniment": "Accompagnement"}
ENGLISH_STEM_LABELS = {"vocals": "Vocals", "accompaniment": "Accompaniment"}
PLAYER_LABELS = {"fr": ("Mélange", "Estimation", "Référence"), "en": ("Mix", "Estimate", "Reference")}
HEADERS = (
		"Morceau", "Piste", "SI-SDR (dB)", "SI-SDR A (dB)", "Pic moyen (Hz)", "Centroïde (Hz)", "Écart médian (Hz)",
		"P90 (Hz)", "Écart de niveau (dB)", "Fenêtres",
		)


# --------------------------------------------------
def audio_player(label: str, url: str) -> str:
	"""
	Construit un lecteur audio accompagné de son libellé.

	:param label: Libellé affiché et transmis aux technologies d'assistance.
	:param url: Adresse de la piste WAV.
	:return: Élément HTML du lecteur.
	"""
	label = escape(label, quote=True)
	return (
			f'<div class="demix-player"><span>{label}</span><audio controls preload="none" '
			f'aria-label="{label}" src="{escape(url, quote=True)}"></audio></div>'
	)


# --------------------------------------------------
def localized_html(indent: int, language: str, html: list[str]) -> list[str]:
	"""
	Insère un fragment HTML dans la version linguistique correspondante.

	:param indent: Indentation de la directive dans le document reStructuredText.
	:param language: Code de la langue du fragment.
	:param html: Lignes du fragment HTML.
	:return: Lignes reStructuredText comprenant la condition Sphinx.
	"""
	prefix = " " * indent
	condition = "language == 'en'" if language == "en" else "language != 'en'"
	return [f"{prefix}.. ifconfig:: {condition}", "", f"{prefix}   .. raw:: html", "", *(f"{prefix}      {line}" for line in html), ""]


# --------------------------------------------------
def stem_html(url: str, title: str, stem: str, *, has_reference: bool, language: str) -> list[str]:
	"""
	Construit les lecteurs et le graphique d'une piste dans la langue demandée.

	:param url: Adresse du dossier des ressources de l'extrait.
	:param title: Titre du morceau.
	:param stem: Identifiant de la piste.
	:param has_reference: Indique si une référence alignée et un graphique sont disponibles.
	:param language: Code de la langue du fragment.
	:return: Lignes du fragment HTML de la piste.
	"""
	_, estimate_label, reference_label = PLAYER_LABELS[language]
	lines = ['<div class="demix-listening">', f'  {audio_player(estimate_label, f"{url}/{stem}.wav")}']
	if has_reference: lines.append(f'  {audio_player(reference_label, f"{url}/reference_{stem}.wav")}')
	lines.append("</div>")
	if has_reference:
		if language == "en":
			plot_title = f"{title} — {ENGLISH_STEM_LABELS.get(stem, stem)} spectra"
			suffix = ".en.html"
		else:
			plot_title = f"Spectres de {title} — {STEM_LABELS.get(stem, stem)}"
			suffix = ".html"
		lines.append(
				f'<iframe class="demix-spectrum" src="{url}/spectrum_{stem}{suffix}" '
				f'title="{escape(plot_title, quote=True)}" loading="lazy"></iframe>'
				)
	return lines


# --------------------------------------------------
def measure_cells(measures: dict) -> list[str]:
	"""
	Formate une ligne du tableau selon les unités des colonnes.

	:param measures: Mesures numériques ou indéfinies d'une piste, chargées depuis le JSON.
	:return: Cellules en ordre d'affichage.
	"""

	# --------------------------------------------------
	def format_number(value: float | str | None, spec: str) -> str:
		"""Formate une valeur définie, avec un tiret pour les mesures indisponibles."""
		if value is None: return "—"
		if isinstance(value, str): return "−∞" if value == "-inf" else "+∞"
		return format(value, spec)

	# --------------------------------------------------
	def format_pair(key: str, spec: str) -> str:
		"""Affiche les valeurs de référence et d'estimation pour une mesure."""
		pair = measures[key]
		if pair is None: return "—"
		return " → ".join(format_number(value, spec) for value in pair)

	windows = measures["active_windows"]
	return [
			format_number(measures["si_sdr_db"], ".1f"), format_number(measures["a_weighted_si_sdr_db"], ".1f"),
			format_pair("peak_hz", ".1f"), format_pair("centroid_hz", ".0f"), format_number(measures["median_peak_error_hz"], ".1f"),
			format_number(measures["p90_peak_error_hz"], ".1f"), format_number(measures["level_difference_db"], "+.1f"),
			f"{windows[0]}/{windows[1]}" if windows is not None else "—",
			]


# --------------------------------------------------
def generate_demix_rst(assets: Path, destination: Path):
	"""
	Écrit le tableau des mesures et les onglets d’écoute et de spectres.

	:param assets: Dossier qui contient les mesures JSON et les ressources des exemples.
	:param destination: Fichier reStructuredText inclus dans la page de démixage.
	"""
	rows = [list(HEADERS)]
	tabs = [".. tab-set::", ""]
	for key, title in EXAMPLES.items():
		metrics = assets / key / "metrics.json"
		stems = json.loads(metrics.read_text(encoding="utf-8"))
		# La page de démixage se trouve dans le sous-dossier analysis de chaque site HTML.
		url = f"../_static/demix/{key}"
		tabs.extend([f"   .. tab-item:: {title}", ""])
		for language, (mix_label, _, _) in PLAYER_LABELS.items():
			tabs.extend(localized_html(6, language, [audio_player(mix_label, f"{url}/mixture.wav")]))
		tabs.extend(["      .. tab-set::", ""])
		for name, measures in stems.items():
			label = STEM_LABELS.get(name, name)
			values = measure_cells(measures) if measures is not None else ["—"] * (len(HEADERS) - 2)
			rows.append([title, label, *values])
			tabs.extend([f"         .. tab-item:: {label}", ""])
			for language in PLAYER_LABELS:
				tabs.extend(localized_html(12, language, stem_html(url, title, name, has_reference=measures is not None, language=language)))
	table = [".. list-table::", "   :header-rows: 1", "   :class: demix-results", ""]
	for first, *cells in rows:
		table.extend([f"   * - {first}", *(f"     - {cell}" for cell in cells)])
	destination.parent.mkdir(parents=True, exist_ok=True)
	destination.write_text("\n".join([*table, "", *tabs]), encoding="utf-8", newline="\n")
