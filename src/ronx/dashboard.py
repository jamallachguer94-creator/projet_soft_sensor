"""Build the self-contained RON-X web interface from one experiment export."""
from __future__ import annotations

import json
from pathlib import Path

_TEMPLATE = Path(__file__).with_name("templates") / "dashboard.html"


def _load_confirmation_summary() -> dict | None:
    """Load the archived 20-seed confirmation summary when available."""
    summary_path = (
        Path(__file__).resolve().parents[2]
        / "benchmarks"
        / "confirmation_500_519_summary.json"
    )
    if not summary_path.is_file():
        return None
    try:
        return json.loads(summary_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def write_dashboard(path: Path, results: dict, sequence: list[dict]) -> None:
    """Generate an offline multi-section dashboard with no external runtime dependencies."""
    if not _TEMPLATE.is_file():
        raise FileNotFoundError(f"Dashboard template not found: {_TEMPLATE}")
    payload = json.dumps(
        {
            "results": results,
            "sequence": sequence,
            "confirmation": _load_confirmation_summary(),
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).replace("</", "<\\/")
    html = _TEMPLATE.read_text(encoding="utf-8").replace("__RONX_DATA__", payload)
    path.write_text(html, encoding="utf-8")
