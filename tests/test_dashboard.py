from pathlib import Path

from ronx.dashboard import write_dashboard


def test_dashboard_embeds_data_and_exposes_main_sections(tmp_path: Path):
    destination = tmp_path / "dashboard.html"
    write_dashboard(destination, {"seed": 107094}, [{"index": 0, "ron_estimate": 98.1}])

    html = destination.read_text(encoding="utf-8")
    assert "__RONX_DATA__" not in html
    assert "Powerforming Intelligence" in html
    for page in ("overview", "process", "prediction", "catalyst",
                 "models", "guardian", "uncertainty", "quality", "exports"):
        assert f"page-{page}" in html
    assert '"seed":107094' in html
    assert "cdnjs.cloudflare.com" not in html
    assert 'class="guide-card"' in html
    assert 'class="process-story card"' in html
    assert 'data-page="guardian"' in html
    assert "LE VOYAGE DU RON" in html
    assert "prefers-reduced-motion:reduce" in html
    assert "Je transforme les informations de l'usine" in html
