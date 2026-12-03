"""Schémas de procédé du rapport (PDF vectoriels), dessinés avec les mêmes formes que l'interface.

    python rapport/schemas.py        # nécessite playwright et un navigateur Chromium
"""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ICI = Path(__file__).resolve().parent
MODELES = ICI.parent / "src" / "ronx" / "templates"
VARIABLES = {
    "ron": {"rx1": "RX1", "rx2": "RX2", "rx3": "RX3", "rx4": "RX4", "debit": "debit", "pressure": "P_debut",
            "analyser": "RON mesuré", "estimate": "RON estimé"},
    "nox": {"fo": "FO1 à FO6", "fg": "FG1 à FG12", "analyser": "NOx mesuré", "estimate": "NOx estimé"},
    "sulfur": {k: k for k in ("AIR_MEA_2", "AIR_MEA", "MEA_GAS", "SWS_GAS_TOT", "AIR_SWS_TOT")}
    | {"analyser": "H2S, SO2", "estimate": "H2S, SO2"},
    "c4": {"u8_charge": "u8", "u1_T_tete": "u1", "u2_P_tete": "u2", "u5_T_plateau6": "u5", "u67_T_pied": "u6, u7",
           "u3_reflux": "u3", "u9_T_eau": "u9", "u4_vers_aval": "u4", "analyser": "C4 mesuré", "estimate": "C4 estimé"},
}
STYLE = ("html,body{margin:0;background:#fff}#h{width:962px}.mm-scroll{border:0;border-radius:0;background:#fff}"
         ".mm{min-width:0}.mm-name{stroke:#fff;font-size:13px}.mm-label{font-size:12px}.mm-value{font-size:16px}"
         ".mm-unit,.mm-track,.mm-bar,.mm>.mm-label{display:none}")


def main():
    css = "".join((MODELES / f).read_text(encoding="utf-8") for f in ("fonts.css", "charts.css", "skin.css"))
    js = (MODELES / "charts.js").read_text(encoding="utf-8")
    chrome = os.environ.get("CHROME", "/usr/bin/google-chrome")
    options = {"args": ["--no-sandbox"]} | ({"executable_path": chrome} if Path(chrome).exists() else {})
    with sync_playwright() as p:
        navigateur = p.chromium.launch(**options)
        for nom, variables in VARIABLES.items():
            page = navigateur.new_page(viewport={"width": 962, "height": 380})
            page.set_content(f'<html data-theme="light"><style>{css}{STYLE}</style><body><div id="h"></div></body></html>')
            page.add_script_tag(content=js)
            page.evaluate("""([nom, variables]) => {
                RIMimic.create(document.getElementById('h'), nom);
                const svg = document.querySelector('svg.mm');
                svg.setAttribute('viewBox', '0 0 962 ' + (nom === 'sulfur' ? 340 : 360));
                for (const [cle, texte] of Object.entries(variables))
                    svg.querySelector('[data-key="' + cle + '"]').textContent = texte;
            }""", [nom, variables])
            page.evaluate("document.fonts.ready")
            hauteur = page.evaluate("document.getElementById('h').getBoundingClientRect().height")
            page.pdf(path=str(ICI / "figures" / f"schema_{nom}.pdf"), width="962px",
                     height=f"{int(hauteur) + 1}px", print_background=True, page_ranges="1")
            page.close()
        navigateur.close()


if __name__ == "__main__":
    main()
