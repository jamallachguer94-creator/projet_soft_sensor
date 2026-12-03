"""Build the self-contained RON-X web interface from one experiment export."""
from __future__ import annotations

import base64
import json
from pathlib import Path

from .refinery_portal import chart_assets, skin_style

_TEMPLATE = Path(__file__).with_name("templates") / "dashboard.html"
_REPO_ROOT = Path(__file__).resolve().parents[2]
_RON_CAMPAIGN = _REPO_ROOT / "experiments" / "ron_campaign.json"


def _load_ron_campaign() -> dict | None:
    """Our own 20-seed RON campaign (scripts/run_units.py), when it has been computed."""
    if not _RON_CAMPAIGN.is_file():
        return None
    return json.loads(_RON_CAMPAIGN.read_text(encoding="utf-8"))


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
            "campaign": _load_ron_campaign(),
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).replace("</", "<\\/")
    script, style = chart_assets()
    html = (_TEMPLATE.read_text(encoding="utf-8")
            .replace("__CHARTS_CSS__", style)
            .replace("</style>", skin_style() + "</style>", 1)
            .replace("__CHARTS_JS__", script)
            .replace("__RONX_DATA__", payload))
    # The unified portal embeds this HTML in srcdoc. Inline the PNG so its
    # relative path does not resolve against the portal's directory.
    diagnostic_path = Path(path).with_name("diagnostic_4plot.png")
    if diagnostic_path.is_file():
        encoded_image = base64.b64encode(diagnostic_path.read_bytes()).decode("ascii")
        html = html.replace(
            'src="diagnostic_4plot.png"',
            'src="data:image/png;base64,' + encoded_image + '" data-source="diagnostic_4plot.png"',
        )
    path.write_text(html, encoding="utf-8")
