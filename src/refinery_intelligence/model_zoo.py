"""Reusable regression candidates and a fair benchmark runner for refinery units."""
from __future__ import annotations

import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


EstimatorFactory = Callable[[], Any]
_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_-]*$")


@dataclass(frozen=True)
class ModelDescriptor:
    """Human-readable metadata for one registered estimator."""

    name: str
    label: str
    family: str
    description: str


class ModelZoo:
    """Registry of fresh scikit-learn-style regression estimators.

    Factories are called for every run so fitted state is never shared between
    experiments, units, seeds, or train/test partitions.
    """

    def __init__(self) -> None:
        self._factories: dict[str, EstimatorFactory] = {}
        self._descriptors: dict[str, ModelDescriptor] = {}

    @property
    def names(self) -> tuple[str, ...]:
        """Registered model keys in their registration order."""
        return tuple(self._factories)

    def register(
        self,
        name: str,
        factory: EstimatorFactory,
        *,
        label: str | None = None,
        family: str = "custom",
        description: str = "",
    ) -> None:
        """Register a factory that returns an unfitted estimator."""
        if not isinstance(name, str) or not _NAME_PATTERN.fullmatch(name):
            raise ValueError("Le nom du modèle doit être un identifiant minuscule de type slug.")
        if name in self._factories:
            raise ValueError(f"Le modèle est déjà enregistré: {name}")
        if not callable(factory):
            raise TypeError("factory doit être appelable.")
        if not isinstance(family, str) or not family.strip():
            raise ValueError("La famille du modèle doit être renseignée.")

        display_label = label or name.replace("_", " ").replace("-", " ").title()
        if not display_label.strip():
            raise ValueError("Le libellé du modèle ne peut pas être vide.")

        self._factories[name] = factory
        self._descriptors[name] = ModelDescriptor(
            name=name,
            label=display_label,
            family=family.strip(),
            description=description.strip(),
        )

    def build(self, name: str) -> Any:
        """Create and validate a new, unfitted estimator instance."""
        if name not in self._factories:
            available = ", ".join(self.names) or "(aucun)"
            raise KeyError(f"Modèle inconnu: {name}. Modèles disponibles: {available}")
        estimator = self._factories[name]()
        if not callable(getattr(estimator, "fit", None)) or not callable(
            getattr(estimator, "predict", None)
        ):
            raise TypeError(
                f"La factory {name} doit retourner un objet avec fit() et predict()."
            )
        return estimator

    def describe(self, names: Sequence[str] | None = None) -> list[dict[str, str]]:
        """Return JSON-friendly descriptions for the requested models."""
        selected = self.names if names is None else tuple(names)
        unknown = [name for name in selected if name not in self._descriptors]
        if unknown:
            raise KeyError(f"Modèles inconnus: {unknown}")
        return [
            {
                "name": self._descriptors[name].name,
                "label": self._descriptors[name].label,
                "family": self._descriptors[name].family,
                "description": self._descriptors[name].description,
            }
            for name in selected
        ]


@dataclass
class ModelZooBenchmark:
    """Benchmark summary plus fitted estimators and aligned raw predictions."""

    comparison: dict[str, Any]
    runtime: dict[str, dict[str, float | int]]
    failed_models: dict[str, str]
    model_descriptions: list[dict[str, str]]
    predictions: dict[str, np.ndarray] = field(repr=False)
    fitted_estimators: dict[str, Any] = field(repr=False)

    def to_dict(self) -> dict[str, Any]:
        """Return the serializable report; estimators and arrays are kept separate."""
        return {
            "comparison": self.comparison,
            "runtime": self.runtime,
            "failed_models": self.failed_models,
            "model_descriptions": self.model_descriptions,
        }


def create_default_model_zoo(seed: int = 42) -> ModelZoo:
    """Create a reproducible starter zoo of baselines and complementary regressors.

    Runtime settings are deliberately conservative (single-threaded tree
    ensembles). The MLP scales its inputs inside its own pipeline.
    """
    seed = int(seed)
    if seed < 0:
        raise ValueError("seed doit être positif ou nul.")

    zoo = ModelZoo()
    zoo.register(
        "mean_baseline",
        lambda: DummyRegressor(strategy="mean"),
        label="Moyenne (baseline)",
        family="baseline",
        description="Référence naïve; tout modèle retenu devrait la dépasser.",
    )
    zoo.register(
        "linear_regression",
        lambda: LinearRegression(),
        label="Régression linéaire",
        family="linear",
        description="Référence linéaire interprétable.",
    )
    zoo.register(
        "ridge",
        lambda: Pipeline(
            [("scale", StandardScaler()), ("regressor", Ridge(alpha=1.0))]
        ),
        label="Ridge",
        family="linear_regularized",
        description="Régression linéaire régularisée avec normalisation ajustée sur train.",
    )
    zoo.register(
        "random_forest",
        lambda: RandomForestRegressor(
            n_estimators=160,
            min_samples_leaf=2,
            random_state=seed,
            n_jobs=1,
        ),
        label="Random Forest",
        family="tree_ensemble",
        description="Ensemble d'arbres pour les relations non linéaires.",
    )
    zoo.register(
        "extra_trees",
        lambda: ExtraTreesRegressor(
            n_estimators=160,
            min_samples_leaf=2,
            random_state=seed,
            n_jobs=1,
        ),
        label="Extra Trees",
        family="tree_ensemble",
        description="Ensemble d'arbres fortement randomisés.",
    )
    zoo.register(
        "hist_gradient_boosting",
        lambda: HistGradientBoostingRegressor(
            max_iter=160,
            learning_rate=0.06,
            l2_regularization=1.0,
            random_state=seed,
        ),
        label="Histogram Gradient Boosting",
        family="boosting",
        description="Boosting de gradients adapté aux relations non linéaires.",
    )
    zoo.register(
        "mlp",
        lambda: Pipeline(
            [
                ("scale", StandardScaler()),
                (
                    "regressor",
                    MLPRegressor(
                        hidden_layer_sizes=(48, 24),
                        activation="relu",
                        solver="adam",
                        alpha=1e-4,
                        learning_rate_init=0.003,
                        max_iter=400,
                        n_iter_no_change=30,
                        early_stopping=False,
                        random_state=seed,
                    ),
                ),
            ]
        ),
        label="MLP (48-24)",
        family="neural_network",
        description=(
            "Réseau dense avec normalisation train-only; le bloc validation "
            "chronologique reste disponible pour la sélection externe."
        ),
    )
    return zoo


def _as_feature_matrix(
    values: Any,
    name: str,
    *,
    allow_unavailable_rows: bool = False,
) -> np.ndarray:
    try:
        matrix = np.asarray(values, dtype=float)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name} doit être une matrice numérique.") from error
    if matrix.ndim != 2 or matrix.shape[0] == 0 or matrix.shape[1] == 0:
        raise ValueError(f"{name} doit être une matrice 2D non vide.")
    if not allow_unavailable_rows and not np.isfinite(matrix).all():
        raise ValueError(f"{name} contient des valeurs non finies; nettoyage train requis.")
    return matrix


def benchmark_model_zoo(
    zoo: ModelZoo,
    x_train: Any,
    y_train: Sequence[float],
    x_eval: Any,
    y_eval: Sequence[float],
    sample_ids: Sequence,
    unit: str,
    model_names: Sequence[str] | None = None,
) -> ModelZooBenchmark:
    """Fit candidates on train and compare predictions on identical evaluation IDs.

    Training inputs and labels must be finite. Evaluation rows with one or more
    unavailable input features are not imputed: predictions for those rows stay
    NaN and the shared benchmark excludes them consistently for every model.
    """
    if not isinstance(zoo, ModelZoo):
        raise TypeError("zoo doit être une instance de ModelZoo.")
    if not isinstance(unit, str) or not unit.strip():
        raise ValueError("L'unité physique doit être renseignée.")

    train_x = _as_feature_matrix(x_train, "x_train")
    eval_x = _as_feature_matrix(
        x_eval, "x_eval", allow_unavailable_rows=True
    )
    train_y = np.asarray(y_train, dtype=float).reshape(-1)
    eval_y = np.asarray(y_eval, dtype=float).reshape(-1)
    ids = np.asarray(sample_ids, dtype=object).reshape(-1)

    if len(train_x) != len(train_y) or not len(train_y):
        raise ValueError("Tailles incohérentes ou bloc train vide.")
    if not np.isfinite(train_y).all():
        raise ValueError("y_train contient des valeurs non finies.")
    if train_x.shape[1] != eval_x.shape[1]:
        raise ValueError("x_train et x_eval doivent avoir le même nombre de variables.")
    if len(eval_x) != len(eval_y) or len(eval_y) != len(ids):
        raise ValueError("x_eval, y_eval et sample_ids doivent avoir la même longueur.")
    if not len(eval_y):
        raise ValueError("Le bloc d'évaluation est vide.")

    available_eval_rows = np.isfinite(eval_x).all(axis=1)
    if not available_eval_rows.any():
        raise ValueError("Aucune ligne d'évaluation ne possède toutes ses variables.")

    selected_names = zoo.names if model_names is None else tuple(model_names)
    if not selected_names:
        raise ValueError("Au moins un modèle doit être demandé.")
    if len(selected_names) != len(set(selected_names)):
        raise ValueError("La liste des modèles demandés contient des doublons.")

    predictions: dict[str, np.ndarray] = {}
    fitted_estimators: dict[str, Any] = {}
    runtime: dict[str, dict[str, float | int]] = {}
    failed_models: dict[str, str] = {}

    for name in selected_names:
        fit_seconds = 0.0
        predict_seconds = 0.0
        try:
            estimator = zoo.build(name)
            started = time.perf_counter()
            estimator.fit(train_x, train_y)
            fit_seconds = time.perf_counter() - started

            started = time.perf_counter()
            raw_prediction = np.asarray(
                estimator.predict(eval_x[available_eval_rows]), dtype=float
            ).reshape(-1)
            predict_seconds = time.perf_counter() - started
            if len(raw_prediction) != int(available_eval_rows.sum()):
                raise ValueError("Le nombre de prédictions ne correspond pas au bloc eval.")

            aligned_prediction = np.full(len(eval_y), np.nan, dtype=float)
            aligned_prediction[available_eval_rows] = raw_prediction
            predictions[name] = aligned_prediction
            fitted_estimators[name] = estimator
            runtime[name] = {
                "fit_seconds": float(fit_seconds),
                "predict_seconds": float(predict_seconds),
                "total_seconds": float(fit_seconds + predict_seconds),
                "n_train": int(len(train_y)),
                "n_eval_rows": int(len(eval_y)),
                "n_eval_rows_with_complete_features": int(available_eval_rows.sum()),
            }
        except Exception as error:
            runtime[name] = {
                "fit_seconds": float(fit_seconds),
                "predict_seconds": float(predict_seconds),
                "total_seconds": float(fit_seconds + predict_seconds),
                "n_train": int(len(train_y)),
                "n_eval_rows": int(len(eval_y)),
                "n_eval_rows_with_complete_features": int(available_eval_rows.sum()),
            }
            failed_models[name] = f"{type(error).__name__}: {error}"

    if not predictions:
        detail = "; ".join(f"{name}: {error}" for name, error in failed_models.items())
        raise RuntimeError(f"Aucun modèle n'a pu être évalué. {detail}")

    from .benchmark import compare_regression_predictions

    comparison = compare_regression_predictions(
        y_true=eval_y,
        predictions=predictions,
        sample_ids=ids,
        unit=unit,
    )
    return ModelZooBenchmark(
        comparison=comparison,
        runtime=runtime,
        failed_models=failed_models,
        model_descriptions=zoo.describe(tuple(predictions)),
        predictions=predictions,
        fitted_estimators=fitted_estimators,
    )
