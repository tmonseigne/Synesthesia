Perception auditive
===================

Sensibilité selon la fréquence
------------------------------

En ordre de grandeur, l’audition humaine couvre environ 20 Hz à 20 kHz chez une personne jeune avec une audition normale.
Le seuil dépend de la fréquence, du niveau, de la durée du son et de la personne.
L’oreille est particulièrement sensible autour de quelques kilohertz, notamment près de 3 kHz où l’oreille externe contribue à amplifier le signal :cite:p:`hearing-purves_neuroscience_2001`.

Les courbes isosoniques ISO 226 décrivent les niveaux de pression nécessaires pour que des sons purs stationnaires soient perçus comme également forts :cite:p:`hearing-iso_equal-loudness_2023`.
Leur forme change avec le niveau d’écoute.
Dans un mélange musical, un son peut aussi relever le seuil de détection d’un autre son par masquage :cite:p:`hearing-oxenham_how_2018`.

Courbe utilisée pour le score
-----------------------------

La :doc:`comparaison des pistes démixées <demixing>` emploie la pondération A de l’IEC 61672-1 comme première approximation fréquentielle :cite:p:`hearing-iec_sound-level_2013`.
Le graphique affiche le gain de la courbe en dB, par rapport à 1 kHz, sur la plage indicative de 20 Hz à 20 kHz.
Le survol indique aussi le coefficient linéaire qui multiplie l’énergie à la fréquence correspondante.
Il s’agit d’une courbe fixe de pondération pour sonomètre.
Ce modèle laisse de côté le niveau d’écoute, le masquage et les différences entre auditeurs.

L’asymétrie du tracé vient de la réponse du filtre A, qui atténue davantage à 20 Hz qu’à 20 kHz.
Lors d’un balayage à niveau donné, un aigu peut sembler disparaître brusquement dès que son niveau passe sous le seuil d’audition à cette fréquence.
La fréquence de cette disparition varie selon l’auditeur et le niveau du son.

.. ifconfig:: language != 'en'

   .. raw:: html

      <iframe src="../_static/demix/a_weighting.html" title="Pondération A selon la fréquence" loading="lazy" style="width:100%;height:430px;border:0"></iframe>

.. ifconfig:: language == 'en'

   .. raw:: html

      <iframe src="../_static/demix/a_weighting.en.html" title="A-weighting by frequency" loading="lazy" style="width:100%;height:430px;border:0"></iframe>

Si le gain d’amplitude est :math:`A(f)`, le poids appliqué à l’énergie est :math:`A(f)^2`.
Le SI-SDR pondéré A utilise ces poids pour ajuster le gain entre référence et estimation, puis pour comparer l’énergie de leur composante commune à celle du résidu.

Conséquences pour Synesthesia
-----------------------------

La même courbe peut également servir à calculer une énergie pondérée par fréquence, :math:`A(f)^2 P(f)`, où :math:`P(f)` est la puissance spectrale mesurée.
Pour choisir un seuil de visualisation, il faudra préciser ce qu’il doit prédire, par exemple la détection d’une attaque ou d’une piste faible dans l’accompagnement.
Un seuil issu d’un score global de ressemblance demande une validation distincte sur des événements et des conditions d’écoute identifiés.

Références bibliographiques
---------------------------

.. bibliography::
   :filter: docname in docnames
   :keyprefix: hearing-
