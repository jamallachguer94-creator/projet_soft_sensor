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
