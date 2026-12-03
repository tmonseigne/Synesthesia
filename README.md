# Synesthesia

![GitHub License](https://img.shields.io/github/license/tmonseigne/Synesthesia)
![GitHub top language](https://img.shields.io/github/languages/top/tmonseigne/Synesthesia)
[![Documentation Status](https://img.shields.io/badge/Documentation-Online-brightgreen)](https://tmonseigne.github.io/Synesthesia/)
[![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/tmonseigne/Synesthesia/ci.yml)](https://github.com/tmonseigne/Synesthesia/actions)
[![codecov](https://codecov.io/gh/tmonseigne/Synesthesia/graph/badge.svg?token=5oDCSBI5sO)](https://codecov.io/gh/tmonseigne/Synesthesia)
![CLOC](https://img.shields.io/endpoint?url=https://tmonseigne.github.io/Synesthesia/cloc.json)

Synesthesia est un projet de visualiseur audio interactif inspiré de la chromesthésie.
Il vise à transformer des caractéristiques d'un signal musical en une représentation visuelle animée,
à partir de correspondances perceptives documentées et de règles que l'utilisateur pourra personnaliser.

Le projet est actuellement au stade de la spécification.
Le [cahier des charges](docs/specification.rst) présente les objectifs, le périmètre envisagé et les limites des connaissances mobilisées.
La présence d'une association observée dans une étude ne suffit pas à définir une règle universelle entre son et couleur ;
les choix de visualisation devront être explicités et évalués dans leur contexte.

## Échantillons audio

Les [échantillons audio](samples/README.md) comprennent un extrait multipiste pour tester la séparation et la recombinaison des sources.

## Générer la documentation

Depuis la racine du dépôt, avec les dépendances de l’extra `documentation` et Graphviz installés :

```powershell
python docs/tools/generate_doc.py
```

En local, le script transforme `reports/test_report.json` en reStructuredText, copie `reports/monitoring.html` s’il existe et actualise les catalogues Gettext.
En mode `--ci`, il assemble les rapports déjà transformés par les jobs de tests et déposés dans `docs/reports/`.
Les deux modes préparent les [exemples de démixage](docs/analysis/demixing.rst) et les [diagrammes de classes](docs/diagram.rst) avant de lancer Sphinx.
Les résultats sont écrits dans `docs/generated/demix_results.rst`, et les fichiers WAV et HTML dans `docs/_static/demix/`.
Sphinx inclut le fragment dans la page de démixage et publie les ressources dans les deux versions du site sous `docs/_build/html/`.

## Usage de l'intelligence artificielle

Des outils d'intelligence artificielle sont utilisés comme aide à la recherche, à la rédaction et au développement de ce projet.
Leurs propositions sont examinées, corrigées ou écartées par l'auteur.
Celui-ci reste responsable des choix méthodologiques, de l'interprétation des sources, de l'implémentation et des conclusions.

L'usage de ces outils ne constitue ni une source de preuve ni une validation scientifique.
Toute affirmation scientifique destinée à une publication doit être étayée par des sources vérifiées et,
lorsque cela s'applique, par des méthodes et des résultats reproductibles.
Les modalités précises de l'assistance reçue seront décrites dans chaque publication selon les exigences de la revue ou de l'éditeur concerné.
