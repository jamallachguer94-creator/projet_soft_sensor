import numpy as np
import pandas as pd
import pytest
from ronx.preprocessing import build_regressors, chronological_split, split_validation_blocks

def test_negative_lag_is_rejected():
    with pytest.raises(ValueError):
        build_regressors(pd.DataFrame({"u":[1.,2.,3.]}), {"u":[-1]})

def test_lag_uses_only_past_samples():
    x = pd.DataFrame({"u":[10.,20.,30.,40.]})
    r = build_regressors(x, {"u":[1,2]})
    assert np.isnan(r.loc[0,"u(k-1)"])
    assert r.loc[2,"u(k-1)"] == 20.
    assert r.loc[2,"u(k-2)"] == 10.

def test_chronological_split():
    a,v,c = chronological_split(np.arange(100), .5, .15)
    assert (len(a),len(v),len(c)) == (50,15,35)
    assert a[-1] < v[0] < v[-1] < c[0]

def test_validation_blocks_are_disjoint_and_complete():
    ix=np.arange(1000,1120)
    debit=np.r_[np.full(40,65.),np.linspace(65,95,40),np.full(40,95.)]
    split=split_validation_blocks(ix,debit,80.,8)
    sets=[set(split[k]) for k in ("stop","selection","calibration")]
    assert all(not sets[i]&sets[j] for i in range(3) for j in range(i+1,3))
    assert set.union(*sets)==set(ix)
