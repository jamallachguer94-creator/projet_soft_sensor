"""Run a paired multi-seed benchmark. Freeze the method before confirmation."""
from __future__ import annotations
import argparse, csv, json, sys
from pathlib import Path
import numpy as np
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from ronx.config import DEVELOPMENT_SEEDS, CONFIRMATION_SEEDS
from ronx.experiment import run_experiment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=("development", "confirmation"), required=True)
    parser.add_argument("--output", type=Path, default=Path("benchmarks"))
    parser.add_argument("--seeds", type=int, nargs="*")
    args = parser.parse_args()
    seeds = args.seeds or list(DEVELOPMENT_SEEDS if args.kind == "development" else CONFIRMATION_SEEDS)
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for seed in seeds:
        r = run_experiment(seed, output_dir=None, make_dashboard=False)
        base, selected = r["best_reference_control_metrics"]["RMSE"], r["control_metrics"]["RMSE"]
        rows.append({"seed": seed, "cso_selected": r["cso_selected"],
            "best_reference": r["best_reference_model"], "rmse_reference": base,
            "rmse_selected": selected, "mae_reference": r["best_reference_control_metrics"]["MAE"],
            "mae_selected": r["control_metrics"]["MAE"], "coverage": r["interval_control_coverage"],
            "gain_rmse_pct": 100 * (base-selected) / base})
        with (args.output / f"{args.kind}_per_seed.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
        print(f"seed={seed} CSO={r['cso_selected']} RMSE ref={base:.4f} selected={selected:.4f} coverage={r['interval_control_coverage']:.3f}", flush=True)
    gains = np.asarray([v["gain_rmse_pct"] for v in rows], float)
    diffs = np.asarray([v["rmse_reference"]-v["rmse_selected"] for v in rows], float)
    rng = np.random.default_rng(20261202)
    boot = np.asarray([np.mean(rng.choice(gains, len(gains), replace=True)) for _ in range(5000)])
    summary = {"kind": args.kind, "seeds": [int(s) for s in seeds], "n": len(rows),
        "cso_selected_count": int(sum(bool(v["cso_selected"]) for v in rows)),
        "mean_rmse_reference": float(np.mean([v["rmse_reference"] for v in rows])),
        "mean_rmse_selected": float(np.mean([v["rmse_selected"] for v in rows])),
        "mean_mae_reference": float(np.mean([v["mae_reference"] for v in rows])),
        "mean_mae_selected": float(np.mean([v["mae_selected"] for v in rows])),
        "mean_interval_coverage": float(np.mean([v["coverage"] for v in rows])),
        "mean_rmse_gain_percent": float(np.mean(gains)),
        "bootstrap_95_percentile_ci_gain_percent": [float(np.quantile(boot,.025)), float(np.quantile(boot,.975))],
        "wilcoxon_one_sided_pvalue": float(wilcoxon(diffs, alternative="greater").pvalue) if len(rows)>1 and np.any(diffs!=0) else None,
        "per_seed": rows, "warning": "Simulation only. Do not tune the method using confirmation results."}
    (args.output / f"{args.kind}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k:v for k,v in summary.items() if k!="per_seed"}, indent=2))


if __name__ == "__main__":
    main()
