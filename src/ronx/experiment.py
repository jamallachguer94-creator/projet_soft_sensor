"""Leakage-aware RON pipeline: benchmark, CSO, uncertainty and final control evaluation."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import precision_score, recall_score, f1_score
from vendor.simulateurs import PROCEDES
from .config import (ACCEPTANCE, CONFORMAL_ALPHA, CSO_MIN_VALIDATION_GAIN,
                     HIDDEN_NEURONS, MIN_ZONE_CALIBRATION, REGIME_TRANSITION_BAND,
                     TRAIN_FRACTION, VALIDATION_FRACTION, VALIDATION_BLOCK_SIZE)
from .metrics import conformal_quantile, operating_zone, regression_metrics
from .models import EarlyStopMLP, fit_reference_models
from .observer import CatalystStateObserver
from .preprocessing import (build_regressors, chronological_split, clean_historical,
                            split_validation_blocks)


def _calibrate_intervals(y_cal, pred_cal, debit_cal, center):
    residual = np.abs(np.asarray(y_cal, float) - np.asarray(pred_cal, float))
    zones = operating_zone(debit_cal, center, REGIME_TRANSITION_BAND)
    global_q = conformal_quantile(residual, CONFORMAL_ALPHA)
    quantiles, counts, fallbacks = {}, {}, {}
    scores = {z: residual[zones == z] for z in ("low", "high", "transition")}
    for zone, values in scores.items():
        counts[zone] = int(len(values))
        if len(values) >= MIN_ZONE_CALIBRATION:
            quantiles[zone] = conformal_quantile(values, CONFORMAL_ALPHA)
            fallbacks[zone] = "quantile propre au régime"
        elif zone == "transition":
            quantiles[zone] = max([global_q] + [quantiles[z] for z in ("low", "high") if z in quantiles])
            fallbacks[zone] = "maximum conservateur disponible"
        else:
            quantiles[zone] = global_q
            fallbacks[zone] = "repli vers quantile global"
    return {"alpha": CONFORMAL_ALPHA, "global_quantile": global_q,
            "quantiles_by_zone": quantiles, "calibration_counts": counts,
            "fallbacks": fallbacks, "method": "split conformal empirique par régime",
            "caveat": "La dépendance temporelle limite la garantie théorique exacte de couverture."}


def _confidence_flags(features, train, debit, center):
    low = train.min() - .10 * (train.max() - train.min())
    high = train.max() + .10 * (train.max() - train.min())
    outside = ((features.to_numpy(float) < low.to_numpy()) |
               (features.to_numpy(float) > high.to_numpy())).any(axis=1)
    zones = operating_zone(debit, center, REGIME_TRANSITION_BAND)
    confidence, reasons = [], []
    for ood, zone in zip(outside, zones):
        if ood:
            confidence.append("réduite"); reasons.append("hors_domaine_apprentissage")
        elif zone == "transition":
            confidence.append("réduite"); reasons.append("transition_regime")
        else:
            confidence.append("normale"); reasons.append("normale")
    return confidence, reasons


def _write_diagnostics(path, index, truth, prediction, lower, upper, debit, center):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = np.asarray(index, float) * 3.0 / 60.0
    fig, axes = plt.subplots(3, 1, figsize=(13, 10), constrained_layout=True)
    axes[0].plot(t, truth, label="RON vrai (simulation)", lw=1)
    axes[0].plot(t, prediction, label="RON-X estimé", lw=1)
    axes[0].fill_between(t, lower, upper, alpha=.18, label="Intervalle calibré")
    axes[0].set_ylabel("RON"); axes[0].legend()
    axes[0].set_title("Contrôle indépendant — diagnostic hors ligne")
    axes[1].plot(t, truth - prediction, lw=.8); axes[1].axhline(0, lw=.8)
    axes[1].set_ylabel("Résidu")
    axes[2].plot(t, debit, lw=.8, label="Débit")
    axes[2].axhline(center, ls="--", label="Centre des régimes")
    axes[2].set_xlabel("Temps (heures)"); axes[2].set_ylabel("Débit"); axes[2].legend()
    fig.savefig(path, dpi=150); plt.close(fig)


def _write_report(path, result):
    m, base = result["control_metrics"], result["best_reference_control_metrics"]
    lines = [
        "# Rapport d'expérience RON-X", "",
        f"- Graine : {result['seed']}",
        f"- Modèle de référence : **{result['best_reference_model']}**",
        f"- Modèle retenu : **{result['selected_model']}**", "",
        "## Résultats sur contrôle (simulation)",
        "| Indicateur | RON-X | Meilleure référence |", "|---|---:|---:|",
        f"| R | {m['R']:.4f} | {base['R']:.4f} |",
        f"| RMSE | {m['RMSE']:.4f} | {base['RMSE']:.4f} |",
        f"| MAE | {m['MAE']:.4f} | {base['MAE']:.4f} |",
        f"| Biais | {m['bias']:.4f} | {base['bias']:.4f} |", "",
        f"- Couverture empirique des intervalles : {result['interval_control_coverage']:.3f}",
        "- Attention : la dépendance temporelle empêche de revendiquer une garantie IID formelle.", "",
        "## Limites",
    ]
    lines.extend(f"- {v}" for v in result["limitations"])
    path.write_text("\n".join(lines), encoding="utf-8")


def run_experiment(seed: int, output_dir: str | Path | None = None,
                   make_dashboard: bool = True) -> dict:
    """Run the full experiment. Simulator truth is opened only after selection/calibration."""
    seed = int(seed)
    data = PROCEDES["ron"].generer(graine=seed)
    x_clean, y_clean = clean_historical(data.X), clean_historical(data.y_mesure)
    raw = build_regressors(x_clean)
    valid = raw.notna().all(axis=1) & y_clean["RON"].notna()
    regressors, target = raw.loc[valid], y_clean.loc[valid, "RON"]
    idx_train, idx_validation, idx_control = chronological_split(
        regressors.index.to_numpy(), TRAIN_FRACTION, VALIDATION_FRACTION)
    debit_col = "debit(k-1)"
    debit_col_index = list(regressors.columns).index(debit_col)
    debit_train = regressors.loc[idx_train, debit_col].to_numpy(float)
    q25, q75 = np.quantile(debit_train, [.25, .75])
    center = float((q25 + q75) / 2)
    subsets = split_validation_blocks(idx_validation,
        regressors.loc[idx_validation, debit_col].to_numpy(float), center,
        block_size=VALIDATION_BLOCK_SIZE)
    idx_stop, idx_selection, idx_calibration = subsets["stop"], subsets["selection"], subsets["calibration"]
    x_train, y_train = regressors.loc[idx_train].to_numpy(float), target.loc[idx_train].to_numpy(float)
    x_stop, y_stop = regressors.loc[idx_stop].to_numpy(float), target.loc[idx_stop].to_numpy(float)
    x_select, y_select = regressors.loc[idx_selection].to_numpy(float), target.loc[idx_selection].to_numpy(float)

    refs = fit_reference_models(x_train, y_train, x_stop, y_stop, debit_train,
        regressors.loc[idx_stop, debit_col].to_numpy(float), debit_col_index, center, seed)
    ref_scores = {name: float(np.sqrt(np.mean((y_select - model.predict(x_select)) ** 2)))
                  for name, model in refs.items()}
    best_name = min(ref_scores, key=ref_scores.get)
    best_ref = refs[best_name]
    best_val = ref_scores[best_name]
    ref_select_pred = best_ref.predict(x_select)
    zones_select = operating_zone(regressors.loc[idx_selection, debit_col].to_numpy(float),
                                  center, REGIME_TRANSITION_BAND)

    # CSO fit is restricted to the chronological training input block.
    train_end = int(np.max(idx_train)) + 1
    observer = CatalystStateObserver().fit(data.X.iloc[:train_end])
    observer_all = observer.transform(data.X, reset=True).shift(1)
    extended = pd.concat([regressors, observer_all], axis=1).loc[regressors.index]
    if extended.isna().any().any():
        raise RuntimeError("Les variables CSO ont modifié l'ensemble valide")
    cso = EarlyStopMLP(HIDDEN_NEURONS, seed=seed).fit(
        extended.loc[idx_train].to_numpy(float), y_train,
        extended.loc[idx_stop].to_numpy(float), y_stop)
    cso_select_pred = cso.predict(extended.loc[idx_selection].to_numpy(float))
    cso_val = float(np.sqrt(np.mean((y_select - cso_select_pred) ** 2)))
    validation_by_zone = {}
    for zone in ("low", "high", "transition"):
        mask = zones_select == zone
        validation_by_zone[zone] = {
            "n": int(mask.sum()),
            "reference_rmse": float(np.sqrt(np.mean((y_select[mask] - ref_select_pred[mask])**2))) if mask.any() else None,
            "cso_rmse": float(np.sqrt(np.mean((y_select[mask] - cso_select_pred[mask])**2))) if mask.any() else None}
    accepted = cso_val <= (1 - CSO_MIN_VALIDATION_GAIN) * best_val
    if accepted:
        selected_name, selected_model, features = "CSO + MLP (13)", cso, extended
    else:
        selected_name, selected_model, features = best_name, best_ref, regressors

    # This third validation subset calibrates intervals only; it does not fit or select.
    x_cal = features.loc[idx_calibration].to_numpy(float)
    y_cal = target.loc[idx_calibration].to_numpy(float)
    cal_pred = selected_model.predict(x_cal)
    cal_info = _calibrate_intervals(y_cal, cal_pred,
        regressors.loc[idx_calibration, debit_col].to_numpy(float), center)

    pred = selected_model.predict(features.loc[idx_control].to_numpy(float))
    debit_control = regressors.loc[idx_control, debit_col].to_numpy(float)
    zones = operating_zone(debit_control, center, REGIME_TRANSITION_BAND)
    half = np.asarray([cal_info["quantiles_by_zone"][z] for z in zones])
    lower, upper = pred - half, pred + half
    confidence, reasons = _confidence_flags(features.loc[idx_control],
        features.loc[idx_train], debit_control, center)

    # Ground truth / event labels are accessed only now, for offline final scoring.
    truth = data.y_vrai.loc[idx_control, "RON"].to_numpy(float)
    metrics = regression_metrics(truth, pred)
    coverage = float(np.mean((truth >= lower) & (truth <= upper)))
    ref_pred = best_ref.predict(regressors.loc[idx_control].to_numpy(float))
    ref_metrics = regression_metrics(truth, ref_pred)
    linear_metrics = regression_metrics(truth, refs["Global linear"].predict(
        regressors.loc[idx_control].to_numpy(float)))
    coverage_by_zone, control_by_zone = {}, {}
    for zone in ("low", "high", "transition"):
        mask = zones == zone
        coverage_by_zone[zone] = {"n": int(mask.sum()),
            "coverage": float(np.mean((truth[mask] >= lower[mask]) & (truth[mask] <= upper[mask]))) if mask.any() else None,
            "mean_width": float(np.mean(upper[mask]-lower[mask])) if mask.any() else None}
        control_by_zone[zone] = {"n": int(mask.sum()),
            "reference_rmse": float(np.sqrt(np.mean((truth[mask]-ref_pred[mask])**2))) if mask.any() else None,
            "selected_rmse": float(np.sqrt(np.mean((truth[mask]-pred[mask])**2))) if mask.any() else None}
    detected = observer_all.loc[idx_control, "regen_observer"].to_numpy(bool)
    true_events = np.asarray(data.evenements_reels[idx_control], bool)
    event_metrics = {"precision": float(precision_score(true_events, detected, zero_division=0)),
                     "recall": float(recall_score(true_events, detected, zero_division=0)),
                     "f1": float(f1_score(true_events, detected, zero_division=0)),
                     "note": "Diagnostic hors ligne; les événements ne sont pas des entrées du modèle."}
    std_truth = float(np.std(truth))
    gain = linear_metrics["RMSE"] / max(metrics["RMSE"], 1e-12)
    criteria = {
        "R_min": {"value": metrics["R"], "threshold": ACCEPTANCE["R_min"], "passed": bool(metrics["R"] >= ACCEPTANCE["R_min"])},
        "RMSE_max": {"value": metrics["RMSE"], "threshold": ACCEPTANCE["RMSE_max"], "passed": bool(metrics["RMSE"] <= ACCEPTANCE["RMSE_max"])},
        "gain_min": {"value": gain, "threshold": ACCEPTANCE["gain_min"], "passed": bool(gain >= ACCEPTANCE["gain_min"])},
        "biais_max": {"value": abs(metrics["bias"])/max(std_truth,1e-12), "threshold": ACCEPTANCE["biais_max"],
                      "passed": bool(abs(metrics["bias"])/max(std_truth,1e-12) <= ACCEPTANCE["biais_max"])}}
    result = {
        "project": "RON-X — Intelligent Soft Sensor", "seed": seed,
        "sampling_period_minutes": float(data.Ts_min),
        "split": {"train": len(idx_train), "validation": len(idx_validation),
                  "validation_early_stop": len(idx_stop), "validation_model_selection": len(idx_selection),
                  "validation_interval_calibration": len(idx_calibration), "control": len(idx_control)},
        "regime_center_debit": center, "reference_validation_rmse": ref_scores,
        "best_reference_model": best_name, "best_reference_validation_rmse": best_val,
        "cso_validation_rmse": cso_val, "validation_selection_by_zone": validation_by_zone,
        "cso_required_relative_improvement": CSO_MIN_VALIDATION_GAIN, "cso_selected": bool(accepted),
        "selected_model": selected_name, "interval_calibration": cal_info,
        "interval_control_coverage": coverage, "interval_control_coverage_by_zone": coverage_by_zone,
        "control_metrics": metrics, "best_reference_control_metrics": ref_metrics,
        "control_metrics_by_zone": control_by_zone, "global_linear_control_metrics": linear_metrics,
        "regeneration_diagnostic": event_metrics, "acceptance_criteria": criteria,
        "observer": observer.metadata(),
        "limitations": [
            "Résultats obtenus sur un simulateur pédagogique; aucune performance industrielle n'est revendiquée.",
            "Le filtre Hampel centré est réservé à la préparation historique hors ligne.",
            "La dépendance temporelle signifie que la couverture empirique des intervalles est mesurée, pas garantie IID.",
            "Le drapeau confiance réduite est informatif et ne constitue pas une alarme de sécurité."]}
    if output_dir is not None:
        out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
        (out / "resultats_ronx.json").write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
        items = []
        raw_control = x_clean.loc[idx_control]
        for i, ix in enumerate(idx_control):
            items.append({"index": int(ix), "time_hours": round(float(ix)*data.Ts_min/60,3),
                "debit": float(raw_control.loc[ix,"debit"]), "pressure": float(raw_control.loc[ix,"P_debut"]),
                "ron_estimate": float(pred[i]), "lower": float(lower[i]), "upper": float(upper[i]),
                "regime": str(zones[i]), "confidence": confidence[i], "uncertainty_reason": reasons[i],
                "selected_model": selected_name})
        seq = {"seed": seed, "Ts_min": float(data.Ts_min), "items": items}
        (out / "sequence_ronx.json").write_text(json.dumps(seq, ensure_ascii=False), encoding="utf-8")
        _write_diagnostics(out / "diagnostic_ronx.png", idx_control, truth, pred, lower, upper, debit_control, center)
        if make_dashboard:
            from .dashboard import write_dashboard
            write_dashboard(out / "dashboard_ronx.html", result, items)
        _write_report(out / "rapport_ronx.md", result)
    return result
