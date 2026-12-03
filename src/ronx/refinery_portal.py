"""Build the single-page four-unit refinery intelligence interface."""
from __future__ import annotations

import base64
import gzip
import json
import os
from pathlib import Path
from urllib.parse import quote

_TEMPLATE = Path(__file__).with_name("templates") / "refinery_portal.html"
_REPO_ROOT = Path(__file__).resolve().parents[2]
_RESULTS_ROOT = _REPO_ROOT / "resultats"
_DATA_ROOT = Path(__file__).with_name("data")
_EXAMPLE_DATA = _DATA_ROOT / "refinery_examples_seed0.json.gz"
_C4_CAMPAIGN = _DATA_ROOT / "c4_campaign_100_119.json"


def _teacher_asset(result_path: str, fallback_name: str) -> Path:
    """Prefer the teacher's original resultats folder, then bundled reference assets."""
    original = _RESULTS_ROOT / result_path
    return original if original.is_file() else _DATA_ROOT / fallback_name


_TEACHER_CAMPAIGN = _teacher_asset(
    "campagne/campagne.json", "teacher_campaign_100_119.compact.json.gz.b64"
)
_TEACHER_4PLOTS = {
    "nox": _teacher_asset("graine_0/figures/nox_4plot.png", "teacher_4plot_nox.png"),
    "ron": _teacher_asset("graine_0/figures/ron_4plot.png", "teacher_4plot_ron.png"),
    "sulfur": _teacher_asset("graine_0/figures/sru_4plot.png", "teacher_4plot_sulfur.png"),
    "c4": _teacher_asset("graine_0/figures/c4_4plot.png", "teacher_4plot_c4.png"),
}


def _load_teacher_campaign(path: Path) -> dict:
    """Load the teacher's campaign JSON or its bundled gzip/base64 text copy."""
    path = Path(path)
    if path.suffix == ".b64":
        encoded = path.read_text(encoding="ascii").strip()
        compressed = base64.b64decode(encoded, validate=True)
        payload = gzip.decompress(compressed).decode("utf-8")
        campaign = json.loads(payload)
    else:
        campaign = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(campaign, dict):
        raise ValueError(f"Invalid teacher campaign payload: {path}")
    return campaign


def build_refinery_portal(output: Path, ron_dashboard: Path) -> bool:
    """Generate one integrated HTML application with embedded RON-X and reference results."""
    output = Path(output).resolve()
    ron_dashboard = Path(ron_dashboard).resolve()
    if not _TEMPLATE.is_file():
        raise FileNotFoundError(f"Refinery portal template not found: {_TEMPLATE}")
    if not _EXAMPLE_DATA.is_file():
        raise FileNotFoundError(f"Reference metrics not found: {_EXAMPLE_DATA}")

    ron_available = ron_dashboard.is_file()
    ron_html = ron_dashboard.read_text(encoding="utf-8") if ron_available else ""
    relative = os.path.relpath(ron_dashboard, start=output.parent).replace(os.sep, "/")
    with gzip.open(_EXAMPLE_DATA, "rt", encoding="utf-8") as stream:
        examples = json.load(stream)

    c4_campaign = None
    if _C4_CAMPAIGN.is_file():
        c4_campaign = json.loads(_C4_CAMPAIGN.read_text(encoding="utf-8"))

    teacher_4plots = {}
    for unit, image_path in _TEACHER_4PLOTS.items():
        # Only the original, lossless teacher PNG is accepted for the control-block 4-plot.
        if image_path.is_file():
            encoded_image = base64.b64encode(image_path.read_bytes()).decode("ascii")
            teacher_4plots[unit] = "data:image/png;base64," + encoded_image

    teacher_campaign = None
    if _TEACHER_CAMPAIGN.is_file():
        teacher_campaign = _load_teacher_campaign(_TEACHER_CAMPAIGN)

    payload = json.dumps(
        {
            "ronDashboardAvailable": ron_available,
            "ronDashboardUrl": quote(relative, safe="/._-"),
            "ronDashboardHtml": ron_html,
            "refineryExamples": examples,
            "c4Campaign": c4_campaign,
            "teacher4Plots": teacher_4plots,
            "teacherCampaign": teacher_campaign,
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).replace("</", "<\\/")
    page = _TEMPLATE.read_text(encoding="utf-8").replace("__PORTAL_DATA__", payload)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")
    return ron_available
