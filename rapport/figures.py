"""Figures du rapport. Les calculs sont ceux du notebook : on exécute ses cellules, puis on trace.

    python rapport/figures.py        # quelques minutes ; ne modifie rien dans tp/
"""
import io
import json
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

ICI = Path(__file__).resolve().parent
TP = ICI.parent / "tp"
SORTIE = ICI / "figures"
ENCRE, LINEAIRE, RETENU, GRIS = "#1d2b3a", "#3b82c4", "#d9601f", "#c9d1d9"
STYLE = {"font.size": 8.5, "axes.titlesize": 9, "axes.titleweight": "bold", "axes.titlelocation": "left",
         "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#7b8794", "axes.grid": True,
         "grid.color": "#e3e8ee", "grid.linewidth": 0.7, "legend.frameon": False, "legend.fontsize": 8,
         "axes.labelcolor": "#394654", "xtick.color": "#52606e", "ytick.color": "#52606e", "pdf.fonttype": 42,
         "savefig.bbox": "tight", "savefig.pad_inches": 0.03}
UNITE = {"NOx": "NOx (mg/Nm³)", "RON": "RON", "H2S": "H2S (% mol)", "SO2": "SO2 (% mol)", "C4": "C4 (% mol)"}


def executer_notebook():
    """Exécute les cellules de code dans une copie de tp/ et renvoie leurs variables."""
    copie = Path(tempfile.mkdtemp()) / "tp"
    shutil.copytree(TP, copie)
    cellules = json.loads((copie / "TP_soft_sensor.ipynb").read_text(encoding="utf-8"))["cells"]
    ici = os.getcwd()
    os.chdir(copie)
    sys.path.insert(0, str(copie))
    variables = {"__name__": "notebook"}
    montrer, plt.show = plt.show, lambda *a, **k: plt.close("all")
    try:
        with redirect_stdout(io.StringIO()):
            for cellule in cellules:
                if cellule["cell_type"] == "code":
                    source = "".join(l for l in cellule["source"] if not l.lstrip().startswith(("%", "!")))
                    exec(compile(source, "cellule", "exec"), variables)
        graine = variables["NUMERO_ETUDIANT"]
        nouveau = json.loads((copie / f"resultats_{graine}.json").read_text(encoding="utf-8"))
    finally:
        plt.show = montrer
        os.chdir(ici)
    # Les figures doivent venir des mêmes calculs que les tableaux.
    ancien = json.loads((TP / f"resultats_{graine}.json").read_text(encoding="utf-8"))
    for s, r in ancien["sorties"].items():
        ecart = abs(r["controle"]["RMSE"] - nouveau["sorties"][s]["controle"]["RMSE"])
        if ecart > 1e-3 * max(1.0, r["controle"]["RMSE"]):
            raise SystemExit(f"{s} : le notebook rejoué ne redonne pas resultats_{graine}.json")
    plt.close("all")
    return variables


def enregistrer(fig, nom):
    fig.savefig(SORTIE / f"{nom}.pdf", dpi=200)
    plt.close(fig)


def suivi(s, m):
    n = min(500, m["vrai"].size)
    fig, ax = plt.subplots(figsize=(6.9, 1.35))
    ax.plot(m["vrai"][:n], color=ENCRE, lw=1.3, label="valeur vraie (simulateur)")
    ax.plot(m["p_lin"][:n], color=LINEAIRE, lw=0.8, label="modèle linéaire")
    ax.plot(m["p_choisi"][:n], color=RETENU, lw=1.0, label=f"modèle retenu : {m['choisi']}")
    ax.set_xlabel("échantillon du bloc de contrôle")
    ax.set_ylabel(UNITE[s])
    ax.set_xlim(0, n)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, borderaxespad=0)
    enregistrer(fig, f"suivi_{s.lower()}")


def quatre_plot(s, m):
    e = np.asarray(m["vrai"] - m["p_choisi"], float)
    e = e[np.isfinite(e)]
    fig, ax = plt.subplots(1, 4, figsize=(6.9, 1.15), gridspec_kw={"wspace": 0.45})
    ax[0].plot(e, lw=0.5, color=ENCRE)
    ax[0].set_title("Séquence")
    ax[1].scatter(e[:-1], e[1:], s=1.5, alpha=0.35, color=ENCRE, rasterized=True)
    ax[1].set_title("e(k) contre e(k-1)")
    ax[2].hist(e, bins=45, color=LINEAIRE)
    ax[2].set_title("Histogramme")
    (theo, obs), (pente, origine, _) = stats.probplot(e)
    ax[3].plot(theo, obs, ".", ms=2, color=ENCRE, rasterized=True)
    ax[3].plot(theo, pente * theo + origine, color=RETENU, lw=1)
    ax[3].set_title("Droite de Henry")
    for a in ax:
        a.tick_params(labelsize=7)
    enregistrer(fig, f"4plot_{s.lower()}")


def main():
    v = executer_notebook()
    plt.rcParams.update(plt.rcParamsDefault)
    plt.rcParams.update(STYLE)
    SORTIE.mkdir(exist_ok=True)
    for nom, m in v["modeles"].items():
        s = v["CONFIG"][nom]["sortie"]
        suivi(s, m)
        quatre_plot(s, m)

    ms, preparer = v["ms"], v["preparer"]
    fig, ax = plt.subplots(1, 2, figsize=(6.9, 2.3), gridspec_kw={"wspace": 0.75})
    for axe, nom, titre in zip(ax, ("sru", "c4"), ("Soufre (sortie H2S)", "Débutaniseur (sortie C4)")):
        R, cible, a, _, _ = preparer(nom)
        meilleures = ms.correlations(R.loc[a], cible.loc[a]).head(10)
        axe.barh(meilleures.index[::-1], meilleures.values[::-1], color=LINEAIRE, height=0.7)
        axe.set_title(titre)
        axe.set_xlabel("|corrélation| (apprentissage)")
        axe.tick_params(axis="y", labelsize=7)
        axe.grid(axis="y", visible=False)
    enregistrer(fig, "correlations")

    n = 900
    fig, ax = plt.subplots(figsize=(6.9, 2.0))
    ax.plot(v["modeles"]["nox"]["vrai"][:n], color=ENCRE, lw=1.2, label="valeur vraie")
    ax.plot(v["y_panne"][:n], color=LINEAIRE, lw=0.8, label="analyseur en panne (biais)")
    ax.plot(v["publie"]["valeur"][:n], color=RETENU, lw=1.0, label="valeur publiée")
    ax.axvline(v["t0"], color="#7b8794", lw=0.9, ls="--")
    ax.axvline(v["alarme"], color=RETENU, lw=0.9, ls=":")
    ax.set_xlabel(f"heure du bloc de contrôle (tirets : début de la panne ; pointillés : alarme, h = 40)")
    ax.set_ylabel(UNITE["NOx"])
    ax.set_xlim(0, n)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, borderaxespad=0)
    enregistrer(fig, "supervision")

    t = v["ok_h"]
    fig, ax = plt.subplots(figsize=(2.9, 1.9))
    ax.plot(t["h"], t["délai (h)"], "o-", color=RETENU, ms=4)
    ax.set_xlabel("seuil h du CUSUM")
    ax.set_ylabel("délai (heures)")
    enregistrer(fig, "delai_h")

    innovation = json.loads((TP / "innovation_capteurs.json").read_text(encoding="utf-8"))
    ex = innovation[str(v["NUMERO_ETUDIANT"])]["exemple"]
    vrai = np.array(ex["vrai"])
    fig, ax = plt.subplots(figsize=(6.9, 2.1))
    ax.axvspan(ex["debut"], ex["fin"], color="#f3e3d8", lw=0, label="thermocouple RX4 en biais (+5 °C)")
    ax.plot(vrai, color=ENCRE, lw=1.2, label="RON vrai")
    ax.plot(np.array(ex["1"], float), color=LINEAIRE, lw=0.8, label="1 thermocouple")
    ax.plot(np.array(ex["3"], float), color=RETENU, lw=0.8, label="3 thermocouples + vote")
    ax.set_xlim(0, vrai.size)
    ax.set_xlabel("échantillon du bloc de contrôle (3 min)")
    ax.set_ylabel("RON")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=4, borderaxespad=0)
    enregistrer(fig, "innovation")


if __name__ == "__main__":
    main()
