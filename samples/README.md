# Échantillons audio

Extraits courts en MP3 pour les tests et démonstrations.
Le [catalogue et les usages envisagés](../docs/samples.rst) sont présentés dans la documentation.

## Coin of the Realm

[« Coin of the Realm »](https://ccmixter.org/files/Mr_Yesterday/62543), Mr_Yesterday (D A Ayer), 2020 — [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

Le dossier `coin_of_the_realm/` contient 20 secondes (30–50 s) de voix, guitare mélodique et guitare rythmique, avec leur mélange.
La voix est traitée et les guitares sont issues du MIDI.
Les pistes ont été découpées depuis l’archive « Mix stems aligned », puis converties en MP3 mono à 48 kHz ; les détails figurent dans `manifest.json`.
Le mélange a été calculé avant compression ; utiliser les FLAC locaux pour vérifier la somme exacte des pistes.

Conserver ce crédit et la licence lors d’une redistribution.

## Midnight Serving Suggestion

[« Midnight Serving Suggestion »](https://ccmixter.org/files/Mr_Yesterday/65869), Mr_Yesterday (D A Ayer), 2022 — [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

Le dossier `midnight_serving_suggestion/` contient 20 secondes (106–126 s) de voix, basse, batterie, piano et saxophone alto, avec leur mélange.
Les cinq pistes ont été découpées dans l’archive de l’artiste et converties en MP3 stéréo à 48 kHz ; les détails figurent dans `manifest.json`.
Le mélange a été calculé en sommant les cinq pistes à 96 kHz avant rééchantillonnage et compression.
Utiliser les FLAC dans `samples/local/midnight_serving_suggestion/` pour vérifier la somme exacte
ou comparer les sorties d’un séparateur aux pistes de référence.

Conserver ce crédit et la licence lors d’une redistribution.

## MIDI

Les fichiers sont dans `midi/` ; leur provenance détaillée figure dans `midi/manifest.json`.
Les éditions Mutopia sont conservées sans découpage ; Grieg contient seulement le début du thème, sans accompagnement ni appoggiatures.

| Fichier                        | Source et crédit                                                                                                                                                                     | Licence                                                   |
|--------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------|
| `satie_gymnopedie_1.mid`       | [Gymnopédie nº 1](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=37), Evin Robertson, Mutopia-37                                                                            | Domaine public                                            |
| `grieg_morning_mood_theme.mid` | [Au matin](https://s9.imslp.org/files/imglnks/usimg/5/52/IMSLP08778-Grieg_-_Op.46_-_Peer_Gynt_Suite_No.1_%284H%29.pdf), transcription des mesures 1–4 du Primo, édition Peters, p. 3 | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `pachelbel_canon_in_d.mid`     | [Canon à trois violons et basse](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=2047), Michael Fischer v. Mollard, Mutopia-2047 ; fichier extrait et renommé                | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `bach_prelude_bwv846.mid`      | [Prélude BWV 846](https://www.mutopiaproject.org/ftp/BachJS/BWV846/wtk1-prelude1/), Tobias Erbsland et contributeurs, Mutopia-5                                                      | Domaine public                                            |
| `joplin_the_entertainer.mid`   | [The Entertainer](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=263), Chris Sawer, Mutopia-263                                                                             | Domaine public                                            |
