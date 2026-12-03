"""NOx / SRU / C4 experiments: protocol, no leakage, reproducibility."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

from refinery_intelligence import units

ROOT = Path(__file__).resolve().parents[1]


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("unit", ["nox", "sru", "c4"])
def test_blocks_are_chronological_and_disjoint(unit):
    prepared = units.prepare(unit, 100)
    delta = units.SPECS[unit]["delta"]
    for block in prepared["targets"].values():
        train, validation, control = block["train"], block["validation"], block["control"]
        # a label at k+delta must not cross into the next block
        assert train.max() + delta < prepared["train_end"] <= validation.min()
        assert validation.max() + delta < prepared["val_end"] <= control.min()
    for frame in prepared["features"].values():
        assert not any("vrai" in name for name in frame.columns)


def test_cleaning_scale_is_learned_on_the_train_block_only():
    data = units.simulateurs.PROCEDES["nox"].generer(graine=100)
    end = int(0.45 * len(data.X))
    changed = data.X.copy()
    changed.iloc[end:] = changed.iloc[end:] * 3.0
    first = units.clean_frame(data.X, end).iloc[: end - 50]
    second = units.clean_frame(changed, end).iloc[: end - 50]
    np.testing.assert_allclose(first.to_numpy(float), second.to_numpy(float), equal_nan=True)


def test_control_truth_does_not_influence_selection_and_runs_are_reproducible(monkeypatch):
    first = units.run_unit("c4", 101)["targets"]["C4"]
    original = units.prepare

    def corrupted(unit, seed):
        prepared = original(unit, seed)
        block = prepared["targets"]["C4"]
        block["truth"] = block["truth"] + 100.0
        return prepared

    monkeypatch.setattr(units, "prepare", corrupted)
    second = units.run_unit("c4", 101)["targets"]["C4"]
    assert second["selected"] == first["selected"]
    assert second["monitor"] == first["monitor"]
    assert second["faults"]["calibration"] == first["faults"]["calibration"]
    for name, model in first["models"].items():
        assert second["models"][name]["validation_rmse"] == model["validation_rmse"]
        assert second["models"][name]["RMSE"] != model["RMSE"]


def test_committed_main_results_can_be_recomputed():
    saved = json.loads((ROOT / "experiments" / "units_main.json").read_text(encoding="utf-8"))
    fresh = units.run_unit("nox", saved["seed"])["targets"]["NOx"]
    stored = saved["units"]["nox"]["targets"]["NOx"]
    assert fresh["selected"] == stored["selected"]
    assert fresh["sample_ids_sha256"] == stored["sample_ids_sha256"]
    # linear models are exact; iterative ones may differ slightly between library builds
    for name in ("Linéaire (moindres carrés)", "Ridge"):
        assert fresh["models"][name]["RMSE"] == pytest.approx(stored["models"][name]["RMSE"], rel=1e-6)


def test_dataset_files_are_reproducible_and_label_the_truth(tmp_path: Path):
    datasets = _script("make_datasets")
    first = json.loads(datasets.write_datasets([100], tmp_path / "a", ["c4"]).read_text(encoding="utf-8"))
    second = json.loads(datasets.write_datasets([100], tmp_path / "b", ["c4"]).read_text(encoding="utf-8"))
    assert first["fichiers"][0]["sha256"] == second["fichiers"][0]["sha256"]
    assert first["fichiers"][0]["simule"] is True
    truth = [c for c in first["fichiers"][0]["colonnes"] if c.startswith("y_vrai_")]
    assert truth and all(c.endswith(datasets.TRUTH_SUFFIX) for c in truth)


def test_tp_functions_pass_the_course_self_check():
    import subprocess
    import sys

    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                          "test_autocorrection.py"], cwd=ROOT / "tp", capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-2000:]
