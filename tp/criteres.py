"""Phase 0 : critères d'acceptation, écrits AVANT de lancer les calculs sur nos numéros d'étudiant.

On ne les modifie plus ensuite, même si un critère échoue.
Les seuils de R, RMSE, gain et biais reprennent ceux du tutoriel du cours (config.py, chapitre 4).
Pour le SO2, que le tutoriel ne donne pas, on garde les mêmes seuils que le H2S (même unité).
Le rappel des pics et l'essai en échelon sont nos propres critères.
"""

# Numéro principal (le nôtre) : fixé avant de voir les résultats. Les deux autres servent de contrôle.
GRAINE_PRINCIPALE = 26519546          # Lbah Soulaimane
AUTRES_GRAINES = (26519647, 26519751)  # Jamal Lachguer, Oujakka Miloud

CRITERES = {
    #        R minimal, RMSE maximale (unité de la sortie), gain minimal sur la référence
    "NOx": {"R_min": 0.90, "RMSE_max": 15.0, "gain_min": 1.05, "reference": "linéaire"},
    "RON": {"R_min": 0.90, "RMSE_max": 0.45, "gain_min": 1.05, "reference": "linéaire"},
    "H2S": {"R_min": 0.90, "RMSE_max": 0.08, "gain_min": 1.05, "reference": "linéaire", "rappel_pics_min": 0.70},
    "SO2": {"R_min": 0.90, "RMSE_max": 0.08, "gain_min": 1.05, "reference": "linéaire"},
    "C4":  {"R_min": 0.90, "RMSE_max": 0.12, "gain_min": 1.20, "reference": "analyseur seul"},
}

BIAIS_MAX = 0.20                 # |biais| / écart-type de la sortie
ECHELON_RAPPORT = (0.5, 1.5)     # gain du modèle / gain du procédé : même signe et à ±50 %

POURQUOI = {
    "NOx": "Remplace l'analyseur en maintenance pour la moyenne mensuelle réglementaire.",
    "RON": "Remplace l'analyseur NIR en maintenance, sur deux points de fonctionnement.",
    "H2S": "Les experts jugent surtout si les pics sont vus.",
    "SO2": "Même analyseur et même unité que le H2S.",
    "C4": "Doit faire clairement mieux que d'attendre l'analyseur, en retard d'environ 45 min.",
}
