from pathlib import Path

from ronx.dashboard import write_dashboard


def test_dashboard_embeds_data_and_exposes_main_sections(tmp_path: Path):
    destination = tmp_path / "dashboard.html"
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
    assert "0.98013" in html
    assert "prefers-reduced-motion:reduce" in html
    assert "Mode sombre" in html
