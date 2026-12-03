"""Autocorrection du TP. À lancer après chaque phase : python -m pytest test_autocorrection.py -k phase1 -v

Réussir ces tests prouve que vos fonctions sont correctes. La note dépend aussi de votre rapport :
interprétation des résultats, choix de conception et réponses aux questions.
"""
import importlib
import os

import numpy as np
import pandas as pd
import pytest

ms = importlib.import_module(os.environ.get("TP_MODULE", "mon_softsensor"))


def _rng(n=0):
    return np.random.default_rng(1234 + n)


# ------------------------------------------------------------------ Phase 1
def test_phase1_marquer_invalides():
    df = pd.DataFrame({"a": [1.0, -9999.0, 3.0], "b": [-9999.0, 2.0, 3.0]})
    copie = df.copy()
    r = ms.marquer_invalides(df)
    assert r["a"].isna().tolist() == [False, True, False]
    assert r["b"].isna().tolist() == [True, False, False]
    pd.testing.assert_frame_equal(df, copie, obj="df ne doit pas être modifié")


def test_phase1_3sigma_trouve_un_pic_et_ignore_les_nan():
    x = _rng().normal(0, 1, 1000)
    x[10] = 40.0
    x[20] = np.nan
    m = ms.regle_3sigma(x)
    assert m[10] and not m[20]
    assert m.mean() < 0.02


def test_phase1_hampel_resiste_au_masquage():
    x = _rng(1).normal(0, 1, 1000)
    x[:200] = 6.0
    assert ms.regle_3sigma(x)[:200].mean() < 0.5, "avec 20 % d'outliers, la règle 3-sigma doit être masquée"
    assert ms.hampel(x)[:200].mean() > 0.95


def test_phase1_reparer():
    v = np.arange(30.0)
    v[5] = np.nan
    v[10:20] = np.nan
    v[0] = np.nan
    r = ms.reparer(pd.DataFrame({"a": v}), longueur_max=3)["a"]
    assert r[5] == pytest.approx(5.0)
    assert r[10:19].isna().all(), "un trou long doit rester vide"
    assert np.isnan(r[0]), "un trou en début de série doit rester vide"


# ------------------------------------------------------------------ Phase 2
def test_phase2_regresseurs_alignement():
    X = pd.DataFrame({"a": np.arange(10.0), "b": 100 + np.arange(10.0)})
    R = ms.construire_regresseurs(X, {"a": [0, 2], "b": [1]})
    assert list(R.columns) == ["a(k-0)", "a(k-2)", "b(k-1)"]
    assert R.loc[5].to_dict() == {"a(k-0)": 5.0, "a(k-2)": 3.0, "b(k-1)": 104.0}
    assert R["a(k-2)"].iloc[:2].isna().all()


def test_phase2_retard_negatif_refuse():
    with pytest.raises(ValueError):
        ms.construire_regresseurs(pd.DataFrame({"a": [1.0, 2.0]}), {"a": [-1]})


def test_phase2_decoupage_sans_melange():
    a, v, c = ms.decouper_chrono(np.arange(100), 0.5, 0.2)
    np.testing.assert_array_equal(a, np.arange(50))
    np.testing.assert_array_equal(v, np.arange(50, 70))
    np.testing.assert_array_equal(c, np.arange(70, 100))


def test_phase2_correlations_triees():
    rng = _rng(2)
    R = pd.DataFrame(rng.normal(0, 1, (500, 3)), columns=["a", "b", "c"])
    y = -3 * R["b"] + 1.5 * R["a"] + rng.normal(0, 0.1, 500)
    c = ms.correlations(R, y)
    assert list(c.index[:2]) == ["b", "a"]
    assert (c >= 0).all(), "valeurs absolues attendues"
    assert c["b"] > 0.8


# ------------------------------------------------------------------ Phase 3
def test_phase3_moindres_carres():
    X = _rng(3).normal(0, 1, (300, 3))
    y = 2.0 + X @ [1.5, -0.5, 3.0]
    coef = ms.moindres_carres(X, y)
    np.testing.assert_allclose(coef, [2.0, 1.5, -0.5, 3.0], atol=1e-8)
    np.testing.assert_allclose(ms.predire_lineaire(coef, X), y, atol=1e-8)


def _non_lineaire(n=1000):
    rng = _rng(4)
    X = rng.uniform(-2, 2, (n, 2))
    return X, np.sin(2 * X[:, 0]) * X[:, 1] + rng.normal(0, 0.02, n)


def test_phase3_mlp_apprend_le_non_lineaire_dans_la_bonne_unite():
    X, y = _non_lineaire()
    y = 1000.0 + 50.0 * y  # échelle volontairement éloignée de 1 : sans normalisation, l'échec est net
    f = ms.entrainer_mlp(X[:600], y[:600], X[600:800], y[600:800], cachees=16)
    p = f(X[800:])
    assert p.ndim == 1
    assert np.corrcoef(p, y[800:])[0, 1] > 0.9


def test_phase3_mlp_restaure_les_meilleurs_poids():
    X, y = _non_lineaire()
    f = ms.entrainer_mlp(X[:200], y[:200], X[200:500], y[200:500], cachees=16, epoques_max=120, patience=25)
    courbe = np.asarray(f.courbe)
    assert courbe.size >= 2
    ecart = np.mean((f(X[200:500]) - y[200:500]) ** 2) / np.var(y[:200])
    assert ecart <= 1.5 * courbe.min() + 1e-6, "les poids finaux doivent être ceux de la meilleure époque"


def test_phase3_agregation_floue():
    v = np.array([0.0, 50.0, 100.0])
    r = ms.agregation_floue(np.zeros(3), np.full(3, 10.0), v, 50.0, 2.0)
    np.testing.assert_allclose(r, [0.0, 5.0, 10.0], atol=1e-6)
    franc = ms.agregation_floue(np.zeros(3), np.full(3, 10.0), v, 50.0, 1e-6)
    assert np.isfinite(franc).all()


# ------------------------------------------------------------------ Phase 4
def test_phase4_metriques():
    m = ms.metriques([1.0, 2.0, 3.0, 4.0], [1.0, 2.0, 3.0, 6.0])
    assert m["RMSE"] == pytest.approx(1.0)
    assert m["MAE"] == pytest.approx(0.5)
    assert m["biais"] == pytest.approx(-0.5)
    assert ms.metriques([1.0, np.nan, 3.0, 4.0], [1.0, 9.0, 3.0, 4.0])["R"] == pytest.approx(1.0)


def test_phase4_autocorrelation():
    e = _rng(5).normal(0, 1, 5000)
    assert abs(ms.autocorrelation(e, 1)) < 0.05
    assert ms.autocorrelation(e, 0) == pytest.approx(1.0)
    lent = np.cumsum(e)
    assert ms.autocorrelation(lent, 1) > 0.9


def test_phase4_rappel_pics():
    y = np.zeros(100)
    y[50] = 5.0
    assert ms.rappel_pics(y, y, quantile=0.98) == 1.0
    assert ms.rappel_pics(y, np.zeros(100), quantile=0.98) == 0.0
    decale = np.zeros(100)
    decale[52] = 5.0
    assert ms.rappel_pics(y, decale, quantile=0.98, tolerance=3) == 1.0
    assert ms.rappel_pics(y, decale, quantile=0.98, tolerance=1) == 0.0


# ------------------------------------------------------------------ Phase 5
def test_phase5_cusum_detecte_un_biais():
    z = np.r_[np.zeros(50), np.full(50, 3.0)]
    assert ms.cusum(z, k=1.0, h=10.0) == 55
    assert ms.cusum(-z, k=1.0, h=10.0) == 55, "le test doit être bilatéral"
    assert ms.cusum(np.zeros(100), k=1.0, h=10.0) is None


def test_phase5_cusum_ignore_les_nan():
    z = np.full(40, 3.0)
    z[2:30] = np.nan
    assert ms.cusum(z, k=1.0, h=10.0) == 33


def test_phase5_superviser():
    y_a = np.array([1.0, np.nan, 3.0, 4.0, 5.0])
    y_s = np.full(5, 9.0)
    r = ms.superviser(y_a, y_s, indice_alarme=3)
    np.testing.assert_array_equal(r["valeur"], [1.0, 9.0, 3.0, 9.0, 9.0])
    assert list(r["source"]) == ["analyseur", "logiciel", "analyseur", "logiciel", "logiciel"]
    sans = ms.superviser(y_a, y_s, indice_alarme=None)
    assert list(sans["source"]) == ["analyseur", "logiciel", "analyseur", "analyseur", "analyseur"]


def test_phase5_moyenne_reglementaire():
    y = np.r_[np.full(70, 100.0), np.full(30, np.nan)]
    brut = ms.moyenne_reglementaire(y)
    assert brut["taux"] == pytest.approx(0.7) and not brut["valide"] and brut["moyenne"] == pytest.approx(100.0)
    assert ms.moyenne_reglementaire(np.full(100, 100.0))["valide"]
    comble = ms.moyenne_reglementaire(y, np.full(100, 200.0))
    assert comble["valide"] and comble["moyenne"] == pytest.approx(130.0)
