"""Causal Catalyst State Observer (CSO) for the unmeasured catalyst activity."""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from typing import Iterable
import numpy as np
import pandas as pd
from sklearn.linear_model import HuberRegressor

RX_COLUMNS = ("RX1", "RX2", "RX3", "RX4")


@dataclass(frozen=True)
class ObserverConfig:
    threshold_quantile: float = 0.04
    rx_window: int = 3
    debit_window: int = 5
    persistence_window: int = 5
    low_samples_to_trigger: int = 3
    clear_samples_to_end: int = 5
    ewma_span: int = 12
    max_age_samples: int = 1500
    invalid_tag: float = -9999.0


class CatalystStateObserver:
    """Estimate catalyst condition using only RX1–RX4 and debit.

    The Huber trend and low-residual threshold are fitted on training inputs.
    transform() uses trailing windows only and retains state across consecutive chunks.
    """
    def __init__(self, config: ObserverConfig | None = None):
        self.config = config or ObserverConfig()
        self.is_fitted_ = False
        self._reset_state()

    @staticmethod
    def _safe_frame(frame: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
        missing = [column for column in columns if column not in frame.columns]
        if missing:
            raise KeyError(f"Entrées CSO absentes : {missing}")
        clean = frame.loc[:, list(columns)].astype(float).copy()
        return clean.replace([np.inf, -np.inf, -9999.0], np.nan)

    def fit(self, x_train: pd.DataFrame) -> "CatalystStateObserver":
        if len(x_train) < 100:
            raise ValueError("Le CSO exige au moins 100 observations d'apprentissage")
        if not 0 < self.config.threshold_quantile < 0.25:
            raise ValueError("Le quantile de seuil doit appartenir à ]0, 0.25[")
        raw = self._safe_frame(x_train, (*RX_COLUMNS, "debit"))
        rx_medians = np.column_stack([
            raw[column].rolling(self.config.rx_window, min_periods=1).median().to_numpy(float)
            for column in RX_COLUMNS
        ])
        with np.errstate(all="ignore"):
            temperature = np.nanmedian(rx_medians, axis=1)
        debit = raw["debit"].rolling(self.config.debit_window, min_periods=1).median().to_numpy(float)
        valid = np.isfinite(temperature) & np.isfinite(debit)
        if int(valid.sum()) < 50:
            raise ValueError("Pas assez de couples température-débit valides pour ajuster le CSO")
        self.initial_temperature_ = float(np.nanmedian(temperature))
        self.initial_debit_ = float(np.nanmedian(debit))
        debit_fit = pd.Series(debit).ffill().fillna(self.initial_debit_).to_numpy(float)
        self.trend_model_ = HuberRegressor(epsilon=1.5).fit(debit[valid, None], temperature[valid])
        residual = pd.Series(temperature).ffill().fillna(self.initial_temperature_).to_numpy(dtype=float, copy=True)
        residual -= self.trend_model_.predict(debit_fit[:, None])
        self.residual_threshold_ = float(np.quantile(residual[np.isfinite(residual)],
                                                     self.config.threshold_quantile))
        self.training_rows_ = int(len(x_train))
        self.is_fitted_ = True
        self._reset_state()
        return self

    def _reset_state(self) -> None:
        self._rx_history = [deque(maxlen=self.config.rx_window) for _ in RX_COLUMNS]
        self._debit_history = deque(maxlen=self.config.debit_window)
        self._low_history = deque(maxlen=self.config.persistence_window)
        self._active, self._clear_count, self._age = False, 0, 0
        self._previous_active = False
        self._last_temperature = getattr(self, "initial_temperature_", np.nan)
        self._last_debit = getattr(self, "initial_debit_", np.nan)
        self._ewma = self._previous_residual = None
        self.samples_seen_ = 0

    def reset_state(self) -> None:
        if not self.is_fitted_:
            raise RuntimeError("Appelez fit() avant reset_state()")
        self._reset_state()

    @staticmethod
    def _median(values: Iterable[float], fallback: float) -> float:
        finite = np.asarray(list(values), dtype=float)
        finite = finite[np.isfinite(finite)]
        return float(np.median(finite)) if finite.size else float(fallback)

    def _step(self, row: pd.Series) -> dict[str, float]:
        values = []
        for column, history in zip(RX_COLUMNS, self._rx_history):
            value = float(row[column]) if pd.notna(row[column]) else np.nan
            if not np.isfinite(value) or value == self.config.invalid_tag:
                value = np.nan
            history.append(value)
            values.append(self._median(history, self._last_temperature))
        available = [value for value, history in zip(values, self._rx_history)
                     if any(np.isfinite(x) for x in history)]
        temperature = float(np.median(available)) if available else self._last_temperature
        if np.isfinite(temperature):
            self._last_temperature = temperature
        debit_value = float(row["debit"]) if pd.notna(row["debit"]) else np.nan
        if not np.isfinite(debit_value) or debit_value == self.config.invalid_tag:
            debit_value = np.nan
        self._debit_history.append(debit_value)
        debit = self._median(self._debit_history, self._last_debit)
        if np.isfinite(debit):
            self._last_debit = debit
        residual = float(temperature - self.trend_model_.predict(np.asarray([[debit]]))[0])
        low = residual < self.residual_threshold_
        self._low_history.append(bool(low))
        persistent = sum(self._low_history) >= self.config.low_samples_to_trigger
        if persistent:
            self._active, self._clear_count = True, 0
        elif self._active:
            self._clear_count += 1
            if self._clear_count >= self.config.clear_samples_to_end:
                self._active, self._clear_count = False, 0
        if self._active:
            self._age = 0
        elif self._previous_active:
            self._age = 1
        elif self.samples_seen_:
            self._age += 1
        self._previous_active = self._active
        alpha = 2.0 / (self.config.ewma_span + 1.0)
        self._ewma = residual if self._ewma is None else alpha * residual + (1-alpha) * self._ewma
        slope = 0.0 if self._previous_residual is None else residual - self._previous_residual
        self._previous_residual = residual
        self.samples_seen_ += 1
        return {"cat_age_log": float(np.log1p(min(self._age, self.config.max_age_samples))),
                "regen_observer": float(self._active), "common_mode_residual": residual,
                "common_mode_ewma": float(self._ewma), "common_mode_slope": float(slope)}

    def transform(self, x: pd.DataFrame, *, reset: bool = False) -> pd.DataFrame:
        if not self.is_fitted_:
            raise RuntimeError("Appelez fit() avant transform()")
        if reset:
            self.reset_state()
        raw = self._safe_frame(x, (*RX_COLUMNS, "debit"))
        rows = [self._step(row) for _, row in raw.iterrows()]
        return pd.DataFrame(rows, index=x.index)

    def metadata(self) -> dict:
        if not self.is_fitted_:
            raise RuntimeError("Le CSO n'est pas ajusté")
        return {"training_rows": self.training_rows_,
                "threshold_quantile": self.config.threshold_quantile,
                "residual_threshold": self.residual_threshold_,
                "debit_trend_slope": float(self.trend_model_.coef_[0]),
                "debit_trend_intercept": float(self.trend_model_.intercept_)}
