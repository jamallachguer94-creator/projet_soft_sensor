"""Innovation : thermocouples redondants sur les réacteurs du powerforming (RON), avec vote médian.

    cd tp && python innovation_capteurs.py          # écrit innovation_capteurs.json

Idée : le capteur logiciel surveille l'analyseur, mais rien ne surveille les thermocouples RX1 à RX4
qui l'alimentent. On ajoute 1 ou 2 thermocouples par réacteur et on utilise la médiane des mesures.

Le simulateur n'est pas modifié. Les capteurs ajoutés mesurent la MÊME température que le capteur
existant (bruit 0,05 %, mêmes anomalies tirées indépendamment). X_propre sert ici à fabriquer leur
mesure (rôle de l'usine) ; il n'entre jamais dans l'apprentissage ni dans le choix.
Hypothèse : les pannes des capteurs sont indépendantes (pas de cause commune).

Choix de la configuration sur la VALIDATION, verdict sur le bloc de CONTRÔLE.
"""
import json

import numpy as np
import pandas as pd

import mon_softsensor as ms
from criteres import AUTRES_GRAINES, CRITERES, GRAINE_PRINCIPALE
from simulateurs import PROCEDES, injecter_anomalies

TEMPERATURES = ["RX1", "RX2", "RX3", "RX4"]
RETARDS = {"RX1": [1, 2, 3], "RX2": [1, 2], "RX3": [1, 2, 3], "RX4": [1, 2],
           "debit": [1, 2], "P_debut": [1, 2]}
DECOUPE = (0.50, 0.15)
CONFIGURATIONS = {"1 (actuel)": 1, "2 (duplex)": 2, "3 (triplex)": 3}   # thermocouples par réacteur
PANNES = {"biais": "Biais de +5 °C", "derive": "Dérive de 0 à +10 °C",
          "gel": "Valeur gelée", "perte": "Capteur perdu"}
# Règle de choix, appliquée à la validation : face à toute panne simple d'un thermocouple,
DEGRADATION_MAX = 1.25      # l'erreur augmente d'au plus 25 %
DISPONIBILITE_MIN = 0.90    # et l'estimation reste disponible au moins 90 % du temps


def nettoyer(df, k=6.0, fenetre=41):
    """Même nettoyage que le notebook (cellule 6) : Hampel glissant puis réparation."""
    propre = ms.marquer_invalides(df)
    for col in propre.columns:
        s = propre[col]
        med = s.rolling(fenetre, center=True, min_periods=5).median()
        ecart = (s - med).abs()
        sigma = 1.4826 * ecart.rolling(fenetre, center=True, min_periods=5).median()
        plancher = 0.5 * 1.4826 * (s - s.median()).abs().median()
        propre.loc[ecart > k * np.maximum(sigma, plancher), col] = np.nan
    return ms.reparer(propre, 3)


def mesurer(d, graine):
    """{température: tableau (n, 3)} ; colonne 0 = thermocouple existant, 1 et 2 = ajoutés."""
    voies = {t: [d.X[t].to_numpy(float)] for t in TEMPERATURES}
    propre = d.X_propre[TEMPERATURES].astype(float)
    for j in (1, 2):
        rng = np.random.default_rng([graine, 5000, j])
        bruitee = propre * (1.0 + rng.normal(0.0, 0.0005, propre.shape))
        factice = pd.DataFrame({"_": rng.normal(0.0, 1.0, len(propre))})
        mesure, _, _ = injecter_anomalies(bruitee, factice, rng)
        for t in TEMPERATURES:
            voies[t].append(mesure[t].to_numpy(float))
    return {t: np.column_stack(v) for t, v in voies.items()}


def voter(m):
    """Médiane des mesures valides à chaque instant (n'utilise pas le futur)."""
    return pd.DataFrame(np.where(m == ms.TAG_INVALIDE, np.nan, m)).median(axis=1).to_numpy()


def entrees(d, voies, nb):
    """Entrées vues par le capteur logiciel avec ``nb`` thermocouples par réacteur."""
    X = d.X.copy()
    if nb > 1:
        for t in TEMPERATURES:
            X[t] = voter(voies[t][:, :nb])
    return X


def panne(x, genre, debut, fin):
    s = np.array(x, float)
    if genre == "biais":
        s[debut:fin] += 5.0
    elif genre == "derive":
        s[debut:fin] += np.linspace(0.0, 10.0, fin - debut)
    elif genre == "gel":
        s[debut:fin] = s[debut]
    else:
        s[debut:fin] = np.nan
    return s


def estimer(modele, X_brut):
    R = ms.construire_regresseurs(nettoyer(X_brut), RETARDS)
    ok = R.notna().all(axis=1)
    y = pd.Series(np.nan, index=R.index)
    y[ok] = modele(R[ok])
    return y.reindex(range(len(X_brut)))


def avec_panne(d, voies, nb, reacteur, genre, debut, fin):
    """Entrées quand UN thermocouple (le premier) d'un réacteur est en panne."""
    v = {t: a.copy() for t, a in voies.items()}
    v[reacteur][:, 0] = panne(v[reacteur][:, 0], genre, debut, fin)
    X = entrees(d, v, nb)
    if nb == 1:
        X[reacteur] = v[reacteur][:, 0]
    return X


def rmse(a, b):
    e = np.asarray(a, float) - np.asarray(b, float)
    e = e[np.isfinite(e)]
    return float(np.sqrt(np.mean(e ** 2))) if e.size else None


def evaluer(graine):
    d = PROCEDES["ron"].generer(graine=graine)
    voies = mesurer(d, graine)
    y_net = nettoyer(d.y_mesure)["RON"]
    y_vrai = d.y_vrai["RON"].to_numpy()
    with open(f"resultats_{graine}.json", encoding="utf-8") as f:
        retenu = json.load(f)["sorties"]["RON"]["retenu"]       # taille choisie sur la validation
    cachees = int(retenu.split("(")[1].rstrip(")"))
    sortie = {"modele": retenu, "configurations": {}}

    for nom, nb in CONFIGURATIONS.items():
        R = ms.construire_regresseurs(nettoyer(entrees(d, voies, nb)), RETARDS)
        garde = R.notna().all(axis=1) & y_net.notna()
        a, v, c = ms.decouper_chrono(R.index[garde], *DECOUPE)
        modele = ms.entrainer_mlp(R.loc[a], y_net.loc[a], R.loc[v], y_net.loc[v],
                                  cachees=cachees, graine=graine)
        sain = estimer(modele, entrees(d, voies, nb))

        # --- VALIDATION : toute panne simple, comparée à la mesure nettoyée (disponible sur site)
        v0, v1 = int(v[0]), int(v[-1]) + 1
        ref = rmse(sain.loc[v], y_net.loc[v])
        dispo_saine = float(sain.loc[v].notna().mean())
        pire, dispo = 0.0, 1.0
        for reacteur in TEMPERATURES:
            for genre in PANNES:
                est = estimer(modele, avec_panne(d, voies, nb, reacteur, genre, v0, v1)).loc[v]
                part = float(est.notna().mean()) / dispo_saine
                dispo = min(dispo, part)
                if part > 0:
                    pire = max(pire, rmse(est, y_net.loc[v]) / ref)

        # --- CONTRÔLE : comparé à la vérité du simulateur ; panne sur 40 % du bloc
        c0, fin_c = int(c[0]), int(c[-1]) + 1
        debut = c0 + int(0.4 * (fin_c - c0))
        fin = debut + int(0.4 * (fin_c - c0))
        bloc, fenetre = slice(c0, fin_c), slice(debut, fin)
        s = sain.to_numpy()
        res = {"ajoutes": 4 * (nb - 1),
               "validation": {"rmse": ref, "pire_degradation": pire, "disponibilite_min": dispo,
                              "conforme": bool(pire <= DEGRADATION_MAX and dispo >= DISPONIBILITE_MIN)},
               "controle": {"rmse": rmse(s[bloc], y_vrai[bloc]), "fenetre_sans_panne": rmse(s[fenetre], y_vrai[fenetre])},
               "pannes": {}}
        for genre in PANNES:
            erreurs, dispos = [], []
            for reacteur in TEMPERATURES:
                est = estimer(modele, avec_panne(d, voies, nb, reacteur, genre, debut, fin)).to_numpy()
                dispos.append(float(np.mean(np.isfinite(est[fenetre]))))
                if dispos[-1] >= 0.5:      # sinon il ne reste que quelques points : pas de RMSE
                    erreurs.append(rmse(est[fenetre], y_vrai[fenetre]))
                if graine == GRAINE_PRINCIPALE and genre == "biais" and reacteur == "RX4" and nb in (1, 3):
                    sortie.setdefault("exemple", {"debut": debut - c0, "fin": fin - c0})[str(nb)] = est[bloc].tolist()
            res["pannes"][genre] = {"rmse": float(np.mean(erreurs)) if erreurs else None,
                                    "disponibilite": float(np.mean(dispos))}
        sortie["configurations"][nom] = res
        if graine == GRAINE_PRINCIPALE and nb == 1:
            sortie.setdefault("exemple", {})["vrai"] = y_vrai[bloc].tolist()

    conformes = [n for n, r in sortie["configurations"].items() if r["validation"]["conforme"]]
    sortie["retenue"] = min(conformes, key=lambda n: sortie["configurations"][n]["ajoutes"]) if conformes else None
    return sortie


if __name__ == "__main__":
    resultats = {str(g): evaluer(g) for g in (GRAINE_PRINCIPALE, *AUTRES_GRAINES)}
    with open("innovation_capteurs.json", "w", encoding="utf-8") as f:
        json.dump(resultats, f, ensure_ascii=False)
    for g, s in resultats.items():
        print(f"\n== {g} ({s['modele']}) ; retenue sur la validation : {s['retenue']}  (RMSE max {CRITERES['RON']['RMSE_max']})")
        for nom, r in s["configurations"].items():
            val, ctl = r["validation"], r["controle"]
            print(f"{nom:12s} val : pire x{val['pire_degradation']:.2f}, dispo {val['disponibilite_min']:.0%}"
                  f" | contrôle {ctl['rmse']:.3f}, fenêtre {ctl['fenetre_sans_panne']:.3f} | "
                  + "  ".join(f"{k}: {p['rmse'] if p['rmse'] is None else round(p['rmse'], 3)} ({p['disponibilite']:.0%})"
                              for k, p in r["pannes"].items()))
