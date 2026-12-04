# 🏭 REFINERY INTELLIGENCE

### Intelligent Soft Sensors — Multi-Unit Refinery Monitoring Platform

<p align="center">

**🚀 [OPEN REFINERY INTELLIGENCE — LIVE DEMO](https://jamallachguer94-creator.github.io/projet_soft_sensor/)**

</p>

An integrated intelligent monitoring platform covering four refinery units:

- **RON** — Powerforming
- **NOx** — Refinery Flue Gases
- **H₂S / SO₂** — Sulfur Recovery Unit
- **C4** — Debutanization Column

Explore the live platform first, then discover the source code, experiments, scientific methodology and technical documentation below.

---

## RON-X — Powerforming Intelligence Platform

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
RON-X utilise le générateur RON du cours (`vendor/simulateurs.py`) ; les autres unités utilisent `tp/simulateurs.py`. Aucun résultat pré-calculé ni solution fournie n'est recopié. Les scores sont simulés, pas une validation industrielle. L'intervalle empirique est surveillé, mais la dépendance temporelle interdit de revendiquer une garantie IID exacte.

## Confirmation indépendante 500–519

Sur 20 graines réservées après l'exploration, le RMSE moyen passe de 0.3112 (meilleure référence) à 0.2583 (modèle sélectionné), soit un gain moyen de 16.6 %. Le CSO est sélectionné dans 14/20 graines ; 12 graines gagnent, 2 perdent et 6 reviennent à la référence sans différence. Attention : la couverture moyenne des intervalles est de 86.3 %, sous l'objectif nominal de 90 %, et 12/20 graines sont sous 90 %. Les détails sont dans `benchmarks/confirmation_500_519.csv` et `docs/RESULTS_CONFIRMATION.md`. Ces chiffres restent propres au simulateur pédagogique.

## Critères complémentaires RON
Ils couvrent le MAE, deux essais en échelon, quatre pannes injectées, les fausses alarmes nominales et la continuité pendant la maintenance. La tolérance ajoutée par RON-X pour les échelons est une règle propre au projet.

## Refinery Intelligence — plateforme multi-unités

Le portail commun regroupe **RON**, **NOx**, **H₂S / SO₂** et **C4**. Les résultats viennent de nos propres expériences sur le simulateur du cours (données simulées).

```powershell
python scripts/run_units.py --seed 26519546
python scripts/run_ronx.py --seed 26519546 --output results/ronx --with-model-zoo
python scripts/build_refinery_portal.py
```

Puis ouvrir `results/refinery_intelligence/index.html`. Protocole, résultats et échecs connus (la supervision n'est pas fiable pour SRU, et déclenche souvent à tort pour NOx et C4) : [docs/REFINERY_PLATFORM.md](docs/REFINERY_PLATFORM.md).

## TP

Le dossier `tp/` contient `mon_softsensor.py` (les fonctions du TP), le simulateur, le test d'autocorrection, les critères fixés à l'avance (`criteres.py`), le notebook exécuté et ses résultats.
Innovation : `cd tp && python innovation_capteurs.py` compare un, deux et trois thermocouples par réacteur avec un vote médian (résultats dans `innovation_capteurs.json`).

Le rapport est dans `rapport/` : `python rapport/generer_rapport.py` réécrit `rapport.tex` à partir des résultats, puis compiler avec `pdflatex` (deux fois). Ses figures sont déjà versionnées ; pour les refaire : `python rapport/figures.py` et `python rapport/schemas.py` (ce dernier demande Playwright et Google Chrome). La capture de l'interface (`figures/interface.png`) est faite à la main.

```powershell
cd tp
python -m pytest test_autocorrection.py
```

## Socle scientifique partagé

La préparation des séries, la comparaison appariée et la traçabilité sont dans `src/refinery_intelligence/` ; les expériences NOx, SRU et C4 dans `units.py`. Voir [`docs/SHARED_ENGINE.md`](docs/SHARED_ENGINE.md).

## Lecture correcte de la couverture des intervalles

Les intervalles sont calibrés sur la sortie nettoyée de l'analyseur (y_mesure), qui constitue la cible observée pendant l'apprentissage. La couverture calculée face à y_vrai est un diagnostic hors ligne propre au simulateur, et non une mesure disponible en exploitation réelle. Le rapport et le tableau de bord comparent la calibration par régime au quantile global sur les mêmes points de contrôle, affichent la largeur moyenne et distinguent les sorties sous la borne inférieure de celles au-dessus de la borne supérieure. Cette comparaison est descriptive : le bloc contrôle n'est pas utilisé pour choisir la méthode.
