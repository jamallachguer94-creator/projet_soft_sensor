"""Build the single-page four-unit refinery intelligence interface."""
from __future__ import annotations

import gzip
import json
import os
from pathlib import Path
from urllib.parse import quote

_TEMPLATE = Path(__file__).with_name("templates") / "refinery_portal.html"
_EXAMPLE_DATA = Path(__file__).with_name("data") / "refinery_examples_seed0.json.gz"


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

    payload = json.dumps(
        {
            "ronDashboardAvailable": ron_available,
            "ronDashboardUrl": quote(relative, safe="/._-"),
            "ronDashboardHtml": ron_html,
            "refineryExamples": examples,
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).replace("</", "<\\/")
    page = _TEMPLATE.read_text(encoding="utf-8").replace("__PORTAL_DATA__", payload)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")
    return ron_available
