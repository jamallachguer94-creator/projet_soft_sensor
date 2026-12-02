# RON-X — plan scientifique et technique

## 1. Référence à reproduire
Le cas RON du support enseignant utilise les entrées RX1, RX2, RX3, RX4, debit et P_debut. Les retards configurés sont :
- RX1 : 1, 2, 3
- RX2 : 1, 2
- RX3 : 1, 2, 3
- RX4 : 1, 2
- debit : 1, 2
- P_debut : 1, 2

Le découpage indiqué est chronologique : 50 % apprentissage, 15 % validation, 35 % contrôle. Le MLP de référence commence avec 13 neurones cachés. Les critères de référence du cas doivent être vérifiés dans le code et le rapport avant de conclure.

## 2. Règles anti-fuite
- Ne jamais entraîner, nettoyer, sélectionner ou calibrer avec y_vrai, X_propre, masques ou evenements_reels.
- Les filtres utilisés en mode en ligne ne regardent que le passé.
- Les hyperparamètres sont choisis sur apprentissage/validation uniquement.
- Le contrôle final n'est utilisé qu'après gel des choix.
- Les comparaisons sont appariées : mêmes graines, mêmes échantillons, même protocole.

## 3. Axes d'innovation à évaluer
1. Intelligence des régimes : détection/pondération douce des deux régimes à partir du débit.
2. Observateur d'état du catalyseur : estimation d'un état latent à partir des seules entrées réellement disponibles. L'hypothèse et les variables dérivées doivent être justifiées physiquement et testées contre les références.
3. Soft Sensor conscient de son incertitude : intervalles calibrés sur validation et diagnostic des transitions.
4. Supervision robuste : suivi des résidus, détection de dérive et stratégie de repli vers l'analyseur quand disponible.

Une innovation n'est retenue dans la version finale que si elle apporte un bénéfice mesuré sans violer les règles anti-fuite.

## 4. Protocole expérimental
- Développement : graines réservées à la mise au point.
- Validation : sélection des modèles, seuils et calibrations.
- Confirmation : graines distinctes, exécutées après gel des choix.
- Publier les métriques par graine, moyenne, dispersion et différences appariées.
- Rapporter également les cas où l'innovation ne gagne pas.

## 5. Jalons
- J1 : intégrer et comprendre le simulateur et la référence RON.
- J2 : reproduire la chaîne de référence.
- J3 : ajouter des tests anti-fuite et de causalité.
- J4 : implémenter une innovation à la fois.
- J5 : comparer sur validation et graines de confirmation.
- J6 : supervision, visualisation et export.
- J7 : rapport reproductible et instructions de remise.
