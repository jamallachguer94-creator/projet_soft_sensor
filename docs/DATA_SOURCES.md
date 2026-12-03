# Données et provenance

## Simulateur RON du dossier pédagogique
Le générateur `PowerformerRON` fourni par l'enseignant est conservé dans `vendor/simulateurs.py`. Les séries sont générées à l'exécution à partir de la graine de l'étudiant. Les unités NOx, SRU et C4 utilisent `tp/simulateurs.py` (les quatre procédés du cours).

Les champs `y_vrai`, `X_propre`, `masques` et `evenements_reels` sont strictement réservés à l'évaluation et au diagnostic hors ligne. Ils ne sont jamais des entrées d'entraînement ou de calibration.

## Archive CSV supplémentaire reçue le 2 décembre 2026
L'archive contient sept jeux génériques : AirQuality, Industrial_IOT, predictive maintenance, smart manufacturing, industrial fault detection et factory sensor simulation. Elle ne contient pas le procédé Powerforming, la cible RON ni les six variables d'entrée RX1–RX4, debit et P_debut alignées avec RON. Ces CSV sont donc exclus du benchmark principal : les mélanger changerait la tâche scientifique.
