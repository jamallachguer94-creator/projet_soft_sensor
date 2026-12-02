"""Generate a self-contained HTML panel from the exportable, truth-free sequence."""
from __future__ import annotations
import json
from pathlib import Path


def write_dashboard(path: Path, results: dict, sequence: list[dict]) -> None:
    payload = json.dumps(sequence, ensure_ascii=False, separators=(",", ":"))
    html = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RON-X | Tableau de bord</title><style>
:root{{color-scheme:dark;--bg:#0c1424;--panel:#17243a;--ink:#eaf0f8;--muted:#aab8ca;--line:#31445e;--accent:#69b7ff}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 Inter,Segoe UI,Arial,sans-serif}}
main{{max-width:1120px;margin:28px auto;padding:0 18px}}header,.card{{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px;margin-bottom:14px}}
h1{{margin:0 0 4px;font-size:28px}}.muted,.k{{color:var(--muted)}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}}
.v{{font-size:23px;font-weight:700;margin-top:5px}}canvas{{width:100%;height:330px;display:block}}input{{width:100%;accent-color:var(--accent)}}
.tag{{display:inline-block;border-radius:20px;padding:5px 10px;background:#1d5a52}}.tag.warn{{background:#684b1e;color:#ffe0a0}}
@media(max-width:650px){{main{{padding:0 10px}}canvas{{height:250px}}h1{{font-size:22px}}}}
</style></head><body><main>
<header><h1>RON-X — Intelligent Soft Sensor</h1><div class="muted">Graine {results['seed']} · échantillonnage {results['sampling_period_minutes']} min · modèle : {results['selected_model']}</div></header>
<section class="grid"><div class="card"><div class="k">RMSE contrôle</div><div class="v">{results['control_metrics']['RMSE']:.4f}</div></div>
<div class="card"><div class="k">R contrôle</div><div class="v">{results['control_metrics']['R']:.4f}</div></div>
<div class="card"><div class="k">Couverture intervalle</div><div class="v">{results['interval_control_coverage']:.1%}</div></div>
<div class="card"><div class="k">CSO retenu par validation</div><div class="v">{'Oui' if results['cso_selected'] else 'Non — modèle de référence'}</div></div></section>
<section class="card"><h2>Estimation et intervalle calibré</h2><canvas id="plot" width="1100" height="330"></canvas><input id="idx" type="range" min="0" max="{len(sequence)-1}" value="0"><div id="details" class="muted"></div></section>
<section class="card"><h2>Lecture du point</h2><div class="grid"><div><div class="k">RON estimé</div><div class="v" id="ron">—</div></div><div><div class="k">Intervalle</div><div class="v" id="bounds">—</div></div><div><div class="k">Régime</div><div class="v" id="regime">—</div></div><div><div class="k">Confiance</div><div class="v" id="confidence">—</div></div></div></section>
<p class="muted">Vue basée sur les estimations et intervalles exportés. La vérité du simulateur n'est pas intégrée à cette séquence.</p>
</main><script>
const data={payload};const $=id=>document.getElementById(id);const slider=$('idx');const canvas=$('plot'),ctx=canvas.getContext('2d');
function draw(){{const vals=data.slice(0,Math.max(1,Number(slider.value)+1));const d=data[Number(slider.value)];ctx.clearRect(0,0,canvas.width,canvas.height);let all=vals.flatMap(x=>[x.lower,x.upper,x.ron_estimate]);let lo=Math.min(...all)-.2,hi=Math.max(...all)+.2;const X=i=>45+i*(canvas.width-75)/Math.max(1,vals.length-1),Y=v=>20+(hi-v)*(canvas.height-55)/(hi-lo||1);
ctx.strokeStyle='#31445e';for(let g=0;g<5;g++){{let y=25+g*(canvas.height-65)/4;ctx.beginPath();ctx.moveTo(40,y);ctx.lineTo(canvas.width-20,y);ctx.stroke()}}
function line(key,color,width){{ctx.beginPath();vals.forEach((v,i)=>i?ctx.lineTo(X(i),Y(v[key])):ctx.moveTo(X(i),Y(v[key])));ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke()}}
line('upper','#69c5ab',1);line('lower','#69c5ab',1);line('ron_estimate','#69b7ff',2.2);
$('ron').textContent=d.ron_estimate.toFixed(3);$('bounds').textContent=d.lower.toFixed(3)+' – '+d.upper.toFixed(3);$('regime').textContent=d.regime.toUpperCase();$('confidence').innerHTML=d.confidence==='réduite'?'<span class="tag warn">À vérifier</span>':'<span class="tag">Normale</span>';$('details').textContent='Échantillon '+d.index+' · '+d.time_hours+' h · débit '+d.debit.toFixed(2)+' · '+d.uncertainty_reason;
}}
slider.addEventListener('input',draw);draw();
</script></body></html>"""
    path.write_text(html, encoding="utf-8")
