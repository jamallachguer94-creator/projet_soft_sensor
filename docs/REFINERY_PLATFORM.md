# Refinery Intelligence — plateforme unifiée

Une seule page HTML autonome regroupe les quatre unités. **Toutes les données sont simulées.**

| Unité | Cible | Entrées | Échantillons | Période | Découpage (apprentissage / validation / contrôle) |
|---|---|---|---|---|---|
| RON · Powerforming | indice d'octane | RX1–RX4, débit, P_debut | 8000 | 3 min | 50 / 15 / 35 % |
| NOx · Cheminées | NOx (mg/Nm³) | 18 débits de combustible | 4300 | 60 min | 45 / 20 / 35 % |
| SRU · Soufre | H₂S et SO₂ (% mol) | 5 débits de gaz et d'air | 8000 | 1 min | 3000 / 1000 / 3800 points |
| C4 · Débutaniseur | C4 en pied (% mol) | 9 tags, sondes de pied fusionnées | 4000 | 6 min | 50 / 20 / 30 % |

## Reproduire

```bash
pip install -e '.[dev]'
python scripts/run_units.py --seed 26519546          # experiments/*.json (environ 12 min avec 2 processus)
python scripts/make_datasets.py --seed 26519546      # results/datasets/*.csv + manifest.json (SHA-256)
python scripts/run_ronx.py --seed 26519546 --output results/ronx --with-model-zoo
python scripts/build_refinery_portal.py            # results/refinery_intelligence/index.html
python -m pytest
```

`26519546` est le numéro d'un membre du trinôme (graine principale). Le rapport du TP (`rapport/`) suit le notebook du cours, pas ce portail : les chiffres diffèrent.

## Protocole NOx, SRU, C4 (`src/refinery_intelligence/units.py`)

1. Découpage chronologique ; pour le C4, la cible est décalée de 6 échantillons et les frontières sont purgées.
2. Nettoyage : −9999 marqué, Hampel glissant (échelle plancher apprise sur l'apprentissage), trous de 3 points au plus interpolés. Ce nettoyage est **hors ligne** (non causal).
3. Apprentissage sur la mesure de l'analyseur ; hyperparamètres et modèle retenu choisis sur la validation.
4. Contrôle noté contre la vérité du simulateur, après tous les choix. La vérité n'est jamais une entrée.
5. Supervision : CUSUM dont le seuil est appris sur la validation saine ; quatre pannes injectées.

Modèles comparés : moyenne, linéaire, Ridge, PLS, Random Forest, Extra Trees, HistGradientBoosting, MLP ; ElasticNet et formule d'experts (NOx) ; MLP statique (SRU) ; variantes NMA et NARX et analyseur seul (C4). La moyenne, la formule d'experts et l'analyseur seul ne peuvent pas être retenus.

## Résultats (RMSE sur le contrôle)

| Cible | Modèle retenu, graine 26519546 | Retenu / référence | 20 graines 100–119, moyenne ± é.-t. | V / D / É | Pannes détectées | Graines avec alarme sur rejeu sain |
|---|---|---|---|---|---|---|
| RON | MLP global (13), égal à la référence | 0,1985 / 0,1985 | 0,270 ± 0,233 contre 0,332 ± 0,240 | 12 / 1 / 7 | 76 / 80 | 2 / 20 |
| NOx | MLP | 6,44 / 16,43 | 4,44 ± 1,42 contre 16,56 ± 2,60 | 20 / 0 / 0 | 52 / 80 | 13 / 20 |
| H₂S | MLP | 0,150 / 0,164 | 0,107 ± 0,026 contre 0,173 ± 0,032 | 20 / 0 / 0 | 32 / 80 | 17 / 20 |
| SO₂ | MLP | 0,078 / 0,102 | 0,064 ± 0,019 contre 0,095 ± 0,015 | 19 / 1 / 0 | 32 / 80 | 17 / 20 |
| C4 | Ridge · NARX | 0,055 / 0,079 | 0,068 ± 0,030 contre 0,096 ± 0,026 | 19 / 1 / 0 | 64 / 80 | 12 / 20 |

Référence : meilleure référence RON-X (RON), moindres carrés (NOx, SRU), analyseur seul retardé (C4).

## Ce qui ne fonctionne pas encore

- **Supervision SRU** : fausse alarme avant la panne sur 12 graines sur 20. Non utilisable.
- **Supervision NOx et C4** : le rejeu sain déclenche souvent une alarme (13 et 12 graines sur 20). Les seuils appris sur la validation ne se transportent pas au contrôle quand le modèle dérive hors de son domaine.
- **Graine 26519546** : rejeu sain en alarme pour H₂S, SO₂ et C4 ; SO₂ et C4 ne détectent aucune panne. RON et NOx détectent les quatre pannes sans fausse alarme.
- **Seuil CUSUM RON** : il est désormais calibré sur la validation saine (au lieu d'un h = 20 fixe). Cette modification a été faite *après* avoir observé des échecs sur le contrôle : elle doit être confirmée sur des graines jamais regardées.
- **C4, gain** : sur un échelon de +2 °C, le modèle de supervision réagit dans le bon sens mais 2,2 fois trop fort (graine 26519546).
- Les hyperparamètres viennent de petites grilles ; la campagne mesure la variabilité du simulateur, pas celle d'une usine.

## Fichiers

- `experiments/units_main.json` : graine principale, avec séries de contrôle.
- `experiments/units_campaign.json`, `experiments/ron_campaign.json` : graines 100–119.
- `src/ronx/templates/charts.js` : colonnes verticales et courbes partagées par le portail et RON-X.

Les schémas de procédé sont conceptuels, pas des P&ID d'ingénierie.
