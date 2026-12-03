import base64
from pathlib import Path

import ronx.dashboard as dashboard_module
from ronx.dashboard import write_dashboard


def test_dashboard_embeds_data_and_exposes_main_sections(tmp_path: Path, monkeypatch):
    destination = tmp_path / "dashboard.html"
    diagnostic = tmp_path / "diagnostic_4plot.png"
    teacher_plot = tmp_path / "teacher_4plot_ron.png"
    teacher_plot.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a1WQAAAAASUVORK5CYII="))
    monkeypatch.setattr(dashboard_module, "_TEACHER_RON_4PLOT", teacher_plot)
    diagnostic.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a1WQAAAAASUVORK5CYII="))
    write_dashboard(destination, {"seed": 107094}, [{"index": 0, "ron_estimate": 98.1}])

    html = destination.read_text(encoding="utf-8")
    assert "__RONX_DATA__" not in html
    assert "Powerforming Intelligence" in html
    for page in (
        "overview", "process", "prediction", "catalyst", "models", "guardian",
        "diagnostics", "supervision", "campaign", "uncertainty", "quality", "exports",
    ):
        assert f"page-{page}" in html
        assert f'data-page="{page}"' in html
    assert '"seed":107094' in html
    assert "cdnjs.cloudflare.com" not in html
    assert "IBM Plex Sans" in html
    assert "IBM Plex Mono" in html
    assert "modelComparisonChart" in html
    assert "MLP locaux + agrégation floue" in html
    assert "diagnostic_4plot.png" in html
    assert "4-plot original du professeur · RON" in html
    assert "data:image/png;base64," in html
    assert "__TEACHER_RON_4PLOT_PANEL__" not in html
    assert "function bindRonChartTooltip(canvasId,tipId)" in html
    assert "function plot(id,series,marker,showState=false)" in html
    assert "const values=const values=" not in html
    assert "function stopRonReplay()" in html
    assert "STATUT GUARDIAN" in html
    assert "Recommencer" in html
    assert "ron_truth" in html
    assert 'src="data:image/png;base64,' in html
    assert 'data-source="diagnostic_4plot.png"' in html
    assert "0.98013" in html
    assert "prefers-reduced-motion:reduce" in html
    assert "Mode sombre" in html
