"""Écrit rapport.tex : les chiffres sont lus dans tp/*.json (notebook et innovation_capteurs.py).

    cd tp && python innovation_capteurs.py && cd ..
    python rapport/schemas.py && python rapport/figures.py && python rapport/generer_rapport.py
    cd rapport && pdflatex rapport.tex && pdflatex rapport.tex
"""
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
TP = ICI.parent / "tp"
sys.path.insert(0, str(TP))
from criteres import AUTRES_GRAINES, CRITERES, GRAINE_PRINCIPALE  # noqa: E402

R = {g: json.loads((TP / f"resultats_{g}.json").read_text(encoding="utf-8"))
     for g in (GRAINE_PRINCIPALE, *AUTRES_GRAINES)}
P = R[GRAINE_PRINCIPALE]
S = P["sorties"]
INNO = json.loads((TP / "innovation_capteurs.json").read_text(encoding="utf-8"))
ORDRE = ["NOx", "RON", "H2S", "SO2", "C4"]
NOM = {"NOx": "NOx", "RON": "RON", "H2S": r"H$_2$S", "SO2": r"SO$_2$", "C4": "C4"}
UNITE = {"NOx": r"mg/Nm$^3$", "RON": "points", "H2S": r"\% mol", "SO2": r"\% mol", "C4": r"\% mol"}


def n(x, d=3):
    """Nombre à la française."""
    return f"{x:.{d}f}".replace(".", "{,}")


def signe(texte):
    """Vrai signe moins, en gardant les chiffres dans la police du texte."""
    return texte.replace("-", "$-$")


def d_(s):
    return 2 if s == "NOx" else 3


def v(s, cle):
    return n(S[s][cle], d_(s))


def rm(s, bloc="controle"):
    return n(S[s][bloc]["RMSE"], d_(s))


def valide(res, s):
    return all(l["ok"] for l in res["sorties"][s]["criteres"])


def verdict(res, s):
    return "validé" if valide(res, s) else r"\textbf{non validé}"


def tableau(colonnes, entetes, lignes, legende, taille=r"\small"):
    corps = "\n".join(" & ".join(l) + r" \\" for l in lignes)
    titres = " & ".join(r"\titre{" + e + "}" for e in entetes)
    return (r"\begin{table}[H]\centering" + taille + "\n" + rf"\caption{{{legende}}}" + "\n"
            + rf"\begin{{tabular}}{{{colonnes}}}\toprule" + "\n" + r"\rowcolor{fond} " + titres + r" \\ \midrule"
            + "\n" + corps + "\n" + r"\bottomrule\end{tabular}" + "\n" + r"\end{table}")


def figure(fichier, largeur, legende):
    return (r"\begin{figure}[H]\centering" + "\n"
            + rf"\includegraphics[width={largeur}\linewidth]{{figures/{fichier}}}" + "\n"
            + rf"\caption{{{legende}}}" + "\n" + r"\end{figure}")


def question(num, texte):
    return rf"\begin{{qbox}}{{Q{num}}}" + "\n" + texte + "\n" + r"\end{qbox}"


def badge(ok):
    return r"\ok{validé}" if ok else r"\ko{non validé}"


# --------------------------------------------------------------------------- tableaux
t_criteres = tableau(
    "lcccl", ["Sortie", "R min", "RMSE max", "Gain min", "Référence à battre"],
    [[NOM[s], n(c["R_min"], 2), n(c["RMSE_max"], 2) + " " + UNITE[s], n(c["gain_min"], 2), c["reference"]]
     for s, c in ((s, CRITERES[s]) for s in ORDRE)],
    "Critères d'acceptation, fixés avant les calculs sur nos numéros.")

donnees = P["donnees"]
t_donnees = tableau(
    "llcccc", ["Contexte", "Sortie", "Entrées", r"$T_s$", "Échantillons", r"Codes $-9999$"],
    [[nom, sortie, str(donnees[k]["entrees"]), f"{donnees[k]['Ts_min']:.0f} min", str(donnees[k]["n"]),
      str(donnees[k]["tags_invalides"])] for k, nom, sortie in (
        ("nox", "Cheminées", "NOx"), ("ron", "Powerforming", "RON"),
        ("sru", "Récupération du soufre", r"H$_2$S, SO$_2$"), ("c4", "Débutaniseur", "C4"))],
    f"Données simulées pour le numéro {GRAINE_PRINCIPALE}.")

q1 = P["q1"]
t_q1 = tableau(
    "lccc", ["Détecteur", "Points signalés", "Vrais outliers trouvés", "Incidents réels effacés"],
    [[nom.replace("3 sigma", r"3 $\sigma$"), str(a), f"{b}/{c}", f"{d}/{e}"] for nom, (a, b, c, d, e) in q1.items()],
    "Comparaison des détecteurs sur la sortie du débutaniseur.")

lignes = []
for s in ORDRE:
    scores = S[s]["validation"]
    texte = []
    for k, x in scores.items():
        morceau = f"{k} : {n(x, d_(s) + 1)}"
        texte.append(r"\textbf{\textcolor{accent}{" + morceau + "}}" if k == S[s]["retenu"] else morceau)
    lignes.append([NOM[s], r" \quad ".join(texte)])
t_validation = tableau(r"l>{\raggedright\arraybackslash}p{0.84\linewidth}",
                       ["Sortie", "RMSE sur la validation (en couleur : modèle retenu)"],
                       lignes, "Choix du modèle sur le bloc de validation.")

t_tailles = tableau(
    "lccc", ["Sortie", "Apprentissage", "Validation", "Contrôle (noté)"],
    [[NOM[s]] + [str(x) for x in S[s]["tailles"][:2]] + [str(S[s]["n_controle"])] for s in ORDRE],
    "Taille des trois blocs, dans l'ordre du temps.")

t_controle = tableau(
    "llccccc", ["Sortie", "Modèle retenu", "R", "RMSE", "RMSE réf.", "Gain", "Verdict"],
    [[NOM[s], S[s]["retenu"], n(S[s]["controle"]["R"]), rm(s), rm(s, "reference"),
      n(S[s]["gain"], 2), badge(valide(P, s))] for s in ORDRE],
    "Performances sur le bloc de contrôle (comparaison à la valeur vraie du simulateur).")


def exigence(texte):
    return (texte.replace(">=", r"$\geq$").replace("<=", r"$\leq$").replace(".", "{,}")
            .replace("entre 0,5 et 1,5", "0{,}5 à 1{,}5"))


def ligne_critere(libelle, cle):
    cellules = [libelle]
    for s in ORDRE:
        l = next((l for l in S[s]["criteres"] if cle(l["critère"])), None)
        if l is None:
            cellules.append("--")
            continue
        valeur = n(l["valeur"], 2 if abs(l["valeur"]) >= 1 else 3)
        valeur = valeur if l["ok"] else r"\ko{" + valeur + "}"
        cellules.append(valeur + r" {\scriptsize\color{gris}(" + exigence(l["exigence"]) + ")}")
    return cellules


t_matrice = tableau(
    "lccccc", ["Critère"] + [NOM[s] for s in ORDRE],
    [ligne_critere("R", lambda c: c == "R"), ligne_critere("RMSE", lambda c: c == "RMSE"),
     ligne_critere("Gain", lambda c: c.startswith("gain")), ligne_critere(r"$|$biais$|$/écart-type", lambda c: "biais" in c),
     ligne_critere("Échelon modèle/réel", lambda c: "échelon" in c), ligne_critere("Rappel des pics", lambda c: "pics" in c)],
    "Tous les critères d'un coup d'\\oe il (entre parenthèses : l'exigence ; en rouge : non respecté).",
    r"\footnotesize\setlength{\tabcolsep}{4pt}")


def resultats(s, commentaire, avis):
    r = S[s]
    e = r["echelon"]
    ac = r["autocorr"]
    fich = s.lower()
    couleur = "okbox" if valide(P, s) else "kobox"
    return "\n".join([
        rf"\subsection{{{NOM[s]}}}",
        r"\begin{figure}[H]\centering",
        rf"\includegraphics[width=0.84\linewidth]{{figures/suivi_{fich}}}\\[1pt]",
        rf"\includegraphics[width=0.84\linewidth]{{figures/4plot_{fich}}}",
        rf"\caption{{{NOM[s]} : suivi au début du contrôle (en haut) et 4-plot du résidu, vrai moins estimé (en bas).}}",
        r"\end{figure}",
        rf"Modèle retenu sur la validation : \textbf{{{r['retenu']}}}. Sur le contrôle : "
        rf"R $=$ {n(r['controle']['R'])}, RMSE $=$ {rm(s)} {UNITE[s]}, biais $=$ {signe(n(r['controle']['biais'], d_(s) + 1))}.",
        commentaire,
        rf"\textbf{{Essai en échelon}} ({e['échelon'].replace('%', chr(92) + '%')}, modèle {e['modèle testé']}) : "
        rf"le procédé change de {signe(n(e['gain réel']))} et le modèle de {signe(n(e['gain modèle']))} "
        rf"(rapport {n(r['rapport_echelon'], 2)}). "
        rf"Autocorrélation du résidu aux retards 1, 5 et 20 : {n(ac[0], 2)} ; {n(ac[1], 2)} ; {n(ac[2], 2)}.",
        rf"\begin{{{couleur}}}\textbf{{Verdict :}} {avis}\end{{{couleur}}}",
    ])


q4 = P["q4"]
t_q4 = tableau(
    "lcc", ["Structure (RON)", "RMSE totale", "RMSE en transition"],
    [[k, n(q4[k][0]), n(q4[k][1])] for k in ("MLP global", "Commutation franche", "Agrégation floue")],
    "Q4 : un MLP global contre deux MLP locaux.")

q5 = P["q5"]
t_q5 = tableau(
    "lccc", ["Option (C4)", "R", "RMSE", "MAE"],
    [[k, n(x["R"]), n(x["RMSE"], 4), n(x["MAE"], 4)] for k, x in q5.items()],
    "Q5 : analyseur seul, NMA et NARX sur le bloc de contrôle.")

# --------------------------------------------------------------------------- innovation
I = INNO[str(GRAINE_PRINCIPALE)]
UN, DEUX, TROIS = "1 (actuel)", "2 (duplex)", "3 (triplex)"
CI = I["configurations"]
assert I["retenue"] == TROIS and abs(CI[UN]["controle"]["rmse"] - S["RON"]["controle"]["RMSE"]) < 1e-6
assert all(r["retenue"] == TROIS for r in INNO.values())


def pc(x):
    return f"{100 * x:.0f}~\\%"


def er(p):
    return r"\ko{arrêt}" if p["rmse"] is None else n(p["rmse"])


t_inno_val = tableau(
    "lcccc", ["Thermocouples par réacteur", "Capteurs ajoutés", "Pire erreur (panne / sain)",
              "Disponibilité minimale", "Règle respectée"],
    [[nom, str(r["ajoutes"]), r"$\times$ " + n(r["validation"]["pire_degradation"], 2),
      pc(r["validation"]["disponibilite_min"]), r"\ok{oui}" if r["validation"]["conforme"] else r"\ko{non}"]
     for nom, r in CI.items()],
    "Choix sur la \\emph{validation} : toute panne simple (4 types sur 4 réacteurs).",
    r"\footnotesize\setlength{\tabcolsep}{4pt}")

t_inno_ctl = tableau(
    "lccccc", ["Thermocouples", "Sans panne", "Biais +5 °C", "Dérive", "Valeur gelée", "Capteur perdu"],
    [[nom, n(r["controle"]["fenetre_sans_panne"])] + [er(r["pannes"][k]) for k in ("biais", "derive", "gel", "perte")]
     for nom, r in CI.items()],
    "Verdict sur le \\emph{contrôle} : RMSE du RON pendant la panne d'un thermocouple (moyenne sur les 4 réacteurs).")

t_inno_graines = tableau(
    "lcccc", ["Numéro", "Sans panne : 1 TC", "Sans panne : 3 TC", "Pire panne : 1 TC", "Pire panne : 3 TC"],
    [[g, n(r["configurations"][UN]["controle"]["rmse"]), n(r["configurations"][TROIS]["controle"]["rmse"]),
      n(max(p["rmse"] for p in r["configurations"][UN]["pannes"].values() if p["rmse"] is not None)) + " (+ arrêt)",
      n(max(p["rmse"] for p in r["configurations"][TROIS]["pannes"].values()))] for g, r in INNO.items()],
    "Innovation sur les trois numéros du groupe (RMSE du RON sur le contrôle).")

autre = INNO[str(AUTRES_GRAINES[0])]["configurations"][TROIS]
source = (TP / "innovation_capteurs.py").read_text(encoding="utf-8")
debut_code = source.index("def voter(")
code_voter = source[debut_code:source.index("\n\n\n", debut_code)]
section_inno = r"""\section{Innovation : des capteurs ajoutés et un vote}\label{sec:inno}
\subsection{Le problème}
Le capteur logiciel surveille l'analyseur, mais \emph{rien ne surveille les thermocouples} RX1 à RX4 qui
l'alimentent. Un thermocouple qui dérive fausse le RON estimé sans alerte ; un thermocouple perdu arrête
l'estimation.

\subsection{Ce que nous avons ajouté}
Un ou deux thermocouples en plus sur chaque réacteur, et le capteur logiciel reçoit la \textbf{médiane} des
mesures. Avec trois thermocouples, une mesure fausse est simplement ignorée. Nous n'avons pas inventé une
nouvelle grandeur physique : le simulateur ne la fournit pas, et il aurait fallu écrire nous-mêmes sa
relation avec le RON, donc le gain n'aurait rien prouvé. Les capteurs ajoutés mesurent la même température,
avec le même bruit (0{,}05~\%) et des anomalies tirées indépendamment. Le code est dans
\texttt{tp/innovation\_capteurs.py} ; le simulateur n'est pas modifié. Le vote tient en quelques lignes
(une mesure perdue, codée $-9999$, est écartée avant la médiane) :
""" + "{\\footnotesize\\begin{verbatim}\n" + code_voter + "\n\\end{verbatim}}\n" + r"""

\subsection{Choix sur la validation}
Règle écrite dans le code : sous toute panne simple, l'erreur augmente d'au plus 25~\% et l'estimation reste
disponible au moins 90~\% du temps. On prend la configuration conforme la moins chère.
""" + t_inno_val + r"""
Deux thermocouples ne suffisent pas : quand les deux ne sont pas d'accord, on ne sait pas lequel croire.
Seuls \textbf{trois thermocouples} respectent la règle, et c'est le cas pour les trois numéros.

\subsection{Verdict sur le contrôle}
La panne est placée sur un thermocouple pendant 40~\% du bloc de contrôle.
""" + t_inno_ctl + figure("innovation", 1, "Un thermocouple de RX4 est en biais dans la zone colorée : avec "
    "un seul capteur l'estimation se décale, avec le vote elle reste proche du RON vrai.") + (
    "Avec un biais, la RMSE passe de " + n(CI[UN]["pannes"]["biais"]["rmse"]) + " (un thermocouple) à "
    + n(CI[TROIS]["pannes"]["biais"]["rmse"]) + " (trois). Quand un thermocouple est perdu, l'estimation "
    "s'arrêtait ; elle continue maintenant avec une RMSE de " + n(CI[TROIS]["pannes"]["perte"]["rmse"]) + ".\n") + (
    t_inno_graines) + r"""
\subsection{Ce que cela n'apporte pas, et son coût}
\begin{itemize}
\item \textbf{Aucun gain de précision sans panne} : """ + n(CI[UN]["controle"]["rmse"]) + r""" avant, """ + n(CI[TROIS]["controle"]["rmse"]) + r""" après. L'apport est la tolérance aux pannes.
\item Avec le numéro """ + str(AUTRES_GRAINES[0]) + r""", la RMSE pendant la valeur gelée reste à """ + n(autre["pannes"]["gel"]["rmse"]) + r""", au-dessus du critère de 0{,}45 (la même période sans panne donne déjà """ + n(autre["controle"]["fenetre_sans_panne"]) + r""").
\item Coût : \textbf{""" + str(CI[TROIS]["ajoutes"]) + r""" thermocouples de plus}, leur câblage et leurs voies d'acquisition. Le calcul d'une médiane est négligeable.
\item Hypothèse forte : les pannes sont indépendantes. Une cause commune (même doigt de gant, même câble) ou
deux thermocouples d'un même réacteur en panne en même temps font échouer le vote.
\end{itemize}

\subsection{Deuxième extension : une interface web}
L'équipe a aussi développé une interface (\texttt{src/}, un seul fichier HTML) : schémas animés des quatre
unités, rejeu des séquences, comparaison de modèles et affichage des échecs. Elle utilise un \textbf{autre
protocole} que ce rapport : ses chiffres ne sont pas ceux des tableaux ci-dessus.
""" + figure("interface.png", 0.72, "L'interface web : extrait de la vue générale de l'unité NOx.")


lignes_h = "\n".join(" & ".join([
    str(l["h"]), "--" if l["délai (h)"] is None else str(int(l["délai (h)"])),
    "oui" if l["fausse alarme avant la panne"] else "non",
    "non" if l["alarme sans aucune panne"] is None else f"oui ($k={int(l['alarme sans aucune panne'])}$)"]) + r" \\"
    for l in P["q7"]["h"])
NON = r"\textbf{non}"
t_graines = tableau(
    "l" + "c" * 3, ["Sortie"] + [str(g) for g in R],
    [[NOM[s]] + [f"{n(res['sorties'][s]['controle']['RMSE'], d_(s))} ({'oui' if valide(res, s) else NON})"
                 for res in R.values()] for s in ORDRE],
    "RMSE de contrôle et validation (oui/non) pour les trois numéros du groupe.")


h2s, so2 = S["H2S"], S["SO2"]
c4_autre = R[AUTRES_GRAINES[0]]["sorties"]["C4"]
q8 = P["q8"]
autres_q4 = [R[g]["q4"] for g in AUTRES_GRAINES]

couverture = "\n".join(
    " & ".join([NOM[s], S[s]["retenu"], n(S[s]["controle"]["R"]), rm(s) + r" {\scriptsize\color{gris}/ "
               + n(CRITERES[s]["RMSE_max"], 2) + "}", badge(valide(P, s))]) + r" \\" for s in ORDRE)

doc = r"""\documentclass[11pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[french]{babel}
\usepackage{charter}
\usepackage[scaled=0.92]{helvet}
\usepackage[a4paper,margin=2cm,top=2.2cm,headheight=15pt]{geometry}
\usepackage{microtype,graphicx,booktabs,array,tabularx,float,caption,enumitem,needspace,fancyhdr,lastpage,titlesec}
\usepackage[table]{xcolor}
\usepackage[most]{tcolorbox}
\usepackage{tocloft}
\setlength{\cftbeforesecskip}{0pt}\renewcommand{\cftsecfont}{\sffamily}\renewcommand{\cftsecpagefont}{\sffamily}
\usepackage{hyperref}
\definecolor{encre}{HTML}{14283C}
\definecolor{accent}{HTML}{B4531A}
\definecolor{fond}{HTML}{E9EEF4}
\definecolor{gris}{HTML}{62707E}
\definecolor{vert}{HTML}{0B6B4F}
\definecolor{rouge}{HTML}{A8261C}
\hypersetup{colorlinks=true,linkcolor=encre,urlcolor=accent,pdftitle={Capteurs logiciels pour une raffinerie}}
\captionsetup{font={small},labelfont={bf,sf,color=encre},textfont={color=gris},skip=4pt}
\setlength{\parindent}{0pt}
\setlength{\parskip}{5pt plus 1pt}
\setlength{\intextsep}{7pt plus 2pt}
\setlist{nosep,leftmargin=1.4em}
\renewcommand{\arraystretch}{1.15}
\titleformat{\section}{\sffamily\bfseries\Large\color{encre}}{\thesection}{0.7em}{}[{\color{accent}\titlerule[1.2pt]}]
\titleformat{\subsection}{\sffamily\bfseries\large\color{encre}}{\thesubsection}{0.6em}{}
\titlespacing*{\section}{0pt}{12pt plus 3pt}{6pt}
\titlespacing*{\subsection}{0pt}{8pt plus 2pt}{3pt}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\sffamily\footnotesize\color{gris}Capteurs logiciels pour une raffinerie}
\fancyhead[R]{\sffamily\footnotesize\color{gris}ENSAM Casablanca, M1 MIT}
\fancyfoot[C]{\sffamily\footnotesize\color{gris}\thepage\ / \pageref{LastPage}}
\renewcommand{\headrulewidth}{0.4pt}
\newcommand{\titre}[1]{{\leavevmode\sffamily\bfseries\color{encre}#1}}
\newcommand{\ok}[1]{\textbf{\textcolor{vert}{#1}}}
\newcommand{\ko}[1]{\textbf{\textcolor{rouge}{#1}}}
\newtcolorbox{qbox}[1]{enhanced,breakable,colback=fond!55,colframe=fond!55,boxrule=0pt,arc=0pt,
  borderline west={2.5pt}{0pt}{encre},left=9pt,right=8pt,top=4pt,bottom=4pt,before upper={\textbf{\sffamily\color{encre}#1.}\ }}
\newtcolorbox{okbox}{enhanced,colback=vert!6,colframe=vert!6,boxrule=0pt,arc=0pt,borderline west={2.5pt}{0pt}{vert},left=9pt,top=3pt,bottom=3pt}
\newtcolorbox{kobox}{enhanced,colback=rouge!6,colframe=rouge!6,boxrule=0pt,arc=0pt,borderline west={2.5pt}{0pt}{rouge},left=9pt,top=3pt,bottom=3pt}
\begin{document}

\thispagestyle{empty}
\vspace*{-12mm}
{\centering\includegraphics[width=0.40\linewidth]{figures/logo_ensam}\par}
\vspace{6pt}
\begin{tcolorbox}[enhanced,colback=encre,colframe=encre,arc=0pt,boxrule=0pt,left=16pt,right=16pt,top=12pt,bottom=12pt]
\sffamily\color{white}
{\small Master 1 MIT, module Smart Sensors}\\[14pt]
{\fontsize{27}{32}\selectfont\bfseries Capteurs logiciels\\pour une raffinerie}\\[10pt]
{\large NOx, indice d'octane, soufre et butane estimés à partir de mesures simples}
\end{tcolorbox}
\vspace{8pt}
\begin{minipage}[t]{0.55\linewidth}
{\sffamily\bfseries\color{encre}Réalisé par}\\[3pt]
\begin{tabular}{@{}ll}
Lbah Soulaimane & """ + str(GRAINE_PRINCIPALE) + r""" \\
Jamal Lachguer & """ + str(AUTRES_GRAINES[0]) + r""" \\
Oujakka Miloud & """ + str(AUTRES_GRAINES[1]) + r""" \\
\end{tabular}
\end{minipage}\hfill
\begin{minipage}[t]{0.40\linewidth}
{\sffamily\bfseries\color{encre}Encadrant}\\[3pt]
Pr.~Youness Ghazi\\[8pt]
{\sffamily\bfseries\color{encre}Année universitaire}\\[3pt]
2026/2027
\end{minipage}

\vspace{8pt}
{\sffamily\bfseries\large\color{encre}Résultats en un coup d'\oe il}\\[4pt]
{\small\renewcommand{\arraystretch}{1.12}
\begin{tabularx}{\linewidth}{lXccc}\toprule
\rowcolor{fond} \titre{Sortie} & \titre{Modèle retenu} & \titre{R} & \titre{RMSE / maximum} & \titre{Verdict} \\ \midrule
""" + couverture + r"""
\bottomrule\end{tabularx}}

\vspace{8pt}
\begin{qbox}{Notre innovation}
Trois thermocouples par réacteur et un vote médian sur le powerforming (section~\ref{sec:inno}) : un
thermocouple en panne n'arrête plus l'estimation du RON et la perturbe beaucoup moins.
\end{qbox}

\vspace{6pt}
{\sffamily\bfseries\large\color{encre}Sommaire}\par\vspace{2pt}
{\small\setcounter{tocdepth}{1}\makeatletter\@starttoc{toc}\makeatother}
\vfill
{\footnotesize\color{gris}Données simulées avec le simulateur du cours. Code :
\url{https://github.com/jamallachguer94-creator/projet_soft_sensor} (branche \texttt{refinery-intelligence-dev}).}
\newpage

\section{Le problème et notre démarche}
Une raffinerie a quatre mesures importantes faites par des analyseurs chers, lents ou fragiles. Un
\emph{capteur logiciel} est un modèle qui calcule cette grandeur à partir de mesures faciles
(températures, débits, pressions). Toutes nos données viennent du simulateur du cours : ce ne sont pas
des données d'usine.

Nous avons suivi les étapes du cours : nettoyage, régresseurs, découpage dans le temps (apprentissage,
validation, contrôle), estimation, validation puis mise en service. Deux règles :
\begin{itemize}
\item les modèles apprennent seulement avec les entrées mesurées et la sortie de l'analyseur ;
\item la valeur vraie du simulateur sert seulement à noter les résultats.
\end{itemize}
Les résultats détaillés sont ceux du numéro """ + str(GRAINE_PRINCIPALE) + r""" (choisi avant les calculs).
Les deux autres numéros du groupe servent de contrôle de robustesse (section~\ref{sec:robustesse}).
""" + t_donnees + r"""
\begin{figure}[H]\centering\sffamily\footnotesize
\begin{minipage}{0.49\linewidth}\includegraphics[width=\linewidth]{figures/schema_nox}\\\centering Cheminées (NOx)\end{minipage}\hfill
\begin{minipage}{0.49\linewidth}\includegraphics[width=\linewidth]{figures/schema_ron}\\\centering Powerforming (RON)\end{minipage}\\[8pt]
\begin{minipage}{0.49\linewidth}\includegraphics[width=\linewidth]{figures/schema_sulfur}\\\centering Récupération du soufre (H$_2$S, SO$_2$)\end{minipage}\hfill
\begin{minipage}{0.49\linewidth}\includegraphics[width=\linewidth]{figures/schema_c4}\\\centering Débutaniseur (C4)\end{minipage}
\caption{Schémas simplifiés des quatre procédés : en vert les variables d'entrée, en orange ce que l'on estime.}
\end{figure}

\section{Phase 0 : critères fixés à l'avance}
Nous avons écrit les critères dans \texttt{tp/criteres.py} avant de lancer les calculs sur nos numéros.
Les seuils de R, RMSE, gain et biais reprennent ceux du tutoriel du cours. Le rappel des pics et la
tolérance de l'essai en échelon sont nos propres choix. Nous avions déjà fait des essais sur d'autres
graines pendant la mise au point.
""" + t_criteres + r"""
En plus, pour toutes les sorties : $|$biais$|$ inférieur à 0{,}2 fois l'écart-type de la sortie, et à
l'essai en échelon un gain du modèle de même signe que celui du procédé, entre 0{,}5 et 1{,}5 fois sa
valeur. Pour H$_2$S, au moins 70~\% des pics doivent être vus. Le NOx et le RON remplacent un analyseur
arrêté ; pour le soufre, les experts regardent surtout les pics ; le capteur C4 doit faire nettement mieux
que d'attendre l'analyseur.
""" + question(0, r"""Peut-on utiliser les sorties passées ? NOx et RON : non, car le capteur doit marcher quand
l'analyseur est en maintenance. SRU : non pour la même raison (les gaz acides abîment l'analyseur). C4 : oui
pour compenser le retard, car l'analyseur fonctionne ; mais ce modèle ne peut pas servir de secours pendant
une longue panne.""") + r"""

\section{Phase 1 : nettoyage}
Les codes $-9999$ sont remplacés par des valeurs vides. Les valeurs aberrantes sont cherchées avec un
filtre de Hampel sur une fenêtre glissante de 41 points (seuil 6), et les trous de 3 points au plus sont
interpolés. Ce nettoyage est fait après coup sur tout l'historique : il utilise aussi des points futurs,
donc il n'est pas utilisable tel quel en temps réel.
""" + t_q1 + r"""
\begin{qbox}{Q1} Les deux détecteurs trouvent les mêmes vrais outliers, mais Hampel (ici calculé sur
toute la série) efface plus de points qui sont de vrais incidents. D'après le livre (§3.3), l'algorithme
ne fait que proposer : la décision finale revient à une personne, avec les experts du site.
\end{qbox}

\section{Phase 2 : régresseurs et découpage}
Nous avons pris les retards du livre : aucun retard pour le NOx (modèle statique), retards 1 à 3 pour le
RON, retards 0, 5, 7 et 9 pour le soufre, 0, 4 et 8 pour le C4. Les deux températures de pied du
débutaniseur, presque identiques, sont remplacées par leur moyenne \texttt{x67}. Pour le C4, l'analyseur
publie avec environ 6 échantillons de retard : la cible est donc la mesure décalée de 6 échantillons.
""" + t_tailles + figure("correlations", 0.92, "Les 10 régresseurs les plus corrélés à la sortie (SRU : H$_2$S).") + r"""
\begin{qbox}{Q2} Pour le C4, c'est cohérent : \texttt{x67} aux retards 4 et 8 est le mieux corrélé. Pour le
H$_2$S, les retards 5 à 9 de \texttt{AIR\_MEA\_2} ressortent, mais cet air est réglé par une boucle à
partir de l'analyseur : la corrélation vient en partie de cette boucle et pas d'une cause. \texttt{AIR\_MEA}
a une corrélation très faible alors que l'excès d'air agit fortement sur le H$_2$S. La corrélation ne
mesure qu'un lien linéaire entre deux variables : elle manque un effet exponentiel qui dépend du rapport
air/gaz.
\end{qbox}

\section{Phase 3 : estimation}
Pour chaque sortie, nous avons essayé le modèle linéaire (moindres carrés) et des réseaux MLP à une
couche (tangente hyperbolique, arrêt anticipé), avec 5, le nombre du livre et 16 neurones. Le modèle
retenu est celui qui a la plus petite erreur sur la \textbf{validation}, par rapport à la sortie mesurée.
""" + t_validation + r"""
\begin{qbox}{Q3} Sur le contrôle, le gain du modèle retenu par rapport au linéaire est le plus grand pour
le RON (""" + n(S["RON"]["lineaire"]["RMSE"]) + r""" $\to$ """ + rm("RON") + r""") et le NOx (""" + n(S["NOx"]["lineaire"]["RMSE"], 2) + r""" $\to$ """ + rm("NOx") + r""" mg/Nm$^3$) :
ces procédés ne sont pas linéaires (seuils sur le NOx, effet courbe de la température sur le RON). Il est
plus petit pour le H$_2$S, le SO$_2$ et surtout le C4 (linéaire sans sortie passée : """ + n(S["C4"]["lineaire"]["RMSE"], 4) + r""",
MLP du livre sans sortie passée : """ + n(q5["NMA"]["RMSE"], 4) + r"""). Pour le C4, la composition de la charge n'est pas
mesurée : aucun modèle ne peut retrouver son effet avec ces entrées seules.
\end{qbox}
""" + t_q4 + r"""
\begin{qbox}{Q4} Nous ne retrouvons pas le gain du livre : le MLP global a la plus petite erreur, au total
comme en transition. Chaque MLP local n'apprend que sur une partie des données (""" + str(q4["tailles locales"][0]) + r""" et """ + str(q4["tailles locales"][1]) + r""" points),
et un seul réseau suffit ici à représenter les deux points de fonctionnement. Avec les deux autres
numéros, le MLP global reste meilleur au total (""" + " ; ".join(f"{n(q['MLP global'][0])} contre {n(q['Agrégation floue'][0])}" for q in autres_q4) + r"""), mais en transition le résultat dépend du jeu.
\end{qbox}
""" + t_q5 + r"""
\begin{qbox}{Q5} L'analyseur seul ne coûte rien de plus : un capteur logiciel qui ne fait pas mieux que lui
est inutile, c'est donc la vraie référence. Le NARX est le meilleur ici car il utilise les dernières
valeurs publiées. Mais si l'analyseur tombe en panne longtemps, ces entrées disparaissent. Pour surveiller
l'analyseur, un NARX recopie aussi ses erreurs : un biais de l'analyseur entre dans l'estimation et l'écart
entre les deux reste petit.
\end{qbox}

\section{Phase 4 : validation sur le bloc de contrôle}
\subsection{Un point important sur la notation}\label{sec:notation}
Au départ, le notebook ne notait que les instants où la sortie mesurée existait encore après nettoyage.
Nous avons vu que le nettoyage efface aussi de vrais pics du soufre : sur le contrôle, """ + str(h2s["retires"]) + r""" instants
sans mesure pour le H$_2$S ont une valeur vraie moyenne de """ + n(h2s["moy_retires"], 2) + r"""~\% mol, contre """ + n(h2s["moy_vrai"], 2) + r"""~\% mol sur
l'ensemble du bloc. En les enlevant, la RMSE du H$_2$S était de """ + n(h2s["rmse_partiel"]) + r""" (critère respecté) ; en les
comptant, elle est de """ + rm("H2S") + r""" (critère non respecté). Nous gardons la notation sur \textbf{tous} les instants,
qui est la plus honnête. Cette correction a été faite après avoir vu le contrôle : elle ne change aucun
modèle ni aucun critère, et elle rend le résultat moins bon. La validation, elle, reste calculée sur la
mesure nettoyée : les pics effacés n'ont donc pas non plus servi à apprendre.
""" + t_controle + t_matrice + "\n\n" + resultats(
    "NOx",
    "Le suivi est bon. Le résidu est à peu près centré (petit biais), mais il n'est pas blanc : le nuage au retard 1 est allongé. "
    "Le simulateur du NOx est statique ; comme les débits changent lentement, une erreur d'approximation du "
    "réseau se répète d'une heure à la suivante.",
    "les critères sont respectés. Un essai sur site est possible en parallèle de l'analyseur, pas à sa "
    "place. Avant cela il faut des données réelles, surveiller les points hors du domaine appris et "
    "recaler le modèle régulièrement avec l'analyseur.") + "\n\n" + resultats(
    "RON",
    "Le réseau suit les changements de point de fonctionnement, alors que le linéaire garde un écart. "
    "Le résidu a quelques grandes valeurs isolées et des périodes plus agitées ; ses queues s'écartent "
    "de la loi normale. L'activité du catalyseur n'est pas mesurée.",
    "les critères sont respectés. Avant un essai sur site : vérifier le comportement pendant les "
    "régénérations du catalyseur et prévoir un recalage dans le temps.") + "\n\n" + resultats(
    "H2S",
    "Le résidu est faible la plupart du temps mais très grand pendant les pics : leur hauteur est mal "
    "estimée. Le modèle voit pourtant " + n(100 * h2s["rappel_pics"], 0) + r"~\% des instants de pic (linéaire : "
    + n(100 * h2s["rappel_pics_lineaire"], 0) + r"~\%).",
    r"\textbf{non validé} : la RMSE (" + rm("H2S") + r") dépasse 0{,}08. La cause probable est le nettoyage, "
    "qui retire des pics de la mesure (section \\ref{sec:notation}). Amélioration à tester sur la "
    "validation : ne pas appliquer le filtre de Hampel à la sortie du soufre, puis refaire l'apprentissage "
    "et juger sur de nouvelles données. Pas d'essai sur site dans l'état actuel.") + "\n\n" + resultats(
    "SO2",
    "Le comportement est proche de celui du H$_2$S. Là aussi des pics sont absents de la mesure nettoyée : "
    + str(so2["retires"]) + " instants du contrôle.",
    "les critères sont respectés mais la marge sur la RMSE est faible (" + rm("SO2") + " pour 0{,}08 au plus). "
    "Avant un essai, il faut traiter le même problème de nettoyage que pour le H$_2$S.") + "\n\n" + resultats(
    "C4",
    "Le modèle suit la tendance mais sous-estime les grandes montées. L'essai en échelon est fait sur le "
    "modèle sans sortie passée, car un NARX a besoin de mesures d'analyseur.",
    "les critères sont respectés de justesse (gain " + n(S["C4"]["gain"], 2) + " pour 1{,}20 au moins). Avec le numéro "
    + str(AUTRES_GRAINES[0]) + ", le C4 n'est pas validé (gain " + n(c4_autre["gain"], 2) + "). Nous ne proposons pas "
    "encore d'essai sur site : il faut d'abord vérifier le gain sur plusieurs périodes.") + r"""

\begin{qbox}{Q6} Aucun résidu n'est blanc : l'autocorrélation au retard 1 va de
""" + n(min(S[s]["autocorr"][0] for s in ORDRE), 2) + r""" à """ + n(max(S[s]["autocorr"][0] for s in ORDRE), 2) + r""".
Le modèle ne voit pas tout : des variables non mesurées (activité du catalyseur, composition de la charge)
et une partie de la dynamique. Un R élevé ne suffit pas : le H$_2$S a R $=$ """ + n(h2s["controle"]["R"], 2) + r""" et échoue quand même sur
la RMSE.
\end{qbox}

\section{Phase 5 : mise en service}
Le capteur logiciel tourne à côté de l'analyseur. Un CUSUM ($k=1$) cumule l'écart normalisé entre les
deux ; au-delà d'un seuil $h$, on déclare l'analyseur en défaut et on publie la valeur du capteur
logiciel. La moyenne et l'écart-type de l'écart sont calculés sur la validation. Nous testons sur le NOx un
biais de 5 écarts-types ajouté à l'analyseur.
""" + figure("supervision", 0.86, "Après l'alarme, la valeur publiée vient du capteur logiciel.") + r"""
\begin{figure}[H]\centering\footnotesize
\begin{minipage}[c]{0.65\linewidth}\centering\setlength{\tabcolsep}{3pt}
\begin{tabular}{cccc}\toprule\rowcolor{fond} \titre{$h$} & \titre{Délai (h)} & \titre{Fausse alarme avant} & \titre{Alarme sans panne} \\ \midrule
""" + lignes_h + r"""
\bottomrule\end{tabular}\end{minipage}\hfill
\begin{minipage}[c]{0.33\linewidth}\includegraphics[width=\linewidth]{figures/delai_h}\end{minipage}
\caption{Q7 : effet du seuil $h$ (NOx, biais injecté à $k=400$). Le délai augmente avec $h$.}
\end{figure}""" + r"""
\begin{qbox}{Q7} Un petit $h$ détecte vite mais peut donner une fausse alarme sur un signal sans panne ; un
grand $h$ évite les fausses alarmes mais détecte tard. On ne peut pas gagner sur les deux. Le délai vaut
ici environ $h/2$ : l'écart normalisé est limité à 3, donc la somme augmente d'environ $3-k=2$ par heure.
Le résidu seul ne dit pas \emph{qui} se trompe : une dérive du modèle donne le même signal qu'un biais de
l'analyseur. Il faut une troisième information, par exemple une analyse de laboratoire.
\end{qbox}

\begin{qbox}{Q8} Avec 30~\% d'heures perdues ajoutées, il reste
""" + n(100 * q8["taux"], 0) + r"""~\% d'heures valides : le mois
n'est """ + ("pas " if not q8["valide_sans"] else "") + r"""valide (il faut 80~\%). L'erreur sur la moyenne mensuelle est de """ + n(q8["erreur_sans"], 2) + r"""~\% sans modèle et de
""" + n(q8["erreur_avec"], 2) + r"""~\% en complétant les trous avec le capteur logiciel. Sur une vraie usine, il faudrait que ce
remplacement soit accepté par la réglementation.
\end{qbox}

""" + section_inno + r"""

\needspace{16\baselineskip}
\section{Robustesse sur les trois numéros}\label{sec:robustesse}
""" + t_graines + r"""
Le modèle est rechoisi sur la validation pour chaque numéro. Les résultats changent d'un jeu à l'autre :
un capteur validé sur un seul jeu n'est pas forcément robuste. Le H$_2$S échoue sur """ + str(sum(not valide(r, "H2S") for r in R.values())) + r""" jeux sur 3 et le
C4 sur """ + str(sum(not valide(r, "C4") for r in R.values())) + r""" sur 3.

\section{Limites et conclusion}
\begin{itemize}
\item Les données sont simulées : nous validons une démarche, pas un instrument d'usine.
\item Le nettoyage utilise des points futurs et efface de vrais pics.
\item Les résidus ne sont pas blancs : il reste de l'information non modélisée.
\item Nous avons essayé peu de tailles de réseau et un seul découpage par jeu.
\item La supervision n'est testée ici que sur le NOx et sur un biais.
\item Les capteurs ajoutés sont simulés avec des pannes indépendantes.
\end{itemize}
Avec le numéro """ + str(GRAINE_PRINCIPALE) + r""", """ + str(sum(valide(P, s) for s in ORDRE)) + r""" sorties sur 5 respectent les critères. Le NOx et le RON sont les plus
convaincants. Le H$_2$S n'est pas prêt et le C4 reste fragile. La suite logique est de corriger le
nettoyage du soufre, puis de juger sur de nouvelles données.

\paragraph{Pour relancer.}\sloppy Aller dans le dossier \texttt{tp/}, lancer
\texttt{python -m pytest test\_autocorrection.py}, exécuter le notebook avec le numéro voulu, puis
\texttt{python innovation\_capteurs.py}.
Les figures et ce rapport sont produits par \texttt{rapport/schemas.py}, \texttt{rapport/figures.py} puis
\texttt{rapport/generer\_rapport.py}.

\end{document}
"""
(ICI / "rapport.tex").write_text(doc, encoding="utf-8")
print("rapport.tex écrit")
