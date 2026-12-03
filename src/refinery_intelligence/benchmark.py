"""Fair, same-sample regression comparisons for refinery-unit experiments."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd


def compare_regression_predictions(
    y_true: Sequence[float],
    predictions: Mapping[str, Sequence[float]],
    sample_ids: Sequence,
    unit: str,
) -> dict:
    """Compare candidates on the exact same finite target/prediction sample IDs.

    A sample is kept only if the target and every candidate prediction are
    finite. This deliberately favours a fair paired comparison over reporting
    different effective test sets for different models.
    """
    if not unit.strip():
        raise ValueError("L'unité physique doit être renseignée.")
    if not predictions:
        raise ValueError("Au moins une prédiction de modèle est requise.")

    truth = np.asarray(y_true, dtype=float).reshape(-1)
    ids = np.asarray(sample_ids, dtype=object).reshape(-1)
    if len(truth) != len(ids):
        raise ValueError("y_true et sample_ids doivent avoir la même longueur.")
    if pd.Index(ids).has_duplicates:
        raise ValueError("Les sample_ids doivent être uniques.")

    model_values = {}
    for name, values in predictions.items():
        if not str(name).strip():
            raise ValueError("Chaque modèle doit avoir un nom non vide.")
        estimate = np.asarray(values, dtype=float).reshape(-1)
        if len(estimate) != len(truth):
            raise ValueError(f"Longueur incohérente pour le modèle {name}.")
        model_values[str(name)] = estimate

    common = np.isfinite(truth)
    for estimate in model_values.values():
        common &= np.isfinite(estimate)
    n_common = int(common.sum())
    if n_common == 0:
        raise ValueError("Aucun échantillon commun fini pour comparer les modèles.")

    y = truth[common]
    kept_ids = [str(value) for value in ids[common].tolist()]
    digest = hashlib.sha256(
        json.dumps(kept_ids, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    metrics = {}
    for name, estimate in model_values.items():
        pred = estimate[common]
        error = pred - y
        total_sum_squares = float(np.sum((y - np.mean(y)) ** 2))
        r2 = (
            1.0 - float(np.sum(error ** 2)) / total_sum_squares
            if total_sum_squares > 1e-15
            else None
        )
        correlation = (
            float(np.corrcoef(y, pred)[0, 1])
            if len(y) > 1 and np.std(y) > 1e-15 and np.std(pred) > 1e-15
            else None
        )
        missing_predictions = int(
            (np.isfinite(truth) & ~np.isfinite(estimate)).sum()
        )
        metrics[name] = {
            "n": n_common,
            "R": correlation,
            "R2": r2,
            "RMSE": float(np.sqrt(np.mean(error ** 2))),
            "MAE": float(np.mean(np.abs(error))),
            "bias_prediction_minus_truth": float(np.mean(error)),
            "missing_predictions_on_labelled_rows": missing_predictions,
        }

    return {
        "unit": unit,
        "n_input": int(len(truth)),
        "n_common": n_common,
        "n_excluded_from_common": int(len(truth) - n_common),
        "sample_ids_sha256": digest,
        "comparison_rule": (
            "Tous les modèles sont évalués sur les mêmes sample_ids dont la cible "
            "et toutes les prédictions sont finies."
        ),
        "models": metrics,
        "warning": (
            "Comparer les métriques uniquement à l'intérieur d'une même unité et "
            "d'une même unité physique; ne pas classer directement des RMSE de cibles différentes."
        ),
    }
