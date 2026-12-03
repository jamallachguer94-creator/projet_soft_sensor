# RON-X — Powerforming Intelligence Platform

Projet de capteur logiciel RON construit autour du simulateur pédagogique `PowerformerRON`. Le but est de produire une chaîne reproductible, traçable et prudente, plutôt que d'annoncer un meilleur score sans preuve.

## Contributions
1. Cinq références : linéaire global, linéaire local flou, MLP global (13 neurones), MLP locaux à commutation franche et MLP locaux à agrégation floue.
2. **Catalyst State Observer (CSO)** : estime un état latent du catalyseur à partir de RX1–RX4 et du débit uniquement.
3. Validation séparée en blocs distincts pour arrêt anticipé, sélection du modèle et calibration d'intervalles.
4. Intervalles empiriques par régime et indicateur de confiance en transition / hors domaine. Le rapport compare aussi, à titre diagnostique, le quantile global et les quantiles par régime sur le même contrôle sans utiliser ce dernier pour choisir la méthode.
5. **RON-X Guardian** : score heuristique de supervision, détection d'entrées atypiques, résidus CSO atypiques et journal d'événements, avec références calculées sur l'apprentissage uniquement.
6. **Comparaison de six modèles** sur le même bloc contrôle avec R, R², RMSE, MAE, biais, dispersion résiduelle et nombre de paramètres.
7. **Diagnostics 4-plot**, tests en échelon du modèle contre le procédé simulé et scénarios de panne d'analyseur avec basculement Soft Sensor.
8. Critères complémentaires de démonstration et campagne de confirmation multi-graines.
9. Exports JSON sans vérité cachée et tableau de bord HTML autonome.

## Règles scientifiques
- Apprentissage sur mesures process disponibles et sortie d'analyseur nettoyée.
- `y_vrai`, `X_propre`, `masques` et `evenements_reels` restent réservés à l'évaluation hors ligne.
- Découpage chronologique : 50 % apprentissage, 15 % validation, 35 % contrôle.
- Les retards négatifs sont interdits.
- CSO accepté seulement si son RMSE de sélection est au moins 10 % inférieur à la meilleure référence.
- Le contrôle est évalué après gel du modèle et de la calibration.
- Guardian utilise uniquement les variables process observables et des références robustes calculées sur l'apprentissage.
- Le score Guardian est heuristique, ni probabilité calibrée ni alarme de sécurité industrielle.

## Interface web RON-X

Après une expérience, ouvrir `results/ronx/dashboard_ronx.html` dans un navigateur. L'interface locale comprend douze espaces : vue générale, procédé, prédiction, intelligence catalyseur, comparaison des modèles, Guardian, 4-plot, pannes analyseur, campagne multi-graines, fiabilité, qualité des données et exports. Elle fonctionne hors ligne et lit une simulation enregistrée ; elle ne prétend pas fournir une télémétrie industrielle en direct.

## Installation (Windows PowerShell)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e .[dev]
```

## Exécution
```powershell
python scripts/run_ronx.py --seed VOTRE_NUMERO_ETUDIANT --output results/ronx
```
Génère un JSON de résultats, une séquence JSON exportable, les diagnostics PNG, un dashboard HTML et un rapport Markdown.

## Tests et benchmark
```powershell
python -m pytest
python scripts/benchmark.py --kind development
```
Le benchmark `confirmation` doit être lancé uniquement une fois la méthode gelée. Les graines 200–219 ont déjà été explorées pendant le développement et ne sont donc pas utilisées comme contrôle final. Une nouvelle plage vierge (500–519) est configurée.

## Provenance et limites
Le dépôt conserve uniquement le générateur RON fourni avec le dossier pédagogique dans `vendor/simulateurs.py`; les trois autres procédés et solutions complètes du dossier exemple ne sont pas recopiés. Les scores sont simulés, pas une validation industrielle. L'intervalle empirique est surveillé, mais la dépendance temporelle interdit de revendiquer une garantie IID exacte.

## Confirmation indépendante 500–519

Sur 20 graines réservées après l'exploration, le RMSE moyen passe de 0.3112 (meilleure référence) à 0.2583 (modèle sélectionné), soit un gain moyen de 16.6 %. Le CSO est sélectionné dans 14/20 graines ; 12 graines gagnent, 2 perdent et 6 reviennent à la référence sans différence. Attention : la couverture moyenne des intervalles est de 86.3 %, sous l'objectif nominal de 90 %, et 12/20 graines sont sous 90 %. Les détails sont dans `benchmarks/confirmation_500_519.csv` et `docs/RESULTS_CONFIRMATION.md`. Ces chiffres restent propres au simulateur pédagogique.

## Comparaison selon la démonstration du professeur
Le dashboard distingue les résultats de notre contrôle, la démonstration RON de l'enseignant (graine 0) et la campagne 20 graines du professeur. Ces jeux utilisent des protocoles et des découpages différents : ils sont affichés comme repères séparés, jamais comme une comparaison statistique directe.
Les critères complémentaires de démonstration couvrent le MAE, deux essais en échelon, quatre pannes injectées, les fausses alarmes nominales et la continuité pendant la maintenance. La tolérance ajoutée par RON-X pour les échelons est documentée comme une règle propre au projet.


## Refinery Intelligence — plateforme multi-unités

Le portail commun regroupe **RON / Powerforming**, **NOx / Cheminées**, **H₂S-SO₂ / Récupération du soufre** et **C4 / Débutanisation**. Le dashboard RON-X original est intégré tel quel, sans réécrire son HTML.

Après avoir généré RON-X, lancer :

```powershell
python scripts/build_refinery_portal.py
```

Puis ouvrir `results/refinery_intelligence/index.html`. Les trois nouveaux espaces sont des fondations d'interface jusqu'à réception des simulateurs ou datasets et définition de leurs cibles et protocoles de validation. Voir [docs/REFINERY_PLATFORM.md](docs/REFINERY_PLATFORM.md).


**Attention SRU (archive de référence, graine 0)** : 686 fausses alarmes nominales sont constatées, alors que le critère exige 0. Ce point reste affiché comme non conforme et doit être amélioré avant de considérer le module validé.


## Dossier original `resultats/` du professeur

Le dossier pédagogique `resultats/` est fourni dans l'archive téléchargeable `resultats_professeur_et_4plots.zip`. Décompresse cette archive à la racine du dépôt avant de reconstruire le portail. Elle contient `graine_0/metriques.json`, le rapport, les quatre PNG originaux 4-plot, les figures de suivi/corrélation/supervision et la campagne complète `campagne/campagne.json` (graines 100–119). Les PNG ne sont ni convertis en WebP ni recompressés. Le code privilégie le dossier original et prévoit des chemins de repli dans `src/ronx/data/`.


## Socle scientifique partagé

Une première bibliothèque commune de préparation des séries temporelles, de
comparaison appariée sur les mêmes échantillons et de traçabilité des expériences
est disponible dans `src/refinery_intelligence/`. Elle ne modifie pas le pipeline
RON-X existant et n'invente aucun résultat pour NOx, SRU ou C4. Voir
[`docs/SHARED_ENGINE.md`](docs/SHARED_ENGINE.md) pour le contrat et les limites.


## Lecture correcte de la couverture des intervalles

Les intervalles sont calibrés sur la sortie nettoyée de l'analyseur (y_mesure), qui constitue la cible observée pendant l'apprentissage. La couverture calculée face à y_vrai est un diagnostic hors ligne propre au simulateur, et non une mesure disponible en exploitation réelle. Le rapport et le tableau de bord comparent la calibration par régime au quantile global sur les mêmes points de contrôle, affichent la largeur moyenne et distinguent les sorties sous la borne inférieure de celles au-dessus de la borne supérieure. Cette comparaison est descriptive : le bloc contrôle n'est pas utilisé pour choisir la méthode.
