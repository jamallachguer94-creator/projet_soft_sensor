"""Build the unified refinery portal after running the RON-X experiment."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ronx.refinery_portal import build_refinery_portal  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ron-dashboard", type=Path,
        default=ROOT / "results" / "ronx" / "dashboard_ronx.html")
    parser.add_argument("--output", type=Path,
        default=ROOT / "results" / "refinery_intelligence" / "index.html")
    args = parser.parse_args()
    available = build_refinery_portal(args.output, args.ron_dashboard)
    print("Refinery Intelligence:", args.output.resolve())
    print("RON-X:", "embedded" if available else "not generated yet")
    print("NOx / SRU / C4: teacher-example reference dashboards, seed 0.")
    print("Important: SRU reference currently fails the nominal false-alarm criterion.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
