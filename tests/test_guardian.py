import numpy as np
import pandas as pd

from ronx.guardian import evaluate_guardian


COLUMNS = ["RX1", "RX2", "RX3", "RX4", "debit", "P_debut"]


def test_guardian_uses_training_reference_and_flags_outliers_and_invalid_inputs():
    rng = np.random.default_rng(42)
    train = pd.DataFrame(rng.normal(0.0, 1.0, size=(250, len(COLUMNS))), columns=COLUMNS)
    control = pd.DataFrame(
        rng.normal(0.0, 1.0, size=(3, len(COLUMNS))),
        columns=COLUMNS,
        index=[500, 501, 502],
    )
    control.loc[501, "RX1"] = 12.0
    control.loc[502, "RX2"] = -9999.0
    residual_train = pd.Series(rng.normal(0.0, 1.0, size=len(train)))
    residual_control = pd.Series([0.0, 0.0, 0.0])

    result = evaluate_guardian(
        train, residual_train, control, residual_control,
        ["normale", "normale", "réduite"],
        ["normale", "normale", "hors_domaine_apprentissage"],
        np.asarray(["low", "high", "low"]),
        np.asarray([-0.2, -0.2, -0.2]),
        np.asarray([0.2, 0.2, 0.2]), 0.2,
    )

    points = result["points"]
    assert points[0]["severity"] == "normal"
    assert points[1]["severity"] == "critical"
    assert points[1]["out_of_domain"] is True
    assert points[2]["severity"] == "warning"
    assert "RX2" in points[2]["invalid_inputs"]
    assert result["summary"]["total_points"] == 3
    assert result["summary"]["critical_points"] >= 1
    assert result["summary"]["average_score"] <= 100
    assert result["events"]


def test_guardian_does_not_emit_alert_for_a_stable_series():
    rng = np.random.default_rng(7)
    train = pd.DataFrame(rng.normal(0.0, 1.0, size=(300, len(COLUMNS))), columns=COLUMNS)
    control = pd.DataFrame(np.zeros((20, len(COLUMNS))), columns=COLUMNS)
    residual_train = pd.Series(rng.normal(0.0, 0.8, size=len(train)))
    residual_control = pd.Series(np.zeros(len(control)))

    result = evaluate_guardian(
        train, residual_train, control, residual_control,
        ["normale"] * len(control), ["normale"] * len(control),
        np.asarray(["low"] * len(control)),
        np.full(len(control), -0.2), np.full(len(control), 0.2), 0.2,
    )

    assert result["summary"]["critical_points"] == 0
    assert result["summary"]["warning_points"] == 0
    assert result["summary"]["overall_status"] == "normal"
