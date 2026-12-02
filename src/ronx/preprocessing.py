"""Préparation historique et construction des retards causaux.

Le Hampel centré correspond au traitement hors ligne du TP et utilise le passé/futur.
Il ne doit pas être présenté comme un filtre temps réel. Le CSO, lui, est causal.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from vendor.simulateurs import TAG_INVALIDE
from .config import DELAYS

MAD_TO_SIGMA = 1.4826


def _hampel_centered(values: pd.Series, window: int = 41, threshold: float = 6.0) -> np.ndarray:
    series = pd.Series(values, dtype=float)
    median = series.rolling(window, center=True, min_periods=5).median()
    deviation = (series - median).abs()
    local_mad = deviation.rolling(window, center=True, min_periods=5).median()
    global_floor = 0.5 * MAD_TO_SIGMA * float(np.nanmedian(np.abs(series - series.median())))
    scale = np.maximum(MAD_TO_SIGMA * local_mad.to_numpy(float), max(global_floor, 1e-12))
    return (deviation.to_numpy(float) > threshold * scale) & np.isfinite(series.to_numpy(float))


def _repair_short_gaps(frame: pd.DataFrame, max_gap: int = 3) -> pd.DataFrame:
    result = frame.astype(float).copy()
    for column in result.columns:
        values = result[column].to_numpy(float, copy=True)
        missing = ~np.isfinite(values)
        edges = np.diff(np.r_[0, missing.astype(int), 0])
        starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
        interpolated = pd.Series(values).interpolate(limit_area="inside").to_numpy(float)
        for start, end in zip(starts, ends):
            if end - start <= max_gap:
                values[start:end] = interpolated[start:end]
        result[column] = values
    return result


def clean_historical(frame: pd.DataFrame, window: int = 41, threshold: float = 6.0,
                     max_gap: int = 3) -> pd.DataFrame:
    clean = frame.astype(float).replace(TAG_INVALIDE, np.nan)
    for column in clean.columns:
        outliers = _hampel_centered(clean[column], window=window, threshold=threshold)
        clean.loc[outliers, column] = np.nan
    return _repair_short_gaps(clean, max_gap=max_gap)


def build_regressors(inputs: pd.DataFrame, delays: dict | None = None) -> pd.DataFrame:
    delays = DELAYS if delays is None else delays
    columns = {}
    for variable, lags in delays.items():
        if variable not in inputs.columns:
            raise KeyError(f"Variable absente des entrées : {variable}")
        for lag in lags:
            lag = int(lag)
            if lag < 0:
                raise ValueError(f"Retard négatif interdit pour {variable}: fuite du futur")
            columns[f"{variable}(k-{lag})"] = inputs[variable].shift(lag)
    return pd.DataFrame(columns, index=inputs.index)


def chronological_split(index, train_fraction: float = 0.50, validation_fraction: float = 0.15):
    values = np.asarray(index)
    if not (0 < train_fraction < 1 and 0 < validation_fraction < 1
            and train_fraction + validation_fraction < 1):
        raise ValueError("Fractions chronologiques invalides")
    train_end = int(train_fraction * len(values))
    validation_end = int((train_fraction + validation_fraction) * len(values))
    return values[:train_end], values[train_end:validation_end], values[validation_end:]


def split_validation_blocks(validation_index: np.ndarray, debit: np.ndarray, center: float,
                             block_size: int = 12):
    """Split validation into disjoint stop/selection/calibration blocks."""
    index, debit = np.asarray(validation_index), np.asarray(debit, dtype=float)
    if len(index) != len(debit) or len(index) < 30:
        raise ValueError("Bloc validation trop petit ou dimensions incohérentes")
    buckets = {"stop": [], "selection": [], "calibration": []}
    groups = {"low": [], "high": [], "transition": []}
    for start in range(0, len(index), block_size):
        end = min(start + block_size, len(index))
        block_debit = debit[start:end]
        transition_share = float(np.mean(np.abs(block_debit - center) < 7.0))
        if transition_share >= 0.20:
            zone = "transition"
        elif float(np.nanmedian(block_debit)) >= center:
            zone = "high"
        else:
            zone = "low"
        groups[zone].append(index[start:end])
    offset, names = 0, ("stop", "selection", "calibration")
    for zone in ("low", "high", "transition"):
        for number, block in enumerate(groups[zone]):
            buckets[names[(number + offset) % 3]].extend(block.tolist())
        offset = (offset + len(groups[zone])) % 3
    result = {name: np.asarray(sorted(values), dtype=index.dtype)
              for name, values in buckets.items()}
    if any(len(result[name]) < 10 for name in names):
        result = {"stop": index[0::3], "selection": index[1::3], "calibration": index[2::3]}
    sets = [set(result[name].tolist()) for name in names]
    if any(not sets[i].isdisjoint(sets[j]) for i in range(3) for j in range(i + 1, 3)):
        raise RuntimeError("Les sous-blocs de validation se chevauchent")
    if set.union(*sets) != set(index.tolist()):
        raise RuntimeError("Des échantillons validation ont été perdus")
    return result
