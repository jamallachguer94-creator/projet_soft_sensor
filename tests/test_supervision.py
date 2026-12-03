import numpy as np

from ronx.supervision import simulate_fault_scenarios, supervise_analyzer


def _synthetic_signals():
    rng = np.random.default_rng(19)
    n = 600
    truth = 97 + 0.3 * np.sin(np.arange(n) / 18) + 0.12 * np.sin(np.arange(n) / 4)
    soft = truth + 0.04 * np.sin(np.arange(n) / 29)
    analyzer = truth + rng.normal(0, 0.045, n)
    calibration = rng.normal(0, 0.07, 400)
    return analyzer, soft, truth, calibration


def test_supervisor_switches_to_soft_sensor_when_analyzer_is_missing():
    analyzer, soft, _, calibration = _synthetic_signals()
    analyzer[200:260] = np.nan
    result = supervise_analyzer(analyzer, soft, calibration)
    assert result["events"][0]["index"] == 200
    assert result["events"][0]["reason"] == "ANALYSEUR_ABSENT"
    assert np.allclose(result["published"][200:260], soft[200:260])


def test_fault_campaign_detects_four_injected_analyzer_faults():
    analyzer, soft, truth, calibration = _synthetic_signals()
    result = simulate_fault_scenarios(analyzer, soft, truth, calibration)
    assert result["n"] == 600
    assert len(result["scenarios"]) == 4
    assert all(item["detected"] for item in result["scenarios"])
    assert all(item["service_continuity"] == 1.0 for item in result["scenarios"])
    by_key = {item["key"]: item for item in result["scenarios"]}
    assert by_key["maintenance"]["rmse_analyzer_only"] is None
    assert by_key["maintenance"]["rmse_published"] is not None
    assert all(
        by_key[key]["rmse_published"] <= by_key[key]["rmse_analyzer_only"]
        for key in ("bias", "drift", "freeze")
    )
    assert result["nominal_false_alarms"] == 0


def test_alarm_threshold_is_learned_from_the_healthy_calibration_block():
    """A slow but healthy model error seen during calibration must not latch the fallback."""
    n = 600
    truth = 97 + 0.3 * np.sin(np.arange(n) / 18)
    analyzer = truth.copy()
    # Healthy model error that stays off-centre for dozens of samples at a time.
    wave = np.where(np.arange(n) % 200 < 60, 0.2, 0.0)
    noise = np.random.default_rng(3).normal(0, 0.03, n)
    soft = truth - wave - noise
    calibration = wave + noise

    result = simulate_fault_scenarios(analyzer, soft, truth, calibration)

    assert result["nominal_false_alarms"] == 0
    assert result["cusum_h"] > 20.0
