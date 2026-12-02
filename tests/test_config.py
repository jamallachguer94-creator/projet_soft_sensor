from ronx.config import ACCEPTANCE, CONTROL_FRACTION, DELAYS, HIDDEN_NEURONS, INPUT_COLUMNS, TARGET, TRAIN_FRACTION, VALIDATION_FRACTION

def test_reference_configuration():
    assert TARGET == "RON"
    assert INPUT_COLUMNS == ("RX1", "RX2", "RX3", "RX4", "debit", "P_debut")
    assert DELAYS == {"RX1": (1,2,3), "RX2": (1,2), "RX3": (1,2,3), "RX4": (1,2), "debit": (1,2), "P_debut": (1,2)}
    assert HIDDEN_NEURONS == 13
    assert TRAIN_FRACTION + VALIDATION_FRACTION + CONTROL_FRACTION == 1.0
    assert ACCEPTANCE["R_min"] == .90
