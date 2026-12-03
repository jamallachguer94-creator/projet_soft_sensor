# RON-X — Interface Powerforming Intelligence Platform

## Objectif
Présenter une expérience Soft Sensor RON sous la forme d'une plateforme d'analyse locale, lisible et interactive, adaptée à une démonstration académique.

## Espaces fonctionnels
L'organisation suit la démarche du cours : chaîne de conception, rejeu des pannes, performances des modèles, critères, diagnostics et campagne multi-graines.
- **Vue générale** : indicateurs RMSE, MAE, R, couverture, modèle retenu et lecture temporelle d'un point.
- **Surveillance du procédé** : exploration RX1–RX4, débit et P_debut.
- **Prédiction RON** : estimation, mesure nettoyée de l'analyseur et bornes de l'intervalle empirique.
- **Intelligence catalyseur** : âge relatif estimé, état de régénération et résidu commun EWMA fournis par le CSO.
- **Laboratoire IA** : comparaison des références et du candidat CSO sur le bloc de contrôle.
- **RON-X Guardian** : surveillance par point, robust z-scores des entrées, anomalie du résidu EWMA, intervalle élargi et journal des transitions d'alerte.
- **Fiabilité** : couverture globale et par régime, nombres de points et quantiles de calibration.
- **Qualité des données** : valeurs manquantes, tags invalides et observations utilisables.
- **Rapports & exports** : JSON, CSV, Markdown et impression navigateur en PDF.

## Mode de fonctionnement
Le dashboard est un fichier HTML autonome généré après une exécution. Il ne dépend pas d'un serveur web, d'une base de données ou d'une connexion Internet. Le lecteur temporel fait défiler la séquence de contrôle déjà calculée.

## Intégrité scientifique
- Aucune connexion à un équipement industriel n'est simulée.
- La vérité cachée du simulateur n'est pas incluse dans les lignes de la séquence exportée.
- Les métriques issues de y_vrai sont présentées comme diagnostics hors ligne.
- Guardian est calculé avant l'accès à y_vrai et aux événements cachés ; ses références proviennent du bloc d'apprentissage.
- Le score Guardian est un indice heuristique de supervision, pas une probabilité ni une alarme de sécurité.
- La couverture contre y_mesure est également rapportée, car les intervalles sont calibrés sur cette mesure.
- Le masque d'anomalies caché n'est pas utilisé pour le nettoyage ni l'entraînement.

## Expérience visuelle et pédagogie
- Navigation horizontale en haut de l'écran, adaptée aux écrans tactiles et aux petits écrans.
- Guide RON-X avec une explication courte en langage simple qui change selon la rubrique sélectionnée.
- Schéma illustré en quatre étapes : capteurs, transformation, modèle IA et résultat RON.
- Synoptique animé du procédé (RON, NOx, soufre, C4) : mesures au point choisi du rejeu ; les conduites ne s’animent que pendant la lecture.
- Les unités NOx, soufre et C4 ont la même « Vue générale » que le RON.
- Les animations sont réduites automatiquement lorsque le système demande une réduction du mouvement.

## Comparaison et validation avancées
- Comparaison visuelle des six modèles RON sur le même bloc contrôle : R, R², RMSE, MAE, biais, écart-type résiduel et nombre de paramètres.
- Comparaisons en colonnes verticales (valeurs affichées, infobulles, choix de la métrique) et robustesse sur les graines 100–119.
- Double lecture des critères : exigences du sujet et critères complémentaires de démonstration (MAE, échelons, défauts analyseur, fausses alarmes et disponibilité).
- 4-plot des résidus, essais en échelon confrontant la réponse du procédé simulé et celle du modèle, et quatre défauts analyseur injectés.
- Campagnes RON-X 100–119 et 500–519 présentées séparément.
- Thème « pupitre de conduite » commun au portail et à RON-X (`templates/skin.css`), clair et sombre. Polices Barlow et Barlow Semi Condensed embarquées (`templates/fonts.css`, licence OFL dans `templates/fonts-LICENSE.txt`).
