import numpy as np
import pytest
from sklearn.linear_model import LinearRegression

from refinery_intelligence.model_zoo import (
    ModelZoo,
    benchmark_model_zoo,
    create_default_model_zoo,
)


def test_default_zoo_exposes_baselines_linear_tree_boosting_and_mlp():
    zoo = create_default_model_zoo(seed=17)
    assert {
        "mean_baseline",
        "linear_regression",
        "ridge",
        "random_forest",
        "extra_trees",
        "hist_gradient_boosting",
        "mlp",
    }.issubset(set(zoo.names))
    assert zoo.build("ridge") is not zoo.build("ridge")
    assert zoo.describe(["mlp"])[0]["family"] == "neural_network"


def test_model_zoo_rejects_duplicate_and_invalid_registrations():
    zoo = ModelZoo()
    zoo.register("linear", LinearRegression, family="linear")
    with pytest.raises(ValueError, match="déjà enregistré"):
        zoo.register("linear", LinearRegression)
    with pytest.raises(ValueError, match="identifiant"):
        zoo.register("../unsafe", LinearRegression)
    with pytest.raises(KeyError, match="Modèle inconnu"):
        zoo.build("missing")


def test_runner_trains_on_train_and_compares_same_eval_ids_without_imputation():
    rng = np.random.RandomState(23)
    features = rng.normal(size=(100, 4))
    target = 1.8 * features[:, 0] - 0.6 * features[:, 1] + 0.2 * features[:, 2]
    x_eval = features[75:].copy()
    x_eval[0, 0] = np.nan

    zoo = create_default_model_zoo(seed=23)
    result = benchmark_model_zoo(
        zoo=zoo,
        x_train=features[:75],
        y_train=target[:75],
        x_eval=x_eval,
        y_eval=target[75:],
        sample_ids=[f"eval-{i}" for i in range(25)],
        unit="RON",
        model_names=["mean_baseline", "linear_regression", "ridge", "extra_trees"],
    )

    assert result.comparison["n_input"] == 25
    assert result.comparison["n_common"] == 24
    assert result.comparison["n_excluded_from_common"] == 1
    assert result.comparison["models"]["ridge"]["n"] == 24
    assert np.isnan(result.predictions["ridge"][0])
    assert set(result.fitted_estimators) == {
        "mean_baseline",
        "linear_regression",
        "ridge",
        "extra_trees",
    }
    assert result.runtime["ridge"]["fit_seconds"] >= 0
    assert result.to_dict()["comparison"]["sample_ids_sha256"]


def test_runner_rejects_nonfinite_training_data_and_duplicate_model_names():
    zoo = create_default_model_zoo()
    with pytest.raises(ValueError, match="x_train"):
        benchmark_model_zoo(
            zoo, [[1.0], [np.nan]], [1.0, 2.0], [[3.0]], [3.0], ["a"], "C4",
            model_names=["ridge"],
        )

    with pytest.raises(ValueError, match="doublons"):
        benchmark_model_zoo(
            zoo, [[1.0], [2.0]], [1.0, 2.0], [[3.0]], [3.0], ["a"], "C4",
            model_names=["ridge", "ridge"],
        )


def test_runner_reports_a_failed_candidate_without_losing_successful_models():
    class BrokenEstimator:
        def fit(self, x, y):
            raise RuntimeError("synthetic failure")

        def predict(self, x):
            return np.zeros(len(x))

    zoo = ModelZoo()
    zoo.register("working", LinearRegression, family="linear")
    zoo.register("broken", BrokenEstimator, family="test")

    result = benchmark_model_zoo(
        zoo,
        [[0.0], [1.0], [2.0]],
        [0.0, 1.0, 2.0],
        [[3.0], [4.0]],
        [3.0, 4.0],
        ["a", "b"],
        "H2S",
    )

    assert "working" in result.comparison["models"]
    assert result.failed_models["broken"].startswith("RuntimeError")
    assert "broken" in result.runtime
