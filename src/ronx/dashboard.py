"""Build the self-contained RON-X web interface from one experiment export."""
from __future__ import annotations

import base64
import json
from pathlib import Path

_TEMPLATE = Path(__file__).with_name("templates") / "dashboard.html"
_REPO_ROOT = Path(__file__).resolve().parents[2]
_TEACHER_RON_4PLOT = (
    _REPO_ROOT / "resultats" / "graine_0" / "figures" / "ron_4plot.png"
)
if not _TEACHER_RON_4PLOT.is_file():
    _TEACHER_RON_4PLOT = (
        Path(__file__).with_name("data") / "teacher_4plots" / "teacher_4plot_ron.png"
    )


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
    # The unified portal embeds this HTML in srcdoc. Inline the PNG so its
    # relative path does not resolve against the portal's directory.
    diagnostic_path = Path(path).with_name("diagnostic_4plot.png")
    if diagnostic_path.is_file():
        encoded_image = base64.b64encode(diagnostic_path.read_bytes()).decode("ascii")
        html = html.replace(
            'src="diagnostic_4plot.png"',
            'src="data:image/png;base64,' + encoded_image + '" data-source="diagnostic_4plot.png"',
        )
    if _TEACHER_RON_4PLOT.is_file():
        encoded = base64.b64encode(_TEACHER_RON_4PLOT.read_bytes()).decode("ascii")
        teacher_panel = (
            '<div class="panneau"><div class="title"><h2>4-plot original du professeur · RON</h2>'
            '<small>Référence pédagogique · contrôle · graine 0</small></div>'
            '<img class="diagnostic-image" src="data:image/png;base64,' + encoded
            + '" alt="4-plot original du professeur pour le capteur RON">'
            '<p class="section-note">PNG original de resultats/graine_0/figures/ron_4plot.png, intégré sans conversion ni recompression.</p></div>'
        )
    else:
        teacher_panel = (
            '<div class="panneau"><h2>4-plot original du professeur · RON</h2>'
            '<p class="note">PNG original absent : ajoute teacher_4plot_ron.png dans src/ronx/data/teacher_4plots/.</p></div>'
        )
    html = html.replace("__TEACHER_RON_4PLOT_PANEL__", teacher_panel)
    path.write_text(html, encoding="utf-8")
