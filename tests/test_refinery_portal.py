from pathlib import Path

from ronx.refinery_portal import build_refinery_portal


def test_portal_embeds_four_unit_reference_dashboards_and_ron(tmp_path: Path):
    destination = tmp_path / "refinery" / "index.html"
    ron_dashboard = tmp_path / "ronx" / "dashboard_ronx.html"
    ron_dashboard.parent.mkdir(parents=True)
    ron_dashboard.write_text("<html><body>RON-X dashboard</body></html>", encoding="utf-8")

    assert build_refinery_portal(destination, ron_dashboard) is True
    html = destination.read_text(encoding="utf-8")

    assert "__PORTAL_DATA__" not in html
    assert '"ronDashboardAvailable":true' in html
    assert "RON-X dashboard" in html
    assert '"seed":0' in html
    assert '"nox":' in html
    assert '"sru":' in html
    assert '"c4":' in html
    assert 'frame.srcdoc=PORTAL.ronDashboardHtml' in html
    assert 'contentWindow.navigate(page)' in html
    assert 'oldTheme.remove()' in html
    assert 'body.ron-mode{overflow:hidden}' in html
    assert "Fausses alarmes" in html
    assert "686 fausses alarmes nominales" in html
    assert "IBM Plex Sans" in html
    assert 'data-view="ron"' in html
    assert 'data-view="nox"' in html
    assert 'data-view="sulfur"' in html
    assert 'data-view="c4"' in html
    assert "À AMÉLIORER · 686 FAUSSES ALARMES" in html
    assert "Séquence : dérive ? variance qui change ?" in html
    assert "Retard 1 : mémoire du résidu ?" in html
    assert "Histogramme : centré ? en cloche ?" in html
    assert "Probabilité normale : droite ?" in html
    assert "function residualQQSvg" in html
    assert "φee · autocorrélation résidu" not in html
    assert html.count('id="themeBtn"') == 1
    assert 'id="noxSubnav" data-unit-subnav="nox"' in html
    assert 'id="sulfurSubnav" data-unit-subnav="sulfur"' in html
    assert 'id="c4Subnav" data-unit-subnav="c4"' in html
    assert "function buildUnitSubnav(key)" in html
    assert "data-unit-tab" in html
    assert "dash-tabs" not in html
    assert "function unitPageSection(key,panel,content,active=false)" in html
    assert "function unitGuideCard(key,panel)" in html
    assert "function buildUnitOverview(key,d,info,m,passed,total)" in html
    assert "unit-process-story" in html
    assert "unit-hero" in html
    assert "unitSamplePanel(key,d,info)" in html
    assert "drawUnitSample(key,index)" in html
    assert "unitPageSection(key," in html
    assert "quality:{eyebrow:" in html
    assert "exports:{eyebrow:" in html


def test_portal_handles_missing_ron_dashboard_without_losing_other_units(tmp_path: Path):
    destination = tmp_path / "refinery" / "index.html"
    missing_dashboard = tmp_path / "ronx" / "dashboard_ronx.html"

    assert build_refinery_portal(destination, missing_dashboard) is False
    html = destination.read_text(encoding="utf-8")

    assert '"ronDashboardAvailable":false' in html
    assert '"nox":' in html
    assert '"sru":' in html
    assert '"c4":' in html
    assert "Le Dashboard RON-X n’a pas encore été généré." in html
