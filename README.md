# RON-X — Powerforming Intelligence Platform

Projet de capteur logiciel RON construit autour du simulateur pédagogique `PowerformerRON`. Le but est de produire une chaîne reproductible, traçable et prudente, plutôt que d'annoncer un meilleur score sans preuve.

## Contributions
1. Cinq références : linéaire global, linéaire local flou, MLP global (13 neurones), MLP locaux à commutation franche et MLP locaux à agrégation floue.
2. **Catalyst State Observer (CSO)** : estime un état latent du catalyseur à partir de RX1–RX4 et du débit uniquement.
3. Validation séparée en blocs distincts pour arrêt anticipé, sélection du modèle et calibration d'intervalles.
4. Intervalles empiriques par régime et indicateur de confiance en transition / hors domaine.
5. **RON-X Guardian** : score heuristique de supervision, détection d'entrées atypiques, résidus CSO atypiques et journal d'événements, avec références calculées sur l'apprentissage uniquement.
6. Exports JSON sans vérité cachée et tableau de bord HTML autonome.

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

Après une expérience, ouvrir `results/ronx/dashboard_ronx.html` dans un navigateur. L'interface locale comprend neuf espaces : vue générale, surveillance du procédé, prédiction RON, intelligence catalyseur, laboratoire IA, RON-X Guardian, fiabilité, qualité des données et exports. Elle fonctionne hors ligne et lit une simulation enregistrée ; elle ne prétend pas fournir une télémétrie industrielle en direct.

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
Génère un JSON de résultats, une séquence JSON exportable, un diagnostic PNG, un dashboard HTML et un rapport Markdown.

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
