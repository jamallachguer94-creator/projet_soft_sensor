# Résultats de confirmation RON-X — graines 500 à 519

## Protocole

L'évaluation porte sur 20 graines de simulation distinctes (500–519), réservées après l'exploration des graines précédentes. La sélection et la calibration n'utilisent pas le bloc contrôle. Le choix CSO est effectué uniquement sur un sous-bloc de sélection de validation ; la calibration d'intervalle est effectuée sur un autre sous-bloc.

## Résultats agrégés

| Indicateur | Résultat |
|---|---:|
| Nombre de graines | 20 |
| CSO retenu sur validation | 14/20 |
| RMSE moyen — meilleure référence | 0.3112 |
| RMSE moyen — modèle sélectionné | 0.2583 |
| Gain moyen RMSE | 16.6 % |
| MAE moyen — meilleure référence | 0.1752 |
| MAE moyen — modèle sélectionné | 0.1358 |
| Gains / pertes / égalités par graine | 12 / 2 / 6 |
| Wilcoxon apparié unilatéral | p = 0.01097 |
| Couverture moyenne des intervalles | 86.3 % |
| Graines avec couverture inférieure à 90 % | 12/20 |

L'intervalle bootstrap percentile à 95 % du gain moyen de RMSE est [0.06 %, 29.78 %]. Deux graines où le CSO avait été retenu sur validation ont néanmoins un RMSE de contrôle supérieur à celui de la meilleure référence : la validation ne prédit donc pas parfaitement le comportement futur.

## Interprétation

Le CSO présente un gain moyen encourageant sur ce lot de simulation, mais son effet n'est pas uniforme : le modèle de référence gagne dans deux graines et le système revient à la référence dans six autres. La couverture empirique n'atteint pas de manière fiable la valeur nominale de 90 % (moyenne 86.3 %, avec 12/20 graines sous 90 %). Les intervalles ne doivent donc pas être présentés comme une garantie fiable en toutes circonstances.

Ces résultats concernent uniquement le simulateur pédagogique PowerformerRON. Ils ne démontrent ni une performance sur une vraie unité industrielle, ni une certification de sécurité. Les résultats par graine se trouvent dans `benchmarks/confirmation_500_519.csv`.
