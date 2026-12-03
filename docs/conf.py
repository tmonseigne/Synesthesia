"""Configure la génération de la documentation avec Sphinx."""

from __future__ import annotations

# ----- Gestion des fichiers à ajouter ----------------------------------------
import shutil
import sys
from pathlib import Path
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from docutils.nodes import document
	from sphinx.application import Sphinx

# ----- Commandes -------------------------------------------------------------
# python -m pytest;
# python docs/tools/generate_doc.py;


# Ajout du chemin vers le dossier synesthesia
root = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(root), str(root / "synesthesia")]

project = "Synesthesia"
copyright = "2026, Thibaut Monseigne"
author = "Thibaut Monseigne"
language = "fr"

# ----- Configuration générale -------------------------------------------------

extensions = [
		"sphinx.ext.autodoc",
		"sphinx.ext.autosummary",
		"sphinx.ext.autosectionlabel",
		"sphinx.ext.intersphinx",
		"sphinx.ext.mathjax",
		"sphinx.ext.napoleon",
		"sphinx.ext.todo",
		"sphinx.ext.viewcode",
		"sphinx.ext.graphviz",
		"sphinx.ext.ifconfig",
		"sphinx_copybutton",
		"sphinxcontrib.bibtex",
		"sphinxcontrib.jquery",
		"sphinx_qt_documentation",
		"sphinx_design",
		]

bibtex_bibfiles = ["references.bib"]
bibtex_reference_style = "author_year"
bibtex_default_style = "unsrtalpha"

autodoc_typehints = "both"
graphviz_output_format = "svg"

intersphinx_mapping = {
		"python":     ("https://docs.python.org/3", None),
		"numpy":      ("https://numpy.org/doc/stable", None),
		"plotly":     ("https://plotly.com/python-api-reference/", None),
		"psutil":     ("https://psutil.readthedocs.io/en/stable/", None),
		"pytest":     ("https://docs.pytest.org/en/latest/", None),
		"pytest-cov": ("https://pytest-cov.readthedocs.io/en/latest/", None),
		"pytest-qt":  ("https://pytest-qt.readthedocs.io/en/latest/", None),
		"sphinx":     ("https://www.sphinx-doc.org/en/master/", None),
		}

templates_path = ["_templates"]
exclude_patterns = ["_build", "generated/demix_results.rst", "Thumbs.db", ".DS_Store"]

# ----- Options de sortie HTML -----------------------------------------------

html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]
html_css_files = ["css/custom.css"]
# html_favicon = "_static/favicon.ico"
html_context = {"allow_html_in_rst": True}  # Autoriser l'inclusion de contenu HTML brut

# ----- Automatisation --------------------------------------------------------

autosummary_generate = False  # .			Évite des arborescences trop profondes et des liens internes vers de nouvelles pages
autodoc_member_order = "bysource"  # .		Évite le tri alphabétique
add_module_names = False  # .				Évite le nom des modules parents au début des objets
toc_object_entries_show_parents = "hide"  # Évite le nom des modules parents au début des objets dans l'arborescence
todo_include_todos = True
python_use_unqualified_type_names = True  # Évite le nom des modules parents au début des objets

suppress_warnings = ["autosectionlabel.*"]

# ----- Multilingue -----------------------------------------------------------
locale_dirs = ["locale/"]
gettext_compact = False
gettext_last_translator = f"{author} <monseignethibaut@gmail.com>"

default_language_code = "fr"

languages = [("Français", "fr"), ("English", "en")]


# --------------------------------------------------
def setup(app: Sphinx):
	"""
	Enregistre le contexte multilingue et la copie des rapports de suivi.

	:param app: Application Sphinx.
	"""

	# --------------------------------------------------
	def _inject_context(app_: Sphinx, pagename: str, templatename: str, context: dict[str, Any], doctree: document | None):
		"""
		Ajoute les informations de langue au contexte du gabarit.

		:param app_: Application Sphinx.
		:param pagename: Nom de la page générée.
		:param templatename: Nom du gabarit.
		:param context: Contexte transmis au gabarit.
		:param doctree: Arbre documentaire de la page.
		"""
		cur = app_.config.language or default_language_code
		context["default_language_code"] = default_language_code
		context["current_language_code"] = cur
		context["languages"] = languages

	app.connect("html-page-context", _inject_context)
	app.connect("build-finished", _copy_monitoring_reports)


# --------------------------------------------------
def _copy_monitoring_reports(app: Sphinx, exception: Exception | None) -> None:
	"""
	Copie les graphiques de suivi à côté des pages de rapport HTML.

	:param app: Application Sphinx qui fournit les répertoires source et de sortie.
	:param exception: Échec de la construction, le cas échéant.
	"""
	if exception is not None or app.builder.format != "html": return
	for path in (Path(app.srcdir) / "reports").glob("monitoring*.html"):
		destination = Path(app.outdir) / "reports"
		destination.mkdir(parents=True, exist_ok=True)
		shutil.copyfile(path, destination / path.name)
