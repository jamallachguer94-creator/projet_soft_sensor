import numpy as np

from ronx.metrics import regression_metrics, residual_diagnostics
from ronx.models import LinearModel, model_parameter_count


def test_linear_parameter_count_matches_intercept_and_coefficients():
    model = LinearModel().fit(
        np.array([[0.0], [1.0], [2.0]]),
        np.array([1.0, 3.0, 5.0]),
    )
    assert model_parameter_count(model) == 2


def test_extended_regression_metrics_include_r2_and_residual_dispersion():
    result = regression_metrics([1, 2, 3], [1, 2, 4])
    assert result["R2"] < 1.0
    assert result["RMSE"] > 0
    assert result["residual_std"] > 0
    diagnostics = residual_diagnostics([1, 2, 3, 4], [1, 2, 3.5, 4])
    assert diagnostics["n"] == 4
    assert -1 <= diagnostics["autocorrelation_lag1"] <= 1
