"""Build the single-page four-unit refinery intelligence interface.

NOx, SRU and C4 pages are drawn from the results of ``scripts/run_units.py`` (our own
experiments on the course simulators). Nothing is copied from pre-computed example results.
"""
from __future__ import annotations

import json
from pathlib import Path

_TEMPLATES = Path(__file__).with_name("templates")
_TEMPLATE = _TEMPLATES / "refinery_portal.html"
_REPO_ROOT = Path(__file__).resolve().parents[2]
EXPERIMENTS = _REPO_ROOT / "experiments"


def chart_assets() -> tuple[str, str]:
    """Shared chart script and style sheet (portal and RON-X dashboard)."""
    return ((_TEMPLATES / "charts.js").read_text(encoding="utf-8"),
            (_TEMPLATES / "charts.css").read_text(encoding="utf-8"))


def skin_style() -> str:
    """Embedded fonts and the common look, applied after each page's own rules."""
    return "".join((_TEMPLATES / name).read_text(encoding="utf-8") for name in ("fonts.css", "skin.css"))


def _load(path: Path):
    if not path.is_file():
        raise FileNotFoundError(f"{path} manquant : lancez d'abord python scripts/run_units.py")
    return json.loads(path.read_text(encoding="utf-8"))


def build_refinery_portal(output: Path, ron_dashboard: Path, experiments: Path | None = None) -> bool:
    """Write one self-contained HTML page. Returns True when the RON-X dashboard is embedded."""
    output, ron_dashboard = Path(output).resolve(), Path(ron_dashboard).resolve()
    experiments = Path(experiments) if experiments else EXPERIMENTS
    ron_available = ron_dashboard.is_file()
    ron_campaign = experiments / "ron_campaign.json"
    ron_results = ron_dashboard.with_name("resultats_ronx.json")
    ron_supervision = None
    if ron_results.is_file():
        faults = json.loads(ron_results.read_text(encoding="utf-8")).get("fault_campaign")
        if faults:
            ron_supervision = {
                "nominalFalseAlarms": faults["nominal_false_alarms"],
                "detected": sum(bool(item["detected"]) for item in faults["scenarios"]),
                "scenarios": len(faults["scenarios"]),
            }
    payload = json.dumps(
        {
            "ronDashboardAvailable": ron_available,
            "ronDashboardHtml": ron_dashboard.read_text(encoding="utf-8") if ron_available else "",
            "main": _load(experiments / "units_main.json"),
            "campaign": _load(experiments / "units_campaign.json"),
            "ron": _load(ron_campaign) if ron_campaign.is_file() else None,
            "ronSupervision": ron_supervision,
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).replace("</", "<\\/")
    script, style = chart_assets()
    page = (_TEMPLATE.read_text(encoding="utf-8")
            .replace("__CHARTS_CSS__", style)
            .replace("</style>", skin_style() + "</style>", 1)
            .replace("__CHARTS_JS__", script)
            .replace("__PORTAL_DATA__", payload))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")
    return ron_available
