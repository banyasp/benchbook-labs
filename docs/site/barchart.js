/* Grouped vertical bar chart for the research notebook (Claude, 2026-12-15; Peter: "bar charts where each arm gets a
   different grouping on the x-axis and within each group there is the vertical bar for % correct, one bar for each
   model side by side"). Dependency-free; styles in barchart.css.

   Usage: <figure class="bc" data-barchart><script type="application/json">SPEC</script></figure>
   SPEC = {
     "label":    accessible name of the chart,
     "y":        {"label": "% correct"}                       (axis is always 0-100, one axis),
     "groups":   [{"key": "self", "label": "own case", "full": "optional longer name for the tooltip"}],
     "series":   [{"key": "gen3s0", "model": "gen3", "label": "SFT gen3 v1, seed 0", "mark": "*" (optional)}],
     "rows":     [{"g": "self", "s": "gen3s0", "x": 241, "n": 244, "p": 98.8 (optional; default 100 x / n),
                   "lo": 96.1, "hi": 100.0 (optional, percent), "ci": "optional per-bar interval text",
                   "star": true (optional: draws * over the bar; put WHAT DIFFERS in "note"),
                   "note": "optional tooltip line"}],
     "groups" items may carry "star": true and "note" too (asterisk on the x label; note in every tooltip of the group).
     Peter's rule (2026-12-15): a bar not exactly comparable to its neighbours (other cells, scoring rule, loosened
     fallback, answered-only, reference, scaffold, ...) gets an asterisk and a tooltip that says exactly what differs.
     "interval": "what the whiskers are, e.g. 95% CI, X1-cluster bootstrap + training-seed term (SD 1.81 pts)",
     "legendNote": optional extra legend text
   }
   Colour follows the MODEL through MODELS below (fixed slot per model on every chart, never by rank). Two series of
   the same model (two seeds; strict and loosened scoring) share its colour and sit next to each other; a series with
   "mark" draws that glyph over each of its bars (the notebook's asterisk for loosened scoring).
   Values a tooltip shows are always also in the table next to the chart. Text goes in with textContent only.

   Extensions (M64 central figure, Claude 2026-12-15; all optional, older specs render exactly as before):
     - MODELS values may be [slot, texture], texture "h45" | "h135" | "x": a hatched bar (stripes of the slot colour on
       a pale wash of it) for a model that shares its hue with another, so every model keeps ONE colour + texture on
       every chart, even when all of them share one chart (composite hue x texture encoding; slots are unchanged).
     - spec.legend === false: no built-in legend (the page draws its own, e.g. a checkbox legend).
     - groups[i].band: a band label over consecutive groups that share it, with a hairline between bands.
     - rows[i].notes: several tooltip lines (after "note").
     - BarChart.create(figure, spec) -> chart; chart.update(spec) re-renders; BarChart.swatch(model) -> CSS background
       for a legend swatch drawn outside the chart. */
(function () {
  "use strict";
  // model key -> palette slot (references/palette.md order: blue, orange, aqua, yellow, magenta, green, violet, red)
  const MODELS = {
    "base": 1,            // base Granite 4.2 8B (+ case)
    "base-qwen": 2,       // base Qwen 3.5 9B
    "gen3": 3,            // SFT gen3 v1 (both seeds)
    "gen3first": 4,       // SFT gen3-first, 1 epoch
    "qwensft": 5,         // Qwen 3.5 9B SFT
    "gen4": 6,            // SFT gen4
    "gen2": 7,            // SFT gen2
    "gen1": 8,            // SFT gen1 (final)
    "qwen-guided": 2,     // base Qwen 3.5 9B on the guided scaffold (same model as base-qwen)
    // Models that never share a chart with the ones above reuse a slot (each chart's legend names them). Slots were
    // chosen so every chart's left-to-right order passes the palette validator (scripts/validate_palette.py, adjacent
    // pairs, light on #ffffff and dark on #0e1116): consecutive slots always pass; a chart that skips slots must be
    // re-validated (e.g. slot 4 next to slot 8 fails the dark normal-vision floor).
    // M64 (all models on one chart): a model that shares a slot with one above keeps that slot and adds a texture
    "luna": [7, "h45"], "haiku": [3, "h45"], "gen1-ck300": [3, "h135"],
    "rl-base": 5, "gen1-ck100": [6, "h45"], "gen1-ck100-rl": [7, "h135"], "gen1-rl": [3, "x"],
    "gen1min": [6, "h135"], "gen3first2ep": [4, "h45"], "solo": [5, "h45"], "gemini4h": [1, "h45"],
    "gemini35fl": [1, "h135"]
  };
  function slotOf(model) { const v = MODELS[model]; return Array.isArray(v) ? v : [v || 8, null]; }
  function swatch(model, tex) {        // CSS background for a legend swatch or tooltip key (solid or hatched)
    const [slot, t0] = slotOf(model), t = tex || t0, c = `var(--bc-s${slot})`;
    if (!t) return c;
    const pale = `color-mix(in srgb, ${c} 30%, transparent)`;
    const st = a => `repeating-linear-gradient(${a}deg, ${c} 0 2px, transparent 2px 5px)`;
    return t === "x" ? `${st(45)}, ${st(135)}, ${pale}` : `${st(t === "h135" ? 135 : 45)}, ${pale}`;
  }
  let chartSeq = 0;
  const NS = "http://www.w3.org/2000/svg";
  const CH = 5.8;          // average glyph width at 12px (Figtree / system sans), for label wrapping
  const LH = 14;           // x-label line height
  const fmt = v => (Math.round(v * 10) / 10).toFixed(1);

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function h(tag, cls, text, parent) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function colour(s) {
    if (!MODELS[s.model]) console.warn("barchart: unknown model", s.model);
    return `var(--bc-s${slotOf(s.model)[0]})`;
  }
  function fillFor(s, svg) {            // solid: the slot colour; textured: an SVG pattern, made once per chart
    const t = s.pattern || slotOf(s.model)[1];
    if (!t) return colour(s);
    const id = `bcp${svg.bcId}-${slotOf(s.model)[0]}-${t}`;
    if (!svg.querySelector("#" + id)) {
      const defs = svg.querySelector("defs") || el("defs", {}, svg);
      const p = el("pattern", { id, patternUnits: "userSpaceOnUse", width: 5, height: 5,
                                patternTransform: `rotate(${t === "h135" ? -45 : 45})` }, defs);
      el("rect", { width: 5, height: 5, fill: colour(s), "fill-opacity": ".30" }, p);
      el("rect", { width: 2.2, height: 5, fill: colour(s) }, p);
      if (t === "x") el("rect", { width: 5, height: 2.2, fill: colour(s) }, p);
    }
    return `url(#${id})`;
  }
  function wrap(label, maxCh, maxLines) {       // break at spaces and after hyphens; ellipsis only as a last resort
    const toks = String(label).match(/[^\s-]+-?|-/g) || [""], lines = [];
    let cur = "";
    for (const t of toks) {
      const glue = cur && !cur.endsWith("-") ? " " : "";
      if (!cur) cur = t;
      else if ((cur + glue + t).length <= maxCh) cur += glue + t;
      else { lines.push(cur); cur = t; }
    }
    if (cur) lines.push(cur);
    while (lines.length > maxLines) lines.splice(maxLines - 1, 2, lines[maxLines - 1] + (lines[maxLines - 1].endsWith("-") ? "" : " ") + lines[maxLines]);
    return lines.map(l => l.length > maxCh ? l.slice(0, Math.max(1, maxCh - 1)) + "…" : l);
  }
  function barPath(x, y0, w, hgt) {        // 4px rounded data end, square at the baseline
    if (hgt <= 0) return "";
    const r = Math.min(4, w / 2, hgt);
    const y = y0 - hgt;
    return `M${x},${y0}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y0}Z`;
  }

  function Chart(fig, specArg) {
    const spec = specArg || JSON.parse(fig.querySelector('script[type="application/json"]').textContent);
    this.fig = fig; this.id = ++chartSeq;
    this.setSpec(spec);
    this.scroll = h("div", "bc-scroll", null, fig);
    this.tip = h("div", "bc-tip", null, fig);
    this.w = 0;
    const ro = new ResizeObserver(() => this.render());
    ro.observe(this.scroll);
    this.render();
  }
  Chart.prototype.setSpec = function (spec) {
    const fig = this.fig;
    this.spec = spec;
    this.rows = {};
    for (const r of spec.rows) this.rows[r.g + "\u0000" + r.s] = r;
    fig.setAttribute("role", "group");
    if (spec.label) fig.setAttribute("aria-label", spec.label);
    if (this.lg) this.lg.remove();
    this.lg = null;
    if (spec.legend === false) return;
    // legend (always, even for one model: the whisker key lives here too)
    const lg = h("div", "bc-legend", null, null);
    this.lg = lg;
    fig.insertBefore(lg, this.scroll || null);
    const seen = {};
    for (const s of spec.series) {
      const it = h("span", null, null, lg);
      const sw = h("i", null, null, it);
      sw.style.background = swatch(s.model, s.pattern);
      h("span", "bc-k", s.label + (s.legendSuffix || ""), it);
      seen[s.model] = true;
    }
    if (spec.interval) {
      const it = h("span", null, null, lg);
      const svg = el("svg", { class: "bc-wk", viewBox: "0 0 12 12", "aria-hidden": "true" }, it);
      el("path", { d: "M6 1V11M3 1H9M3 11H9", stroke: "var(--bc-ink2)", "stroke-width": "1.5", fill: "none", "stroke-linecap": "round" }, svg);
      it.classList.add("bc-wrap");
      h("span", null, spec.interval, it);
    }
    if (spec.legendNote) h("span", "bc-wrap", spec.legendNote, lg);
  };
  Chart.prototype.update = function (spec) {
    this.setSpec(spec);
    this.hide();
    this.w = 0;
    this.render();
  };

  Chart.prototype.render = function () {
    const avail = Math.floor(this.scroll.clientWidth);
    if (!avail || avail === this.w) return;
    this.w = avail;
    const S = this.spec, G = S.groups, SR = S.series, nG = G.length, nS = SR.length;
    let L = 40;
    const hasBand = G.some(g => g.band);
    const R = 6, T = hasBand ? 40 : 22, gap = 2, minBar = 5, maxBar = 24, fill = 0.84;
    let plotW = avail - L - R;
    let slot = plotW / nG;
    // narrow slots: x labels turn 45 degrees (full name, one line) instead of wrapping into fragments
    const rot = slot < 52;
    const rotLen = g => Math.min(28, g.label.length + 1) * CH * 0.71;
    if (rot) {
      L = Math.max(40, Math.ceil(rotLen(G[0]) - slot / 2 + 4));
      plotW = avail - L - R; slot = plotW / nG;
    }
    let bw = Math.min(maxBar, (slot * fill - (nS - 1) * gap) / nS);
    if (bw < minBar) {                       // still too narrow: keep minimum bars and scroll sideways
      bw = minBar;
      slot = (nS * bw + (nS - 1) * gap) / fill;
      plotW = slot * nG;
    }
    const W = Math.ceil(L + plotW + R);
    const maxCh = Math.max(4, Math.floor((slot - 2) / CH));
    const lab = g => g.label + (g.star ? "*" : "");
    const labels = G.map(g => rot ? [lab(g).length > 28 ? lab(g).slice(0, 27) + "…" : lab(g)] : wrap(lab(g), maxCh, 4));
    const nLines = Math.max(...labels.map(l => l.length));
    const band = rot ? Math.ceil(Math.max(...G.map(rotLen)) + 12) : nLines * LH + 4;
    const PH = 220, H = T + PH + 8 + band;
    const y = v => T + PH - (Math.max(0, Math.min(100, v)) / 100) * PH;

    this.scroll.textContent = "";
    const svg = el("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": S.label || "bar chart" }, this.scroll);
    svg.bcId = this.id;
    if (hasBand) {                         // band labels over runs of groups; hairline between bands
      let i0 = 0;
      for (let i = 1; i <= nG; i++) {
        if (i < nG && G[i].band === G[i0].band) continue;
        const x0 = L + i0 * slot, x1 = L + i * slot;
        if (G[i0].band) {
          const bt = el("text", { class: "bc-band", x: (x0 + x1) / 2, y: 28, "text-anchor": "middle" }, svg);
          bt.textContent = G[i0].band;
          el("line", { class: "bc-bandrule", x1: x0 + 4, x2: x1 - 4, y1: 33.5, y2: 33.5 }, svg);
        }
        if (i < nG) el("line", { class: "bc-gl", x1: Math.round(x1) + .5, x2: Math.round(x1) + .5, y1: 18, y2: T + PH }, svg);
        i0 = i;
      }
    }
    // y axis: 0-100, hairline grid, one axis only
    for (let v = 0; v <= 100; v += 25) {
      el("line", { class: v === 0 ? "bc-base" : "bc-gl", x1: L, x2: L + plotW, y1: Math.round(y(v)) + .5, y2: Math.round(y(v)) + .5 }, svg);
      const t = el("text", { class: "bc-tick", x: L - 6, y: y(v) + 4, "text-anchor": "end" }, svg);
      t.textContent = v;
    }
    const yt = el("text", { class: "bc-yt", x: 0, y: 12 }, svg);
    yt.textContent = (S.y && S.y.label) || "% correct";

    const groupW = nS * bw + (nS - 1) * gap;
    this.bars = [];
    G.forEach((g, gi) => {
      const gx = L + gi * slot + (slot - groupW) / 2;
      // x label, wrapped
      const tx = L + gi * slot + slot / 2;
      if (rot) {
        const ly = T + PH + 12;
        const t = el("text", { class: "bc-xl", "text-anchor": "end", x: tx + 3, y: ly, transform: `rotate(-45 ${tx + 3} ${ly})` }, svg);
        t.textContent = labels[gi][0];
      } else {
        const t = el("text", { class: "bc-xl", "text-anchor": "middle" }, svg);
        labels[gi].forEach((line, li) => { const ts = el("tspan", { x: tx, y: T + PH + 8 + (li + 1) * LH - 3 }, t); ts.textContent = line; });
      }
      // focusable group target (keyboard: every model's value for this arm)
      const grp = el("rect", { class: "bc-grp", x: L + gi * slot, y: T, width: slot, height: PH, tabindex: 0, rx: 4 }, svg);
      const desc = SR.map(s => { const r = this.rows[g.key + "\u0000" + s.key]; return `${s.label}: ${r ? valText(r) : "no data"}`; }).join("; ");
      grp.setAttribute("aria-label", `${g.full || g.label}. ${desc}`);
      grp.addEventListener("focus", () => this.showGroup(g, grp));
      grp.addEventListener("blur", () => this.hide());
      SR.forEach((s, si) => {
        const r = this.rows[g.key + "\u0000" + s.key];
        const bx = gx + si * (bw + gap);
        if (r) {
          const p = r.p != null ? r.p : 100 * r.x / r.n;
          const hgt = Math.max(p > 0 ? 0 : 2, y(0) - y(p));   // a zero bar keeps a 2px stub so it reads as 0, not missing
          const bar = el("path", { class: "bc-bar", d: barPath(bx, y(0), bw, hgt), fill: fillFor(s, svg) }, svg);
          let top = y(p);
          if (r.lo != null && r.hi != null) {
            const cx = bx + bw / 2, cw = Math.min(bw * 0.6, 8) / 2;
            el("path", { class: "bc-wh", d: `M${cx},${y(r.lo)}V${y(r.hi)}M${cx - cw},${y(r.hi)}H${cx + cw}M${cx - cw},${y(r.lo)}H${cx + cw}` }, svg);
            top = Math.min(top, y(r.hi));
          }
          if (s.mark || r.star) {           // the notebook's asterisk: a value that relies on the loosened rule
            const m = el("text", { class: "bc-tick", x: bx + bw / 2, y: top - 3, "text-anchor": "middle" }, svg);
            m.textContent = s.mark || "*";
          }
          this.bars.push(bar);
          const hit = el("rect", { class: "bc-hit", x: bx - gap / 2 - 1, y: T, width: bw + gap + 2, height: PH }, svg);
          hit.addEventListener("pointermove", e => this.showBar(g, s, r, bar, e));
          hit.addEventListener("pointerleave", () => this.hide());
        }
      });
    });
  };

  function valText(r) {
    const p = r.p != null ? r.p : 100 * r.x / r.n;
    const st = r.star ? "*" : "";
    if (r.x != null) return `${r.x}/${r.n} (${fmt(p)}%)${st}`;
    return (r.n != null ? `${fmt(p)}% of ${r.n} replies` : `${fmt(p)}%`) + st;
  }
  Chart.prototype.place = function (cx, cy) {
    const fr = this.fig.getBoundingClientRect(), tip = this.tip;
    tip.style.display = "block";
    const tw = tip.offsetWidth, th = tip.offsetHeight;
    let left = cx - fr.left + 14, top = cy - fr.top + 14;
    if (left + tw > fr.width) left = Math.max(0, cx - fr.left - tw - 14);
    if (top + th > fr.height + 40) top = Math.max(0, cy - fr.top - th - 14);
    tip.style.left = left + "px"; tip.style.top = top + "px";
  };
  Chart.prototype.line = function (s, r) {
    const row = h("div", "bc-row", null, null);
    const name = h("span", null, null, row);
    const k = h("i", "bc-tk", null, name); k.style.background = swatch(s.model, s.pattern);
    name.appendChild(document.createTextNode(s.label));
    h("b", null, r ? valText(r) : "no data", row);
    return row;
  };
  Chart.prototype.showBar = function (g, s, r, bar, e) {
    const tip = this.tip; tip.textContent = "";
    h("b", null, valText(r), tip);
    const m = h("div", null, null, tip);
    const k = h("i", "bc-tk", null, m); k.style.background = swatch(s.model, s.pattern);
    m.appendChild(document.createTextNode(s.label));
    h("div", null, (g.full || g.label) + (g.star ? "*" : ""), tip);
    if (g.note) h("div", "bc-m", "* " + g.note, tip);
    if (r.lo != null) {
      const iv = String(r.ci || this.spec.interval || "95% CI");
      const m2 = iv.match(/^([^:]+):\s*(.*)$/);
      h("div", null, `${m2 ? m2[1] : "interval"} [${fmt(r.lo)}, ${fmt(r.hi)}]`, tip);
      if (m2) h("div", "bc-m", m2[2], tip);
    }
    if (r.note) h("div", "bc-m", (r.star && !/^\*/.test(r.note) ? "* " : "") + r.note, tip);
    if (r.notes) for (const n of r.notes) h("div", "bc-m", n, tip);
    this.bars.forEach(b => b.classList.toggle("on", b === bar));
    this.place(e.clientX, e.clientY);
  };
  Chart.prototype.showGroup = function (g, grp) {
    const tip = this.tip; tip.textContent = "";
    h("div", null, (g.full || g.label) + (g.star ? "*" : ""), tip).style.fontWeight = "700";
    if (g.note) h("div", "bc-m", "* " + g.note, tip);
    for (const s of this.spec.series) tip.appendChild(this.line(s, this.rows[g.key + "\u0000" + s.key]));
    if (this.spec.interval) h("div", "bc-m", "Whiskers: " + this.spec.interval, tip);
    const b = grp.getBoundingClientRect();
    this.place(b.left + b.width / 2, b.top + 20);
  };
  Chart.prototype.hide = function () {
    this.tip.style.display = "none";
    (this.bars || []).forEach(b => b.classList.remove("on"));
  };

  function init() {
    document.querySelectorAll("figure[data-barchart]").forEach(f => { if (!f.bcChart) f.bcChart = new Chart(f); });
  }
  window.BarChart = { init, MODELS, swatch, create: (fig, spec) => (fig.bcChart = new Chart(fig, spec)) };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
