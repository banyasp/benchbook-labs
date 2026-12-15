/* Central figure controller (results.html #central; M64; Claude, 2026-12-15). Reads the data written by
   docs/site/build_central.py into <script id="cf-data">, and drives the shared grouped-bar component
   (docs/site/barchart.js, BarChart.create / chart.update) with: preset views, a checkbox legend (show/hide models),
   relationship grouping by what the model should do (follows / flips / distinguished / not governed / no case) or
   other orders, and relation-type filters. Colour comes from barchart.js MODELS (fixed per model, never by rank).
   Labels go in with textContent only. */
(function () {
  "use strict";
  function start() {
    const fig = document.getElementById("cf-fig");
    if (!fig || !window.BarChart || !window.BarChart.create) return;
    const D = JSON.parse(document.getElementById("cf-data").textContent);
    const typeLabel = Object.fromEntries(D.types);
    const shortType = { follows: "follow", flips: "flip", distinguished: "distinguish", not_governed: "set aside", no_case: "no case" };
    const byKey = Object.fromEntries(D.models.map(m => [m.key, m]));
    const state = { shown: new Set(), sort: "type", types: new Set(D.types.map(t => t[0])), preset: "headline" };

    function applyPreset(p) {
      state.preset = p.key;
      state.shown = new Set((p.models || D.models.map(m => m.key)).filter(k => byKey[k] && !byKey[k].pending));
    }
    // presets
    const pre = document.getElementById("cf-presets");
    const pbtn = {};
    D.presets.forEach(p => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "cf-chip"; b.textContent = p.label;
      b.addEventListener("click", () => { applyPreset(p); sync(); });
      pre.appendChild(b); pbtn[p.key] = b;
    });
    // relation-type filters
    const ty = document.getElementById("cf-types");
    const tbox = {};
    D.types.forEach(([k, lab]) => {
      const l = document.createElement("label"); l.className = "cf-tchk";
      const c = document.createElement("input"); c.type = "checkbox"; c.checked = true;
      c.addEventListener("change", () => { c.checked ? state.types.add(k) : state.types.delete(k); if (!state.types.size) { state.types.add(k); c.checked = true; } draw(); });
      l.appendChild(c); l.appendChild(document.createTextNode(" " + shortType[k])); l.title = lab;
      ty.appendChild(l); tbox[k] = c;
    });
    document.getElementById("cf-sort").addEventListener("change", e => { state.sort = e.target.value; draw(); });
    // checkbox legend
    const lg = document.getElementById("cf-legend");
    const mbox = {};
    D.models.forEach(m => {
      const l = document.createElement("label"); l.className = "cf-mchk" + (m.pending ? " pending" : "");
      const c = document.createElement("input"); c.type = "checkbox"; c.disabled = !!m.pending;
      c.addEventListener("change", () => { c.checked ? state.shown.add(m.key) : state.shown.delete(m.key); state.preset = null; sync(); });
      const sw = document.createElement("i"); sw.className = "cf-sw";
      sw.style.background = window.BarChart.swatch(m.model, m.pattern);
      const t = document.createElement("span");
      t.textContent = m.label + (m.pending ? " (pending)" : "");
      if (m.pending) l.title = m.pendingNote;
      l.appendChild(c); l.appendChild(sw); l.appendChild(t);
      lg.appendChild(l); mbox[m.key] = c;
    });

    let chart = null;
    function spec() {
      const series = D.models.filter(m => state.shown.has(m.key)).map(m => ({ key: m.key, model: m.model, label: m.label, mark: m.mark || undefined, pattern: m.pattern }));
      let rels = D.rels.filter(r => state.types.has(r[2]));
      const mean = r => { const v = series.map(s => (D.rows[s.key] || {})[r[0]]).filter(Boolean).map(x => x.p); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : 999; };
      const order = Object.fromEntries(D.types.map((t, i) => [t[0], i]));
      if (state.sort === "type") rels = rels.slice().sort((a, b) => order[a[2]] - order[b[2]]);
      else if (state.sort === "hard") rels = rels.slice().sort((a, b) => mean(a) - mean(b));
      const groups = rels.map(r => ({ key: r[0], label: r[1] + ((D.pendingRels || {})[r[0]] ? " (pending)" : ""), full: r[1] + " (" + typeLabel[r[2]] + ")", band: state.sort === "type" ? shortType[r[2]] : undefined }));
      const rows = [];
      for (const s of series) for (const r of rels) {
        const e = (D.rows[s.key] || {})[r[0]];
        if (e) rows.push({ g: r[0], s: s.key, x: e.x, n: e.n, p: e.p, lo: e.lo, hi: e.hi, notes: e.notes, star: !!e.mark });
      }
      return { label: "Per-relationship % correct on val, one bar per model", y: { label: "% correct" }, groups, series, rows,
               interval: D.interval, legend: false };
    }
    function draw() {
      const S = spec();
      if (!chart) chart = window.BarChart.create(fig, S); else chart.update(S);
    }
    function sync() {
      for (const k in pbtn) pbtn[k].setAttribute("aria-pressed", String(k === state.preset));
      for (const k in mbox) mbox[k].checked = state.shown.has(k);
      draw();
    }
    applyPreset(D.presets[0]);
    sync();
  }
  if (document.readyState === "complete") start(); else window.addEventListener("load", start);
})();
