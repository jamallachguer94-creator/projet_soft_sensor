"""Heuristic operational monitoring for RON-X predictions.

This module uses only observable process inputs and training-derived references.
Its score is an engineering indicator, not a calibrated probability or a safety alarm.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

INPUT_COLUMNS = ("RX1", "RX2", "RX3", "RX4", "debit", "P_debut")
INVALID_TAG = -9999.0
ROBUST_Z_WARNING = 3.5
ROBUST_Z_CRITICAL = 6.0
UNCERTAINTY_RATIO_WARNING = 1.5


def _reference(values: pd.Series) -> dict[str, float]:
    clean = pd.to_numeric(values, errors="coerce").replace(
        [INVALID_TAG, np.inf, -np.inf], np.nan
    ).dropna().to_numpy(dtype=float)
    if not clean.size:
        return {"center": 0.0, "scale": 1.0}
    center = float(np.median(clean))
    mad = float(np.median(np.abs(clean - center)))
    q25, q75 = np.quantile(clean, [0.25, 0.75])
    spread = float(np.std(clean))
    scale = max(1.4826 * mad, float(q75 - q25) / 1.349, spread * 0.1, 1e-6)
    return {"center": center, "scale": float(scale)}


def _robust_z(value: float, reference: dict[str, float]) -> float:
    if not np.isfinite(value):
        return 0.0
    return abs(float(value) - reference["center"]) / reference["scale"]


def evaluate_guardian(
    x_train: pd.DataFrame,
    residual_train: pd.Series,
    x_control: pd.DataFrame,
    residual_control: pd.Series,
    confidence: list[str],
    confidence_reasons: list[str],
    regimes: np.ndarray,
    lower: np.ndarray,
    upper: np.ndarray,
    global_quantile: float,
) -> dict:
    """Score each control point using training-only robust references.

    No simulator truth, hidden anomaly mask, or control labels are accepted by this API.
    """
    missing_columns = [name for name in INPUT_COLUMNS if name not in x_train.columns]
    missing_columns += [name for name in INPUT_COLUMNS if name not in x_control.columns]
    if missing_columns:
        raise KeyError(f"Variables Guardian absentes : {sorted(set(missing_columns))}")

    count = len(x_control)
    arrays = (residual_control, confidence, confidence_reasons, regimes, lower, upper)
    if any(len(values) != count for values in arrays):
        raise ValueError("Les séries Guardian doivent avoir la même longueur que x_control")

    input_reference = {name: _reference(x_train[name]) for name in INPUT_COLUMNS}
    residual_reference = _reference(pd.Series(residual_train, dtype=float))
    global_scale = max(abs(float(global_quantile)), 1e-6)
    points: list[dict] = []
    events: list[dict] = []
    previous_severity = "normal"
    severity_rank = {"normal": 0, "warning": 1, "critical": 2}

    for position, (index, row) in enumerate(x_control.loc[:, INPUT_COLUMNS].iterrows()):
        invalid_columns: list[str] = []
        robust_scores: list[float] = []
        for name in INPUT_COLUMNS:
            value = pd.to_numeric(pd.Series([row[name]]), errors="coerce").iloc[0]
            if not np.isfinite(value) or float(value) == INVALID_TAG:
                invalid_columns.append(name)
                continue
            robust_scores.append(_robust_z(float(value), input_reference[name]))

        max_robust_z = max(robust_scores, default=0.0)
        out_of_domain = max_robust_z >= ROBUST_Z_WARNING
        residual_value = pd.to_numeric(
            pd.Series([residual_control.iloc[position]]), errors="coerce"
        ).iloc[0]
        residual_missing = not np.isfinite(residual_value)
        residual_z = (
            _robust_z(float(residual_value), residual_reference)
            if not residual_missing else 0.0
        )
        half_width = max(0.0, float(upper[position]) - float(lower[position])) / 2.0
        uncertainty_ratio = half_width / global_scale
        is_transition = str(regimes[position]) == "transition"
        confidence_reduced = str(confidence[position]) != "normale"

        reasons: list[str] = []
        if invalid_columns:
            reasons.append("Entrée absente ou invalide : " + ", ".join(invalid_columns))
        if out_of_domain:
            reasons.append(
                f"Profil des entrées éloigné de l'apprentissage (z robuste max {max_robust_z:.1f})"
            )
        if is_transition:
            reasons.append("Régime de débit en transition")
        elif confidence_reduced and not out_of_domain:
            reasons.append(
                "Confiance réduite par le contrôle de domaine : " + str(confidence_reasons[position])
            )
        if residual_missing:
            reasons.append("Résidu EWMA du CSO indisponible")
        elif residual_z >= ROBUST_Z_WARNING:
            reasons.append(f"Résidu EWMA du CSO atypique (z robuste {residual_z:.1f})")
        if uncertainty_ratio >= UNCERTAINTY_RATIO_WARNING:
            reasons.append("Intervalle d'incertitude élargi par rapport au quantile global")

        critical = (
            max_robust_z >= ROBUST_Z_CRITICAL
            or residual_z >= ROBUST_Z_CRITICAL
        )
        severity = "critical" if critical else ("warning" if reasons else "normal")

        score = 100.0
        if invalid_columns or residual_missing:
            score -= 15.0
        if out_of_domain:
            score -= 25.0 if max_robust_z >= ROBUST_Z_CRITICAL else 15.0
        if confidence_reduced and not is_transition and not out_of_domain:
            score -= 10.0
        if is_transition:
            score -= 8.0
        if residual_z >= ROBUST_Z_WARNING:
            score -= 25.0 if residual_z >= ROBUST_Z_CRITICAL else 15.0
        if uncertainty_ratio >= UNCERTAINTY_RATIO_WARNING:
            score -= 10.0
        score = round(max(0.0, min(100.0, score)), 1)

        point = {
            "index": int(index) if isinstance(index, (int, np.integer)) else str(index),
            "severity": severity,
            "score": score,
            "max_robust_z": round(float(max_robust_z), 3),
            "residual_robust_z": round(float(residual_z), 3),
            "uncertainty_ratio": round(float(uncertainty_ratio), 3),
            "out_of_domain": bool(out_of_domain),
            "invalid_inputs": invalid_columns,
            "reasons": reasons,
        }
        points.append(point)

        if severity_rank[severity] > severity_rank[previous_severity]:
            events.append({
                "index": point["index"],
                "severity": severity,
                "score": score,
                "reasons": reasons or ["Dégradation du statut de surveillance"],
            })
        previous_severity = severity

    totals = {
        name: sum(item["severity"] == name for item in points)
        for name in ("normal", "warning", "critical")
    }
    overall = "critical" if totals["critical"] else (
        "warning" if totals["warning"] else "normal"
    )
    summary = {
        "total_points": count,
        "normal_points": int(totals["normal"]),
        "warning_points": int(totals["warning"]),
        "critical_points": int(totals["critical"]),
        "average_score": round(
            float(np.mean([item["score"] for item in points])) if points else 0.0, 1
        ),
        "overall_status": overall,
        "alert_events_count": len(events),
        "thresholds": {
            "robust_z_warning": ROBUST_Z_WARNING,
            "robust_z_critical": ROBUST_Z_CRITICAL,
            "uncertainty_ratio_warning": UNCERTAINTY_RATIO_WARNING,
        },
        "score_note": (
            "Indice heuristique de supervision, ni probabilité calibrée ni alarme de sécurité."
        ),
    }
    return {"summary": summary, "points": points, "events": events}
