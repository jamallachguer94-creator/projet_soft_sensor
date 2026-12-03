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
    parser.add_argument(
        "--with-model-zoo",
        action="store_true",
        help="Ajouter le benchmark partagé de 7 modèles sur le bloc contrôle final",
    )
    args = parser.parse_args()
    result = run_experiment(
        args.seed,
        args.output,
        make_dashboard=not args.no_dashboard,
        include_model_zoo=args.with_model_zoo,
    )
    print("\n=== RON-X ===")
    print("Modèle choisi :", result["selected_model"])
    print("CSO retenu sur validation :", result["cso_selected"])
    print("RMSE contrôle :", round(result["control_metrics"]["RMSE"], 4))
    print("MAE contrôle :", round(result["control_metrics"]["MAE"], 4))
    nominal = result["interval_calibration"]["alpha"]
    truth_coverage = result["interval_control_coverage"]
    analyzer_coverage = result["interval_control_coverage_analyzer"]
    print("Couverture nominale visée :", f"{(1.0 - nominal):.1%}")
    print("Couverture vs vérité simulée (diagnostic offline) :", f"{truth_coverage:.1%}")
    print("Couverture vs analyseur nettoyé (cible de calibration) :", f"{analyzer_coverage:.1%}")
    print("Largeur moyenne — par régime :", f"{result['interval_diagnostics']['regime_conditioned']['mean_width']:.4f}")
    print("Largeur moyenne — quantile global :", f"{result['interval_diagnostics']['global']['mean_width']:.4f}")
    print("Sorties :", args.output.resolve())


if __name__ == "__main__":
    main()
