# RON-X — Intelligent Soft Sensor for Powerforming

Projet pédagogique de capteur logiciel pour estimer le Research Octane Number (RON)
à partir des mesures disponibles du procédé Powerforming.

## Objectif
Construire une chaîne reproductible, causalement correcte et vérifiable :
données du simulateur → contrôle qualité → régresseurs retardés → modèles de référence
→ innovations évaluées sur validation → supervision → rapport et visualisation.

## Principes scientifiques
- L'apprentissage et le choix des modèles utilisent uniquement les entrées disponibles et
  la sortie d'analyseur autorisée.
- La vérité terrain du simulateur, les masques d'anomalies, les événements cachés et les
  entrées propres sont réservés à l'évaluation hors ligne.
- Les partitions restent chronologiques : apprentissage, validation, contrôle.
- Le bloc de contrôle n'est utilisé qu'une fois, après gel du protocole et des réglages.
- Toute amélioration est comparée au protocole de référence sur les mêmes échantillons.
- Les résultats ne sont jamais annoncés avant exécution reproductible.

## État
Initialisation du dépôt. Le développement se fait sur la branche `ron-x-dev`.
Le simulateur fourni par l'enseignant sera conservé comme référence et son code ne sera
pas modifié sans justification documentée.

## Exécution
Les commandes d'installation et d'exécution seront ajoutées après la première version
fonctionnelle du pipeline.

## Traçabilité
Les inspirations tirées du dossier pédagogique seront identifiées dans les commentaires
et la documentation. Les contributions propres au groupe seront séparées clairement.
