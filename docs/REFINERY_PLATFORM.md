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
