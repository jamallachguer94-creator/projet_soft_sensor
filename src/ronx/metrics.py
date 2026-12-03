"""Regression and residual diagnostics for the RON control block."""
from __future__ import annotations

import numpy as np
from scipy.stats import kurtosis, skew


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
    corr = float(np.corrcoef(truth, estimate)[0, 1]) if len(truth) > 1 else 0.0
    total = float(np.sum((truth - np.mean(truth)) ** 2))
    r2 = 1.0 - float(np.sum(error ** 2)) / total if total > 1e-15 else 0.0
    residual_std = float(np.std(error, ddof=1)) if len(error) > 1 else 0.0
    return {
        "R": corr,
        "R2": float(r2),
        "RMSE": float(np.sqrt(np.mean(error ** 2))),
        "MAE": float(np.mean(np.abs(error))),
        "bias": float(np.mean(estimate - truth)),
        "residual_std": residual_std,
        "n": int(len(truth)),
    }


def residual_diagnostics(y, prediction) -> dict[str, float]:
    """Summarize serial structure and residual shape on an offline control block."""
    truth = np.asarray(y, dtype=float).reshape(-1)
    estimate = np.asarray(prediction, dtype=float).reshape(-1)
    if truth.shape != estimate.shape:
        raise ValueError("y et prediction doivent avoir la même forme")
    valid = np.isfinite(truth) & np.isfinite(estimate)
    residual = truth[valid] - estimate[valid]
    if not residual.size:
        raise ValueError("Aucun résidu fini à diagnostiquer")
    lag1 = (
        float(np.corrcoef(residual[:-1], residual[1:])[0, 1])
        if len(residual) > 2 and np.std(residual[:-1]) > 0 and np.std(residual[1:]) > 0
        else 0.0
    )
    return {
        "n": int(len(residual)),
        "mean": float(np.mean(residual)),
        "std": float(np.std(residual, ddof=1)) if len(residual) > 1 else 0.0,
        "autocorrelation_lag1": lag1,
        "skewness": float(skew(residual, bias=False)) if len(residual) > 2 else 0.0,
        "excess_kurtosis": float(kurtosis(residual, fisher=True, bias=False)) if len(residual) > 3 else 0.0,
    }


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
    return np.where(
        np.abs(values - center) < transition_band,
        "transition",
        np.where(values >= center, "high", "low"),
    )

def interval_metrics(y, lower, upper) -> dict[str, float | int]:
    """Summarize empirical interval coverage and the direction of misses."""
    truth = np.asarray(y, dtype=float).reshape(-1)
    low = np.asarray(lower, dtype=float).reshape(-1)
    high = np.asarray(upper, dtype=float).reshape(-1)
    if truth.shape != low.shape or truth.shape != high.shape:
        raise ValueError("y, lower et upper doivent avoir la même forme.")
    valid = np.isfinite(truth) & np.isfinite(low) & np.isfinite(high)
    if not valid.any():
        raise ValueError("Aucune observation finie pour évaluer les intervalles.")
    if np.any(low[valid] > high[valid]):
        raise ValueError("La borne inférieure ne peut pas dépasser la borne supérieure.")
    values, lo, hi = truth[valid], low[valid], high[valid]
    below = values < lo
    above = values > hi
    return {
        "n": int(len(values)),
        "coverage": float(np.mean(~(below | above))),
        "below_lower": int(below.sum()),
        "above_upper": int(above.sum()),
    }
