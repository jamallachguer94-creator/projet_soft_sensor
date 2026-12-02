"""Build the self-contained RON-X web interface from one experiment export."""
from __future__ import annotations
import json
from pathlib import Path

_TEMPLATE = Path(__file__).with_name("templates") / "dashboard.html"


def write_dashboard(path: Path, results: dict, sequence: list[dict]) -> None:
    """Generate an offline, multi-section dashboard with no external dependencies."""
    if not _TEMPLATE.is_file():
        raise FileNotFoundError(f"Dashboard template not found: {_TEMPLATE}")
    payload = json.dumps(
        {"results": results, "sequence": sequence},
        ensure_ascii=False, separators=(",", ":"), allow_nan=False,
    ).replace("</", "<\\/")
    html = _TEMPLATE.read_text(encoding="utf-8").replace("__RONX_DATA__", payload)
    path.write_text(html, encoding="utf-8")
