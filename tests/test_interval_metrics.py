import numpy as np
import pytest

from ronx.metrics import interval_metrics


def test_interval_metrics_reports_coverage_and_directional_misses():
    result = interval_metrics(
        y=[0.0, 1.0, 2.0, 3.0],
        lower=[0.5, 0.5, 1.5, 2.5],
        upper=[1.5, 1.5, 2.5, 2.5],
    )
    assert result == {
        "n": 4,
        "coverage": 0.5,
        "below_lower": 1,
        "above_upper": 1,
    }


def test_interval_metrics_ignores_nonfinite_rows_but_checks_shapes():
    result = interval_metrics(
        y=[1.0, np.nan, 3.0],
        lower=[0.0, 0.0, 4.0],
        upper=[2.0, 2.0, 5.0],
    )
    assert result["n"] == 2
    assert result["coverage"] == 0.5
    with pytest.raises(ValueError, match="même forme"):
        interval_metrics([1.0, 2.0], [0.0], [2.0, 3.0])
    with pytest.raises(ValueError, match="dépasser"):
        interval_metrics([1.0], [2.0], [1.0])
    with pytest.raises(ValueError, match="Aucune observation"):
        interval_metrics([np.nan], [0.0], [1.0])
