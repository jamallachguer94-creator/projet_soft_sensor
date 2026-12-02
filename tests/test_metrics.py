import numpy as np
from ronx.metrics import conformal_quantile, operating_zone, regression_metrics

def test_metrics_and_bias():
    m=regression_metrics([1,2,3],[1,2,4])
    assert m["RMSE"] > 0 and m["bias"] > 0

def test_conformal_quantile():
    assert conformal_quantile(np.arange(1.,11.),.20) == 9.

def test_regime_transition():
    assert operating_zone([65,80,95],80,7).tolist()==["low","transition","high"]
