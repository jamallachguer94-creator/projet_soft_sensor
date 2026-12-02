from ronx.experiment import run_experiment


def test_end_to_end_returns_metrics_and_keeps_split_sizes():
    r=run_experiment(12345,output_dir=None,make_dashboard=False)
    s=r["split"]
    assert s["train"]+s["validation"]+s["control"]>0
    assert s["validation_early_stop"]+s["validation_model_selection"]+s["validation_interval_calibration"]==s["validation"]
    assert r["control_metrics"]["n"]==s["control"]
    assert 0<=r["interval_control_coverage"]<=1
