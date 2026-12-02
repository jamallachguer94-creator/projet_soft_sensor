import numpy as np
import pandas as pd
from ronx.observer import CatalystStateObserver


def make_inputs(n=600, seed=8):
    rng=np.random.default_rng(seed)
    debit=np.where((np.arange(n)//100)%2==0,65.,95.)
    common=500+.15*(debit-80)+2*np.sin(np.arange(n)/30)
    regen=np.zeros(n); regen[240:275]=-20
    return pd.DataFrame({**{f"RX{i}":common+regen+rng.normal(0,.6,n) for i in range(1,5)},
                         "debit":debit+rng.normal(0,.4,n)})


def test_observer_is_finite():
    x=make_inputs(); obs=CatalystStateObserver().fit(x.iloc[:180])
    f=obs.transform(x,reset=True)
    assert f.shape==(len(x),5)
    assert np.isfinite(f.to_numpy()).all()


def test_future_changes_do_not_change_past_features():
    x=make_inputs(); obs=CatalystStateObserver().fit(x.iloc[:180])
    first=obs.transform(x,reset=True)
    changed=x.copy(); changed.loc[400:,["RX1","RX2","RX3","RX4","debit"]]+=20
    second=obs.transform(changed,reset=True)
    np.testing.assert_allclose(first.iloc[:400],second.iloc[:400],atol=1e-10)


def test_streaming_chunks_match_single_pass():
    x=make_inputs(); obs=CatalystStateObserver().fit(x.iloc[:180])
    one=obs.transform(x,reset=True)
    obs.reset_state()
    chunks=pd.concat([obs.transform(x.iloc[:333]),obs.transform(x.iloc[333:])])
    np.testing.assert_allclose(one.to_numpy(),chunks.to_numpy(),atol=1e-10)
