import numpy as np
import pandas as pd
import pytest

from refinery_intelligence.data_pipeline import (
    DatasetSpec,
    chronological_split_by_timestamp,
    clean_timeseries_partition,
)


def test_global_timestamp_split_keeps_simultaneous_stations_together():
    times = pd.date_range("2026-01-01", periods=10, freq="h", tz="UTC")
    frame = pd.DataFrame(
        [(time, station, i) for i, time in enumerate(times) for station in ("A", "B")],
        columns=["timestamp", "station", "target"],
    )
    splits = chronological_split_by_timestamp(
        frame, "timestamp", train_fraction=0.6, validation_fraction=0.2
    )
    assert [len(splits[name]) for name in ("train", "validation", "test")] == [12, 4, 4]
    for name, part in splits.items():
        counts = part.groupby("timestamp")["station"].nunique()
        assert (counts == 2).all()
    assert splits["train"]["timestamp"].max() < splits["validation"]["timestamp"].min()
    assert splits["validation"]["timestamp"].max() < splits["test"]["timestamp"].min()


def test_split_rejects_invalid_timestamps_and_bad_fractions():
    frame = pd.DataFrame({"timestamp": ["2026-01-01", None, "2026-01-03"]})
    with pytest.raises(ValueError):
        chronological_split_by_timestamp(frame, "timestamp")
    frame["timestamp"] = pd.date_range("2026-01-01", periods=3, freq="h")
    with pytest.raises(ValueError):
        chronological_split_by_timestamp(frame, "timestamp", 0.8, 0.3)


def test_cleaning_is_bounded_causal_grouped_and_never_fills_target():
    frame = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(
                [
                    "2026-01-01 00:00",
                    "2026-01-01 00:15",
                    "2026-01-01 00:30",
                    "2026-01-01 00:45",
                    "2026-01-01 03:00",
                ],
                utc=True,
            ),
            "station": ["A"] * 5,
            "temperature": [10.0, np.nan, np.nan, 40.0, -999.0],
            "target": [1.0, np.nan, 3.0, np.nan, 5.0],
        }
    )
    spec = DatasetSpec(
        unit="nox",
        timestamp_col="timestamp",
        target_col="target",
        feature_cols=("temperature",),
        group_cols=("station",),
        invalid_values={"temperature": (-999.0,)},
    )
    clean, report = clean_timeseries_partition(
        frame, spec, max_forward_fill=1, max_time_gap="30min"
    )
    assert clean.loc[1, "temperature"] == 10.0
    assert np.isnan(clean.loc[2, "temperature"])
    assert np.isnan(clean.loc[4, "temperature"])
    assert clean.loc[1, "__missing_feature__temperature"]
    assert clean.loc[1, "__repaired_feature__temperature"]
    assert np.isnan(clean.loc[1, "target"])
    assert clean.loc[1, "__target_missing__"]
    assert report.missing_features_before_fill["temperature"] == 3
    assert report.repaired_features["temperature"] == 1
    assert report.missing_target == 2


def test_conflicting_duplicate_timestamps_are_rejected():
    frame = pd.DataFrame(
        {
            "timestamp": ["2026-01-01", "2026-01-01"],
            "station": ["A", "A"],
            "temperature": [10.0, 11.0],
            "target": [1.0, 1.0],
        }
    )
    spec = DatasetSpec(
        unit="nox",
        timestamp_col="timestamp",
        target_col="target",
        feature_cols=("temperature",),
        group_cols=("station",),
    )
    with pytest.raises(ValueError, match="contradictoires"):
        clean_timeseries_partition(frame, spec)


def test_exact_duplicate_rows_are_removed_and_reported():
    frame = pd.DataFrame(
        {
            "timestamp": ["2026-01-01", "2026-01-01"],
            "temperature": [10.0, 10.0],
            "target": [1.0, 1.0],
        }
    )
    spec = DatasetSpec(
        unit="ron",
        timestamp_col="timestamp",
        target_col="target",
        feature_cols=("temperature",),
    )
    clean, report = clean_timeseries_partition(frame, spec)
    assert len(clean) == 1
    assert report.exact_duplicates_removed == 1
