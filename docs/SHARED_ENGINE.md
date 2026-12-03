# Shared scientific engine — première brique

Cette bibliothèque est indépendante des données propres à une unité. Elle
prépare les futures chaînes d'expériences NOx, SRU, C4 et RON sans remplacer
les règles scientifiques spécifiques déjà documentées pour RON-X.

## Contrat de préparation

1. Définir explicitement les colonnes temps, cible, entrées, groupe (station /
   équipement) et marqueurs invalides dans DatasetSpec.
2. Faire le découpage chronologique avec
   chronological_split_by_timestamp **avant** tout nettoyage ou filtrage par
   disponibilité de la cible. Les stations qui partagent un horodatage restent
   dans la même partition.
3. Nettoyer chaque partition séparément avec clean_timeseries_partition.
   Le remplissage avant borné est limité aux variables d'entrée, séparé par
   station et éventuellement interrompu après un grand trou temporel.
4. La cible n'est jamais imputée. Les masques d'absence initiale, de réparation,
   de cible absente et d'éligibilité à l'entraînement restent disponibles.

Les doublons exacts sont comptés puis retirés. Deux lignes portant la même clé
(station, horodatage) mais des valeurs différentes provoquent une erreur plutôt
qu'une suppression silencieuse.

## Catalogue de modèles (Model Zoo)

create_default_model_zoo fournit un catalogue de départ commun :
baseline moyenne, régression linéaire, Ridge, Random Forest, Extra Trees,
Histogram Gradient Boosting et MLP avec normalisation ajustée uniquement sur
le bloc d'entraînement.

ModelZoo enregistre des fabriques d'estimateurs, et non des objets déjà
entraînés. Chaque appel à build() crée une instance neuve. La fonction
benchmark_model_zoo entraîne les candidats sur le bloc train, calcule leurs
prédictions sur les mêmes identifiants d'évaluation et ajoute les temps
d'entraînement et d'inférence. Les lignes dont les variables d'entrée sont
incomplètes ne sont pas imputées : leur prédiction reste manquante et elles
sont exclues du score commun de tous les candidats. Les échecs d'un candidat
sont rapportés séparément, sans masquer les autres modèles évalués.

Les temps d'une seule exécution sont indicatifs et dépendent de la machine.
Pour comparer la stabilité des méthodes, il faut répéter les expériences avec
des graines appariées et conserver la même partition temporelle.

## Comparaison équitable

compare_regression_predictions calcule les métriques de tous les modèles sur
le même ensemble de sample_ids finis. Elle garde le nombre de prédictions
manquantes par modèle et un condensat SHA-256 des identifiants évalués. Une
corrélation ou un R² non définissable est enregistré comme null, jamais
comme zéro artificiel. Les RMSE de cibles et d'unités physiques différentes ne
doivent pas être classés dans un même tableau.

## Registre d'expériences

record_experiment crée un dossier unique contenant un manifest.json avec la
graine, la configuration, les métriques, le SHA-256 du dataset et les empreintes
des artefacts. La fonction ne copie ni ne modifie le dataset. Un modèle n'est
annoncé comme sauvegardé que si un véritable fichier de poids est passé parmi
les artefacts.

## Frontière avec RON-X et limites actuelles

Le Model Zoo générique n'écrase pas les modèles spécifiques de src/ronx/models.py,
le Catalyst State Observer (CSO), ni les règles de validation propres à RON-X.
Ces composants spécialisés restent inchangés.

Cette bibliothèque n'entraîne toujours pas NOx, SRU ou C4 et ne produit aucun
score de performance pour ces unités. Les références pédagogiques de
l'enseignant restent identifiées comme telles. Il faut d'abord obtenir les
CSV/simulateurs et dictionnaires de tags officiels de chaque procédé. Ensuite
seront ajoutés les adaptateurs propres aux procédés, la supervision et les
campagnes appariées, en conservant les mêmes identifiants d'échantillons.


## Premier benchmark RON-X (optionnel)

La commande standard RON-X ne change pas. Pour lancer en plus le Model Zoo
partagé sur le même seed et le même bloc contrôle final :

```powershell
python scripts/run_ronx.py --seed 107094 --output results/ronx --with-model-zoo
```

Cette option entraîne les sept candidats génériques sur le bloc train existant,
puis les compare avec la meilleure référence et le modèle RON-X retenu sur les
mêmes identifiants du bloc contrôle. Les hyperparamètres sont fixés et le
résultat ne participe pas à la sélection ni à la calibration RON-X. Le rapport
et `model_zoo_benchmark_ronx.json` enregistrent les scores et les temps.
Le benchmark réutilise volontairement la préparation historique RON-X pour
conserver les mêmes échantillons; le Hampel centré reste donc une étape hors
ligne. Il ne s'agit pas d'une validation industrielle.
