# Refinery Intelligence — plateforme unifiée

## Une seule application

La page d'accueil d'origine est conservée. Les quatre unités sont accessibles depuis le même en-tête :
- **RON — Powerforming** : le HTML RON-X généré est embarqué dans la vue principale. Sa navigation interne devient une sous-navigation de l'application ; son deuxième bouton de thème est retiré et le thème global lui est synchronisé. En mode RON, le défilement externe est verrouillé pour ne laisser qu'une seule barre de défilement.
- **NOx — Cheminées** : espace avec comparaison de trois modèles, métriques, diagnostic des résidus, rejeu temporel, supervision et critères.
- **H₂S / SO₂ — Récupération du soufre** : tableau multi-sorties séparant H₂S et SO₂, comparaison de six modèles, diagnostics, pannes et essais physiques.
- **C4 — Débutanisation** : comparaison des approches FIR/NMA/NARX, prise en compte du retard d'analyseur, diagnostics et essais physiques.

## Provenance des trois nouveaux tableaux

Les résultats NOx, SRU et C4 affichés sont extraits du dossier exemple pédagogique fourni par l'enseignant, avec **graine 0**. Ils sont marqués dans l'interface comme exemples simulés de référence. Ce ne sont ni des résultats industriels, ni les résultats recalculés avec les graines personnelles des membres du groupe.

Le dossier compact `src/ronx/data/refinery_examples_seed0.json.gz` conserve les métriques, critères, essais physiques, supervision, diagnostics et un rejeu temporel allégé issus de `resultats/graine_0/metriques.json`. Le cas SRU n'est pas masqué : la carte de la page d'accueil et son tableau de supervision signalent 686 fausses alarmes sur le rejeu nominal, au lieu de l'objectif 0.

## Détail de la colonne C4

La page C4 reprend les douze sections de navigation de RON-X, mais avec le contenu documenté du cas de débutanisation :

- **Vue générale** : carte d’estimation C4, indicateurs NARX/NMA/analyseur et rejeu temporel avec sélection d’un point.
- **Procédé** : alimentation, colonne, condenseur, reflux, rebouilleur et composition en pied ; schéma conceptuel, non P&ID.
- **Prédiction** : NARX, chronologie analyseur (cycle 15 min + transport 30 min, soit environ 45 min), et alignement moyen de six échantillons (36 min à Ts = 6 min).
- **Variables & tags** : les neuf tags u1–u9, fusion de u6/u7 en u67, retards d’entrée [0, 4, 8] et d’historique publié [0, 3, 6], sélection VIP-PLS et précaution sur u9_T_eau.
- **Modèles & critères** : les sept méthodes comparées sur leur bloc de contrôle ; MLP NARX retenu, MLP NMA VIP-PLS comme modèle indépendant de secours.
- **4-plot** : figure originale C4 du professeur, calculée sur le bloc de contrôle final (1 134 points, graine 0). Le diagnostic séparé du rejeu de supervision utilise 800 points ; les deux fenêtres ne sont pas confondues.
- **Supervision / Pannes analyseur** : calibration indépendante par NMA, comparaison des détecteurs et quatre défauts injectés.
- **20 graines** : campagne pédagogique complète, graines 100–119. Quinze cas sur vingt sont valides ; les échecs et délais individuels restent visibles.
- **Fiabilité** : neuf critères d’acceptation et deux essais en échelon de température de pied.
- **Qualité des données** : partitions temporelles, fusion des tags, régresseurs retenus et méthodes de détection des valeurs aberrantes.
- **Rapports & exports** : métriques, rejeu 800 points, campagne JSON/CSV et impression.

Les métriques graine 0 et la campagne 100–119 viennent des fichiers du professeur. Elles sont des résultats de référence pédagogique, pas des résultats recalculés avec les graines des membres du groupe. La figure 4-plot intégrée est la figure originale du bloc de contrôle ; elle n'est pas recalculée à partir du rejeu de 800 points.

## Images originales 4-plot du professeur

Les graphiques 4-plot NOx, C4 et SRU sont chargés depuis `src/ronx/data/teacher_4plots/` :
- `teacher_4plot_nox.webp`
- `teacher_4plot_c4.webp`
- `teacher_4plot_sulfur.webp`

Lorsqu’ils sont présents, le générateur les intègre sans redessin dans le HTML autonome. Les visuels de référence restent les figures du professeur, distinctes des diagnostics calculés sur le rejeu.

## Générer le portail

Générer d'abord le dashboard RON-X :

```powershell
python scripts/run_ronx.py --seed VOTRE_NUMERO_ETUDIANT --output results/ronx
```

Construire ensuite l'application unifiée :

```powershell
python scripts/build_refinery_portal.py
```

Ouvrir `results/refinery_intelligence/index.html`. Le générateur incorpore le HTML RON-X directement au fichier final ; le portail peut donc être déplacé avec le dossier `results` sans dépendre d'un iframe pointant vers un deuxième fichier local.

## Prochaine étape scientifique

Les tableaux de référence prouvent que les trois autres vues peuvent présenter le même niveau de détail que RON-X. Pour revendiquer des résultats propres au groupe, il faudra exécuter ou reconstruire les chaînes d'apprentissage sur les graines convenues, puis comparer les résultats avec cette référence. La supervision SRU devra notamment être réglée afin de réduire les fausses alarmes nominales à zéro.

Les schémas de procédé sont conceptuels, pas des P&ID d'ingénierie.

## Données de campagne et figures de référence

La campagne complète des graines 100–119 est lue depuis `src/ronx/data/teacher_campaign_100_119.compact.json.gz.b64`. Elle contient les résultats individuels, critères manqués, alarmes nominales et délais de détection pour les quatre contextes. Le générateur l’embarque dans la page HTML lorsque le fichier est présent.

Les 4-plot des trois nouvelles unités sont chargés depuis les PNG originaux de l’archive du professeur :
- `src/ronx/data/teacher_4plots/teacher_4plot_nox.png`
- `src/ronx/data/teacher_4plots/teacher_4plot_sulfur.png`
- `src/ronx/data/teacher_4plots/teacher_4plot_c4.png`

Les PNG sont embarqués sans conversion avec perte. Si les figures ne sont pas présentes, l’interface affiche leur absence au lieu de présenter un diagnostic du rejeu comme s’il s’agissait du bloc de contrôle officiel.

## Rejeu interactif et qualité des références

Les pages NOx, SRU et C4 utilisent le même rejeu interactif : bouton Rejouer/Pause, remise à zéro, curseur temporel et tooltip synchronisé (temps, vérité simulée, analyseur, valeur publiée, état et source). Les courbes sont dessinées progressivement, les données manquantes restent des interruptions et les valeurs extrêmes de l’analyseur sont écrêtées uniquement pour l’échelle du tracé ; la valeur brute reste disponible au tooltip.

La campagne complète de 20 graines est exportée pour les trois unités. La vue distingue le nombre de graines ayant une fausse alarme du nombre total d’alarmes nominales.

Les figures de référence attendues sont les PNG originaux du professeur dans `src/ronx/data/teacher_4plots/`. Aucun WebP n’est accepté comme remplacement. La campagne complète est `src/ronx/data/teacher_campaign_100_119.compact.json.gz.b64`.


## Rejeu multi-unités et images pédagogiques originales

Le rejeu des quatre unités reprend la lecture de la démonstration du professeur : courbes progressives au rythme de deux échantillons par pas de 40 ms, position temporelle partagée, curseur vertical, bande d'état et info-bulle. Pour RON-X, la vérité simulée est enregistrée uniquement dans le fichier d'export de séquence après la sélection et l'évaluation du modèle ; elle n'est pas une variable d'apprentissage ni une entrée de prédiction.

Les 4-plot de référence du professeur sont quatre PNG distincts : NOx, RON, SRU et C4. Le 4-plot RON de l'enseignant est présenté à part du 4-plot calculé par RON-X. Aucune conversion WebP ni recompression n'est appliquée.

Le dossier source `resultats/` de l'enseignant contient le rapport et les métriques de la graine 0, les figures de chaque unité ainsi que la campagne des graines 100–119. Une copie de la campagne est embarquée dans `src/ronx/data/teacher_campaign_100_119.compact.json.gz.b64` pour alimenter les pages multi-graines NOx, SRU et C4.


### Emplacement canonique des résultats de référence

Le dossier original de l'enseignant est fourni dans l'archive `resultats_professeur_et_4plots.zip`, à décompresser à la racine du dépôt. Le portail charge en priorité les quatre PNG depuis `resultats/graine_0/figures/` et la campagne depuis `resultats/campagne/campagne.json`. Des fichiers de repli sont prévus sous `src/ronx/data/` pour permettre un lancement lorsque l'archive n'a pas été extraite. Les figures PNG d'origine ne sont pas recompressées ni transformées en WebP.


La copie compacte embarquée est une représentation gzip/Base64 du fichier de campagne original extrait de `resultats/campagne/campagne.json`. Le constructeur la décompresse automatiquement. Si le dossier source `resultats/campagne/campagne.json` est présent à la racine, il garde la priorité ; sinon la copie compacte intégrée est utilisée. Les trois unités NOx, SRU et C4 disposent chacune des vingt lignes 100–119.
