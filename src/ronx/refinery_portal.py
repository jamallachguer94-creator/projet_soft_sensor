"""Build the single-page four-unit refinery intelligence interface."""
from __future__ import annotations

import base64
import gzip
import json
import os
from pathlib import Path
from urllib.parse import quote

_TEMPLATE = Path(__file__).with_name("templates") / "refinery_portal.html"
_EXAMPLE_DATA = Path(__file__).with_name("data") / "refinery_examples_seed0.json.gz"
_C4_CAMPAIGN = Path(__file__).with_name("data") / "c4_campaign_100_119.json"
_C4_4PLOT_B64 = Path(__file__).with_name("data") / "c4_4plot_reference.webp.b64"
_TEACHER_4PLOTS = {
    "nox": Path(__file__).with_name("data") / "teacher_4plots" / "teacher_4plot_nox.webp",
    "c4": Path(__file__).with_name("data") / "teacher_4plots" / "teacher_4plot_c4.webp",
    "sulfur": Path(__file__).with_name("data") / "teacher_4plots" / "teacher_4plot_sulfur.webp",
}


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

    c4_plot_data_uri = None
    if _C4_4PLOT_B64.is_file():
        encoded_plot = "".join(_C4_4PLOT_B64.read_text(encoding="ascii").split())
        # The compressed image is the teacher's original C4 control-block 4-plot.
        base64.b64decode(encoded_plot, validate=True)
        c4_plot_data_uri = "data:image/webp;base64," + encoded_plot

    teacher_4plots = {}
    for unit, image_path in _TEACHER_4PLOTS.items():
        if image_path.is_file():
            encoded_image = base64.b64encode(image_path.read_bytes()).decode("ascii")
            teacher_4plots[unit] = "data:image/webp;base64," + encoded_image

    payload = json.dumps(
        {
            "ronDashboardAvailable": ron_available,
            "ronDashboardUrl": quote(relative, safe="/._-"),
            "ronDashboardHtml": ron_html,
            "refineryExamples": examples,
            "c4Campaign": c4_campaign,
            "c4DiagnosticPlot": c4_plot_data_uri,
            "teacher4Plots": teacher_4plots,
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).replace("</", "<\\/")
    page = _TEMPLATE.read_text(encoding="utf-8").replace("__PORTAL_DATA__", payload)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")
    return ron_available
