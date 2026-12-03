# Shared scientific engine — première brique

Cette brique est indépendante des données propres à une unité. Elle prépare les
futures chaînes d'expériences NOx, SRU, C4 et les expériences RON sans remplacer
les règles scientifiques spécifiques déjà documentées pour RON-X.

## Contrat de préparation

1. Définir explicitement les colonnes temps, cible, entrées, groupe (station /
   équipement) et marqueurs invalides dans `DatasetSpec`.
2. Faire le découpage chronologique avec
   `chronological_split_by_timestamp` **avant** tout nettoyage ou filtrage par
   disponibilité de la cible. Les stations qui partagent un horodatage restent
   dans la même partition.
3. Nettoyer chaque partition séparément avec `clean_timeseries_partition`.
   Le remplissage avant borné est limité aux variables d'entrée, séparé par
   station et éventuellement interrompu après un grand trou temporel.
4. La cible n'est jamais imputée. Les masques d'absence initiale, de réparation,
   de cible absente et d'éligibilité à l'entraînement restent disponibles.

Les doublons exacts sont comptés puis retirés. Deux lignes portant la même clé
(station, horodatage) mais des valeurs différentes provoquent une erreur plutôt
qu'une suppression silencieuse.

## Comparaison équitable

`compare_regression_predictions` calcule les métriques de tous les modèles sur
le même ensemble de `sample_ids` finis. Elle garde le nombre de prédictions
manquantes par modèle et un condensat SHA-256 des identifiants évalués. Une
corrélation ou un R² non définissable est enregistré comme `null`, jamais
comme zéro artificiel. Les RMSE de cibles et d'unités physiques différentes ne
doivent pas être classés dans un même tableau.

## Registre d'expériences

`record_experiment` crée un dossier unique contenant un `manifest.json`
avec la graine, la configuration, les métriques, le SHA-256 du dataset et les
empreintes des artefacts. La fonction ne copie ni ne modifie le dataset. Un
modèle n'est annoncé comme sauvegardé que si un véritable fichier de poids est
passé parmi les artefacts.

## Ce qui n'est pas encore revendiqué

Cette première brique n'entraîne pas NOx, SRU ou C4, ne choisit pas leurs
hyperparamètres et ne produit aucun score de performance pour ces unités.
Les références pédagogiques de l'enseignant restent identifiées comme telles.
Il faut d'abord obtenir les CSV/simulateurs et dictionnaires de tags officiels
de chaque procédé. Ensuite seulement seront ajoutés les adaptateurs de modèles,
la supervision et les campagnes appariées, en conservant les mêmes identifiants
d'échantillons pour toutes les méthodes.
