from pathlib import Path

from ronx.refinery_portal import build_refinery_portal


def test_portal_embeds_four_unit_reference_dashboards_and_ron(tmp_path: Path, monkeypatch):
    destination = tmp_path / "refinery" / "index.html"
    ron_dashboard = tmp_path / "ronx" / "dashboard_ronx.html"
    ron_dashboard.parent.mkdir(parents=True)
    ron_dashboard.write_text("<html><body>RON-X dashboard</body></html>", encoding="utf-8")

    import ronx.refinery_portal as portal_module

    monkeypatch.setattr(portal_module, "_TEACHER_4PLOTS", {})
    monkeypatch.setattr(portal_module, "_TEACHER_CAMPAIGN", tmp_path / "missing-campaign.json")

    assert build_refinery_portal(destination, ron_dashboard) is True
    html = destination.read_text(encoding="utf-8")

    assert "__PORTAL_DATA__" not in html
    assert '"ronDashboardAvailable":true' in html
    assert "RON-X dashboard" in html
    assert '"seed":0' in html
    assert '"nox":' in html
    assert '"sru":' in html
    assert '"c4":' in html
    assert '"c4Campaign":' in html
    assert '"graines":[100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,119]' in html
    assert '"teacher4Plots":{}' in html
    assert '"teacherCampaign":null' in html
    assert "function unitReplaySvg(key,d,index)" in html
    assert "function startUnitReplay(key)" in html
    assert "function showUnitReplayTooltip(key,event,wrap)" in html
    assert 'data-unit-replay-toggle=' in html
    assert 'data-unit-replay-reset=' in html
    assert "function teacherCampaignPanel(key)" in html
    assert "const unitPageOverrides" in html
    assert "Rappel pics H₂S" in html
    assert "686" in html
    assert "campaign-json" in html and "campaign-csv" in html
    assert "Le PNG original est absent" in html
    assert "Object.keys(unitReplayState).forEach(stopUnitReplay)" in html
    assert 'role="tabpanel" aria-labelledby="tab-' in html
    assert 'function teacher4PlotPanel(key,d)' in html
    assert 'c=teacher4PlotPanel(key,d);' in html
    assert 'PORTAL.teacher4Plots?.c4' in html
    assert 'teacher-4plot-image' in html
    assert 'function buildC4UnitView(d,info,m,passed,total)' in html
    assert 'function c4ProcessPanel(d,info)' in html
    assert 'function c4PredictionPanel(d)' in html
    assert 'function c4VariablesPanel(d)' in html
    assert 'function c4ModelsPanel(d)' in html
    assert 'function c4DiagnosticPanel(d)' in html
    assert 'function c4SupervisionPanel(d)' in html
    assert 'function c4FaultsPanel(d)' in html
    assert 'function c4CampaignPanel()' in html
    assert 'function c4ReliabilityPanel(d)' in html
    assert 'function c4QualityPanel(d)' in html
    assert 'function c4ExportsPanel()' in html
    assert 'u67_T_pied' in html
    assert 'MLP NARX (entrées + y publié)' in html
    assert 'NMA VIP-PLS' in html
    assert 'data-kind="campaign-csv"' in html
    assert "graines satisfont tous les critères" in html
    assert "Graines avec alarmes" in html
    assert "Total alarmes nominales" in html
    assert '1 134 échantillons' in html
    assert '800 points' in html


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
    assert "unitReplayPanel(key,d,info)" in html
    assert "Ⅱ Pause" in html
    assert "Rejouer" in html
    assert "Recommencer" in html
    assert "data-unit-replay-tooltip" in html
    assert "function bindUnitReplayPanels(root,key)" in html
    assert "function stopUnitReplay(key)" in html
    assert "Analyseur" in html
    assert "Source publiée" in html
    assert "FO1–FO6" in html
    assert "FG1–FG12" in html
    assert "viewBox=\"0 0 820 310\"" in html
    assert "Schéma du procédé · combustibles vers cheminée" in html
    assert "Les neuf tags C4 du simulateur" in html
    assert "Retour de correction vers AIR_MEA_2" in html
    assert "AIR_MEA_2(k) = clip₀₋₁₂[AIR_MEA_2(k−1) + 0,05 × signal_trim(k−7)]" in html
    assert 'const campaignKey=key==="sulfur"?"sru":key' in html
    assert "Famille 1 · Fuel oil (6 tags)" in html
    assert "Famille 2 · Fuel gas (12 tags)" in html
    assert "AIR_MEA_2" in html
    assert "686" in html

    assert "drawUnitSample(key,index)" in html
    assert "const step=2" in html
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



def test_builder_embeds_original_pngs_and_full_teacher_campaign(tmp_path: Path, monkeypatch):
    import base64
    import json

    import ronx.refinery_portal as portal_module

    destination = tmp_path / "refinery" / "index.html"
    ron_dashboard = tmp_path / "ronx" / "dashboard_ronx.html"
    ron_dashboard.parent.mkdir(parents=True)
    ron_dashboard.write_text("<html>RON-X</html>", encoding="utf-8")

    assets = tmp_path / "teacher-assets"
    assets.mkdir()
    one_pixel_png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
    )
    image_paths = {}
    for unit in ("nox", "ron", "sulfur", "c4"):
        image_path = assets / f"teacher_4plot_{unit}.png"
        image_path.write_bytes(one_pixel_png)
        image_paths[unit] = image_path

    campaign_path = assets / "teacher_campaign_100_119.json"
    campaign_path.write_text(
        json.dumps(
            {
                "graines": [100, 101],
                "synthese": [{"nom": "nox", "valides": 1, "n": 2}],
                "detail": {
                    "nox": {
                        "titre": "NOx test",
                        "Ts_min": 60,
                        "lignes": [
                            {"graine": 100, "valide": True, "retenu": "MLP 18-11-1"},
                            {"graine": 101, "valide": False, "retenu": "MLP 18-11-1"},
                        ],
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    monkeypatch.setattr(portal_module, "_TEACHER_4PLOTS", image_paths)
    monkeypatch.setattr(portal_module, "_TEACHER_CAMPAIGN", campaign_path)

    assert build_refinery_portal(destination, ron_dashboard) is True
    html = destination.read_text(encoding="utf-8")
    encoded = base64.b64encode(one_pixel_png).decode("ascii")

    for unit in ("nox", "ron", "sulfur", "c4"):
        assert f'"{unit}":"data:image/png;base64,{encoded}"' in html

    assert '"teacherCampaign":{"graines":[100,101]' in html
    assert '"nom":"nox","valides":1,"n":2' in html
    assert '"graine":101,"valide":false' in html
    assert "data:image/webp;base64," not in html


def test_other_units_get_the_same_process_explorer_as_ron(tmp_path: Path, monkeypatch):
    import ronx.refinery_portal as portal_module

    destination = tmp_path / "refinery" / "index.html"
    ron_dashboard = tmp_path / "ronx" / "dashboard_ronx.html"
    ron_dashboard.parent.mkdir(parents=True)
    ron_dashboard.write_text("<html>RON-X dashboard</html>", encoding="utf-8")
    monkeypatch.setattr(portal_module, "_TEACHER_4PLOTS", {})
    monkeypatch.setattr(portal_module, "_TEACHER_CAMPAIGN", tmp_path / "missing-campaign.json")

    assert build_refinery_portal(destination, ron_dashboard) is True
    html = destination.read_text(encoding="utf-8")

    assert "function unitProcessMonitor(key,d,info)" in html
    assert "function unitProcessCatalog(key,d,info)" in html
    assert "function drawUnitProcess(key)" in html
    assert "function unitProcessChartSvg(option,replayIndex,replayCount)" in html
    assert "data-unit-process-select" in html
    assert "data-unit-process-scrubber" in html
    assert "Surveillance des signaux du procédé" in html
    assert "Valeur au point sélectionné" in html
    assert "Moyenne de la séquence" in html
    assert "Minimum / maximum" in html
    assert 'c+=unitProcessMonitor(key,d,info);' in html
    assert 'c4ProcessPanel(d,info)+unitProcessMonitor("c4",d,info)' in html
    assert 'unitProcessTagSpecs' in html
    for tag in ("FO1", "FO6", "FG1", "FG12", "MEA_GAS", "AIR_MEA_2", "u1_T_tete", "u9_T_eau"):
        assert tag in html
    assert "Les séries temporelles des tags d’entrée ne sont pas présentes" in html


def test_bundled_teacher_campaign_has_all_twenty_seeds_for_nox_sru_and_c4():
    import ronx.refinery_portal as portal_module

    campaign = portal_module._load_teacher_campaign(portal_module._TEACHER_CAMPAIGN)

    assert campaign["graines"] == list(range(100, 120))
    summaries = {row["nom"]: row for row in campaign["synthese"]}
    assert summaries["nox"]["valides"] == 15
    assert summaries["sru"]["valides"] == 7
    assert summaries["c4"]["valides"] == 15

    for unit in ("nox", "sru", "c4"):
        detail = campaign["detail"][unit]
        rows = detail["lignes"]
        assert len(rows) == 20
        assert [row["graine"] for row in rows] == list(range(100, 120))
        assert all("echecs" in row and isinstance(row["echecs"], list) for row in rows)
        assert all("alarmes_nominal" in row for row in rows)
        assert all("delais" in row and "detectees" in row for row in rows)


def test_portal_embeds_and_labels_the_three_original_20_seed_campaigns(tmp_path: Path, monkeypatch):
    import ronx.refinery_portal as portal_module

    destination = tmp_path / "refinery" / "index.html"
    missing_dashboard = tmp_path / "ronx" / "dashboard_ronx.html"
    monkeypatch.setattr(portal_module, "_TEACHER_4PLOTS", {})
    monkeypatch.setattr(portal_module, "_TEACHER_CAMPAIGN", portal_module._TEACHER_CAMPAIGN)

    assert build_refinery_portal(destination, missing_dashboard) is False
    html = destination.read_text(encoding="utf-8")

    assert '"teacherCampaign":{' in html
    assert '"graines":[100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,119]' in html
    assert '"nom":"nox"' in html
    assert '"nom":"sru"' in html
    assert '"nom":"c4"' in html
    assert '"valides":15' in html
    assert '"valides":7' in html
    assert "function campaignRmseChart(rows)" in html
    assert "function applyCampaignFilter(key)" in html
    assert 'data-campaign-filter="valid"' in html
    assert 'data-campaign-filter="failed"' in html
    assert 'campaignKey=key==="sulfur"?"sru":key' in html


def test_portal_uses_ranked_model_cards_and_progressive_unit_charts(tmp_path: Path, monkeypatch):
    import ronx.refinery_portal as portal_module

    destination = tmp_path / "refinery" / "index.html"
    missing_dashboard = tmp_path / "ronx" / "dashboard_ronx.html"
    monkeypatch.setattr(portal_module, "_TEACHER_4PLOTS", {})
    monkeypatch.setattr(portal_module, "_TEACHER_CAMPAIGN", tmp_path / "missing-campaign.json")

    assert build_refinery_portal(destination, missing_dashboard) is False
    html = destination.read_text(encoding="utf-8")

    assert ".model-bar-rank" in html
    assert "model-bars-intro" in html
    assert "model-retained-strip" in html
    assert "Classement descriptif du bloc de contrôle" in html
    assert "@keyframes model-bar-grow" in html
    assert "const W=1100,H=390" in html
    assert "const W=1100,H=400" in html
    assert "const step=1" in html
