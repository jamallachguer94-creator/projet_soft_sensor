"""Run the NOx / SRU / C4 experiments (and the RON campaign) and write compact JSON results.

    python scripts/run_units.py                 # main seed + seeds 100-119
    python scripts/run_units.py --seed 123456   # another main seed
"""
from __future__ import annotations

import os

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import argparse
import json
import platform
import sys
import tempfile
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import sklearn  # noqa: E402

from refinery_intelligence.units import SPECS, run_unit  # noqa: E402


def _unit_job(job):
    unit, seed, detail = job
    result = run_unit(unit, seed, detail=detail)
    print(f"{unit} seed {seed}: {result['runtime_seconds']:.0f} s", flush=True)
    return result


def _ron_job(seed):
    from ronx.experiment import run_experiment

    with tempfile.TemporaryDirectory() as folder, warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = run_experiment(seed, folder, make_dashboard=False)
    faults = r["fault_campaign"]
    print(f"ron seed {seed} done", flush=True)
    return {
        "seed": seed, "selected": r["selected_model"], "control": r["control_metrics"],
        "reference": r["best_reference_model"],
        "reference_control": r["best_reference_control_metrics"],
        "models": r["model_comparison"], "coverage": r["interval_control_coverage"],
        "faults_detected": int(sum(bool(s["detected"]) for s in faults["scenarios"])),
        "nominal_false_alarms": faults["nominal_false_alarms"],
        "convergence_warnings": sum("Convergence" in w.category.__name__ for w in caught),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=107094, help="graine principale (numéro d'étudiant)")
    parser.add_argument("--campaign-start", type=int, default=100)
    parser.add_argument("--campaign-size", type=int, default=20)
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2)))
    parser.add_argument("--output", type=Path, default=ROOT / "experiments")
    parser.add_argument("--skip-ron", action="store_true")
    parser.add_argument("--main-only", action="store_true",
                        help="recalcule seulement la graine principale (units_main.json)")
    args = parser.parse_args()
    seeds = [] if args.main_only else list(range(args.campaign_start, args.campaign_start + args.campaign_size))
    args.output.mkdir(parents=True, exist_ok=True)

    environment = {"python": platform.python_version(), "numpy": np.__version__,
                   "scikit_learn": sklearn.__version__, "simulated": True}
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        main_runs = list(pool.map(_unit_job, [(u, args.seed, True) for u in SPECS]))
        campaign = list(pool.map(_unit_job, [(u, s, False) for s in seeds for u in SPECS]))
        ron = [] if args.skip_ron or not seeds else list(pool.map(_ron_job, seeds))

    def write(name, payload):
        (args.output / name).write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
            encoding="utf-8")

    write("units_main.json", {"environment": environment, "seed": args.seed,
                              "units": {r["unit"]: r for r in main_runs}})
    for run in campaign:
        for target in run["targets"].values():
            target["faults"].pop("calibration", None)
    if campaign:
        write("units_campaign.json", {"environment": environment, "seeds": seeds, "runs": campaign})
    if ron:
        write("ron_campaign.json", {"environment": environment, "seeds": seeds, "runs": ron})
    print("Written to", args.output)


if __name__ == "__main__":
    main()
