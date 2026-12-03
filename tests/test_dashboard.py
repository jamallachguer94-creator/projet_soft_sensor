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

def test_dashboard_renders_optional_model_zoo_comparison_and_report_controls(tmp_path: Path, monkeypatch):
    destination = tmp_path / "dashboard.html"
    monkeypatch.setattr(dashboard_module, "_TEACHER_RON_4PLOT", tmp_path / "missing.png")
    benchmark = {
        "comparison": {
            "unit": "RON",
            "n_input": 12,
            "n_common": 12,
            "sample_ids_sha256": "a" * 64,
            "models": {
                "RON-X sélectionné (avec CSO si retenu)": {
                    "RMSE": 0.24, "MAE": 0.15, "R": 0.99, "R2": 0.98,
                    "bias_prediction_minus_truth": 0.01, "n": 12,
                },
                "extra_trees": {
                    "RMSE": 0.31, "MAE": 0.20, "R": 0.98, "R2": 0.96,
                    "bias_prediction_minus_truth": -0.02, "n": 12,
                },
            },
        },
        "runtime": {
            "extra_trees": {"fit_seconds": 0.12, "predict_seconds": 0.01},
        },
        "failed_models": {},
        "model_descriptions": [],
        "training_rows": 40,
        "evaluation_rows": 12,
        "training_target": "RON mesuré par l'analyseur",
        "evaluation_target": "RON vrai du simulateur",
        "protocol_note": "Évaluation sur les mêmes IDs contrôle.",
        "architecture_note": "RON-X conserve le CSO.",
        "preprocessing_note": "Prétraitement historique offline.",
    }
    write_dashboard(
        destination,
        {"seed": 107094, "model_zoo_benchmark": benchmark},
        [{"index": 0, "ron_estimate": 98.1}],
    )
    html = destination.read_text(encoding="utf-8")
    assert "Comparaison élargie · Model Zoo partagé" in html
    assert "modelZooChart" in html
    assert "modelZooRows" in html
    assert "function fillModelZoo()" in html
    assert "function drawModelZooComparison()" in html
    assert "RON-X sélectionné" in html
    assert '"n_common":12' in html
    assert "modelZooMetric" in html


def test_dashboard_uses_progressive_traces_and_ranked_model_comparisons(tmp_path: Path, monkeypatch):
    destination = tmp_path / "dashboard.html"
    monkeypatch.setattr(dashboard_module, "_TEACHER_RON_4PLOT", tmp_path / "missing.png")
    write_dashboard(destination, {"seed": 107094}, [{"index": 0, "ron_estimate": 98.1}])
    html = destination.read_text(encoding="utf-8")

    assert "function drawBenchmarkComparison(" in html
    assert "SCORE RELATIF · PLUS LONG = MIEUX" in html
    assert "const limit=Math.min(a.values.length-1,last)" in html
    assert ".chartbox.model{height:470px}" in html
    assert "},180);" in html
