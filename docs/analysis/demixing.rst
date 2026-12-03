Démixage voix et accompagnement
===============================

Intérêt pour Synesthesia
------------------------

Séparer la voix et l’accompagnement permet d’extraire des caractéristiques temporelles et spectrales propres à chacun et de les relier à des éléments visuels distincts.
Par exemple, une animation peut suivre les phrases chantées pendant qu’une autre représente la dynamique de l’accompagnement.
Les fuites entre les deux pistes peuvent déclencher une réaction visuelle sur la mauvaise source.

Méthode
-------

Le premier traitement accepte un mélange mono ou stéréo et produit deux pistes, voix et accompagnement.
Le modèle préentraîné Hybrid Transformer Demucs combine les représentations temporelle et spectrale pour estimer la voix :cite:p:`demix-rouard_hybrid_2023`.
L’accompagnement est calculé par différence avec le mélange.
La recombinaison reproduit donc le mélange à la précision numérique près, même lorsque l’estimation attribue certains sons à la mauvaise piste.

Un second traitement pourra analyser le seul accompagnement pour en extraire automatiquement plusieurs sources.
Les essais précédents avec BS-RoFormer ont évalué des sorties instrumentales choisies à l’avance :cite:p:`demix-lu_music_2024`.
Ils renseignent sur la qualité de ces sorties ciblées et laissent ouverte la question de la découverte des sources d’un morceau inconnu.

Extraits et références
----------------------

Les deux extraits de 20 secondes proviennent de morceaux publiés par Mr_Yesterday (D A Ayer) sous licence `CC BY 3.0 <https://creativecommons.org/licenses/by/3.0/>`_.
Leur intérêt expérimental vient de la disponibilité de pistes alignées, utilisables comme références pour une comparaison à l’écoute et par mesure.

- `Coin of the Realm <https://ccmixter.org/files/Mr_Yesterday/62543>`_ (2020, 30–50 s) mêle une voix traitée et deux guitares issues du MIDI, en mono. Il sert de cas simple pour séparer le chant et l’accompagnement.
- `Midnight Serving Suggestion <https://ccmixter.org/files/Mr_Yesterday/65869>`_ (2022, 106–126 s) mêle voix, basse, batterie, piano et saxophone alto, en stéréo. Les sources se superposent sur une grande partie de l’extrait.

Le séparateur reçoit uniquement le mélange MP3 à 48 kHz, reconstruit avant compression par sommation des pistes d’origine.
L’évaluation utilise les pistes MP3 à 48 kHz du dépôt, en local comme en CI.
La référence de l’accompagnement est la somme des pistes instrumentales alignées après décodage.
Le :doc:`catalogue des échantillons </samples>` décrit leur provenance et leurs usages.

Mesures
-------

Le :term:`SI-SDR` (*Scale-Invariant Signal-to-Distortion Ratio*, rapport signal sur distorsion invariant au gain) compare la forme d’onde estimée à une version de la référence ajustée par un gain global :cite:p:`demix-leroux_sdr_2019`.
Le score est le rapport entre l’énergie de la partie de l’estimation alignée sur cette référence et l’énergie du résidu, exprimé en dB.
Un SI-SDR de 10 dB correspond à dix fois plus d’énergie dans la partie alignée que dans le résidu.

.. dropdown:: Lire les colonnes du tableau

   **SI-SDR / SI-SDR A (dB)**
      Fidélité après ajustement du gain. La variante A donne aux fréquences le poids énergétique :math:`A(f)^2`, à la fois pour l’ajustement du gain et pour la mesure du résidu. Une valeur élevée indique une meilleure ressemblance selon le score.
      La :doc:`page sur la perception auditive <auditory_perception>` explique cette pondération :cite:p:`demix-iec_sound-level_2013`.

   **Pic moyen / centroïde (Hz)**
      La flèche va de la référence vers l’estimation. Le pic moyen est la fréquence la plus énergétique du spectre moyen. Le centroïde est la moyenne des fréquences pondérée par leur puissance. Un pic peut correspondre à une harmonique.

   **Écart médian / P90 (Hz)**
      Écart absolu des pics entre les pistes, calculé fenêtre par fenêtre. La médiane et le P90 sont respectivement les 50ᵉ et 90ᵉ percentiles de ces écarts. Un P90 élevé révèle des désaccords que la médiane peut masquer.

   **Écart de niveau (dB)**
      Énergie totale de l’estimation rapportée à celle de la référence. Une valeur négative indique une estimation plus faible, et zéro un niveau identique.

   **Fenêtres**
      Nombre de fenêtres comparées sur le nombre de fenêtres actives dans la référence. Le numérateur compte les fenêtres où les deux pistes franchissent le seuil d’activité.

Les spectres sont calculés par FFT sur des fenêtres de Hann de 8192 échantillons, avec un recouvrement de 50 %.
La composante continue est exclue.
Le spectre moyen est calculé pendant l’activité de la référence et affiché en dB relatifs à son propre pic.
Les écarts temporels sont calculés quand les deux pistes dépassent un seuil à −35 dB du maximum d’énergie par fenêtre de la référence.

Résultats
---------

.. include:: ../generated/demix_results.rst

Conclusion
----------

Le tableau et les courbes temporelles permettent de vérifier si le démixage préserve le niveau et les fréquences dominantes des deux pistes.
Une différence entre les SI-SDR classique et pondéré A indique que le gain relatif de fidélité dépend de la fréquence.

La séparation voix et accompagnement fournit une base pour le premier traitement de Synesthesia.
Il reste à vérifier sur des morceaux variés comment les fuites affectent les caractéristiques retenues et les animations.
L’évaluation du futur second traitement devra aussi mesurer sa capacité à retrouver les sources présentes sans liste d’instruments fournie.

Références bibliographiques
---------------------------

.. bibliography::
   :filter: docname in docnames
   :keyprefix: demix-
