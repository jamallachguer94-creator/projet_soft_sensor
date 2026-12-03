/* Graphiques partagés (portail et RON-X) : colonnes verticales et courbes, en SVG sans dépendance. */
(function () {
  "use strict";
  const esc = v => String(v ?? "—").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const finite = v => v !== null && v !== undefined && v !== "" && Number.isFinite(Number(v));

  function fmt(v, digits) {
    if (!finite(v)) return "n.d.";
    const x = Number(v), a = Math.abs(x);
    const d = digits ?? (a >= 100 ? 1 : a >= 10 ? 2 : a >= 1 ? 3 : 4);
    return x.toFixed(d).replace("-", "−");
  }

  function niceStep(span, count) {
    const raw = span / Math.max(1, count), power = Math.pow(10, Math.floor(Math.log10(raw)));
    const unit = raw / power;
    return (unit <= 1 ? 1 : unit <= 2 ? 2 : unit <= 2.5 ? 2.5 : unit <= 5 ? 5 : 10) * power;
  }

  function ticks(min, max, count = 5) {
    const step = niceStep((max - min) || 1, count), out = [];
    for (let v = Math.floor(min / step + 1e-9) * step; v <= max + step * 0.999; v += step) {
      out.push(Math.abs(v) < step / 1e6 ? 0 : v);
      if (v >= max - step / 1e6) break;
    }
    return out;
  }

  function tickLabel(v, step) {
    const d = Math.max(0, Math.min(6, -Math.floor(Math.log10(step) + 1e-9) + (String(step / Math.pow(10, Math.floor(Math.log10(step)))).startsWith("2.5") ? 1 : 0)));
    return v.toFixed(d).replace("-", "−");
  }

  function wrap(text, width) {
    const lines = [];
    String(text).replace("HistGradientBoosting", "HistGradient Boosting").split(" ").forEach(word => {
      const last = lines[lines.length - 1];
      if (last !== undefined && (last + " " + word).length <= width) lines[lines.length - 1] = last + " " + word;
      else lines.push(word);
    });
    return lines.slice(0, 4);
  }

  let tip = null;
  function showTip(html, x, y) {
    if (!tip) {
      tip = document.createElement("div");
      tip.className = "ri-tip";
      tip.setAttribute("role", "status");
      document.body.appendChild(tip);
    }
    tip.innerHTML = html;
    tip.hidden = false;
    const box = tip.getBoundingClientRect();
    tip.style.left = Math.max(6, Math.min(x + 14, window.innerWidth - box.width - 6)) + "px";
    tip.style.top = Math.max(6, y - box.height - 10) + "px";
  }
  function hideTip() { if (tip) tip.hidden = true; }

  function legend(items) {
    return '<div class="ri-legend">' + items.map(i =>
      '<span><i style="background:' + i.color + '"></i>' + esc(i.name) + "</span>").join("") + "</div>";
  }

  /*
   * Colonnes verticales. options :
   *   categories : libellés (axe X) ; series : [{name, color, colors?, values, errors?}]
   *   yLabel, better ('low' | 'high' | 'zero'), digits, height, slot (px par catégorie), floor
   *   legendItems : légende explicite quand la couleur code le rôle de la catégorie
   */
  function columns(el, options) {
    const o = Object.assign({ height: 340, better: null }, options);
    const cats = o.categories, series = o.series, grouped = series.length > 1;
    const barW = grouped ? 15 : 34, gap = grouped ? 2 : 0;
    const slot = o.slot || (grouped ? series.length * (barW + gap) + 16 : 88);
    const L = 62, R = 14, labelSpace = 62, T = 42;
    // occupe la largeur disponible ; défile si les catégories n'y tiennent pas
    const W = Math.max(o.minWidth || 560, L + R + cats.length * slot, el.clientWidth || 0), H = o.height + labelSpace;
    const plotH = H - T - labelSpace;
    const all = [];
    series.forEach(s => s.values.forEach((v, i) => {
      if (!finite(v)) return;
      const e = s.errors && finite(s.errors[i]) ? Number(s.errors[i]) : 0;
      all.push(Number(v) + e, Number(v) - e);
    }));
    let max = Math.max(0, ...all), min = Math.min(0, ...all);
    if (finite(o.floor) && min < o.floor) min = Number(o.floor);
    if (max === min) max = min + 1;
    const marks = ticks(min, max);
    const lo = marks[0], hi = marks[marks.length - 1], step = marks[1] - marks[0];
    const y = v => T + (hi - v) / (hi - lo) * plotH;
    const slotW = (W - L - R) / cats.length;
    const parts = ['<svg class="ri-svg" viewBox="0 0 ' + W + " " + H + '" width="' + W + '" height="' + H + '" role="img" aria-label="' +
      esc((o.title || o.yLabel || "Graphique") + " — colonnes verticales") + '">'];
    marks.forEach(v => parts.push('<line class="ri-grid" x1="' + L + '" x2="' + (W - R) + '" y1="' + y(v) + '" y2="' + y(v) + '"/>' +
      '<text class="ri-axis" x="' + (L - 8) + '" y="' + (y(v) + 3.5) + '" text-anchor="end">' + tickLabel(v, step) + "</text>"));
    parts.push('<text class="ri-axis" x="12" y="14">' + esc(o.yLabel || "") + "</text>");
    if (o.better) {
      const hint = o.better === "low" ? "Plus bas = meilleur" : o.better === "high" ? "Plus haut = meilleur" : "Plus proche de 0 = meilleur";
      parts.push('<text class="ri-hint" x="' + (W - R) + '" y="14" text-anchor="end">' + hint + "</text>");
    }
    const tips = [];
    cats.forEach((cat, i) => {
      const center = L + slotW * (i + 0.5);
      const total = series.length * barW + (series.length - 1) * gap;
      series.forEach((s, j) => {
        const v = s.values[i];
        const x = center - total / 2 + j * (barW + gap);
        const color = (s.colors && s.colors[i]) || s.color;
        if (!finite(v)) {
          parts.push('<text class="ri-value" x="' + (x + barW / 2) + '" y="' + (y(0) - 5) + '" text-anchor="middle">n.d.</text>');
          return;
        }
        const clipped = Number(v) < lo, shown = Math.max(lo, Number(v));
        const top = Math.min(y(shown), y(0)), height = Math.max(1, Math.abs(y(shown) - y(0)));
        const id = tips.length;
        tips.push("<b>" + esc(cat) + "</b>" + (grouped ? "<br>" + esc(s.name) : "") + "<br>" + esc(o.yLabel || "Valeur") + " : " + fmt(v, o.digits) +
          (s.errors && finite(s.errors[i]) ? " ± " + fmt(s.errors[i], o.digits) : "") + (s.notes && s.notes[i] ? "<br>" + esc(s.notes[i]) : ""));
        parts.push('<rect class="ri-col" tabindex="0" data-tip="' + id + '" x="' + x + '" y="' + top + '" width="' + barW + '" height="' + height + '" fill="' + color + '"/>');
        let edge = Number(v) >= 0 ? top : top + height;
        if (s.errors && finite(s.errors[i])) {
          const mid = x + barW / 2, a = y(Number(v) + Number(s.errors[i])), b = y(Math.max(lo, Number(v) - Number(s.errors[i])));
          parts.push('<path class="ri-whisker" d="M' + mid + " " + a + "V" + b + "M" + (mid - 5) + " " + a + "h10M" + (mid - 5) + " " + b + 'h10"/>');
          if (Number(v) >= 0) edge = a;
        }
        const label = (clipped ? "⌄ " : "") + fmt(v, o.digits);
        const below = Number(v) < 0 && !clipped;
        if (grouped) {
          const tx = x + barW / 2 + 3.5, ty = below ? edge + 4 : edge - 4;
          parts.push('<text class="ri-value small" transform="rotate(-90 ' + tx + " " + ty + ')" x="' + tx + '" y="' + ty + '" text-anchor="' + (below ? "end" : "start") + '">' + label + "</text>");
        } else {
          const ty = clipped ? top + height - 6 : below ? edge + 13 : edge - 6;
          parts.push('<text class="ri-value' + (clipped ? " clipped" : "") + '" x="' + (x + barW / 2) + '" y="' + ty + '" text-anchor="middle">' + label + "</text>");
        }
      });
      const lines = wrap(cat, Math.max(6, Math.floor(slotW / 6.2)));
      lines.forEach((line, k) => parts.push('<text class="ri-cat' + (o.highlight === i ? " strong" : "") + '" x="' + center + '" y="' + (H - labelSpace + 16 + k * 12) + '" text-anchor="middle">' + esc(line) + "</text>"));
    });
    parts.push('<line class="ri-zero" x1="' + L + '" x2="' + (W - R) + '" y1="' + y(0) + '" y2="' + y(0) + '"/></svg>');
    const items = o.legendItems || (grouped ? series.map(s => ({ name: s.name, color: s.color })) : null);
    el.innerHTML = (items ? legend(items) : "") + '<div class="ri-scroll">' + parts.join("") + "</div>";
    el.querySelectorAll("[data-tip]").forEach(node => {
      const html = tips[Number(node.dataset.tip)];
      node.addEventListener("pointermove", e => showTip(html, e.clientX, e.clientY));
      node.addEventListener("pointerleave", hideTip);
      node.addEventListener("focus", () => { const r = node.getBoundingClientRect(); showTip(html, r.left, r.top); });
      node.addEventListener("blur", hideTip);
    });
  }

  /* Courbes temporelles. options : x, series [{name, color, values, dashed}], yLabel, xLabel, upTo, from */
  function lines(el, options) {
    const o = Object.assign({ height: 280, xLabel: "Temps (h)" }, options);
    const W = 1100, H = o.height, L = 62, R = 14, T = 26, B = 40;
    const from = o.from || 0, upTo = o.upTo ?? o.x.length - 1;
    const values = [];
    o.series.forEach(s => { for (let i = from; i <= upTo; i++) if (finite(s.values[i])) values.push(Number(s.values[i])); });
    if (!values.length) { el.innerHTML = '<p class="ri-empty">Aucune valeur à afficher.</p>'; return; }
    let min = values.reduce((a, b) => Math.min(a, b), Infinity), max = values.reduce((a, b) => Math.max(a, b), -Infinity);
    if (min === max) { min -= 1; max += 1; }
    const marks = ticks(min, max), lo = marks[0], hi = marks[marks.length - 1], step = marks[1] - marks[0];
    const x0 = Number(o.x[from]), x1 = Number(o.x[upTo]) || x0 + 1;
    const px = v => L + (Number(v) - x0) / ((x1 - x0) || 1) * (W - L - R);
    const py = v => T + (hi - v) / (hi - lo) * (H - T - B);
    const parts = ['<svg class="ri-svg fluid" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + esc(o.title || o.yLabel || "Courbes") + '">'];
    marks.forEach(v => parts.push('<line class="ri-grid" x1="' + L + '" x2="' + (W - R) + '" y1="' + py(v) + '" y2="' + py(v) + '"/>' +
      '<text class="ri-axis" x="' + (L - 8) + '" y="' + (py(v) + 3.5) + '" text-anchor="end">' + tickLabel(v, step) + "</text>"));
    const xm = ticks(x0, x1, 8).filter(v => v >= x0 && v <= x1);
    const xs = xm.length > 1 ? xm[1] - xm[0] : 1;
    xm.forEach(v => parts.push('<text class="ri-axis" x="' + px(v) + '" y="' + (H - B + 16) + '" text-anchor="middle">' + tickLabel(v, xs) + "</text>"));
    parts.push('<text class="ri-axis" x="12" y="14">' + esc(o.yLabel || "") + '</text><text class="ri-axis" x="' + (W - R) + '" y="' + (H - 6) + '" text-anchor="end">' + esc(o.xLabel) + "</text>");
    o.series.forEach(s => {
      let d = "", drawing = false;
      for (let i = from; i <= upTo; i++) {
        if (!finite(s.values[i])) { drawing = false; continue; }
        d += (drawing ? "L" : "M") + px(o.x[i]).toFixed(1) + " " + py(Number(s.values[i])).toFixed(1);
        drawing = true;
      }
      if (s.points) {
        for (let i = from; i <= upTo; i++) if (finite(s.values[i])) parts.push('<circle cx="' + px(o.x[i]).toFixed(1) + '" cy="' + py(Number(s.values[i])).toFixed(1) + '" r="1.4" fill="' + s.color + '"/>');
      } else {
        parts.push('<path d="' + d + '" fill="none" stroke="' + s.color + '" stroke-width="1.4"' + (s.dashed ? ' stroke-dasharray="5 4"' : "") + "/>");
      }
    });
    (o.markers || []).forEach(m => parts.push('<line class="ri-marker" x1="' + px(m.x) + '" x2="' + px(m.x) + '" y1="' + T + '" y2="' + (H - B) + '"/>' +
      '<text class="ri-hint" x="' + (px(m.x) + 4) + '" y="' + (T + 10) + '">' + esc(m.label) + "</text>"));
    parts.push('<line class="ri-cursor" y1="' + T + '" y2="' + (H - B) + '" visibility="hidden"/></svg>');
    el.innerHTML = legend(o.series) + '<div class="ri-scroll">' + parts.join("") + "</div>";
    const svg = el.querySelector("svg"), cursor = svg.querySelector(".ri-cursor");
    svg.addEventListener("pointermove", e => {
      const box = svg.getBoundingClientRect(), vx = (e.clientX - box.left) / box.width * W;
      const target = x0 + (vx - L) / (W - L - R) * (x1 - x0);
      let a = from, b = upTo;
      while (b - a > 1) { const m = (a + b) >> 1; (Number(o.x[m]) < target ? a = m : b = m); }
      const i = Math.abs(Number(o.x[a]) - target) < Math.abs(Number(o.x[b]) - target) ? a : b;
      cursor.setAttribute("x1", px(o.x[i])); cursor.setAttribute("x2", px(o.x[i])); cursor.setAttribute("visibility", "visible");
      showTip("<b>" + esc(o.xLabel) + " : " + fmt(o.x[i], 2) + "</b>" + o.series.map(s => "<br>" + esc(s.name) + " : " + fmt(s.values[i])).join(""), e.clientX, e.clientY);
    });
    svg.addEventListener("pointerleave", () => { cursor.setAttribute("visibility", "hidden"); hideTip(); });
  }

  window.RIChart = { columns, lines, legend, fmt, esc, finite, ticks, hideTip };
})();

/* Synoptiques de procédé (portail et RON-X) : équipements, tuyauteries et mesures au point choisi du rejeu. */
(function () {
  "use strict";
  const { esc, finite, fmt } = window.RIChart;
  let uid = 0;

  const vessel = (x, y, w, h, id) => '<rect class="mm-body" x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="' + Math.min(w, h) / 2.4 + '" fill="url(#' + id + ')"/>';
  const drum = vessel;
  const column = (x, y, w, h, id) => vessel(x, y, w, h, id) + Array.from({ length: 7 }, (_, k) => '<path class="mm-tray" d="M' + (x + 6) + " " + (y + 42 + k * (h - 84) / 6) + "H" + (x + w - 6) + '"/>').join("");
  const furnace = (x, y, w, h, id) => '<path class="mm-body" d="M' + x + " " + (y + h) + "V" + (y + 40) + "L" + (x + w * 0.3) + " " + y + "H" + (x + w * 0.7) + "L" + (x + w) + " " + (y + 40) + "V" + (y + h) + 'Z" fill="url(#' + id + ')"/>' +
    [0.25, 0.5, 0.75].map(p => { const cx = x + w * p, by = y + h - 8, k = Math.min(1, w / 105), X = d => cx + d * k, Y = d => by - d * k;
      return '<path class="mm-flame" d="M' + cx + " " + Y(34) + "C" + X(14) + " " + Y(18) + " " + X(12) + " " + by + " " + cx + " " + by + "C" + X(-12) + " " + by + " " + X(-14) + " " + Y(18) + " " + cx + " " + Y(34) + 'Z"/>'; }).join("");
  const stack = (x, y, w, h, id) => '<path class="mm-body" d="M' + (x + 6) + " " + y + "H" + (x + w - 6) + "L" + (x + w) + " " + (y + h) + "H" + x + 'Z" fill="url(#' + id + ')"/><path class="mm-tray" d="M' + (x + 3) + " " + (y + 24) + "H" + (x + w - 3) + '"/><circle class="mm-smoke" cx="' + (x + w / 2) + '" cy="' + (y - 10) + '" r="7"/><circle class="mm-smoke" cx="' + (x + w / 2 + 12) + '" cy="' + (y - 18) + '" r="5"/>';
  const exchanger = (x, y, w, h, id) => '<circle class="mm-body" cx="' + (x + w / 2) + '" cy="' + (y + h / 2) + '" r="' + w / 2 + '" fill="url(#' + id + ')"/><path class="mm-tray" d="M' + (x + 5) + " " + (y + h / 2) + "l" + (w * 0.18) + " -8l" + (w * 0.18) + " 16l" + (w * 0.18) + " -16l" + (w * 0.18) + ' 8"/>';
  const SHAPES = { vessel, drum, column, furnace, stack, exchanger };

  const TAG_W = 118, TAG_H = 38;
  const tag = t => '<g class="mm-tag ' + (t.kind || "") + '" transform="translate(' + t.x + " " + t.y + ')"><rect width="' + (t.w || TAG_W) + '" height="' + TAG_H + '" rx="8"/>' +
    '<text class="mm-label" x="9" y="14">' + esc(t.label) + '</text><text class="mm-value" x="9" y="31" data-key="' + t.key + '">n.d.</text>' +
    (t.unit ? '<text class="mm-unit" x="' + ((t.w || TAG_W) - 8) + '" y="31" text-anchor="end">' + esc(t.unit) + "</text>" : "") + "</g>";

  const T = (key, label, x, y, unit, kind, w) => ({ key, label, x, y, unit, kind, w });
  const seq = (prefix, n) => Array.from({ length: n }, (_, i) => prefix + (i + 1));

  const SPECS = {
    ron: {
      title: "Powerforming : quatre réacteurs en série",
      equip: [["furnace", 80, 190, 80, 90], ["vessel", 200, 120, 58, 150], ["vessel", 320, 120, 58, 150], ["vessel", 440, 120, 58, 150], ["vessel", 560, 120, 58, 150], ["drum", 666, 214, 92, 52]],
      pipes: [["M14 252H80"], ["M160 232H180V108H229V120"], ["M229 270V292H289V108H349V120"], ["M349 270V292H409V108H469V120"], ["M469 270V292H529V108H589V120"], ["M589 270V292H640V240H666"], ["M758 240H812", "product"], ["M712 214V190", "gas"], ["M812 240V138H830", "signal"], ["M812 240V272H830", "signal"]],
      tags: [T("rx1", "Réacteur 1", 170, 52, "°C"), T("rx2", "Réacteur 2", 292, 52, "°C", "", 116), T("rx3", "Réacteur 3", 413, 52, "°C", "", 116), T("rx4", "Réacteur 4", 535, 52, "°C", "", 116), T("debit", "Débit de charge", 14, 298, ""), T("pressure", "Pression P_debut", 664, 152, ""),
        T("analyser", "Analyseur RON", 830, 119, "", "analyser"), T("estimate", "Capteur logiciel", 830, 253, "", "estimate")],
      labels: [["Four", 120, 296], ["R1", 229, 200], ["R2", 349, 200], ["R3", 469, 200], ["R4", 589, 200], ["Séparateur", 712, 284], ["Charge", 40, 242], ["Réformat", 786, 230]]
    },
    nox: {
      title: "Cheminées : brûleurs, four et analyseur NOx",
      equip: [["furnace", 300, 120, 250, 160], ["stack", 650, 62, 54, 230]],
      pipes: [["M20 170H300"], ["M20 250H300", "gas"], ["M550 220H600V270H654", "product"], ["M700 110H790V101H830", "signal"], ["M425 280V318H830", "signal"]],
      tags: [T("fo", "Fuel oil (6 lignes)", 30, 122, "", "", 132), T("fg", "Fuel gas (12 lignes)", 30, 262, "", "", 132), T("analyser", "Analyseur NOx", 830, 82, "", "analyser"), T("estimate", "Capteur logiciel", 830, 299, "", "estimate")],
      bars: { x: 590, y: 358, keys: [...seq("FO", 6), ...seq("FG", 12)], label: "Débit par brûleur : FO1 à FO6, puis FG1 à FG12" },
      labels: [["Four", 425, 175], ["Cheminée", 677, 312], ["Fumées", 575, 210]]
    },
    sulfur: {
      title: "Récupération du soufre : combustion, réaction, condensation",
      equip: [["furnace", 250, 130, 130, 130], ["exchanger", 420, 180, 56, 56], ["vessel", 520, 110, 70, 170], ["drum", 636, 226, 96, 50]],
      pipes: [["M20 170H250", "gas"], ["M20 110H282V150"], ["M20 62H345V150"], ["M20 240H250", "gas"], ["M20 306H315V260"], ["M380 208H420"], ["M476 208H520"], ["M590 208H612V250H636"], ["M684 226V150H830", "product"], ["M684 276V320", "gas"], ["M770 150V269H830", "signal"], ["M889 131V10H79V20", "signal"]],
      tags: [T("AIR_MEA_2", "Air de trim", 20, 20, ""), T("AIR_MEA", "Air principal MEA", 20, 66, ""), T("MEA_GAS", "Gaz MEA", 20, 126, ""), T("SWS_GAS_TOT", "Gaz SWS", 20, 196, ""), T("AIR_SWS_TOT", "Air SWS", 20, 262, ""),
        T("analyser", "Analyseur", 830, 131, "%", "analyser"), T("estimate", "Capteur logiciel", 830, 250, "%", "estimate")],
      labels: [["Retour de correction vers l’air de trim", 560, 28], ["Chambre de combustion", 315, 207], ["Échangeur", 448, 256], ["Réacteur", 555, 296], ["Condenseur", 636, 296], ["Soufre liquide", 730, 322], ["Gaz de queue", 740, 140]]
    },
    c4: {
      title: "Débutaniseur : colonne, condenseur et rebouilleur",
      equip: [["column", 330, 52, 84, 272], ["exchanger", 480, 42, 52, 52], ["drum", 566, 98, 100, 46], ["exchanger", 470, 258, 52, 52]],
      pipes: [["M20 186H330"], ["M372 52V30H506V42", "gas"], ["M532 68H616V98"], ["M590 144V166H414"], ["M666 121H730V150", "product"], ["M372 324V344H496V310", "product"], ["M470 284H414", "gas"], ["M496 344H812V338H830", "product"], ["M812 338V250H830", "signal"], ["M560 20V42H532", "signal"]],
      tags: [T("u8_charge", "Charge", 40, 196, ""), T("u1_T_tete", "Température de tête", 190, 46, "°C", "", 128), T("u2_P_tete", "Pression de tête", 190, 92, "", "", 128), T("u5_T_plateau6", "Plateau 6", 190, 140, "°C", "", 128), T("u67_T_pied", "Température de pied", 190, 272, "°C", "", 128),
        T("u3_reflux", "Reflux", 430, 176, ""), T("u9_T_eau", "Eau", 562, 20, "°C"), T("u4_vers_aval", "Vers l’aval", 684, 150, ""), T("analyser", "Analyseur (retardé)", 830, 231, "%", "analyser", 124), T("estimate", "Capteur logiciel", 830, 319, "%", "estimate", 124)],
      labels: [["Colonne", 372, 200], ["Condenseur", 506, 108], ["Ballon de reflux", 714, 108], ["Rebouilleur", 496, 250], ["C4 en pied", 660, 332]]
    }
  };

  function create(host, key) {
    const spec = SPECS[key], id = "mm" + (++uid), height = spec.bars ? 440 : 380;
    const parts = ['<div class="mm-scroll"><svg class="mm" viewBox="0 0 962 ' + height + '" role="img" aria-label="' + esc(spec.title) + '"><defs><linearGradient id="' + id + '" x1="0" x2="1">' +
      '<stop offset="0" class="mm-s1"/><stop offset=".42" class="mm-s2"/><stop offset="1" class="mm-s3"/></linearGradient></defs>'];
    spec.pipes.forEach(([d, kind]) => {
      parts.push('<path class="mm-pipe ' + (kind || "feed") + '" d="' + d + '"/>');
      if (kind !== "signal") parts.push('<path class="mm-flow" d="' + d + '"/>');
    });
    spec.equip.forEach(([type, x, y, w, h]) => parts.push(SHAPES[type](x, y, w, h, id)));
    spec.labels.forEach(([text, x, y]) => parts.push('<text class="mm-name" x="' + x + '" y="' + y + '" text-anchor="middle">' + esc(text) + "</text>"));
    spec.tags.forEach(t => parts.push(tag(t)));
    if (spec.bars) {
      const b = spec.bars, step = 19;
      parts.push('<text class="mm-label" x="20" y="' + (b.y + 62) + '">' + esc(b.label) + "</text>");
      b.keys.forEach((k, i) => parts.push('<rect class="mm-track" x="' + (20 + i * step * 2.6) + '" y="' + (b.y - 6) + '" width="32" height="52" rx="4"/><rect class="mm-bar ' + (k.startsWith("FG") ? "gas" : "") + '" data-bar="' + k + '" x="' + (20 + i * step * 2.6) + '" y="' + (b.y + 46) + '" width="32" height="0" rx="3"/>'));
    }
    parts.push("</svg></div>");
    host.innerHTML = parts.join("");
    const svg = host.querySelector("svg");
    return {
      update(values, options) {
        const o = options || {};
        svg.classList.toggle("playing", Boolean(o.playing));
        svg.querySelectorAll("[data-key]").forEach(el => {
          const k = el.dataset.key, v = values[k];
          el.textContent = finite(v) ? fmt(v, k === "estimate" || k === "analyser" ? o.digits : undefined) : "n.d.";
        });
        if (spec.bars) {
          const top = o.barMax || 1;
          svg.querySelectorAll("[data-bar]").forEach(el => {
            const v = Number(values[el.dataset.bar]), h = finite(v) ? Math.max(0, Math.min(1, v / top)) * 50 : 0;
            el.setAttribute("y", spec.bars.y + 45 - h);
            el.setAttribute("height", h);
          });
        }
      }
    };
  }

  const PLANT = {
    ron: { equip: [["furnace", 8, 128, 48, 70], ["vessel", 76, 62, 28, 120], ["vessel", 118, 62, 28, 120], ["vessel", 160, 62, 28, 120], ["vessel", 202, 62, 28, 120], ["drum", 248, 150, 44, 30]],
      pipes: [["M0 184H8"], ["M56 168H66V52H90V62"], ["M90 182V198H111V52H132V62"], ["M132 182V198H153V52H174V62"], ["M174 182V198H195V52H216V62"], ["M216 182V198H238V165H248"], ["M292 165H300", "product"]] },
    nox: { equip: [["furnace", 62, 104, 118, 94], ["stack", 222, 42, 30, 156]],
      pipes: [["M0 138H62"], ["M0 176H62", "gas"], ["M180 168H202V182H224", "product"]] },
    sulfur: { equip: [["furnace", 36, 104, 62, 94], ["exchanger", 122, 134, 38, 38], ["vessel", 184, 66, 40, 126], ["drum", 244, 160, 48, 32]],
      pipes: [["M0 134H36", "gas"], ["M0 176H36"], ["M98 153H122"], ["M160 153H184"], ["M224 168H234V176H244"], ["M268 160V40H300", "gas"], ["M268 192V220H300", "product"]] },
    c4: { equip: [["column", 90, 30, 56, 184], ["exchanger", 188, 22, 36, 36], ["drum", 214, 72, 64, 30], ["exchanger", 182, 166, 36, 36]],
      pipes: [["M0 124H90"], ["M118 30V12H206V22", "gas"], ["M224 40H246V72"], ["M230 102V118H146"], ["M118 214V232H200V202"], ["M182 184H146", "gas"], ["M200 232H300", "product"]] }
  };
  function plant(host, key) {
    const id = "pl" + (++uid), spec = PLANT[key];
    host.innerHTML = '<svg class="mm pl" viewBox="0 0 300 244" aria-hidden="true"><defs><linearGradient id="' + id + '" x1="0" x2="1"><stop offset="0" class="mm-s1"/><stop offset=".42" class="mm-s2"/><stop offset="1" class="mm-s3"/></linearGradient></defs>' +
      spec.pipes.map(([d, kind]) => '<path class="mm-pipe ' + (kind || "feed") + '" d="' + d + '"/><path class="mm-flow" d="' + d + '"/>').join("") +
      spec.equip.map(([type, x, y, w, h]) => SHAPES[type](x, y, w, h, id)).join("") + "</svg>";
  }

  window.RIMimic = { create, plant };
})();

/* 4-plot des résidus (portail et RON-X). */
(function () {
"use strict";
const { esc } = window.RIChart;
function inverseNormal(p){
 const a=[-39.69683028665376,220.9460984245205,-275.9285104469687,138.357751867269,-30.66479806614716,2.506628277459239],b=[-54.47609879822406,161.5858368580409,-155.6989798598866,66.80131188771972,-13.28068155288572],
  c=[-0.007784894002430293,-0.3223964580411365,-2.400758277161838,-2.549732539343734,4.374664141464968,2.938163982698783],d=[0.007784695709041462,0.3224671290700398,2.445134137142996,3.754408661907416];
 const tail=q=>(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);
 if(p<0.02425)return tail(Math.sqrt(-2*Math.log(p)));
 if(p>0.97575)return -tail(Math.sqrt(-2*Math.log(1-p)));
 const q=p-0.5,r=q*q;
 return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1);
}
function smallPlot(title,xs,ys,xLabel,yLabel,mode){
 const W=520,H=300,L=62,R=24,T=30,B=40;
 const lo=a=>a.reduce((m,v)=>Math.min(m,v),Infinity),hi=a=>a.reduce((m,v)=>Math.max(m,v),-Infinity);
 const xm=RIChart.ticks(lo(xs),hi(xs),5),ym=RIChart.ticks(mode==="bars"?0:lo(ys),hi(ys),5);
 const x0=xm[0],x1=xm[xm.length-1],y0=ym[0],y1=ym[ym.length-1];
 const px=v=>L+(v-x0)/((x1-x0)||1)*(W-L-R),py=v=>T+(y1-v)/((y1-y0)||1)*(H-T-B);
 const num=v=>String(+v.toPrecision(3)).replace("-","−");
 let s='<svg class="ri-svg" viewBox="0 0 '+W+" "+H+'" role="img" aria-label="'+esc(title)+'"><text class="ri-hint" x="12" y="17">'+esc(title)+"</text>";
 ym.forEach(v=>s+='<line class="ri-grid" x1="'+L+'" x2="'+(W-R)+'" y1="'+py(v)+'" y2="'+py(v)+'"/><text class="ri-axis" x="'+(L-6)+'" y="'+(py(v)+3)+'" text-anchor="end">'+num(v)+"</text>");
 xm.forEach(v=>s+='<text class="ri-axis" x="'+px(v)+'" y="'+(H-B+15)+'" text-anchor="middle">'+num(v)+"</text>");
 s+='<text class="ri-axis" x="'+(W-R)+'" y="'+(H-6)+'" text-anchor="end">'+esc(xLabel)+'</text><text class="ri-axis" x="'+(W-R)+'" y="17" text-anchor="end">'+esc(yLabel)+"</text>";
 if(mode==="line")s+='<path fill="none" stroke="var(--c-ours)" stroke-width="1" d="'+xs.map((v,i)=>(i?"L":"M")+px(v).toFixed(1)+" "+py(ys[i]).toFixed(1)).join("")+'"/>';
 if(mode==="points")xs.forEach((v,i)=>s+='<circle cx="'+px(v).toFixed(1)+'" cy="'+py(ys[i]).toFixed(1)+'" r="1.5" fill="var(--c-ours)" opacity=".55"/>');
 if(mode==="bars"){const w=(px(xs[1])-px(xs[0]))-1;xs.forEach((v,i)=>s+='<rect x="'+(px(v)-w/2)+'" y="'+py(ys[i])+'" width="'+w+'" height="'+Math.max(0,py(0)-py(ys[i]))+'" fill="var(--c-ours)"><title>'+num(v)+" : "+ys[i]+"</title></rect>");}
 return s+"</svg>";
}
function fourPlot(el,res,unit){
 el.classList.add("four");
 const index=res.map((_,i)=>i),sorted=[...res].sort((a,b)=>a-b),n=res.length;
 const bins=25,min=sorted[0],max=sorted[n-1],width=(max-min)/bins||1,counts=Array(bins).fill(0);
 res.forEach(v=>counts[Math.min(bins-1,Math.floor((v-min)/width))]++);
 el.innerHTML=smallPlot("Séquence : dérive ? variance qui change ?",index,res,"échantillon",unit,"line")+
  smallPlot("Retard 1 : mémoire du résidu ?",res.slice(0,-1),res.slice(1),"résidu(k−1)","résidu(k)","points")+
  smallPlot("Histogramme : centré ? en cloche ?",counts.map((_,i)=>min+width*(i+0.5)),counts,"résidu ("+unit+")","effectif","bars")+
  smallPlot("Probabilité normale : droite ?",sorted.map((_,i)=>inverseNormal((i+0.5)/n)),sorted,"quantile normal",unit,"points");
}

/* ---------------------------------------------------------------- navigation */
window.RIChart.fourPlot=fourPlot;
})();
