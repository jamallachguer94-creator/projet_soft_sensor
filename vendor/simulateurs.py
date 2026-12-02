"""RON-only extraction of the teacher-provided Powerformer simulator.

Source: the supplied pedagogical file simulateurs.py. The helper functions and
PowerformerRON generator below are kept faithful to the original implementation.
Only unrelated process classes are omitted from this RON-focused project.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np
import pandas as pd
from scipy.signal import lfilter

TAG_INVALIDE = -9999.0


def ou(n: int, tau: float, sigma: float, rng: np.random.Generator) -> np.ndarray:
    a = np.exp(-1.0 / tau)
    e = rng.normal(0.0, sigma * np.sqrt(1.0 - a * a), n)
    return lfilter([1.0], [1.0, -a], e, zi=[a * rng.normal(0.0, sigma)])[0]


def paliers(n: int, duree: float, sigma: float, rng: np.random.Generator) -> np.ndarray:
    x = np.empty(n)
    i = 0
    while i < n:
        d = max(2, int(rng.exponential(duree)))
        x[i:i + d] = rng.normal(0.0, sigma)
        i += d
    return x


def premier_ordre(x: np.ndarray, tau: float) -> np.ndarray:
    a = np.exp(-1.0 / tau)
    return lfilter([1.0 - a], [1.0, -a], x, zi=[a * x[0]])[0]


def retarder(x: np.ndarray, d: int) -> np.ndarray:
    return x.copy() if d == 0 else np.r_[np.full(d, x[0]), x[:-d]]


@dataclass
class DonneesProcede:
    nom: str
    Ts_min: float
    X: pd.DataFrame
    y_mesure: pd.DataFrame
    y_vrai: pd.DataFrame
    X_propre: pd.DataFrame
    masques: pd.DataFrame
    evenements_reels: np.ndarray
    meta: dict = field(default_factory=dict)


def injecter_anomalies(X: pd.DataFrame, y: pd.DataFrame, rng: np.random.Generator,
                       taux_pics: float = 0.003, n_groupes: int = 8,
                       duree_groupes: tuple[int, int] = (6, 30)):
    tout = pd.concat([X, y], axis=1).astype(float)
    masque = pd.DataFrame(False, index=tout.index, columns=tout.columns)
    n = len(tout)
    for col in tout.columns:
        ecart = tout[col].std()
        idx = rng.choice(n, size=max(1, int(taux_pics * n)), replace=False)
        tout.loc[idx, col] += rng.choice([-1.0, 1.0], idx.size) * rng.uniform(6, 12, idx.size) * ecart
        masque.loc[idx, col] = True
    for _ in range(n_groupes):
        col = tout.columns[rng.integers(len(tout.columns))]
        debut = int(rng.integers(0, n - duree_groupes[1]))
        d = int(rng.integers(*duree_groupes))
        tout.iloc[debut:debut + d, tout.columns.get_loc(col)] = (
            np.nan if rng.random() < 0.5 else TAG_INVALIDE)
        masque.iloc[debut:debut + d, masque.columns.get_loc(col)] = True
    return tout[X.columns], tout[y.columns], masque


def _assembler(nom, Ts, U, Y, X_bruit_rel, y_mesure, rng, anomalies,
               evenements=None, meta=None, **kw):
    X_propre = pd.DataFrame(U.copy())
    X_b = X_propre * (1.0 + rng.normal(0.0, X_bruit_rel, X_propre.shape))
    y_b = pd.DataFrame(y_mesure.copy())
    if anomalies:
        X_b, y_b, masques = injecter_anomalies(X_b, y_b, rng, **kw)
    else:
        masques = pd.DataFrame(False, index=X_b.index, columns=list(X_b.columns) + list(y_b.columns))
    return DonneesProcede(
        nom=nom, Ts_min=Ts, X=X_b, y_mesure=y_b, y_vrai=pd.DataFrame(Y.copy()),
        X_propre=X_propre, masques=masques,
        evenements_reels=np.zeros(len(X_b), bool) if evenements is None else evenements,
        meta=meta or {},
    )


class PowerformerRON:
    """Températures RX1-4, débit, pression -> RON. Deux points, Ts = 3 min."""
    nom = "ron"
    titre = "Unité de powerforming (RON)"
    Ts_min = 3.0
    colonnes = ["RX1", "RX2", "RX3", "RX4", "debit", "P_debut"]
    sorties = ["RON"]
    poids_wait = np.array([0.10, 0.15, 0.30, 0.45])

    def _statique(self, wait, debit, pression, activite):
        s = wait - 500.0
        v = (debit - 80.0) / 15.0
        return (98.0 - 0.9 * v + (0.17 - 0.07 * v) * s - (0.006 + 0.003 * v) * s**2
                - 0.25 * (pression - 12.0) + activite)

    def reponse(self, U: np.ndarray, activite: np.ndarray | float = 0.0) -> np.ndarray:
        U = np.asarray(U, float)
        wait = U[:, :4] @ self.poids_wait
        wait_f = premier_ordre(retarder(wait, 1), 4.0)
        debit_f = premier_ordre(retarder(U[:, 4], 1), 3.0)
        pression_f = premier_ordre(U[:, 5], 2.0)
        return self._statique(wait_f, debit_f, pression_f, activite)[:, None]

    def generer(self, n: int = 8000, graine: int = 0, anomalies: bool = True) -> DonneesProcede:
        rng = np.random.default_rng(graine)
        debit = np.empty(n)
        i, haut = 0, bool(rng.integers(2))
        while i < n:
            d = int(rng.integers(350, 900))
            debit[i:i + d] = 95.0 if haut else 65.0
            haut = not haut
            i += d
        debit = premier_ordre(debit, 40.0) + ou(n, 25, 1.2, rng)
        commun = paliers(n, 200, 4.5, rng) + ou(n, 40, 1.5, rng)
        consigne = 500.0 + (debit - 80.0) * 0.12
        activite, regen = np.zeros(n), np.zeros(n)
        t_regen = sorted(int(n * f + rng.integers(-150, 150)) for f in (0.15, 0.40, 0.58, 0.85))
        derniere = 0
        for k in range(n):
            if t_regen and k >= t_regen[0]:
                d = int(rng.integers(50, 110))
                regen[k:k + d] = -22.0
                derniere = k + d
                t_regen.pop(0)
            activite[k] = -1e-4 * max(0, k - derniere)
        regen = premier_ordre(regen, 6.0)
        U = np.empty((n, 6))
        for j, poids in enumerate([1.0, 1.0, 1.1, 0.9]):
            U[:, j] = consigne + poids * commun + ou(n, 30, 1.0, rng) + regen
        U[:, 4] = debit
        U[:, 5] = 12.0 + ou(n, 60, 0.35, rng)
        Y = self.reponse(U, activite)
        y_m = Y + rng.normal(0.0, 0.05, Y.shape)
        return _assembler(
            self.nom, self.Ts_min, pd.DataFrame(U, columns=self.colonnes),
            pd.DataFrame(Y, columns=self.sorties), 0.0005,
            pd.DataFrame(y_m, columns=self.sorties), rng, anomalies,
            evenements=regen < -3.0, meta={"unite": "RON", "bruit_y": 0.05})


PROCEDES = {"ron": PowerformerRON()}
