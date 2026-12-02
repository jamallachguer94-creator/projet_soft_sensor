from ronx.experiment import run_experiment


def test_end_to_end_returns_metrics_and_keeps_split_sizes():
    r = run_experiment(12345, output_dir=None, make_dashboard=False)
    s = r["split"]
    assert s["train"] + s["validation"] + s["control"] > 0
    assert (
        s["validation_early_stop"]
        + s["validation_model_selection"]
        + s["validation_interval_calibration"]
        == s["validation"]
    )
    assert r["control_metrics"]["n"] == s["control"]
    assert 0 <= r["interval_control_coverage"] <= 1
    assert 0 <= r["interval_control_coverage_analyzer"] <= 1
    assert r["data_quality"]["usable_rows"] == s["train"] + s["validation"] + s["control"]
    assert len(r["model_comparison"]) == 6
    assert sum(bool(model["selected"]) for model in r["model_comparison"].values()) == 1

    guardian = r["guardian"]
    assert guardian["total_points"] == s["control"]
    assert (
        guardian["normal_points"]
        + guardian["warning_points"]
        + guardian["critical_points"]
        == s["control"]
    )
    assert 0 <= guardian["average_score"] <= 100
    assert len(r["guardian_alerts"]) == guardian["alert_events_count"]

    assert all("R2" in model and "parameters" in model for model in r["model_comparison"].values())
    assert r["residual_diagnostics"]["n"] == s["control"]
    assert len(r["step_tests"]["tests"]) == 2
    assert len(r["fault_campaign"]["scenarios"]) == 4
    assert len(r["demo_criteria"]) == 5
