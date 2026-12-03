"""Simulateurs des quatre procédés industriels du TP.

Les variables reprennent celles décrites dans l'annexe A de Fortuna et al. (2007),
mais les équations ci-dessous sont des modèles pédagogiques écrits pour ce TP :
ce ne sont NI les données réelles du livre, NI des modèles validés sur site.

Intérêt d'un simulateur en TP :
  * chaque étudiant obtient un jeu de données propre (graine = numéro d'étudiant) ;
  * la vérité terrain ``y_vrai`` et la liste des anomalies injectées sont connues,
    ce qui permet de noter objectivement détection d'outliers et estimation ;
  * ``reponse(U)`` joue le rôle de l'essai sur site pour les tests physiques.

Règle d'or : ``y_vrai`` et ``masques`` servent uniquement à évaluer. Un modèle
ne doit être entraîné qu'à partir de ``X`` et ``y_mesure``, comme sur une vraie usine.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.signal import lfilter

TAG_INVALIDE = -9999.0  # étiquette "Out_of_Range" du système d'acquisition


# ---------------------------------------------------------------------------
# Générateurs de signaux
# ---------------------------------------------------------------------------
def ou(n: int, tau: float, sigma: float, rng: np.random.Generator) -> np.ndarray:
    """Processus AR(1) stationnaire de constante de temps ``tau`` (échantillons)."""
    a = np.exp(-1.0 / tau)
    e = rng.normal(0.0, sigma * np.sqrt(1.0 - a * a), n)
    return lfilter([1.0], [1.0, -a], e, zi=[a * rng.normal(0.0, sigma)])[0]


def paliers(n: int, duree: float, sigma: float, rng: np.random.Generator) -> np.ndarray:
    """Signal constant par morceaux : changements de consigne de durée exponentielle."""
    x = np.empty(n)
    i = 0
    while i < n:
        d = max(2, int(rng.exponential(duree)))
        x[i : i + d] = rng.normal(0.0, sigma)
        i += d
    return x


def premier_ordre(x: np.ndarray, tau: float) -> np.ndarray:
    """Filtre causal du premier ordre, initialisé en régime établi sur ``x[0]``."""
    a = np.exp(-1.0 / tau)
    return lfilter([1.0 - a], [1.0, -a], x, zi=[a * x[0]])[0]


def retarder(x: np.ndarray, d: int) -> np.ndarray:
    """Retard pur de ``d`` échantillons (la première valeur est répétée)."""
    return x.copy() if d == 0 else np.r_[np.full(d, x[0]), x[:-d]]


# ---------------------------------------------------------------------------
# Conteneur et anomalies
# ---------------------------------------------------------------------------
@dataclass
class DonneesProcede:
    """Historique simulé d'un procédé, tel qu'extrait de la base de données usine."""

    nom: str
    Ts_min: float
    X: pd.DataFrame  # entrées brutes (bruit + anomalies)
    y_mesure: pd.DataFrame  # sorties de l'analyseur (bruit + anomalies + retard éventuel)
    y_vrai: pd.DataFrame  # EVALUATION UNIQUEMENT : sortie sans bruit ni retard
    X_propre: pd.DataFrame  # EVALUATION UNIQUEMENT : entrées sans anomalie
    masques: pd.DataFrame  # EVALUATION UNIQUEMENT : True = anomalie injectée
    evenements_reels: np.ndarray  # EVALUATION UNIQUEMENT : vrais incidents à conserver
    meta: dict = field(default_factory=dict)


def injecter_anomalies(
    X: pd.DataFrame,
    y: pd.DataFrame,
    rng: np.random.Generator,
    taux_pics: float = 0.003,
    n_groupes: int = 8,
    duree_groupes: tuple[int, int] = (6, 30),
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Ajoute pics isolés et groupes invalides (NaN ou ``TAG_INVALIDE``)."""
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
        tout.iloc[debut : debut + d, tout.columns.get_loc(col)] = (
            np.nan if rng.random() < 0.5 else TAG_INVALIDE
        )
        masque.iloc[debut : debut + d, masque.columns.get_loc(col)] = True
    return tout[X.columns], tout[y.columns], masque


def _assembler(nom, Ts, U, Y, X_bruit_rel, y_mesure, rng, anomalies, evenements=None, meta=None, **kw):
    X_propre = pd.DataFrame(U.copy())
    X_b = X_propre * (1.0 + rng.normal(0.0, X_bruit_rel, X_propre.shape))
    y_b = pd.DataFrame(y_mesure.copy())
    if anomalies:
        X_b, y_b, masques = injecter_anomalies(X_b, y_b, rng, **kw)
    else:
        masques = pd.DataFrame(False, index=X_b.index, columns=list(X_b.columns) + list(y_b.columns))
    return DonneesProcede(
        nom=nom, Ts_min=Ts, X=X_b, y_mesure=y_b, y_vrai=pd.DataFrame(Y.copy()), X_propre=X_propre,
        masques=masques,
        evenements_reels=np.zeros(len(X_b), bool) if evenements is None else evenements,
        meta=meta or {},
    )


# ---------------------------------------------------------------------------
# Contexte 1 : cheminées de raffinerie, NOx  (livre : §5.2 et A.2)
# ---------------------------------------------------------------------------
class ChemineeNOx:
    """18 débits de fuel oil / fuel gas -> NOx dans les fumées. Modèle statique, Ts = 1 h."""

    nom = "nox"
    titre = "Cheminées de raffinerie (NOx)"
    Ts_min = 60.0
    colonnes = [f"FO{i}" for i in range(1, 7)] + [f"FG{i}" for i in range(1, 13)]
    sorties = ["NOx"]
    base = np.array([6, 4, 5, 3, 7, 2, 12, 9, 15, 7, 11, 6, 10, 8, 14, 5, 9, 13], float)
    pci = np.array([40, 40, 41, 39, 40, 41, 48, 46, 50, 47, 49, 45, 48, 50, 47, 46, 49, 48], float)
    zones = np.array([0, 0, 1, 1, 2, 2, 0, 0, 1, 1, 2, 2, 3, 3, 0, 1, 2, 3])

    def reponse(self, U: np.ndarray) -> np.ndarray:
        """NOx (mg/Nm3) en fonction des 18 débits : carburant + thermique + interactions."""
        U = np.asarray(U, float)
        chaleur = U * self.pci
        Q = chaleur.sum(1) / (self.base * self.pci).sum()
        part_fo = chaleur[:, :6].sum(1) / chaleur.sum(1)
        u = U / self.base
        carburant = 420.0 * part_fo * Q
        thermique = 60.0 * np.exp(2.2 * (Q - 1.0))
        # Seuil de formation thermique : les NOx décrochent au-delà d'une charge élevée.
        seuil_charge = 95.0 / (1.0 + np.exp(-(Q - 1.12) / 0.05))
        mauvais_melange = 85.0 / (1.0 + np.exp(-7.0 * (u[:, 8] / np.maximum(u[:, 13], 0.1) - 1.15)))
        bruleur = 34.0 * np.tanh(4.0 * (u[:, 2] - 1.0)) * u[:, 10]
        return (40.0 + carburant + thermique + seuil_charge + mauvais_melange + bruleur)[:, None]

    def modele_heuristique(self, U: np.ndarray) -> np.ndarray:
        """Formule d'experts (éq. 5.1) : somme pondérée de 9 groupes, volontairement prudente."""
        U = np.asarray(U, float)
        groupes = np.c_[U[:, :2].sum(1), U[:, 2:4].sum(1), U[:, 4:6].sum(1)]
        groupes = np.c_[groupes, *[U[:, i : i + 2].sum(1) for i in range(6, 18, 2)]]
        poids = np.array([5.0, 4.5, 5.0, 1.2, 1.1, 1.4, 1.1, 1.0, 1.2])
        return groupes @ poids + 20.0

    def generer(self, n: int = 4300, graine: int = 0, anomalies: bool = True) -> DonneesProcede:
        rng = np.random.default_rng(graine)
        global_ = paliers(n, 60, 0.13, rng) + ou(n, 30, 0.06, rng)
        zones = [paliers(n, 40, 0.13, rng) + ou(n, 20, 0.07, rng) for _ in range(4)]
        gains = rng.uniform(0.7, 1.3, 18)
        U = np.empty((n, 18))
        for i in range(18):
            rel = 1.0 + gains[i] * (0.5 * global_ + 0.9 * zones[self.zones[i]]) + ou(n, 15, 0.05, rng)
            U[:, i] = self.base[i] * np.clip(rel, 0.15, None)
        Y = self.reponse(U)
        y_m = Y + rng.normal(0.0, 5.0, Y.shape)
        return _assembler(
            self.nom, self.Ts_min, pd.DataFrame(U, columns=self.colonnes),
            pd.DataFrame(Y, columns=self.sorties), 0.005,
            pd.DataFrame(y_m, columns=self.sorties), rng, anomalies,
            meta={"unite": "mg/Nm3", "bruit_y": 5.0},
        )


# ---------------------------------------------------------------------------
# Contexte 2 : unité de powerforming, RON (livre : §5.3, §7.3 et A.4)
# ---------------------------------------------------------------------------
class PowerformerRON:
    """Températures RX1-4, débit, pression -> RON. Deux points de fonctionnement, Ts = 3 min."""

    nom = "ron"
    titre = "Unité de powerforming (RON)"
    Ts_min = 3.0
    colonnes = ["RX1", "RX2", "RX3", "RX4", "debit", "P_debut"]
    sorties = ["RON"]
    poids_wait = np.array([0.10, 0.15, 0.30, 0.45])

    def _statique(self, wait, debit, pression, activite):
        s = wait - 500.0
        v = (debit - 80.0) / 15.0
        return (
            98.0 - 0.9 * v + (0.17 - 0.07 * v) * s - (0.006 + 0.003 * v) * s**2
            - 0.25 * (pression - 12.0) + activite
        )

    def reponse(self, U: np.ndarray, activite: np.ndarray | float = 0.0) -> np.ndarray:
        U = np.asarray(U, float)
        wait = U[:, :4] @ self.poids_wait
        wait_f = premier_ordre(retarder(wait, 1), 4.0)
        debit_f = premier_ordre(retarder(U[:, 4], 1), 3.0)
        pression_f = premier_ordre(U[:, 5], 2.0)
        return self._statique(wait_f, debit_f, pression_f, activite)[:, None]

    def generer(self, n: int = 8000, graine: int = 0, anomalies: bool = True) -> DonneesProcede:
        rng = np.random.default_rng(graine)
        # Le débit saute entre deux plages : c'est lui qui définit le point de fonctionnement.
        debit = np.empty(n)
        i, haut = 0, bool(rng.integers(2))
        while i < n:
            d = int(rng.integers(350, 900))
            debit[i : i + d] = 95.0 if haut else 65.0
            haut = not haut
            i += d
        debit = premier_ordre(debit, 40.0) + ou(n, 25, 1.2, rng)
        commun = paliers(n, 200, 4.5, rng) + ou(n, 40, 1.5, rng)
        consigne = 500.0 + (debit - 80.0) * 0.12
        # Régénérations du catalyseur : chute des températures, activité remise à zéro.
        activite, regen = np.zeros(n), np.zeros(n)
        # Une régénération dans chaque période : le modèle doit l'avoir vue pour en juger.
        t_regen = sorted(int(n * f + rng.integers(-150, 150)) for f in (0.15, 0.40, 0.58, 0.85))
        derniere = 0
        for k in range(n):
            if t_regen and k >= t_regen[0]:
                d = int(rng.integers(50, 110))
                regen[k : k + d] = -22.0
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
            evenements=regen < -3.0, meta={"unite": "RON", "bruit_y": 0.05},
        )


# ---------------------------------------------------------------------------
# Contexte 3 : unité de récupération du soufre, H2S/SO2 (livre : §5.4, §7.2 et A.5)
# ---------------------------------------------------------------------------
class RecuperationSoufre:
    """Débits de gaz et d'air -> H2S et SO2 du gaz de queue. Ts = 1 min, boucle de trim d'air."""

    nom = "sru"
    titre = "Récupération du soufre (H2S / SO2)"
    Ts_min = 1.0
    colonnes = ["MEA_GAS", "AIR_MEA", "AIR_MEA_2", "SWS_GAS_TOT", "AIR_SWS_TOT"]
    sorties = ["H2S", "SO2"]
    retard = 5
    tau = 1.0

    def _ecart_air(self, U: np.ndarray, composition: np.ndarray | float) -> np.ndarray:
        return (U[:, 1] + U[:, 2] + 0.9 * U[:, 4]) / (1.5 * U[:, 0] + 1.62 * U[:, 3]) - 1.0 + composition

    def _sorties(self, d: np.ndarray, sws: np.ndarray) -> np.ndarray:
        h2s = (0.55 * np.exp(-18.0 * d) + 0.05) * (1.0 + 0.25 * (sws / 15.0 - 1.0))
        so2 = 0.28 * np.exp(18.0 * d) + 0.03
        return np.c_[h2s, so2]

    def reponse(self, U: np.ndarray, composition: np.ndarray | float = 0.0) -> np.ndarray:
        """Réponse en boucle ouverte (``AIR_MEA_2`` imposé), utilisée pour la simulation what-if."""
        U = np.asarray(U, float)
        d = retarder(self._ecart_air(U, composition), self.retard)
        d = premier_ordre(premier_ordre(d, self.tau), self.tau)
        return self._sorties(d, premier_ordre(retarder(U[:, 3], self.retard), self.tau))

    def generer(self, n: int = 8000, graine: int = 0, anomalies: bool = True) -> DonneesProcede:
        rng = np.random.default_rng(graine)
        mea = 40.0 * (1.0 + paliers(n, 120, 0.06, rng) + ou(n, 25, 0.025, rng))
        sws = 15.0 * (1.0 + paliers(n, 90, 0.09, rng) + ou(n, 20, 0.03, rng))
        air_sws = 1.8 * sws * (1.0 + ou(n, 15, 0.012, rng))
        # Excursions d'air de quelques minutes : elles provoquent les pics à prédire.
        bosses = np.zeros(n)
        k = int(rng.integers(20, 80))
        while k < n:
            d = int(rng.integers(5, 25))
            bosses[k : k + d] = rng.choice([-1.0, 1.0]) * rng.uniform(0.05, 0.13)
            k += d + int(rng.exponential(130)) + 20
        air_mea = 1.5 * premier_ordre(mea, 2.0) * (0.95 + ou(n, 40, 0.012, rng) + bosses)
        composition = ou(n, 180, 0.003, rng)  # non mesurée

        U = np.c_[mea, air_mea, np.full(n, 3.0), sws, air_sws]
        # Boucle fermée : AIR_MEA_2 corrige lentement à partir de l'analyseur [H2S]-2[SO2].
        a = np.exp(-1.0 / self.tau)
        d1 = d2 = None
        analyse = np.zeros(n)
        sws_f = sws[0]
        for k in range(n):
            if k > 0:
                erreur = analyse[max(k - 7, 0)]
                U[k, 2] = np.clip(U[k - 1, 2] + 0.05 * erreur, 0.0, 12.0)
            brut = self._ecart_air(U[k : k + 1], composition[k])[0]
            if k == 0:
                premiere_valeur = brut
                d1 = d2 = brut
            source = (
                self._ecart_air(U[k - self.retard : k - self.retard + 1], composition[k - self.retard])[0]
                if k >= self.retard
                else premiere_valeur
            )
            d1 = (1 - a) * source + a * d1
            d2 = (1 - a) * d1 + a * d2
            s_src = sws[k - self.retard] if k >= self.retard else sws[0]
            sws_f = (1 - a) * s_src + a * sws_f
            h, s = self._sorties(np.array([d2]), np.array([sws_f]))[0]
            analyse[k] = h - 2.0 * s
        Y = self.reponse(U, composition)
        y_m = Y * (1.0 + rng.normal(0.0, 0.02, Y.shape)) + rng.normal(0.0, 0.004, Y.shape)
        return _assembler(
            self.nom, self.Ts_min, pd.DataFrame(U, columns=self.colonnes),
            pd.DataFrame(Y, columns=self.sorties), 0.003,
            pd.DataFrame(y_m, columns=self.sorties), rng, anomalies,
            meta={"unite": "% mol", "analyse_boucle": analyse, "composition": composition},
        )


# ---------------------------------------------------------------------------
# Contexte 4 : colonne de débutanisation, C4 (livre : ch. 4, §5.5, ch. 6 et A.3)
# ---------------------------------------------------------------------------
class Debutaniseur:
    """Températures, pression, débits -> C4 en pied. Analyseur retardé d'environ 45 min, Ts = 6 min."""

    nom = "c4"
    titre = "Colonne de débutanisation (C4)"
    Ts_min = 6.0
    colonnes = ["u1_T_tete", "u2_P_tete", "u3_reflux", "u4_vers_aval", "u5_T_plateau6",
                "u6_T_pied", "u7_T_pied", "u8_charge", "u9_T_eau"]
    sorties = ["C4"]
    cycle_analyseur_min = 15.0
    transport_analyseur_min = 30.0

    def reponse(self, U: np.ndarray, z: np.ndarray | float = 0.0) -> np.ndarray:
        """C4 en pied (% mol). ``z`` est la composition de charge, non mesurée."""
        U = np.asarray(U, float)
        t_pied = 0.5 * (U[:, 5] + U[:, 6])
        t_f = premier_ordre(retarder(t_pied, 3), 5.0)
        reflux_f = premier_ordre(U[:, 2], 5.0)
        charge_f = premier_ordre(U[:, 7], 5.0)
        p_f = premier_ordre(U[:, 1], 5.0)
        ecart = t_f - 150.0
        ln_c4 = (
            -1.15 - 0.17 * ecart + 0.008 * ecart**2 + 0.28 * z
            + 0.8 * (charge_f / 100.0 - 1.0) - 0.7 * (reflux_f / 40.0 - 1.0) + 0.30 * (p_f - 5.0)
        )
        return np.exp(ln_c4)[:, None]

    def _analyseur(self, y: np.ndarray, Ts: float) -> np.ndarray:
        """Bloqueur d'ordre 0 toutes les 15 min, puis 30 min de transport."""
        n = len(y)
        cycle = self.cycle_analyseur_min / Ts
        d = int(round(self.transport_analyseur_min / Ts))
        instants = np.floor(np.maximum(np.arange(n) - d, 0) / cycle) * cycle
        return y[np.floor(instants).astype(int)]

    def generer(self, n: int = 4000, graine: int = 0, anomalies: bool = True) -> DonneesProcede:
        rng = np.random.default_rng(graine)
        charge = 100.0 * (1.0 + paliers(n, 70, 0.05, rng) + ou(n, 25, 0.015, rng))
        z = ou(n, 90, 1.0, rng)  # composition de charge : non mesurée
        t_pied = 150.0 + paliers(n, 22, 2.6, rng) + ou(n, 12, 0.6, rng)
        # Vrais incidents de rebouilleur : rares, mais à ne surtout pas effacer.
        evenements = np.zeros(n, bool)
        for debut in rng.integers(60, n - 60, size=6):
            d = int(rng.integers(8, 18))
            t_pied[debut : debut + d] -= rng.uniform(4.0, 6.0)
            evenements[debut : debut + d + 20] = True
        reflux = 40.0 * (charge / 100.0) * (1.0 + ou(n, 40, 0.025, rng))
        pression = 5.0 + ou(n, 50, 0.22, rng)
        u5 = 95.0 + 0.55 * premier_ordre(t_pied - 150.0, 2.0) + 0.7 * premier_ordre(z, 6.0) + ou(n, 10, 0.12, rng)
        u1 = 55.0 + 0.25 * (reflux - 40.0) * -1.0 + 4.0 * (pression - 5.0) + ou(n, 12, 0.3, rng)
        U = np.c_[
            u1, pression, reflux, 0.62 * charge + ou(n, 10, 0.6, rng), u5,
            t_pied + rng.normal(0, 0.05, n), t_pied + 0.6 + rng.normal(0, 0.05, n),
            charge, 22.0 + ou(n, 200, 2.0, rng),
        ]
        Y = self.reponse(U, z)
        y_ech = Y[:, 0] * (1.0 + rng.normal(0.0, 0.015, n))
        y_m = self._analyseur(y_ech, self.Ts_min)[:, None]
        return _assembler(
            self.nom, self.Ts_min, pd.DataFrame(U, columns=self.colonnes),
            pd.DataFrame(Y, columns=self.sorties), 0.0005,
            pd.DataFrame(y_m, columns=self.sorties), rng, anomalies,
            evenements=evenements, duree_groupes=(4, 16), n_groupes=10,
            meta={"unite": "% mol", "z": z, "retard_moyen_ech": 6},
        )


PROCEDES = {p.nom: p for p in (ChemineeNOx(), PowerformerRON(), RecuperationSoufre(), Debutaniseur())}
