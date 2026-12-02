"""Transparent linear, MLP and fuzzy local models for the RON case."""
from __future__ import annotations
import copy
import warnings
from dataclasses import dataclass
import numpy as np
from scipy.special import expit
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPRegressor
from .config import MLP_BATCH_SIZE, MLP_MAX_EPOCHS, MLP_PATIENCE


class LinearModel:
    def fit(self, x, y):
        matrix, target = np.asarray(x, float), np.asarray(y, float).reshape(-1)
        self.coefficients_ = np.linalg.lstsq(np.column_stack([np.ones(len(matrix)), matrix]),
                                             target, rcond=None)[0]
        return self

    def predict(self, x):
        matrix = np.asarray(x, float)
        return self.coefficients_[0] + matrix @ self.coefficients_[1:]


class EarlyStopMLP:
    """One-hidden-layer MLP, normalized on train only and stopped on a separate block."""
    def __init__(self, hidden=13, seed=0, max_epochs=MLP_MAX_EPOCHS,
                 patience=MLP_PATIENCE, learning_rate=0.004):
        self.hidden, self.seed = int(hidden), int(seed)
        self.max_epochs, self.patience = int(max_epochs), int(patience)
        self.learning_rate = float(learning_rate)

    def fit(self, x_train, y_train, x_stop, y_stop):
        x_train, x_stop = np.asarray(x_train, float), np.asarray(x_stop, float)
        y_train, y_stop = np.asarray(y_train, float).reshape(-1), np.asarray(y_stop, float).reshape(-1)
        if len(x_train) != len(y_train) or len(x_stop) != len(y_stop):
            raise ValueError("Tailles incohérentes entre X et y")
        if len(x_train) < 20 or len(x_stop) < 10:
            raise ValueError("Blocs insuffisants pour entraîner le MLP")
        self.x_mean_ = x_train.mean(axis=0)
        self.x_scale_ = x_train.std(axis=0)
        self.x_scale_[self.x_scale_ < 1e-12] = 1.0
        self.y_mean_, self.y_scale_ = float(y_train.mean()), float(y_train.std()) or 1.0
        train_x, stop_x = (x_train - self.x_mean_) / self.x_scale_, (x_stop - self.x_mean_) / self.x_scale_
        train_y, stop_y = (y_train - self.y_mean_) / self.y_scale_, (y_stop - self.y_mean_) / self.y_scale_
        network = MLPRegressor(hidden_layer_sizes=(self.hidden,), activation="tanh", solver="adam",
                               learning_rate_init=self.learning_rate,
                               batch_size=min(MLP_BATCH_SIZE, len(train_x)), alpha=1e-4,
                               random_state=self.seed)
        best_score, wait, best_weights = np.inf, 0, None
        self.validation_curve_ = []
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            for _ in range(self.max_epochs):
                network.partial_fit(train_x, train_y)
                score = float(np.mean((network.predict(stop_x).reshape(-1) - stop_y) ** 2))
                self.validation_curve_.append(score)
                if score < best_score - 1e-10:
                    best_score, wait = score, 0
                    best_weights = (copy.deepcopy(network.coefs_), copy.deepcopy(network.intercepts_))
                else:
                    wait += 1
                    if wait >= self.patience:
                        break
        if best_weights is None:
            raise RuntimeError("Le MLP n'a pas produit de poids valides")
        network.coefs_, network.intercepts_ = best_weights
        self.network_ = network
        self.best_epoch_ = int(np.argmin(self.validation_curve_)) + 1
        return self

    def predict(self, x):
        values = np.asarray(x, float)
        scaled = (values - self.x_mean_) / self.x_scale_
        return self.y_mean_ + self.y_scale_ * self.network_.predict(scaled).reshape(-1)


@dataclass
class FuzzyLocalModel:
    low: object
    high: object
    debit_column: int
    center: float
    slope: float = 2.5
    hard_switch: bool = False

    def predict(self, x):
        matrix = np.asarray(x, float)
        low_pred, high_pred = self.low.predict(matrix), self.high.predict(matrix)
        debit = matrix[:, self.debit_column]
        if self.hard_switch:
            return np.where(debit >= self.center, high_pred, low_pred)
        weight = expit((debit - self.center) / max(self.slope, 1e-6))
        return (1.0 - weight) * low_pred + weight * high_pred


def fit_reference_models(x_train, y_train, x_stop, y_stop, debit_train, debit_stop,
                         debit_column: int, center: float, seed: int):
    low_train, high_train = debit_train < center, debit_train >= center
    low_stop, high_stop = debit_stop < center, debit_stop >= center
    if min(low_train.sum(), high_train.sum(), low_stop.sum(), high_stop.sum()) < 30:
        raise ValueError("Un des deux régimes RON contient trop peu d'échantillons")
    models = {"Global linear": LinearModel().fit(x_train, y_train)}
    models["Local linear + fuzzy"] = FuzzyLocalModel(
        LinearModel().fit(x_train[low_train], y_train[low_train]),
        LinearModel().fit(x_train[high_train], y_train[high_train]),
        debit_column, center, 2.5, False)
    models["Global MLP (13)"] = EarlyStopMLP(13, seed=seed).fit(x_train, y_train, x_stop, y_stop)
    low_mlp = EarlyStopMLP(11, seed=seed).fit(
        x_train[low_train], y_train[low_train], x_stop[low_stop], y_stop[low_stop])
    high_mlp = EarlyStopMLP(14, seed=seed + 1).fit(
        x_train[high_train], y_train[high_train], x_stop[high_stop], y_stop[high_stop])
    models["Local MLP (hard switch)"] = FuzzyLocalModel(low_mlp, high_mlp, debit_column, center, 1e-3, True)
    models["Local MLP + fuzzy"] = FuzzyLocalModel(low_mlp, high_mlp, debit_column, center, 2.5, False)
    return models


def model_parameter_count(model) -> int:
    """Count fitted scalar parameters for transparent model comparison."""
    if isinstance(model, LinearModel):
        return int(np.asarray(model.coefficients_).size)
    if isinstance(model, EarlyStopMLP):
        return int(
            sum(np.asarray(weight).size for weight in model.network_.coefs_)
            + sum(np.asarray(bias).size for bias in model.network_.intercepts_)
        )
    if isinstance(model, FuzzyLocalModel):
        # Two additional scalar parameters define the fuzzy membership transition.
        return model_parameter_count(model.low) + model_parameter_count(model.high) + 2
    return 0
