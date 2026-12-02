from ronx.config import (
    ACCEPTANCE,
    CONTROL_FRACTION,
    DELAYS,
    HIDDEN_NEURONS,
    INPUT_COLUMNS,
    TARGET,
    TRAIN_FRACTION,
    VALIDATION_FRACTION,
)


def test_ron_reference_configuration():
    assert TARGET == "RON"
    assert INPUT_COLUMNS == ("RX1", "RX2", "RX3", "RX4", "debit", "P_debut")
    assert DELAYS["RX1"] == (1, 2, 3)
    assert DELAYS["RX2"] == (1, 2)
    assert DELAYS["RX3"] == (1, 2, 3)
    assert DELAYS["RX4"] == (1, 2)
    assert DELAYS["debit"] == (1, 2)
    assert DELAYS["P_debut"] == (1, 2)
    assert HIDDEN_NEURONS == 13


def test_chronological_split_fractions_sum_to_one():
    assert TRAIN_FRACTION + VALIDATION_FRACTION + CONTROL_FRACTION == 1.0


def test_acceptance_thresholds_are_explicit():
    assert ACCEPTANCE["R_min"] == 0.90
    assert ACCEPTANCE["RMSE_max"] == 0.45
    assert ACCEPTANCE["gain_min"] == 1.05
    assert ACCEPTANCE["biais_max"] == 0.20
