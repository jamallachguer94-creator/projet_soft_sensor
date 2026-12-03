import json

import pytest

from refinery_intelligence.registry import record_experiment


def test_registry_records_dataset_and_artifact_fingerprints(tmp_path):
    dataset = tmp_path / "training.csv"
    dataset.write_text("x,y\n1,2\n", encoding="utf-8")
    artifact = tmp_path / "model.bin"
    artifact.write_bytes(b"example-weights")

    first = record_experiment(
        tmp_path / "runs",
        unit="ron",
        dataset_path=dataset,
        config={"model": "linear", "split": "70/15/15"},
        metrics={"RMSE": 0.12},
        seed=42,
        artifact_paths=[artifact],
    )
    saved = json.loads(first["manifest_path"].read_text(encoding="utf-8"))
    assert saved["dataset"]["sha256"] == first["manifest"]["dataset"]["sha256"]
    assert saved["artifacts"][0]["sha256"] == first["manifest"]["artifacts"][0]["sha256"]
    assert saved["seed"] == 42

    second = record_experiment(
        tmp_path / "runs",
        unit="ron",
        dataset_path=dataset,
        config={"model": "linear"},
        metrics={"RMSE": 0.12},
    )
    assert second["run_id"] != first["run_id"]


def test_registry_rejects_unsafe_unit_slug_and_nonfinite_metrics(tmp_path):
    dataset = tmp_path / "data.csv"
    dataset.write_text("x\n1\n", encoding="utf-8")
    with pytest.raises(ValueError):
        record_experiment(
            tmp_path / "runs",
            unit="../ron",
            dataset_path=dataset,
            config={},
            metrics={},
        )
    with pytest.raises(ValueError):
        record_experiment(
            tmp_path / "runs",
            unit="ron",
            dataset_path=dataset,
            config={},
            metrics={"RMSE": float("nan")},
        )
