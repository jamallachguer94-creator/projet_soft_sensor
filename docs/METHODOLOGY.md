# Méthodologie RON-X

## Référence pédagogique
Entrées RON : `RX1`, `RX2`, `RX3`, `RX4`, `debit`, `P_debut`. Période : 3 minutes. Découpage chronologique : 50 % apprentissage, 15 % validation, 35 % contrôle. Retards et MLP(13) sont définis dans `src/ronx/config.py`.

## Catalyst State Observer
Le CSO estime un état latent à partir du mouvement commun des quatre températures et du débit. La tendance robuste et le seuil sont ajustés uniquement sur les entrées du bloc apprentissage. Les filtres sont arrière uniquement et les cinq caractéristiques CSO sont décalées d'un échantillon.

## Validation cloisonnée
Le bloc validation est séparé en trois sous-blocs disjoints : arrêt anticipé, sélection du modèle et calibration des intervalles. Le CSO n'est sélectionné que si son RMSE de sélection est au moins 10 % inférieur à celui de la meilleure référence.

## Incertitude
Les intervalles sont calibrés sur le sous-bloc indépendant de calibration, séparément selon les régimes bas, haut et transition. Si la transition contient trop peu de points, un quantile conservateur est utilisé. La couverture sur contrôle est rapportée après gel des choix. À cause de l'autocorrélation temporelle, cette couverture est empirique et non une garantie IID.

## Avertissements et limites
Le filtre Hampel centré est réservé à la préparation historique hors ligne, car il utilise des observations passées et futures. Le drapeau de confiance réduite informe sur transition ou extrapolation et n'est pas une alarme de sécurité. Aucun score simulé ne constitue une validation industrielle.
