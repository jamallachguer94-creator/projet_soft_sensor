# RON-X — plan scientifique et technique

## Référence à reproduire
Cas Powerforming RON : entrées RX1, RX2, RX3, RX4, debit et P_debut. Retards : RX1 (1,2,3), RX2 (1,2), RX3 (1,2,3), RX4 (1,2), debit (1,2), P_debut (1,2). Découpage chronologique : 50 % apprentissage, 15 % validation, 35 % contrôle. MLP de référence : 13 neurones cachés.

## Règles anti-fuite
- Ne jamais entraîner, nettoyer, sélectionner ou calibrer avec y_vrai, X_propre, masques ou evenements_reels.
- Les filtres CSO en ligne ne regardent que le passé.
- Les réglages sont choisis sur apprentissage/validation uniquement.
- Le contrôle final n'est utilisé qu'après gel des choix.
- Les comparaisons sont appariées : mêmes graines, échantillons et protocole.

## Innovations à évaluer
1. Intelligence des régimes à partir du débit.
2. Observateur d'état du catalyseur estimé à partir des seules entrées disponibles.
3. Estimation d'incertitude calibrée sur validation et diagnostic des transitions.
4. Supervision des résidus et stratégie de repli vers la référence.

Une innovation n'est retenue que si son bénéfice est mesuré sans fuite de données.

## Protocole
Graines de développement distinctes des graines de confirmation. Publier métriques par graine, moyenne, dispersion et différences appariées. Rapporter aussi les cas où l'innovation ne gagne pas. Les graines 200–219 ont été utilisées pendant l'exploration et ne sont donc pas considérées comme holdout.

## Jalons
J1 intégrer le simulateur ; J2 reproduire la référence ; J3 tests anti-fuite et causalité ; J4 implémenter une innovation à la fois ; J5 benchmark sur graines vierges ; J6 supervision et visualisation ; J7 rapport reproductible.
