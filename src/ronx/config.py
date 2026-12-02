"""Configuration explicite du cas RON, issue du support pédagogique."""

TARGET = "RON"
INPUT_COLUMNS = ("RX1", "RX2", "RX3", "RX4", "debit", "P_debut")
DELAYS = {
    "RX1": (1, 2, 3),
    "RX2": (1, 2),
    "RX3": (1, 2, 3),
    "RX4": (1, 2),
    "debit": (1, 2),
    "P_debut": (1, 2),
}
TRAIN_FRACTION = 0.50
VALIDATION_FRACTION = 0.15
CONTROL_FRACTION = 0.35
HIDDEN_NEURONS = 13
TARGET_DELAY = 0
TARGET_DELAYS = ()
FUZZY_FUSION_IN_REFERENCE = False

# Critères pédagogiques du cas RON. Leur interprétation doit être décrite dans le rapport.
ACCEPTANCE = {
    "R_min": 0.90,
    "RMSE_max": 0.45,
    "gain_min": 1.05,
    "biais_max": 0.20,
}

DEVELOPMENT_SEEDS = tuple(range(100, 110))
CONFIRMATION_SEEDS = tuple(range(200, 210))
