"""The portal must be built from our own experiment files, with vertical column charts."""
import json
from pathlib import Path

import pytest

from ronx.refinery_portal import EXPERIMENTS, build_refinery_portal

TEMPLATES = Path(__file__).resolve().parents[1] / "src" / "ronx" / "templates"


def _payload(html: str) -> dict:
    start = html.index("const PORTAL=") + len("const PORTAL=")
    end = html.index(";\nconst $=", start)
    return json.loads(html[start:end].replace("<\\/", "</"))


def test_portal_embeds_our_experiments_and_the_ron_dashboard(tmp_path: Path):
    ron = tmp_path / "ronx" / "dashboard_ronx.html"
    ron.parent.mkdir(parents=True)
    ron.write_text("<html><body>RON-X</body></html>", encoding="utf-8")
    out = tmp_path / "portal" / "index.html"

    assert build_refinery_portal(out, ron) is True
    html = out.read_text(encoding="utf-8")
    for marker in ("__PORTAL_DATA__", "__CHARTS_JS__", "__CHARTS_CSS__", "__KEEP__"):
        assert marker not in html
    data = _payload(html)
    assert data["ronDashboardAvailable"] is True
    assert set(data["main"]["units"]) == {"nox", "sru", "c4"}
    assert data["main"]["environment"]["simulated"] is True
    assert data["campaign"]["seeds"] == list(range(100, 120))
    assert len(data["campaign"]["runs"]) == 60


def test_portal_builds_without_ron_dashboard(tmp_path: Path):
    out = tmp_path / "index.html"
    assert build_refinery_portal(out, tmp_path / "absent.html") is False
    assert _payload(out.read_text(encoding="utf-8"))["ronDashboardAvailable"] is False


def test_portal_refuses_to_build_without_results(tmp_path: Path):
    with pytest.raises(FileNotFoundError, match="run_units"):
        build_refinery_portal(tmp_path / "index.html", tmp_path / "absent.html", experiments=tmp_path)


def test_every_unit_has_the_pages_and_exports(tmp_path: Path):
    out = tmp_path / "index.html"
    build_refinery_portal(out, tmp_path / "absent.html")
    html = out.read_text(encoding="utf-8")
    for tab in ("overview", "process", "data", "models", "robustness", "control",
                "uncertainty", "supervision", "replay", "limits", "exports"):
        assert f'["{tab}",' in html
    for kind in ("json", "models", "control", "campaign"):
        assert f'data-export="{kind}"' in html
    assert "verite_evaluation_seulement" in html


def test_model_comparisons_use_the_shared_vertical_column_chart():
    portal = (TEMPLATES / "refinery_portal.html").read_text(encoding="utf-8")
    dashboard = (TEMPLATES / "dashboard.html").read_text(encoding="utf-8")
    charts = (TEMPLATES / "charts.js").read_text(encoding="utf-8")
    assert "function columns(el, options)" in charts
    assert portal.count("RIChart.columns(") >= 5
    assert dashboard.count("RIChart.columns(") >= 2
    for old in ("model-bar-track", "SCORE RELATIF", "model-bar-fill"):
        assert old not in portal and old not in dashboard


def test_no_pre_computed_example_results_are_left():
    sources = [TEMPLATES / "refinery_portal.html", TEMPLATES / "dashboard.html",
               TEMPLATES.parent / "refinery_portal.py", TEMPLATES.parent / "dashboard.py"]
    for path in sources:
        text = path.read_text(encoding="utf-8").lower()
        for word in ("teacher", "du professeur", "refinery_examples", "686 fausses"):
            assert word not in text, f"{word!r} in {path.name}"
    assert not (TEMPLATES.parent / "data").exists()


def test_committed_results_are_simulated_and_never_use_truth_as_input():
    main = json.loads((EXPERIMENTS / "units_main.json").read_text(encoding="utf-8"))
    for unit in main["units"].values():
        assert unit["simulated"] is True
        assert not any("vrai" in name for name in unit["inputs"])
        for target in unit["targets"].values():
            assert target["failed_models"] == {}
            chosen = target["models"][target["selected"]]
            assert chosen["kind"] in {"ours", "reference"}
            assert target["selected"] not in {"Moyenne (baseline)", "Formule d'experts",
                                              "Analyseur seul (retardé)"}
