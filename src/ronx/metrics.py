"""Evaluation helpers; control truth is accessed only after model selection."""
from __future__ import annotations
import numpy as np


def regression_metrics(y, prediction) -> dict[str, float]:
    truth = np.asarray(y, dtype=float).reshape(-1)
    estimate = np.asarray(prediction, dtype=float).reshape(-1)
    if truth.shape != estimate.shape:
        raise ValueError("y et prediction doivent avoir la même forme")
    valid = np.isfinite(truth) & np.isfinite(estimate)
    if valid.sum() == 0:
        raise ValueError("Aucune paire finie pour calculer les métriques")
    truth, estimate = truth[valid], estimate[valid]
    error = truth - estimate
    corr = float(np.corrcoef(truth, estimate)[0, 1]) if len(truth) > 1 else float("nan")
    return {"R": corr, "RMSE": float(np.sqrt(np.mean(error ** 2))),
            "MAE": float(np.mean(np.abs(error))), "bias": float(np.mean(estimate - truth)),
            "n": int(len(truth))}


def conformal_quantile(scores, alpha: float = 0.10) -> float:
    """Finite-sample split-conformal quantile; temporal dependence remains a caveat."""
    values = np.asarray(scores, dtype=float).reshape(-1)
    values = values[np.isfinite(values)]
    if not len(values) or not 0 < alpha < 1:
        raise ValueError("Calibration vide ou alpha invalide")
    rank = min(len(values), int(np.ceil((len(values) + 1) * (1.0 - alpha))))
    return float(np.partition(values, rank - 1)[rank - 1])


def operating_zone(debit, center: float, transition_band: float = 7.0) -> np.ndarray:
    values = np.asarray(debit, dtype=float)
    return np.where(np.abs(values - center) < transition_band, "transition",
                    np.where(values >= center, "high", "low"))
