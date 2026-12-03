"""Construit la documentation bilingue de Synesthesia en local ou en CI."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING or __package__:
	from .demix_results import EXAMPLES, generate_demix_rst
else:
	from demix_results import EXAMPLES, generate_demix_rst

ROOT_PATH = Path(__file__).resolve().parents[2]
DOCS_PATH = ROOT_PATH / "docs"
TOOLS_PATH = DOCS_PATH / "tools"
BUILD_PATH = DOCS_PATH / "_build"
PO_HEADER_PATTERN = re.compile(rb'(?m)^(?:#[^\r\n]*\r?\n)*msgid[ \t]+""\r?\nmsgstr[ \t]+""\r?\n(?:"[^\r\n]*"\r?\n)*')
PO_CREATION_DATE_PATTERN = re.compile(rb'(?m)^"POT-Creation-Date:[^\r\n]*"\r?\n')
PO_UNUSED_HEADER_PATTERN = re.compile(rb'(?m)^(?:"(?:Report-Msgid-Bugs-To|Language-Team|Generated-By):[^\r\n]*"'
									  rb'|"PO-Revision-Date: YEAR-MO-DA HO:MI\+ZONE\\n"'
									  rb'|# SOME DESCRIPTIVE TITLE\.|# FIRST AUTHOR <EMAIL@ADDRESS>, [^\r\n]*'
									  rb'|(?:#[ \t]*\r?\n)?#,[ \t]*fuzzy[ \t]*)\r?\n')


# --------------------------------------------------
def run_python(*arguments: str | Path) -> None:
	"""
	Exécute un outil avec l'interpréteur courant depuis la racine du dépôt.

	:param arguments: Arguments de la commande Python.
	"""
	subprocess.run([sys.executable, "-B", *arguments], cwd=ROOT_PATH, check=True)


# --------------------------------------------------
def prepare_local_reports() -> None:
	"""Convertit le rapport Pytest local disponible et copie son suivi des ressources."""
	source = ROOT_PATH / "reports"
	destination = DOCS_PATH / "reports"
	if (source / "test_report.json").is_file(): run_python(TOOLS_PATH / "pytest_json_to_rst.py", source / "test_report.json", destination / "test_report.rst")
	if (source / "monitoring.html").is_file():
		destination.mkdir(parents=True, exist_ok=True)
		shutil.copyfile(source / "monitoring.html", destination / "monitoring.html")


# --------------------------------------------------
def generate_demix_examples(destination: Path, *, device: str) -> None:
	"""
	Génère les rapports d'écoute, les WAV et la courbe de pondération des mesures.

	:param destination: Dossier parent des artefacts par exemple.
	:param device: Périphérique PyTorch utilisé pour le démixage.
	"""
	for example in EXAMPLES:
		run_python("-m", "scripts.demix_audio", "--example", example, "--output", destination / example, "--device", device, "--english-plots")
	run_python("-m", "scripts.plot_auditory_weighting", "--output", destination / "a_weighting.html", "--english-plots")


# --------------------------------------------------
def clean_catalog_header(content: bytes) -> bytes:
	"""
	Retire les champs inutilisés et les lignes du modèle dans l'en-tête Gettext.

	:param content: Contenu du fichier PO.
	:return: Catalogue dont l'en-tête a été nettoyé.
	"""
	return PO_HEADER_PATTERN.sub(lambda match: PO_UNUSED_HEADER_PATTERN.sub(b"", match[0]), content, count=1)


# --------------------------------------------------
def catalog_without_creation_date(content: bytes) -> bytes:
	"""
	Retire la date de création de l'en-tête Gettext pour comparer deux catalogues.

	:param content: Contenu du fichier PO.
	:return: Contenu utilisé pour la comparaison, sans la date de création.
	"""
	return PO_HEADER_PATTERN.sub(lambda match: PO_CREATION_DATE_PATTERN.sub(b"", match[0]), content, count=1)


# --------------------------------------------------
def update_translations(gettext: Path, locale: Path):
	"""
	Actualise les catalogues anglais en ignorant les changements de date de création.

	:param gettext: Répertoire des modèles POT extraits par Sphinx.
	:param locale: Répertoire des traductions Sphinx.
	:raises RuntimeError: Si un catalogue à actualiser a été modifié pendant la génération.
	"""
	language_path = Path("en") / "LC_MESSAGES"
	catalogs = locale / language_path
	with tempfile.TemporaryDirectory(prefix="gettext-", dir=gettext.parent) as temporary_directory:
		staging = Path(temporary_directory)
		staged_catalogs = staging / language_path
		originals = {}
		for path in catalogs.rglob("*.po"):
			relative = path.relative_to(catalogs)
			originals[relative] = path.read_bytes()
			copy = staged_catalogs / relative
			copy.parent.mkdir(parents=True, exist_ok=True)
			copy.write_bytes(originals[relative])

		run_python("-m", "sphinx_intl", "update", "-p", gettext, "-d", staging, "-l", "en", "-w", "0")

		updates = []
		for path in staged_catalogs.rglob("*.po"):
			relative = path.relative_to(staged_catalogs)
			original = originals.get(relative)
			generated = path.read_bytes()
			content = clean_catalog_header(generated)
			if original is not None and catalog_without_creation_date(content) == catalog_without_creation_date(original): continue
			destination = catalogs / relative
			current = destination.read_bytes() if destination.is_file() else None
			if current != original:
				raise RuntimeError(f"Translation catalog changed during generation: {destination}")
			if content != generated: path.write_bytes(content)
			updates.append((path, destination))

		for path, destination in updates:
			destination.parent.mkdir(parents=True, exist_ok=True)
			path.replace(destination)


# --------------------------------------------------
def main() -> None:
	"""Prépare les rapports, l'API, les diagrammes et les deux versions HTML."""
	parser = argparse.ArgumentParser(description="Build the French and English Synesthesia documentation.")
	parser.add_argument("--ci", action="store_true", help="Use the reports produced by the CI test jobs and preserve the translation catalogs.")
	args = parser.parse_args()

	try:
		if not args.ci: prepare_local_reports()
		run_python(TOOLS_PATH / "generate_test_reports_toc.py")  # Génération du sommaire des rapports
		run_python(TOOLS_PATH / "generate_api_files.py")  # Génération de l'API
		run_python(TOOLS_PATH / "generate_class_diagrams.py")

		# Génération d'artefacts pour la documentation
		assets = DOCS_PATH / "_static" / "demix"
		generate_demix_examples(assets, device="cpu" if args.ci else "auto")
		generate_demix_rst(assets, DOCS_PATH / "generated" / "demix_results.rst")

		# Génération de la documentation
		html = BUILD_PATH / "html"
		for language, destination in (("fr", html), ("en", html / "en")):
			run_python("-m", "sphinx", "-b", "html", "-D", f"language={language}", DOCS_PATH, destination)

		# Génération des fichiers de traduction
		if not args.ci:
			gettext = BUILD_PATH / "gettext"
			run_python("-m", "sphinx", "-b", "gettext", DOCS_PATH, gettext)
			update_translations(gettext, DOCS_PATH / "locale")

	except subprocess.CalledProcessError as error: parser.exit(error.returncode, f"Documentation command failed: {error}\n")
	except RuntimeError as error: parser.exit(1, f"{error}\n")


if __name__ == "__main__": main()
