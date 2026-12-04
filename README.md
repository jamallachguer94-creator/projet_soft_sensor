# 🏭 REFINERY INTELLIGENCE

### Intelligent Soft Sensors — Multi-Unit Refinery Monitoring Platform

## 🚀 [OPEN REFINERY INTELLIGENCE — LIVE DEMO](https://jamallachguer94-creator.github.io/projet_soft_sensor/)

An integrated intelligent monitoring platform covering four refinery units:

- **RON** — Powerforming
- **NOx** — Refinery Flue Gases
- **H₂S / SO₂** — Sulfur Recovery Unit
- **C4** — Debutanization Column

Explore the live platform first, then discover the source code, experiments, scientific methodology and technical documentation below.

---

## Sommaire

- [Présentation](#présentation)
- [Les quatre unités](#les-quatre-unités)
- [Démarrage rapide](#démarrage-rapide)
- [Reproduire les résultats](#reproduire-les-résultats)
- [Structure du dépôt](#structure-du-dépôt)
- [RON-X — capteur logiciel Powerforming](#ron-x--capteur-logiciel-powerforming)
- [Résultats](#résultats)
- [Limites connues](#limites-connues)
- [TP et rapport](#tp-et-rapport)
- [Tests](#tests)
- [Documentation](#documentation)

## Présentation

Refinery Intelligence est une plateforme de **capteurs logiciels** (soft sensors) : des modèles qui estiment en continu une grandeur de qualité (indice d'octane, NOx, H₂S/SO₂, C4) à partir des mesures procédé disponibles, là où l'analyseur en ligne est lent, intermittent ou en panne.

Le projet privilégie une chaîne **reproductible, traçable et prudente** plutôt qu'un meilleur score sans preuve :

- découpage chronologique apprentissage / validation / contrôle, sans fuite d'information ;
- modèles et calibrations figés avant l'évaluation sur le bloc contrôle ;
- la vérité du simulateur (`y_vrai`, `X_propre`, `masques`, `evenements_reels`) ne sert qu'à l'évaluation hors ligne, jamais en entrée ;
- campagnes multi-graines pour mesurer la variabilité, et échecs documentés.

> ⚠️ Toutes les données sont **simulées** à partir des simulateurs pédagogiques du cours. Les scores ne constituent pas une validation industrielle.

## Les quatre unités

| Unité | Cible | Entrées | Échantillons | Période | Découpage (app. / val. / contrôle) |
|---|---|---|---|---|---|
| RON · Powerforming | indice d'octane | RX1–RX4, débit, P_debut | 8000 | 3 min | 50 / 15 / 35 % |
| NOx · Cheminées | NOx (mg/Nm³) | 18 débits de combustible | 4300 | 60 min | 45 / 20 / 35 % |
| SRU · Soufre | H₂S et SO₂ (% mol) | 5 débits de gaz et d'air | 8000 | 1 min | 3000 / 1000 / 3800 points |
| C4 · Débutaniseur | C4 en pied (% mol) | 9 tags, sondes de pied fusionnées | 4000 | 6 min | 50 / 20 / 30 % |

## Démarrage rapide

Prérequis : **Python ≥ 3.11**.

**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

**Linux / macOS**
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Lancer une expérience RON-X et ouvrir son tableau de bord :
```bash
python scripts/run_ronx.py --seed VOTRE_NUMERO_ETUDIANT --output results/ronx
# puis ouvrir results/ronx/dashboard_ronx.html dans un navigateur
```

## Reproduire les résultats

```bash
python scripts/run_units.py --seed 26519546          # NOx, SRU, C4 + campagne 100–119 → experiments/*.json (~12 min)
python scripts/make_datasets.py --seed 26519546      # results/datasets/*.csv + manifest.json (SHA-256)
python scripts/run_ronx.py --seed 26519546 --output results/ronx --with-model-zoo
python scripts/build_refinery_portal.py              # results/refinery_intelligence/index.html
```

`26519546` est la graine principale (numéro d'étudiant d'un membre du trinôme). Le dossier `results/` est ignoré par Git : tout y est régénérable.

| Script | Rôle | Options utiles |
|---|---|---|
| `scripts/run_ronx.py` | expérience RON-X complète (JSON, PNG, dashboard, rapport Markdown) | `--seed` (obligatoire), `--output`, `--no-dashboard`, `--with-model-zoo` |
| `scripts/run_units.py` | expériences NOx / SRU / C4 et campagne RON multi-graines | `--seed`, `--campaign-start`, `--campaign-size`, `--workers`, `--main-only`, `--skip-ron` |
| `scripts/make_datasets.py` | export des jeux de données en CSV avec manifeste SHA-256 | `--seed`, `--output` |
| `scripts/build_refinery_portal.py` | génération du portail HTML multi-unités | `--ron-dashboard`, `--output` |
| `scripts/benchmark.py` | campagnes de développement ou de confirmation | `--kind development\|confirmation`, `--seeds` |

## Structure du dépôt

```
projet_soft_sensor/
├── src/
│   ├── ronx/                    # RON-X : modèles, observateur CSO, Guardian, supervision, dashboard
│   │   └── templates/           # HTML / CSS / JS du dashboard et du portail
│   └── refinery_intelligence/   # socle partagé : pipeline de données, model zoo, unités NOx/SRU/C4
├── scripts/                     # points d'entrée en ligne de commande
├── experiments/                 # résultats versionnés (graine principale + campagnes)
├── benchmarks/                  # confirmation indépendante sur les graines 500–519
├── docs/                        # méthodologie, sources de données, résultats, site GitHub Pages (index.html)
├── tp/                          # TP du cours : notebook, mon_softsensor.py, autocorrection, innovation
├── rapport/                     # rapport LaTeX, générateur et figures
├── vendor/                      # simulateur RON du cours
└── tests/                       # suite pytest
```

## RON-X — capteur logiciel Powerforming

RON-X estime l'indice d'octane (RON) à partir du simulateur pédagogique `PowerformerRON`.

**Contributions principales**

1. **Cinq références** : linéaire global, linéaire local flou, MLP global (13 neurones), MLP locaux à commutation franche et MLP locaux à agrégation floue.
2. **Catalyst State Observer (CSO)** : état latent du catalyseur estimé à partir de RX1–RX4 et du débit uniquement. Retenu seulement si son RMSE de sélection est au moins 10 % inférieur à la meilleure référence.
3. **Validation en blocs distincts** pour l'arrêt anticipé, la sélection du modèle et la calibration des intervalles.
4. **Intervalles empiriques par régime** et indicateur de confiance en transition / hors domaine.
5. **RON-X Guardian** : score heuristique de supervision (entrées atypiques, résidus CSO atypiques, journal d'événements), avec références robustes calculées sur l'apprentissage. Ce n'est ni une probabilité calibrée ni une alarme de sécurité.
6. **Comparaison de six modèles** sur le même bloc contrôle : R, R², RMSE, MAE, biais, dispersion résiduelle, nombre de paramètres.
7. **Diagnostics 4-plot**, essais en échelon et scénarios de panne d'analyseur avec basculement sur le capteur logiciel.
8. **Tableau de bord HTML autonome** (12 espaces, hors ligne) et exports JSON sans vérité cachée.

**Règles scientifiques** : découpage chronologique 50 / 15 / 35 %, retards négatifs interdits, évaluation du contrôle après gel du modèle et de la calibration.

### Lecture de la couverture des intervalles

Les intervalles sont calibrés sur la sortie nettoyée de l'analyseur (`y_mesure`). La couverture calculée face à `y_vrai` est un diagnostic hors ligne propre au simulateur, indisponible en exploitation réelle. La comparaison calibration par régime / quantile global est descriptive : le bloc contrôle ne sert pas à choisir la méthode.

## Résultats

### Plateforme multi-unités (RMSE sur le contrôle)

| Cible | Modèle retenu (graine 26519546) | Retenu / référence | 20 graines 100–119 (moy. ± é.-t.) | V / D / É | Pannes détectées |
|---|---|---|---|---|---|
| RON | MLP global (13) | 0,1985 / 0,1985 | 0,270 ± 0,233 vs 0,332 ± 0,240 | 12 / 1 / 7 | 76 / 80 |
| NOx | MLP | 6,44 / 16,43 | 4,44 ± 1,42 vs 16,56 ± 2,60 | 20 / 0 / 0 | 52 / 80 |
| H₂S | MLP | 0,150 / 0,164 | 0,107 ± 0,026 vs 0,173 ± 0,032 | 20 / 0 / 0 | 32 / 80 |
| SO₂ | MLP | 0,078 / 0,102 | 0,064 ± 0,019 vs 0,095 ± 0,015 | 19 / 1 / 0 | 32 / 80 |
| C4 | Ridge · NARX | 0,055 / 0,079 | 0,068 ± 0,030 vs 0,096 ± 0,026 | 19 / 1 / 0 | 64 / 80 |

Référence : meilleure référence RON-X (RON), moindres carrés (NOx, SRU), analyseur seul retardé (C4). V / D / É = victoires / défaites / égalités face à la référence. Détails : [docs/REFINERY_PLATFORM.md](docs/REFINERY_PLATFORM.md).

### Confirmation indépendante RON-X (graines 500–519)

Sur 20 graines jamais utilisées pendant le développement, le RMSE moyen passe de **0,3112** (meilleure référence) à **0,2583** (modèle sélectionné), soit un gain moyen de **16,6 %**. Le CSO est sélectionné dans 14/20 graines (12 gains, 2 pertes, 6 retours à la référence). La couverture moyenne des intervalles est de **86,3 %**, sous l'objectif nominal de 90 %. Détails : [docs/RESULTS_CONFIRMATION.md](docs/RESULTS_CONFIRMATION.md) et `benchmarks/confirmation_500_519.csv`.

## Limites connues

- **Supervision SRU** non fiable : fausse alarme avant la panne sur 12 graines sur 20.
- **Supervision NOx et C4** : le rejeu sain déclenche souvent une alarme (13 et 12 graines sur 20).
- **Seuil CUSUM RON** recalibré sur la validation saine après observation d'échecs : à confirmer sur des graines vierges.
- **Couverture des intervalles RON-X** sous l'objectif de 90 % ; la dépendance temporelle interdit de revendiquer une garantie IID exacte.
- Hyperparamètres issus de petites grilles ; les campagnes mesurent la variabilité du simulateur, pas celle d'une usine.

## TP et rapport

**TP** (`tp/`) : `mon_softsensor.py` (fonctions du TP), simulateur, test d'autocorrection, critères fixés à l'avance (`criteres.py`), notebook exécuté et résultats JSON.

Innovation — thermocouples redondants : comparaison de un, deux et trois thermocouples par réacteur avec un vote médian.
```bash
cd tp
python innovation_capteurs.py     # → innovation_capteurs.json
```

**Rapport** (`rapport/`) :
```bash
python rapport/generer_rapport.py   # réécrit rapport.tex à partir des résultats
cd rapport && pdflatex rapport.tex && pdflatex rapport.tex
```
Les figures sont versionnées. Pour les régénérer : `python rapport/figures.py` et `python rapport/schemas.py` (ce dernier nécessite Playwright et Google Chrome). La capture `figures/interface.png` est faite à la main.

## Tests

```bash
python -m pytest                                    # suite principale (tests/)
cd tp && python -m pytest test_autocorrection.py    # autocorrection du TP
```

Benchmark de développement :
```bash
python scripts/benchmark.py --kind development
```
Le benchmark `confirmation` ne doit être lancé qu'une fois la méthode gelée (plage vierge 500–519 ; les graines 200–219 ont servi au développement).

## Documentation

| Document | Contenu |
|---|---|
| [docs/REFINERY_PLATFORM.md](docs/REFINERY_PLATFORM.md) | protocole, résultats et échecs de la plateforme multi-unités |
| [docs/METHODOLOGY.md](docs/METHODOLOGY.md) | méthodologie scientifique de RON-X |
| [docs/SHARED_ENGINE.md](docs/SHARED_ENGINE.md) | socle partagé : préparation des séries, comparaison appariée, traçabilité |
| [docs/RESULTS_CONFIRMATION.md](docs/RESULTS_CONFIRMATION.md) | confirmation indépendante sur les graines 500–519 |
| [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) | provenance des données et des simulateurs |
| [docs/FRONTEND.md](docs/FRONTEND.md) | interface web et tableaux de bord |
| [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md) | plan scientifique et technique de RON-X |

**Provenance** : RON-X utilise le générateur RON du cours (`vendor/simulateurs.py`) ; les autres unités utilisent `tp/simulateurs.py`. Aucun résultat pré-calculé ni solution fournie n'est recopié.
