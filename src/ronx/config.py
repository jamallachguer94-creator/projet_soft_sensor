"""Configuration explicite du cas RON, tirée du support pédagogique."""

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
MLP_MAX_EPOCHS = 200
MLP_PATIENCE = 25
MLP_BATCH_SIZE = 256
TARGET_DELAY = 0
TARGET_DELAYS = ()
FUZZY_FUSION_IN_REFERENCE = False

# Seuils d'acceptation fournis pour le cas RON.
ACCEPTANCE = {"R_min": 0.90, "RMSE_max": 0.45, "gain_min": 1.05, "biais_max": 0.20}

# Seed 0 à 4 réservées aux exemples du guide.
DEVELOPMENT_SEEDS = tuple(range(100, 110))
# Holdout vierge : à exécuter une seule fois après gel du protocole.
CONFIRMATION_SEEDS = tuple(range(500, 520))
VALIDATION_BLOCK_SIZE = 12
CONFORMAL_ALPHA = 0.10
MIN_ZONE_CALIBRATION = 25
CSO_MIN_VALIDATION_GAIN = 0.10
REGIME_TRANSITION_BAND = 7.0
