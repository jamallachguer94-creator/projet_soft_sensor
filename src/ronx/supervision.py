"""Offline analyzer fault tests with a soft-sensor fallback.

The detector uses only analyzer measurements, soft-sensor predictions and
validation residuals. Simulator truth is accepted only for post-replay scoring.
"""
from __future__ import annotations

import numpy as np


def _robust_location_scale(residuals) -> tuple[float, float]:
    values = np.asarray(residuals, dtype=float).reshape(-1)
    values = values[np.isfinite(values)]
    if len(values) < 10:
        raise ValueError("Au moins dix résidus de calibration sont requis")
    center = float(np.median(values))
    mad = float(np.median(np.abs(values - center)))
    scale = max(1.4826 * mad, float(np.std(values)) * 0.5, 1e-6)
    return center, scale


CUSUM_H_FLOOR = 20.0
CUSUM_H_MARGIN = 1.5


def calibrate_cusum_h(calibration_residual, cusum_k: float = 1.0) -> float:
    """Alarm threshold learned on healthy calibration residuals (analyser - soft sensor).

    The largest CUSUM value reached on the healthy block, with a safety margin, never
    below the historical threshold. The control replay plays no part in this value.
    """
    values = np.asarray(calibration_residual, dtype=float).reshape(-1)
    center, scale = _robust_location_scale(values)
    positive = negative = largest = 0.0
    for z_score in (values[np.isfinite(values)] - center) / scale:
        positive = max(0.0, positive + z_score - cusum_k)
        negative = min(0.0, negative + z_score + cusum_k)
        largest = max(largest, positive, -negative)
    return float(max(CUSUM_H_FLOOR, CUSUM_H_MARGIN * largest))


def supervise_analyzer(
    analyzer,
    soft_prediction,
    calibration_residual,
    *,
    cusum_k: float = 1.0,
    cusum_h: float | None = None,
    freeze_window: int = 8,
    freeze_soft_span: float = 0.02,
) -> dict:
    """Monitor an analyzer and latch a soft-sensor fallback after a detected fault."""
    measured = np.asarray(analyzer, dtype=float).reshape(-1)
    prediction = np.asarray(soft_prediction, dtype=float).reshape(-1)
    if measured.shape != prediction.shape:
        raise ValueError("Analyseur et prédiction soft sensor doivent avoir la même taille")
    if len(measured) < 1:
        raise ValueError("La séquence de supervision est vide")
    center, scale = _robust_location_scale(calibration_residual)
    if cusum_h is None:
        cusum_h = calibrate_cusum_h(calibration_residual, cusum_k)

    flags = np.zeros(len(measured), dtype=bool)
    reasons = ["NOMINAL"] * len(measured)
    published = np.empty(len(measured), dtype=float)
    events: list[dict] = []
    positive, negative = 0.0, 0.0
    latched = False

    for i, value in enumerate(measured):
        reason = ""
        if not np.isfinite(value):
            reason = "ANALYSEUR_ABSENT"
            positive, negative = 0.0, 0.0
        else:
            if i + 1 >= freeze_window:
                recent_analyzer = measured[i + 1 - freeze_window:i + 1]
                recent_soft = prediction[i + 1 - freeze_window:i + 1]
                if (
                    np.all(np.isfinite(recent_analyzer))
                    and np.max(recent_analyzer) - np.min(recent_analyzer) <= 1e-9
                    and np.max(recent_soft) - np.min(recent_soft) >= freeze_soft_span
                ):
                    reason = "ANALYSEUR_GELE"

            z_score = (value - prediction[i] - center) / scale
            positive = max(0.0, positive + z_score - cusum_k)
            negative = min(0.0, negative + z_score + cusum_k)
            if not reason and (positive >= cusum_h or negative <= -cusum_h):
                reason = "ANALYSEUR_DIVERGENT"

        if reason and not latched:
            latched = True
            events.append({"index": int(i), "reason": reason})
        flags[i] = latched
        reasons[i] = reason if reason else ("SECOURS_SOFT_SENSOR" if latched else "NOMINAL")
        published[i] = prediction[i] if latched or not np.isfinite(value) else value

    return {
        "flags": flags,
        "reasons": reasons,
        "published": published,
        "events": events,
        "calibration_center": center,
        "calibration_scale": scale,
        "fallback_fraction": float(np.mean(flags)),
    }


def simulate_fault_scenarios(
    analyzer,
    soft_prediction,
    truth,
    calibration_residual,
    *,
    sampling_period_minutes: float = 3.0,
) -> dict:
    """Inject four faults into an analyzer replay and evaluate fallback afterwards."""
    measured = np.asarray(analyzer, dtype=float).reshape(-1)
    prediction = np.asarray(soft_prediction, dtype=float).reshape(-1)
    target = np.asarray(truth, dtype=float).reshape(-1)
    if measured.shape != prediction.shape or target.shape != prediction.shape:
        raise ValueError("Les séries analyseur, prédiction et vérité doivent avoir la même taille")
    n = min(700, len(measured))
    if n < 80:
        return {
            "n": int(n),
            "fault_start": None,
            "nominal_false_alarms": None,
            "scenarios": [],
            "note": "Séquence trop courte pour les essais de panne.",
        }

    measured, prediction, target = measured[:n], prediction[:n], target[:n]
    fault_start = max(30, n // 3)
    _, scale = _robust_location_scale(calibration_residual)
    bias_size = max(0.60, 8.0 * scale)
    drift_size = max(1.20, 12.0 * scale)
    nominal = supervise_analyzer(measured, prediction, calibration_residual)
    scenarios = []
    definitions = (
        ("maintenance", "Maintenance / analyseur absent"),
        ("bias", "Biais constant"),
        ("drift", "Dérive progressive"),
        ("freeze", "Valeur gelée"),
    )
    for key, label in definitions:
        faulty = measured.copy()
        if key == "maintenance":
            faulty[fault_start:] = np.nan
        elif key == "bias":
            faulty[fault_start:] += bias_size
        elif key == "drift":
            faulty[fault_start:] += np.linspace(0.0, drift_size, n - fault_start)
        elif key == "freeze":
            faulty[fault_start:] = faulty[fault_start - 1]

        replay = supervise_analyzer(faulty, prediction, calibration_residual)
        false_events = [event for event in replay["events"] if event["index"] < fault_start]
        fault_events = [event for event in replay["events"] if event["index"] >= fault_start]
        detection = fault_events[0] if fault_events else None
        published = replay["published"]
        # Compare both sources on the same post-fault window, never on different samples.
        analyzer_fault_window = faulty[fault_start:]
        truth_fault_window = target[fault_start:]
        published_fault_window = published[fault_start:]
        finite_analyzer = np.isfinite(analyzer_fault_window)
        rmse_analyzer = (
            float(np.sqrt(np.mean(
                (truth_fault_window[finite_analyzer] - analyzer_fault_window[finite_analyzer]) ** 2
            )))
            if finite_analyzer.any() else None
        )
        rmse_published = float(np.sqrt(np.mean(
            (truth_fault_window - published_fault_window) ** 2
        )))
        delay = None if detection is None else int(detection["index"] - fault_start)
        scenarios.append({
            "key": key, "label": label, "detected": detection is not None,
            "detection_reason": None if detection is None else detection["reason"],
            "detection_delay_samples": delay,
            "detection_delay_minutes": None if delay is None else float(delay * sampling_period_minutes),
            "false_alarms_before_fault": int(len(false_events)),
            "service_continuity": float(np.mean(np.isfinite(published))),
            "fallback_fraction": replay["fallback_fraction"],
            "rmse_analyzer_only": rmse_analyzer,
            "rmse_published": rmse_published,
        })

    return {
        "n": int(n),
        "fault_start": int(fault_start),
        "sampling_period_minutes": float(sampling_period_minutes),
        "nominal_false_alarms": int(len(nominal["events"])),
        "cusum_h": calibrate_cusum_h(calibration_residual),
        "calibration_scale": float(scale),
        "injected_bias": float(bias_size),
        "injected_drift": float(drift_size),
        "scenarios": scenarios,
        "note": (
            "Essais synthétiques hors ligne : les défauts sont injectés artificiellement "
            "dans la mesure analyseur nettoyée. La vérité simulée sert uniquement au scoring."
        ),
    }
