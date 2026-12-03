"""Write the simulated datasets of the four units to CSV, with a manifest.

    python scripts/make_datasets.py                  # seed 107094
    python scripts/make_datasets.py --seed 100 101   # several seeds

The files are not committed: the same seed and the same simulator give the same data
(SHA-256 in manifest.json). Columns prefixed ``y_vrai_`` are the simulator truth: they are
for evaluation only and must never be used as model inputs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tp"))
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import simulateurs  # noqa: E402

TRUTH_SUFFIX = "__EVALUATION_SEULEMENT"


def dataset_frame(unit: str, seed: int) -> tuple[pd.DataFrame, float]:
    data = simulateurs.PROCEDES[unit].generer(graine=seed)
    parts = [
        pd.DataFrame({"echantillon": np.arange(len(data.X)),
                      "temps_h": np.arange(len(data.X)) * data.Ts_min / 60.0}),
        data.X.reset_index(drop=True),
        data.y_mesure.reset_index(drop=True).add_prefix("y_mesure_"),
        data.y_vrai.reset_index(drop=True).add_prefix("y_vrai_").add_suffix(TRUTH_SUFFIX),
    ]
    return pd.concat(parts, axis=1), float(data.Ts_min)


def write_datasets(seeds: list[int], output: Path, units: list[str] | None = None) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    files = []
    for seed in seeds:
        for unit in units or list(simulateurs.PROCEDES):
            frame, period = dataset_frame(unit, seed)
            path = output / f"{unit}_graine{seed}.csv"
            frame.to_csv(path, index=False, float_format="%.10g", lineterminator="\n")
            files.append({
                "fichier": path.name, "unite": unit, "graine": seed, "simule": True,
                "echantillons": int(len(frame)), "periode_min": period,
                "colonnes": list(frame.columns),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            })
    manifest = output / "manifest.json"
    manifest.write_text(json.dumps({
        "provenance": "tp/simulateurs.py (simulateur du cours) : données entièrement simulées",
        "numpy": np.__version__, "pandas": pd.__version__,
        "regle": "les colonnes y_vrai_* servent uniquement à l'évaluation",
        "fichiers": files,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, nargs="+", default=[107094])
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "datasets")
    args = parser.parse_args()
    print("Manifest:", write_datasets(args.seed, args.output))


if __name__ == "__main__":
    main()
