"""Run one reproducible RON-X experiment."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from ronx.experiment import run_experiment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True,
                        help="Votre numéro étudiant utilisé comme graine")
    parser.add_argument("--output", type=Path, default=Path("results/ronx"))
    parser.add_argument("--no-dashboard", action="store_true")
    args = parser.parse_args()
    result = run_experiment(args.seed, args.output, make_dashboard=not args.no_dashboard)
    print("\n=== RON-X ===")
    print("Modèle choisi :", result["selected_model"])
    print("CSO retenu sur validation :", result["cso_selected"])
    print("RMSE contrôle :", round(result["control_metrics"]["RMSE"], 4))
    print("MAE contrôle :", round(result["control_metrics"]["MAE"], 4))
    print("Couverture des intervalles :", round(result["interval_control_coverage"], 3))
    print("Sorties :", args.output.resolve())


if __name__ == "__main__":
    main()
