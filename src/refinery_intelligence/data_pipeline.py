"""Leakage-aware preparation helpers shared by refinery-unit experiments.

The caller must split chronologically before cleaning each partition. This keeps
forward filling bounded to the partition being prepared and prevents validation
or test rows from borrowing values from an earlier partition.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Mapping, Sequence

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class DatasetSpec:
    """Explicit schema for one unit's time-series dataset."""

    unit: str
    timestamp_col: str
    target_col: str
    feature_cols: tuple[str, ...]
    group_cols: tuple[str, ...] = ()
    invalid_values: Mapping[str, tuple[float, ...]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.unit.strip():
            raise ValueError("Le nom de l'unité ne peut pas être vide.")
        if not self.timestamp_col or not self.target_col:
            raise ValueError("Les colonnes temps et cible sont obligatoires.")
        if not self.feature_cols:
            raise ValueError("Au moins une variable d'entrée est requise.")
        columns = [self.timestamp_col, self.target_col, *self.feature_cols, *self.group_cols]
        if len(columns) != len(set(columns)):
            raise ValueError("Les colonnes temps, cible, entrées et groupes doivent être distinctes.")
        unknown_markers = set(self.invalid_values) - set(columns)
        if unknown_markers:
            raise ValueError(f"Marqueurs invalides définis pour des colonnes inconnues: {sorted(unknown_markers)}")


@dataclass(frozen=True)
class DataQualityReport:
    """Counts describing the transformations applied to one partition."""

    unit: str
    rows_before: int
    rows_after: int
    exact_duplicates_removed: int
    missing_features_before_fill: dict[str, int]
    repaired_features: dict[str, int]
    missing_target: int
    eligible_rows: int

    def to_dict(self) -> dict:
        return asdict(self)


def chronological_split_by_timestamp(
    frame: pd.DataFrame,
    timestamp_col: str,
    train_fraction: float = 0.70,
    validation_fraction: float = 0.15,
) -> dict[str, pd.DataFrame]:
    """Split by globally unique timestamps, keeping simultaneous stations together.

    The split is performed before target filtering, so every station that shares
    a timestamp is assigned to the same partition.
    """
    if timestamp_col not in frame.columns:
        raise KeyError(f"Colonne temporelle absente: {timestamp_col}")
    if not (
        0 < train_fraction < 1
        and 0 < validation_fraction < 1
        and train_fraction + validation_fraction < 1
    ):
        raise ValueError("Fractions invalides: train + validation doit être inférieur à 1.")

    timestamps = pd.to_datetime(frame[timestamp_col], errors="coerce", utc=True)
    if timestamps.isna().any():
        raise ValueError("Les horodatages absents ou illisibles doivent être corrigés avant le split.")

    unique_times = pd.Index(timestamps.unique()).sort_values()
    if len(unique_times) < 3:
        raise ValueError("Au moins trois horodatages distincts sont requis.")

    train_end = max(1, int(np.floor(len(unique_times) * train_fraction)))
    validation_end = max(
        train_end + 1,
        int(np.floor(len(unique_times) * (train_fraction + validation_fraction))),
    )
    if validation_end >= len(unique_times):
        raise ValueError("Pas assez d'horodatages pour créer trois partitions non vides.")

    partitions = {
        "train": unique_times[:train_end],
        "validation": unique_times[train_end:validation_end],
        "test": unique_times[validation_end:],
    }
    result = {
        name: frame.loc[timestamps.isin(values)].copy()
        for name, values in partitions.items()
    }
    if any(part.empty for part in result.values()):
        raise ValueError("Le split produit une partition vide.")
    return result


def clean_timeseries_partition(
    frame: pd.DataFrame,
    spec: DatasetSpec,
    max_forward_fill: int = 3,
    max_time_gap: str | pd.Timedelta | None = None,
) -> tuple[pd.DataFrame, DataQualityReport]:
    """Clean one already-split partition without imputing its target.

    * Conflicting duplicate keys are rejected; exact duplicate rows are counted
      and removed.
    * Invalid markers and infinities become missing values.
    * Only input features receive bounded causal forward filling.
    * Filling is isolated by group (for example, station or equipment).
    * An optional time-gap limit prevents carrying values across long outages.
    * Original-missing and repaired masks remain in the returned frame.
    """
    if max_forward_fill < 0:
        raise ValueError("max_forward_fill doit être positif ou nul.")

    required = {
        spec.timestamp_col,
        spec.target_col,
        *spec.feature_cols,
        *spec.group_cols,
    }
    missing_columns = sorted(required - set(frame.columns))
    if missing_columns:
        raise KeyError(f"Colonnes requises absentes: {missing_columns}")

    reserved = {
        "__target_missing__",
        "__eligible_for_training__",
        *[f"__missing_feature__{name}" for name in spec.feature_cols],
        *[f"__repaired_feature__{name}" for name in spec.feature_cols],
    }
    collisions = sorted(reserved.intersection(frame.columns))
    if collisions:
        raise ValueError(f"Colonnes réservées déjà présentes: {collisions}")

    out = frame.copy().reset_index(drop=True)
    rows_before = len(out)
    out[spec.timestamp_col] = pd.to_datetime(
        out[spec.timestamp_col], errors="coerce", utc=True
    )
    if out[spec.timestamp_col].isna().any():
        raise ValueError("Horodatages absents ou illisibles: nettoyage interrompu.")

    key_cols = [*spec.group_cols, spec.timestamp_col]
    duplicate_mask = out.duplicated(key_cols, keep=False)
    value_cols = [name for name in out.columns if name not in key_cols]
    if duplicate_mask.any():
        grouper = key_cols[0] if len(key_cols) == 1 else key_cols
        for _, duplicate_group in out.loc[duplicate_mask].groupby(
            grouper, sort=False, dropna=False
        ):
            if value_cols and any(
                duplicate_group[column].nunique(dropna=False) > 1
                for column in value_cols
            ):
                first = duplicate_group.iloc[0]
                key = {column: str(first[column]) for column in key_cols}
                raise ValueError(f"Horodatage dupliqué avec valeurs contradictoires: {key}")

    exact_duplicates_removed = int(out.duplicated(key_cols, keep="first").sum())
    out = out.drop_duplicates(subset=key_cols, keep="first").copy()
    out = out.sort_values([*spec.group_cols, spec.timestamp_col], kind="mergesort")
    out = out.reset_index(drop=True)

    numeric_cols = [*spec.feature_cols, spec.target_col]
    for column in numeric_cols:
        values = pd.to_numeric(out[column], errors="coerce").astype(float)
        values = values.replace([np.inf, -np.inf], np.nan)
        for marker in spec.invalid_values.get(column, ()):
            values = values.mask(values == float(marker))
        out[column] = values

    original_missing = {
        column: ~np.isfinite(out[column].to_numpy(dtype=float))
        for column in spec.feature_cols
    }
    missing_features_before_fill = {
        column: int(mask.sum()) for column, mask in original_missing.items()
    }
    target_missing = ~np.isfinite(out[spec.target_col].to_numpy(dtype=float))

    if max_forward_fill > 0 and len(out):
        if spec.group_cols:
            grouper = (
                spec.group_cols[0] if len(spec.group_cols) == 1 else list(spec.group_cols)
            )
            position_groups = out.groupby(
                grouper, sort=False, dropna=False
            ).indices.values()
        else:
            position_groups = [np.arange(len(out))]

        gap_limit = None if max_time_gap is None else pd.Timedelta(max_time_gap)
        if gap_limit is not None and gap_limit <= pd.Timedelta(0):
            raise ValueError("max_time_gap doit être strictement positif.")

        for positions in position_groups:
            positions = np.asarray(positions, dtype=int)
            if not len(positions):
                continue
            if gap_limit is None or len(positions) < 2:
                chunks = [positions]
            else:
                group_times = out.iloc[positions][spec.timestamp_col].reset_index(drop=True)
                gap_breaks = np.flatnonzero(
                    (group_times.diff() > gap_limit).fillna(False).to_numpy()
                )
                chunks = np.split(positions, gap_breaks)

            for chunk in chunks:
                if len(chunk):
                    out.loc[chunk, list(spec.feature_cols)] = (
                        out.loc[chunk, list(spec.feature_cols)].ffill(limit=max_forward_fill)
                    )

    repaired_features = {}
    complete_masks = []
    for column in spec.feature_cols:
        after = np.isfinite(out[column].to_numpy(dtype=float))
        repaired = original_missing[column] & after
        out[f"__missing_feature__{column}"] = original_missing[column]
        out[f"__repaired_feature__{column}"] = repaired
        repaired_features[column] = int(repaired.sum())
        complete_masks.append(after)

    features_complete = np.column_stack(complete_masks).all(axis=1)
    out["__target_missing__"] = target_missing
    out["__eligible_for_training__"] = (~target_missing) & features_complete

    report = DataQualityReport(
        unit=spec.unit,
        rows_before=rows_before,
        rows_after=len(out),
        exact_duplicates_removed=exact_duplicates_removed,
        missing_features_before_fill=missing_features_before_fill,
        repaired_features=repaired_features,
        missing_target=int(target_missing.sum()),
        eligible_rows=int(out["__eligible_for_training__"].sum()),
    )
    return out, report
