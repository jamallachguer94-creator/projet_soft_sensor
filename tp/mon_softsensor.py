"""TP Smart Sensors : boîte à outils de capteur logiciel.

    python -m pytest test_autocorrection.py -v

Autorisés : numpy, pandas, scipy et, pour ``entrainer_mlp`` seulement, scikit-learn.
"""
import copy

import numpy as np
import pandas as pd

TAG_INVALIDE = -9999.0


# =============================================================================
# PHASE 1 : données invalides et outliers (livre, §3.3 et chapitre 4)
# =============================================================================
def marquer_invalides(df: pd.DataFrame, tag: float = TAG_INVALIDE) -> pd.DataFrame:
    """Copie de ``df`` où les valeurs égales à ``tag`` sont remplacées par NaN."""
    return df.mask(df == tag)


def regle_3sigma(x, k: float = 3.0) -> np.ndarray:
    """True si |x - moyenne| > k * écart-type (éq. 3.3). Les NaN valent False."""
    x = np.asarray(x, float)
    return np.abs(x - np.nanmean(x)) > k * np.nanstd(x)


def hampel(x, k: float = 3.0) -> np.ndarray:
    """Même règle avec la médiane et sigma robuste = 1,4826 * MAD."""
    x = np.asarray(x, float)
    ecart = np.abs(x - np.nanmedian(x))
    return ecart > k * 1.4826 * np.nanmedian(ecart)


def reparer(df: pd.DataFrame, longueur_max: int = 3) -> pd.DataFrame:
    """Interpole les trous intérieurs d'au plus ``longueur_max`` échantillons."""
    propre = df.copy()
    for col in df.columns:
        s = df[col]
        vide = s.isna()
        # Chaque suite de NaN consécutifs reçoit un numéro de groupe ; sa longueur est la somme.
        longueur = vide.groupby((~vide).cumsum()).transform("sum")
        combler = vide & (longueur <= longueur_max)
        interpole = s.interpolate(method="linear", limit_area="inside")
        propre[col] = s.where(~combler, interpole)
    return propre


# =============================================================================
# PHASE 2 : régresseurs et découpage (livre, §3.4 et §5.5)
# =============================================================================
def construire_regresseurs(X: pd.DataFrame, retards: dict) -> pd.DataFrame:
    """Colonnes ``col(k-d)`` ; refuse un retard négatif (lecture du futur)."""
    colonnes = {}
    for col, liste in retards.items():
        for d in liste:
            if d < 0:
                raise ValueError(f"Retard négatif pour {col} : le modèle lirait le futur.")
            colonnes[f"{col}(k-{d})"] = X[col].shift(d)
    return pd.DataFrame(colonnes, index=X.index)


def decouper_chrono(index, fraction_appr: float, fraction_val: float):
    """Découpage chronologique (apprentissage, validation, contrôle), sans mélange."""
    n = len(index)
    i = int(fraction_appr * n)
    j = int((fraction_appr + fraction_val) * n)
    return index[:i], index[i:j], index[j:]


def correlations(R: pd.DataFrame, y) -> pd.Series:
    """|corrélation| de chaque colonne de R avec y, par ordre décroissant."""
    cible = pd.Series(np.asarray(y, float), index=R.index)
    return R.corrwith(cible).abs().sort_values(ascending=False)


# =============================================================================
# PHASE 3 : modèles (livre, §3.4, chapitres 5 et 7)
# =============================================================================
def moindres_carres(X, y) -> np.ndarray:
    """Coefficients LMS avec constante : [constante, b1, ..., bp] (éq. 3.8)."""
    X = np.asarray(X, float)
    A = np.column_stack([np.ones(len(X)), X])
    coef, *_ = np.linalg.lstsq(A, np.asarray(y, float).ravel(), rcond=None)
    return coef


def predire_lineaire(coef, X) -> np.ndarray:
    return coef[0] + np.asarray(X, float) @ coef[1:]


def entrainer_mlp(X_a, y_a, X_v, y_v, cachees: int = 10, graine: int = 0,
                  epoques_max: int = 300, patience: int = 30):
    """MLP tanh à une couche cachée avec arrêt anticipé sur la validation.

    La normalisation utilise les statistiques de l'apprentissage seulement.
    ``predire.courbe`` contient l'erreur de validation (normalisée) de chaque époque.
    """
    from sklearn.neural_network import MLPRegressor

    X_a, X_v = np.asarray(X_a, float), np.asarray(X_v, float)
    y_a, y_v = np.asarray(y_a, float).ravel(), np.asarray(y_v, float).ravel()
    mx, sx = X_a.mean(0), X_a.std(0)
    sx = np.where(sx > 0, sx, 1.0)
    my, sy = y_a.mean(), y_a.std() or 1.0
    Z_a, Z_v = (X_a - mx) / sx, (X_v - mx) / sx
    t_a, t_v = (y_a - my) / sy, (y_v - my) / sy

    reseau = MLPRegressor(hidden_layer_sizes=(cachees,), activation="tanh", learning_rate_init=0.004,
                          batch_size=min(64, len(Z_a)), random_state=graine)
    meilleure, poids, attente, courbe = np.inf, None, 0, []
    for _ in range(epoques_max):
        reseau.partial_fit(Z_a, t_a)
        erreur = float(np.mean((reseau.predict(Z_v) - t_v) ** 2))
        courbe.append(erreur)
        if erreur < meilleure:
            meilleure, attente = erreur, 0
            poids = copy.deepcopy((reseau.coefs_, reseau.intercepts_))
        else:
            attente += 1
            if attente >= patience:
                break
    reseau.coefs_, reseau.intercepts_ = poids

    def predire(X):
        return reseau.predict((np.asarray(X, float) - mx) / sx) * sy + my

    predire.courbe = courbe
    predire.parametres = int(sum(w.size for w in reseau.coefs_) + sum(b.size for b in reseau.intercepts_))
    return predire


def agregation_floue(y_bas, y_haut, v, centre: float, pente: float) -> np.ndarray:
    """(1 - mu) * y_bas + mu * y_haut avec mu sigmoïde en ``v`` (§7.3)."""
    from scipy.special import expit  # sigmoïde sans débordement

    mu = expit((np.asarray(v, float) - centre) / pente)
    return (1.0 - mu) * np.asarray(y_bas, float) + mu * np.asarray(y_haut, float)


# =============================================================================
# PHASE 4 : validation (livre, §3.5 et chapitre 6)
# =============================================================================
def metriques(y, y_est) -> dict:
    """R, RMSE, MAE et biais (moyenne de y - y_est) sur les paires sans NaN."""
    y, y_est = np.asarray(y, float).ravel(), np.asarray(y_est, float).ravel()
    ok = np.isfinite(y) & np.isfinite(y_est)
    y, y_est = y[ok], y_est[ok]
    e = y - y_est
    r = np.corrcoef(y, y_est)[0, 1] if y.std() > 0 and y_est.std() > 0 else np.nan
    return {"R": float(r), "RMSE": float(np.sqrt(np.mean(e ** 2))),
            "MAE": float(np.mean(np.abs(e))), "biais": float(np.mean(e))}


def autocorrelation(e, retard: int) -> float:
    """Autocorrélation normalisée du résidu (éq. 3.33)."""
    e = np.asarray(e, float).ravel()
    e = e[np.isfinite(e)]
    e = e - e.mean()
    return float(np.dot(e[retard:], e[:len(e) - retard]) / np.dot(e, e))


def rappel_pics(y, y_est, quantile: float = 0.95, tolerance: int = 3) -> float:
    """Part des échantillons en pic que l'estimation signale à ± ``tolerance`` échantillons."""
    y, y_est = np.asarray(y, float).ravel(), np.asarray(y_est, float).ravel()
    seuil = np.nanquantile(y, quantile)
    pics = np.flatnonzero(y > seuil)
    if pics.size == 0:
        return float("nan")
    trouves = [np.any(y_est[max(i - tolerance, 0): i + tolerance + 1] > seuil) for i in pics]
    return float(np.mean(trouves))


# =============================================================================
# PHASE 5 : le capteur en service (livre, §2.2.1, §2.2.4, §9.7 ; annexe A.2)
# =============================================================================
def cusum(z, k: float, h: float):
    """CUSUM bilatéral ; indice de la première alarme ou None. Les NaN sont ignorés."""
    haut = bas = 0.0
    for i, valeur in enumerate(np.asarray(z, float).ravel()):
        if np.isnan(valeur):
            continue
        haut = max(0.0, haut + valeur - k)
        bas = max(0.0, bas - valeur - k)
        if max(haut, bas) > h:
            return i
    return None


def superviser(y_analyseur, y_soft, indice_alarme) -> dict:
    """Publie le capteur logiciel si l'analyseur est absent ou déclaré en défaut."""
    y_a, y_s = np.asarray(y_analyseur, float), np.asarray(y_soft, float)
    secours = np.isnan(y_a)
    if indice_alarme is not None:
        secours[indice_alarme:] = True
    return {"valeur": np.where(secours, y_s, y_a),
            "source": np.where(secours, "logiciel", "analyseur")}


def moyenne_reglementaire(y_analyseur, y_soft=None, taux_min: float = 0.80) -> dict:
    """Moyenne mensuelle réglementaire (annexe A.2) : taux, validité, moyenne."""
    y_a = np.asarray(y_analyseur, float)
    present = np.isfinite(y_a)
    taux = float(present.mean())
    if y_soft is None:
        return {"taux": taux, "valide": bool(taux >= taux_min), "moyenne": float(np.mean(y_a[present]))}
    comble = np.where(present, y_a, np.asarray(y_soft, float))
    return {"taux": taux, "valide": True, "moyenne": float(np.nanmean(comble))}
