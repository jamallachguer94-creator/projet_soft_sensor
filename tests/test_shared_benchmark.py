import numpy as np
import pytest

from refinery_intelligence.benchmark import compare_regression_predictions


def test_models_are_compared_on_identical_finite_sample_ids():
    result = compare_regression_predictions(
        y_true=[1, 2, 3, 4],
        predictions={
            "linear": [1, 3, 3, 4],
            "mlp": [1, 2, np.nan, 5],
        },
        sample_ids=["a", "b", "c", "d"],
        unit="RON",
    )
    assert result["n_input"] == 4
    assert result["n_common"] == 3
    assert result["n_excluded_from_common"] == 1
    assert result["models"]["linear"]["n"] == result["models"]["mlp"]["n"] == 3
    assert result["models"]["mlp"]["missing_predictions_on_labelled_rows"] == 1
    assert len(result["sample_ids_sha256"]) == 64


def test_comparison_rejects_duplicate_ids_and_inconsistent_lengths():
    with pytest.raises(ValueError, match="uniques"):
        compare_regression_predictions([1, 2], {"m": [1, 2]}, ["x", "x"], "RON")
    with pytest.raises(ValueError, match="Longueur"):
        compare_regression_predictions([1, 2], {"m": [1]}, ["x", "y"], "RON")


def test_undefined_statistics_are_null_not_fabricated_zero():
    result = compare_regression_predictions(
        y_true=[2, 2, 2],
        predictions={"flat": [2, 2, 3]},
        sample_ids=[1, 2, 3],
        unit="C4",
    )
    assert result["models"]["flat"]["R"] is None
    assert result["models"]["flat"]["R2"] is None
