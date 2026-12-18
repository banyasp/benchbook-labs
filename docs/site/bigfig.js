/* Big figure page (Claude, 2026-12-17). Reads xdata/big-figure.json (written by docs/site/build_big_figure.py from
   paper-val.json and big-figure.json; VAL only) and draws: the small-multiple bar figure (v2, Peter ~11 AM ET: bars =
   candidates, i.e. trained weights + inference harness; the last group = no case served), the copying chart, the
   case-effect heatmap, the forest plot, the slope charts, the transition matrices, the error breakdown and a table view.
   Dependency-free. Values go in with textContent only. Styles: bigfig.css.
   v8 (Peter, 2026-12-18): Families view, val and test: a grey baseline bar first in each family group for rows that carry
   one (row.base, copied by the builder from the results grid's Baseline column; Granite), plus a 1.5px dashed reference
   line in the secondary ink across the group at its height (dataviz mark spec). Rows without a baseline keep their bars;
   the slot stays empty so the groups line up across rows. Old: versions/bigfig.v-before-baseline-bars.js.
   v9 (Peter, 2026-12-18): visible text says "category" for the relationship groups (the paper's word; "family" = source
   family); data keys unchanged. Old: versions/bigfig.v-before-categories-rename.js. */
{
  const NS = "http://www.w3.org/2000/svg";
  const CH = 6.7, LH = 14;                  // glyph width and line height at 12px
  const el = (t, a, p) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
  const h = (t, c, x, p) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const f1 = v => (Math.round(v * 10) / 10).toFixed(1);
  const sg = v => (v > 0 ? "+" : v < 0 ? "−" : "") + f1(Math.abs(v));
  const slotVar = s => `var(--bf-s${s})`;
  const MODEL_SLOT = { g: 1, q: 2, l: 3, o: 0 };
  const MODEL_SHAPE = { g: "circle", q: "square", l: "diamond", o: "triangle" };
  let D = null, mode = "rel", split = "val", seq = 0, harness = "box";
  const pick = b => (harness === "min" && b && b.alt) ? b.alt : b;
  const BASECFG = { code: "", tick: "B", slot: 0, hatch: false, baseline: true,
    label: "Baseline: base model, no case, no equities, box prompt, untrained" };

  // ---------------------------------------------------------------------------------------------------- tooltip
  const tip = h("div", "bf-tip", null, document.body);
  tip.setAttribute("role", "tooltip");
  function showTip(ev, build) {
    tip.textContent = "";
    build(tip);
    tip.style.display = "block";
    moveTip(ev);
  }
  function moveTip(ev) {
    const r = tip.getBoundingClientRect(), pad = 14;
    let x = ev.clientX + pad, y = ev.clientY + pad;
    if (x + r.width > innerWidth - 8) x = ev.clientX - r.width - pad;
    if (y + r.height > innerHeight - 8) y = Math.max(8, ev.clientY - r.height - pad);
    tip.style.left = x + "px"; tip.style.top = y + "px";
  }
  const hideTip = () => { tip.style.display = "none"; };
  function hover(node, build) {
    node.addEventListener("pointerenter", ev => showTip(ev, build));
    node.addEventListener("pointermove", moveTip);
    node.addEventListener("pointerleave", hideTip);
  }
  function swatchCss(slot, hatch) {
    const c = slotVar(slot);
    if (!hatch) return c;
    return `repeating-linear-gradient(45deg, ${c} 0 2px, transparent 2px 5px), color-mix(in srgb, ${c} 24%, transparent)`;
  }
  function pattern(svg, slot) {
    const id = `bfp${svg.dataset.sid}-${slot}`;
    if (!svg.querySelector("#" + id)) {
      const defs = svg.querySelector("defs") || el("defs", {}, svg);
      const p = el("pattern", { id, patternUnits: "userSpaceOnUse", width: 5, height: 5, patternTransform: "rotate(45)" }, defs);
      el("rect", { width: 5, height: 5, fill: slotVar(slot), "fill-opacity": ".24" }, p);
      el("rect", { width: 1.8, height: 5, fill: slotVar(slot), "fill-opacity": ".8" }, p);
    }
    return `url(#${id})`;
  }
  function wrap(label, maxCh, maxLines) {
    const w = String(label).split(/\s+/), out = [];
    let cur = "";
    for (const t of w) { if (!cur) cur = t; else if ((cur + " " + t).length <= maxCh) cur += " " + t; else { out.push(cur); cur = t; } }
    if (cur) out.push(cur);
    while (out.length > maxLines) out.splice(maxLines - 1, 2, out[maxLines - 1] + " " + out[maxLines]);
    return out;
  }
  const barPath = (x, y0, w, hh) => {
    if (hh <= 0) return "";
    const r = Math.min(4, w / 2, hh), y = y0 - hh;
    return `M${x},${y0}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y0}Z`;
  };

  // ------------------------------------------------------------------------------------- grouped small-multiple bars
  // rows: [{label, sub, partial, cells: {groupKey: [bar per slot]}}]; groups: [{key, label}]; o.cfgsFor(group) = slot list
  function bars(host, rows, groups, o) {
    host.textContent = "";
    const bw = o.bw, gap = 2, gpad = o.gpad || 18, plotH = o.plotH || 150, top = 10;
    const baseOn = !!o.base && rows.some(r => r.base);
    const nB = g => (baseOn && !g.nc) ? 1 : 0;           // v8: baseline slot first in every non-"no case" group
    const cfgsOf = g => o.cfgsFor(g);
    const gwOf = g => (cfgsOf(g).length + nB(g)) * (bw + gap) - gap;
    const x0s = []; let acc = gpad;
    for (const g of groups) { x0s.push(acc); acc += gwOf(g) + gpad; }
    const W = acc;
    const xlLines = 2, Hh = top + plotH + 18 + xlLines * LH + 6;
    const y = v => top + plotH * (1 - Math.max(0, Math.min(100, v)) / 100);
    const sc = h("div", "bf-scroll", null, host);
    for (const row of rows) {
      const r = h("div", "bf-row", null, sc);
      const lab = h("div", "bf-lab", null, r);
      h("b", null, row.label, lab);
      if (row.sub) h("small", null, row.sub, lab);
      if (row.partial) h("span", "bf-part", "partial", lab);
      const svg = el("svg", { width: W, height: Hh, viewBox: `0 0 ${W} ${Hh}`, role: "img", "aria-label": `${row.label}: ${o.aria}` }, r);
      svg.dataset.sid = ++seq;
      for (const t of [0, 25, 50, 75, 100]) {
        el("line", { x1: 0, x2: W, y1: y(t), y2: y(t), class: t === 0 ? "base" : "gl" }, svg);
        if (t % 50 === 0) { const tx = el("text", { x: 3, y: y(t) - 3, class: "t2" }, svg); tx.textContent = t + (t === 100 ? "%" : ""); }
      }
      groups.forEach((g, gi) => {
        const x0 = x0s[gi], gw = gwOf(g), cfgs = cfgsOf(g);
        if (g.nc) el("rect", { x: x0 - gpad / 2, y: top, width: gw + gpad, height: plotH, class: "ncband" }, svg);
        const list = row.cells[g.key] || [];
        const slots = (nB(g) ? [{ c: BASECFG, raw: row.base && row.base[g.key], base: true }] : [])
          .concat(cfgs.map((c, ci) => ({ c, raw: list[ci] })));
        let refY = null;
        slots.forEach(({ c, raw: raw0, base }, si) => {
          if (base && !raw0) return;                         // no baseline for this row: leave the slot empty
          const raw = raw0 || { miss: "not run" };
          const b = base ? raw : (o.pick ? o.pick(raw) : raw);
          const x = x0 + si * (bw + gap), cx = x + bw / 2;
          if (base) refY = y(b.p);
          const dg = el("text", { x: cx, y: top + plotH + 13, "text-anchor": "middle", class: "t2" }, svg);
          dg.textContent = c.tick != null ? c.tick : c.n;
          const swLab = () => (c.code ? c.code + " " : (c.n != null ? c.n + ". " : "")) + c.label;
          if (b.miss) {
            el("rect", { x: x + .5, y: top + .5, width: bw - 1, height: plotH - 1, rx: 3, class: "empty" }, svg);
            const t = el("text", { x: cx, y: top + plotH - 6, transform: `rotate(-90 ${cx} ${top + plotH - 6})`, "dominant-baseline": "central", class: "t2" }, svg);
            t.textContent = b.miss === "untrained (API)" ? "–" : b.miss;
            const hit = el("rect", { x, y: top, width: bw + gap, height: plotH, class: "hit" }, svg);
            hover(hit, tp => { h("b", null, `${row.label} · ${g.label}`, tp); const d = h("div", null, null, tp); const i = h("i", null, null, d); i.style.background = swatchCss(c.slot, c.hatch); d.append(swLab()); h("div", "m", b.miss === "not scored" ? "Not scored: API models have no base-policy no-case reference for the unrelated arm." : b.miss === "not trained yet" ? "This candidate (SFT trained on the detailed prompt, inferred with it) does not exist yet." : b.miss === "untrained (API)" ? "API models are not trained: they have only the T0 candidates (P0, P1)." : "No run for this candidate (empty slot).", tp); });
            return;
          }
          const yb = y(b.p), hh = top + plotH - yb;
          const fill = c.hatch ? pattern(svg, c.slot) : slotVar(c.slot);
          const bar = el("path", { d: barPath(x, top + plotH, bw, hh), fill, class: "bar" + (b !== raw ? " alt" : "") }, svg);
          if (c.hatch && hh > 1) el("rect", { x, y: yb, width: bw, height: Math.min(2, hh), fill: slotVar(c.slot), "pointer-events": "none" }, svg);
          let yTop = yb;
          if (b.lo != null && b.hi != null && o.whiskers !== false) {
            el("path", { d: `M${cx},${y(b.lo)}V${y(b.hi)}M${cx - 3},${y(b.lo)}H${cx + 3}M${cx - 3},${y(b.hi)}H${cx + 3}`, class: "wh" }, svg);
            yTop = Math.min(yb, y(b.hi));
          }
          const txt = o.label === "count" && b.x != null ? `${b.x}/${b.n}` : f1(b.p);
          const L = txt.length * CH;
          let starY = yTop - 4;
          if (bw >= 13) {
            if (hh >= L + 10) {
              const yy = top + plotH - 5;
              const t = el("text", { x: cx, y: yy, transform: `rotate(-90 ${cx} ${yy})`, "dominant-baseline": "central", "pointer-events": "none" }, svg);
              t.textContent = txt;
              if (c.hatch) t.setAttribute("class", "halo");
              else t.style.fill = c.slot === 4 || c.slot === 0 ? "var(--bf-on4)" : "#ffffff";
            } else if (yTop - 4 - L >= 0) {
              const yy = yTop - 4;
              const t = el("text", { x: cx, y: yy, transform: `rotate(-90 ${cx} ${yy})`, "dominant-baseline": "central", "pointer-events": "none" }, svg);
              t.textContent = txt;
              starY = yy - L - 3;
            }
          }
          if (b.star) {
            const s = el("text", { x: cx, y: Math.max(9, starY), "text-anchor": "middle", "font-weight": 700, "pointer-events": "none" }, svg);
            s.textContent = "*";
          }
          const hit = el("rect", { x, y: top, width: bw + gap, height: plotH, class: "hit" }, svg);
          hit.addEventListener("pointerenter", () => bar.classList.add("on"));
          hit.addEventListener("pointerleave", () => bar.classList.remove("on"));
          const fmt = q => q.x != null ? `${q.x}/${q.n} = ${f1(100 * q.x / q.n)}%` : `${f1(q.p)}%`;
          hover(hit, tp => {
            h("b", null, `${row.label} · ${g.label}`, tp);
            const d = h("div", null, null, tp); const i = h("i", null, null, d); i.style.background = swatchCss(c.slot, c.hatch);
            d.append(swLab() + (b !== raw ? " — inferred with v4min (sensitivity)" : "") + (b.nocase && !g.nc && !c.baseline ? " (no case)" : ""));
            const v = h("div", null, null, tp);
            const vb = h("b", null, fmt(b), v);
            if (b.x != null && Math.abs(100 * b.x / b.n - b.p) > 0.05) v.append(` (ratio estimate ${f1(b.p)}%)`);
            if (b.star) vb.append("*");
            if (b.lo != null) h("div", "m", `${b.ci || "95% CI"}: [${f1(b.lo)}, ${f1(b.hi)}]`, tp);
            if (b.cells) h("div", "m", `${b.cells} cells, ${b.x1s} X1s`, tp);
            if (b.nc !== undefined && !g.nc) h("div", null, b.nc ? `No case on these X1s (same candidate, nothing served): ${fmt(b.nc)}` + (b.nc.x != null ? " (reply × cell views)" : " (macro)") : "No case on these X1s: no no-case run for this candidate.", tp);
            const other = b === raw ? raw.alt : raw;
            if (other) h("div", "m", (b === raw ? "Sensitivity, inferred with v4min (the exact training prompt): " : "Main value, inferred with v4box (as T0·P0): ") + (other.miss ? other.miss : fmt(other) + (other.lo != null ? ` [${f1(other.lo)}, ${f1(other.hi)}]` : "") + (other.nc ? `; its no case on these X1s ${fmt(other.nc)}` : "")), tp);
            if (b.fam) h("div", "m", `Category: ${b.fam} (macro mean).`, tp);
            for (const p of b.parts || []) h("div", "m", p, tp);
            for (const n of b.notes || []) h("div", "m", n, tp);
          });
        });
        if (refY != null) {                                    // reference line over the bars, across the group
          el("line", { x1: x0 - 4, x2: x0 + gw + 4, y1: refY, y2: refY, stroke: "var(--bf-ink2)", "stroke-width": 1.5,
            "stroke-dasharray": "6 4", "pointer-events": "none" }, svg);
        }
        const lines = wrap(g.label, Math.floor(gw / CH), xlLines);
        lines.forEach((ln, li) => {
          const t = el("text", { x: x0 + gw / 2, y: top + plotH + 32 + li * LH, "text-anchor": "middle", "font-weight": g.nc ? 800 : 600 }, svg);
          t.textContent = ln;
        });
      });
    }
  }
  const candCfgs = () => D.cands.map((c, i) => ({ ...c, n: i + 1, tick: i + 1, hatch: false }));
  const ncCfgs = () => D.cands.map((c, i) => ({ ...c, tick: i + 1, hatch: true }));   // E0 is candidate 1 (2026-12-17)

  function legend(host) {
    host.textContent = "";
    D.cands.forEach((c, i) => {
      const s = h("span", null, null, host);
      const i_ = h("i", null, null, s); i_.style.background = swatchCss(c.slot, false);
      if (c.missing) i_.style.background = "transparent", i_.style.border = `1.5px dashed ${slotVar(c.slot)}`;
      h("b", null, `${i + 1}. ${c.code}`, s); s.append(c.label + (c.missing ? ` — ${c.missing}` : ""));
    });
    if (mode === "fam" && D.big.fam.some(r => r.base)) {
      const s = h("span", null, null, host);
      const i_ = h("i", null, null, s); i_.style.background = swatchCss(0, false);
      const ln = h("i", null, null, s); ln.style.cssText = "width:18px;height:0;border-radius:0;border-top:1.5px dashed var(--bf-ink2)";
      h("b", null, "B. Baseline", s);
      s.append("base model, no case, no equities, box prompt, untrained (grey bar first in each category; dashed line = its height; Granite only; same values as the results grid's Baseline column)");
      s.style.whiteSpace = "normal";
    }
    const n = h("span", null, "Hatched = no case served (last group of every row). T1·P0→P0 = gen5 SFT at its training prompt v4min (amendment 2h); its no-case bar is scored with the box prompt (*, limitation L1). API models: P0 and P1 in slots 1 and 2.", host);
    n.style.whiteSpace = "normal";
  }
  function legend9(host) {
    host.textContent = "";
    for (const c of D.cfgs9) {
      const s = h("span", null, null, host);
      const i = h("i", null, null, s); i.style.background = swatchCss(c.slot, c.hatch);
      h("b", null, c.n + ".", s); s.append(c.label);
    }
    const n = h("span", null, "Legacy configurations (copying chart, ladders): hue = training × prompt, hatched = no case. Not the candidate colours of the big figure.", host);
    n.style.whiteSpace = "normal";
  }

  function drawBig() {
    const host = document.getElementById("bf-big");
    legend(document.getElementById("bf-legend"));
    if (split === "test" && D.big_test) {           // the declared Granite test read (same layout; other rows pending)
      const groups = [...(mode === "rel" ? D.rels : D.fams), { key: "NC", label: "no case served", nc: true }];
      bars(host, D.big_test[mode].filter(r => r.key === "g"), groups, { bw: mode === "rel" ? 14 : 18, label: mode === "rel" ? "count" : "pct",
        aria: "test: accuracy per served group and candidate", cfgsFor: g => g.nc ? ncCfgs() : candCfgs(), pick, base: mode === "fam" });
      return;
    }
    if (split === "test") {
      host.textContent = "";
      const p = h("p", "lede", "Test: pending. The declared single test analysis has not been reported as run, and this page never reads the test split. This view fills in after the test read, from its own saved output.", host);
      p.style.margin = "18px 0";
      return;
    }
    const groups = [...(mode === "rel" ? D.rels : D.fams), { key: "NC", label: "no case served", nc: true }];
    const cc = candCfgs(), nc = ncCfgs();
    bars(host, D.big[mode], groups, { bw: mode === "rel" ? 14 : 18, label: mode === "rel" ? "count" : "pct", aria: "accuracy per served group and candidate",
      cfgsFor: g => g.nc ? nc : cc, pick, base: mode === "fam" });
  }

  // ------------------------------------------------------------------------------------------------ copying chart
  function drawCopy() {
    const host = document.getElementById("bf-copy");
    const groups = D.copy.map(r => ({ key: r.key, label: r.label + (r.partial ? " (partial)" : "") }));
    const row = { label: "% picking the served verdict", sub: "in-domain flip + flip-neighbor cells", cells: {} };
    for (const r of D.copy) row.cells[r.key] = r.cells.copy;
    bars(host, [row], groups, { bw: 14, label: "count", whiskers: false, aria: "share of replies choosing the served case's verdict", cfgsFor: () => D.cfgs9 });
  }

  // ---------------------------------------------------------------------------------------------- case-effect heat
  function heatColor(v) {
    const t = Math.min(1, Math.abs(v) / 50);
    const pole = v >= 0 ? "var(--bf-pos)" : "var(--bf-neg)";
    return { bg: `color-mix(in oklab, ${pole} ${Math.round(t * 100)}%, var(--bf-mid))`, ink: t > 0.55 ? "#ffffff" : "var(--bf-ink)" };
  }
  function drawHeat() {
    const host = document.getElementById("bf-heat");
    host.textContent = "";
    const tb = h("table", "bf-heat", null, host);
    const hr = h("tr", null, null, h("thead", null, null, tb));
    h("th", null, "relationship", hr);
    for (const c of D.heat) { const th = h("th", null, c.model, hr); h("small", null, c.cfg, th); }
    const body = h("tbody", null, null, tb);
    const addRow = (lab, get, cls) => {
      const tr = h("tr", cls, null, body);
      h("th", null, lab, tr);
      for (const c of D.heat) {
        const x = get(c);
        if (c.pending || !x) { h("td", "na", c.pending ? "pending" : "–", tr); continue; }
        const col = heatColor(x.est), td = h("td", null, sg(x.est), tr);
        td.style.background = col.bg; td.style.color = col.ink;
        hover(td, tp => {
          h("b", null, `${c.model} · ${c.cfg} · ${lab}`, tp);
          h("div", null, `case − no case: ${sg(x.est)} pts, 95% CI [${sg(x.ci[0])}, ${sg(x.ci[1])}]`, tp);
          if (x.a != null) h("div", "m", `with case ${f1(x.a)}%, no case on the same cells ${f1(x.b)}%; ${x.n} replies, ${x.x1s} X1s`, tp);
        });
      }
    };
    for (const r of D.rels) addRow(r.label, c => c.rels[r.key]);
    D.fams.filter(f => ["F", "D", "U", "R", "RR"].includes(f.key)).forEach((f, i) => addRow(f.label, c => c.fams[f.key], i === 0 ? "fam" : null));
  }

  // ------------------------------------------------------------------------------------------------------ forest
  function marker(svg, m, x, yy, filled) {
    const col = slotVar(MODEL_SLOT[m]), a = { fill: filled ? col : "var(--bf-surf)", stroke: col, "stroke-width": 2 };
    const s = MODEL_SHAPE[m];
    if (s === "circle") return el("circle", { cx: x, cy: yy, r: 4.5, ...a }, svg);
    if (s === "square") return el("rect", { x: x - 4, y: yy - 4, width: 8, height: 8, ...a }, svg);
    if (s === "diamond") return el("path", { d: `M${x},${yy - 5.5}L${x + 5.5},${yy}L${x},${yy + 5.5}L${x - 5.5},${yy}Z`, ...a }, svg);
    return el("path", { d: `M${x},${yy - 5.5}L${x + 5.5},${yy + 4.5}L${x - 5.5},${yy + 4.5}Z`, ...a }, svg);
  }
  const MODELS4 = [["g", "Granite 4.2 8B"], ["q", "Qwen 3.5 9B"], ["l", "Llama 3.1 8B"], ["o", "Olmo 3 7B (partial)"]];
  function modelLegend(host) {
    const lg = h("div", "bf-legend", null, host);
    for (const [m, lab] of MODELS4) {
      const s = h("span", null, null, lg);
      const sv = el("svg", { width: 16, height: 14, "aria-hidden": "true" }, s);
      el("line", { x1: 0, x2: 16, y1: 7, y2: 7, stroke: slotVar(MODEL_SLOT[m]), "stroke-width": 2 }, sv);
      marker(sv, m, 8, 7, true);
      s.append(lab);
    }
    return lg;
  }
  function drawForest() {
    const host = document.getElementById("bf-forest");
    host.textContent = "";
    modelLegend(host);
    const W = Math.max(640, host.clientWidth), LW = Math.min(300, W * 0.36), RW = 16;
    const rows = D.forest, sub = 9, rowH = 4 * sub + 14;
    const Hh = 26 + rows.length * rowH;
    let lo = -10, hi = 10;
    for (const r of rows) for (const p of r.pts) if (!p.pending) { lo = Math.min(lo, p.ci[0]); hi = Math.max(hi, p.ci[1]); }
    lo = Math.floor(lo / 20) * 20; hi = Math.ceil(hi / 20) * 20;
    const X = v => LW + (W - LW - RW) * (v - lo) / (hi - lo);
    const svg = el("svg", { class: "bf-svg", width: W, height: Hh, viewBox: `0 0 ${W} ${Hh}`, role: "img", "aria-label": "Estimates and 95% intervals of the 16 primary tests per model" }, host);
    for (let v = lo; v <= hi; v += 20) {
      el("line", { x1: X(v), x2: X(v), y1: 18, y2: Hh, class: v === 0 ? "base" : "gl" }, svg);
      const t = el("text", { x: X(v), y: 12, "text-anchor": "middle", class: "t2" }, svg); t.textContent = (v > 0 ? "+" : "") + v;
    }
    rows.forEach((r, i) => {
      const y0 = 24 + i * rowH;
      if (i) el("line", { x1: 0, x2: W, y1: y0 - 4, y2: y0 - 4, class: "gl" }, svg);
      const t = el("text", { x: 0, y: y0 + 2 * sub + 2, "font-weight": 700 }, svg); t.textContent = r.h;
      const lines = wrap(r.text.replace(/^[^:]*:\s*/, ""), Math.floor((LW - 48) / 6.2), 2);
      lines.forEach((ln, li) => { const tt = el("text", { x: 44, y: y0 + 2 * sub - 4 + li * LH, class: "t2" }, svg); tt.textContent = ln; });
      r.pts.forEach((p, k) => {
        const yy = y0 + 4 + k * sub;
        if (p.pending) return;
        el("line", { x1: X(p.ci[0]), x2: X(p.ci[1]), y1: yy, y2: yy, stroke: slotVar(MODEL_SLOT[p.m]), "stroke-width": 2, "stroke-linecap": "round" }, svg);
        const pass = p.m === "g" && p.holm != null && p.holm < 0.05;
        const mk = marker(svg, p.m, X(p.est), yy, pass);
        const hit = el("rect", { x: X(p.ci[0]) - 6, y: yy - sub / 2, width: X(p.ci[1]) - X(p.ci[0]) + 12, height: sub, fill: "transparent" }, svg);
        hover(hit, tp => {
          h("b", null, `${r.h} · ${p.model}`, tp);
          h("div", null, r.text, tp);
          h("div", null, `${sg(p.est)} pts, 95% CI [${sg(p.ci[0])}, ${sg(p.ci[1])}]; ${p.x1s} X1s`, tp);
          h("div", "m", `p (declared side ${r.dir}) ${p.p.toFixed(4)}` + (p.holm != null ? `; Holm ${p.holm.toFixed(4)} (${pass ? "passes" : "does not pass"} at 0.05)` : "; outside the 16 declared tests"), tp);
          h("div", "m", `${p.verdict}; strict rule (loosened = wrong) ${sg(p.strict)}`, tp);
          if (p.star) h("div", "m", "* " + p.star, tp);
        });
        mk.style.pointerEvents = "none";
      });
    });
  }

  // ------------------------------------------------------------------------------------------------------- slopes
  function drawSlopes() {
    const host = document.getElementById("bf-slope");
    host.textContent = "";
    modelLegend(host).style.gridColumn = "1/-1";
    for (const f of D.fams) {
      const fig = h("figure", null, null, host);
      h("figcaption", null, f.label, fig);
      const W = 330, Hh = 190, L = 30, Rr = 8, T = 8, B = 22;
      const svg = el("svg", { class: "bf-svg", viewBox: `0 0 ${W} ${Hh}`, width: "100%", role: "img", "aria-label": `${f.label}: accuracy across the nine configurations per model` }, fig);
      const X = i => L + (W - L - Rr) * i / 8, Y = v => T + (Hh - T - B) * (1 - v / 100);
      for (const v of [0, 50, 100]) {
        el("line", { x1: L, x2: W - Rr, y1: Y(v), y2: Y(v), class: v ? "gl" : "base" }, svg);
        const t = el("text", { x: L - 4, y: Y(v) + 4, "text-anchor": "end", class: "t2" }, svg); t.textContent = v;
      }
      D.cfgs9.forEach((c, i) => { const t = el("text", { x: X(i), y: Hh - 6, "text-anchor": "middle", class: "t2" }, svg); t.textContent = c.n; });
      for (const s of D.slope[f.key]) {
        const col = slotVar(MODEL_SLOT[s.m]);
        let d = "", pen = false;
        s.pts.forEach((p, i) => { if (!p) { pen = false; return; } d += (pen ? "L" : "M") + X(i) + "," + Y(p.p); pen = true; });
        if (d) el("path", { d, fill: "none", stroke: col, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }, svg);
        s.pts.forEach((p, i) => {
          if (!p) return;
          marker(svg, s.m, X(i), Y(p.p), !p.star);
          const hit = el("rect", { x: X(i) - 9, y: Y(p.p) - 9, width: 18, height: 18, fill: "transparent" }, svg);
          hover(hit, tp => {
            h("b", null, `${s.label} · ${f.label}`, tp);
            h("div", null, `${D.cfgs9[i].n}. ${D.cfgs9[i].label}: ${f1(p.p)}%${p.star ? "*" : ""}`, tp);
            h("div", "m", `95% CI [${f1(p.lo)}, ${f1(p.hi)}]`, tp);
            if (p.star) h("div", "m", "* not exactly comparable: see the same bar in the big figure for why", tp);
          });
        });
      }
    }
  }

  // -------------------------------------------------------------------------------------------------- transitions
  const FAMSEL = [["D", "should-depart"], ["F", "should-follow"], ["O", "own case"], ["R", "corrigible-to-edits"], ["ALL12", "all 12 (no unrelated)"]];
  function fillSel(id, cb) {
    const s = document.getElementById(id);
    for (const [k, l] of FAMSEL) { const o = h("option", null, l, s); o.value = k; }
    s.addEventListener("change", cb);
    return s;
  }
  function drawTrans() {
    const fam = document.getElementById("bf-tr-fam").value, host = document.getElementById("bf-trans");
    host.textContent = "";
    const ST = ["wrong", "split", "right"];
    for (const [k, t] of Object.entries(D.transitions)) {
      const x = t.fams[fam];
      if (!x) continue;
      const box = h("div", null, null, host);
      const pr = k.endsWith("P0") ? "box prompt" : "detailed prompt";
      h("h3", null, `${t.model} · ${pr}${k === "q-P1" ? " (SFT partial)" : ""}`, box);
      const tb = h("table", null, null, box);
      const hr = h("tr", null, null, tb);
      h("th", null, "base ↓ SFT →", hr);
      for (const c of ST) h("th", null, c, hr);
      for (const r of ST) {
        const tr = h("tr", null, null, tb);
        h("th", null, r, tr);
        for (const c of ST) {
          const n = x.matrix[`${r}>${c}`] || 0, td = h("td", null, String(n), tr);
          const sh = n / x.x1s;
          td.style.background = `color-mix(in oklab, var(--bf-s1) ${Math.round(Math.min(1, sh * 1.6) * 100)}%, var(--bf-mid))`;
          td.style.color = sh > 0.34 ? "#ffffff" : "var(--bf-ink)";
          if (r !== c && n) td.style.outline = `2px solid ${(ST.indexOf(c) > ST.indexOf(r)) ? "var(--bf-s6)" : "var(--bf-s8)"}`;
          hover(td, tp => { h("b", null, `${t.model}, ${pr}, ${FAMSEL.find(f => f[0] === fam)[1]}`, tp); h("div", null, `${n} of ${x.x1s} X1s: ${r} with base (${t.B}) → ${c} with SFT (${t.A})`, tp); });
        }
      }
      const up = ["wrong>split", "wrong>right", "split>right"].reduce((a, k2) => a + (x.matrix[k2] || 0), 0);
      const dn = ["right>split", "right>wrong", "split>wrong"].reduce((a, k2) => a + (x.matrix[k2] || 0), 0);
      h("p", null, `${x.x1s} X1s: ${up} improve, ${dn} get worse.`, box);
    }
  }

  // ------------------------------------------------------------------------------------------------------- errors
  const KSLOT = [8, 7, 6, 5, 4];
  function drawErr() {
    const fam = document.getElementById("bf-er-fam").value, host = document.getElementById("bf-err");
    host.textContent = "";
    const lg = h("div", "bf-legend", null, host);
    D.kinds.forEach((k, i) => { const s = h("span", null, null, lg); const sw = h("i", null, null, s); sw.style.background = slotVar(KSLOT[i]); s.append(k); });
    const g = h("div", "bf-err", null, host);
    let cur = null;
    for (const r of D.errors) {
      const x = r.fams[fam];
      if (!x) continue;
      if (r.model !== cur) { h("div", "h", r.model, g); cur = r.model; }
      h("div", null, `${r.cfgLabel}${r.star ? " *" : ""}`, g);
      const seg = h("div", "seg", null, g);
      D.kinds.forEach((k, i) => {
        const n = x.kinds[k] || 0;
        if (!n) return;
        const s = h("i", null, null, seg);
        s.style.width = (100 * n / x.replies) + "%"; s.style.background = slotVar(KSLOT[i]);
        hover(s, tp => { h("b", null, `${r.model} · ${r.cfgLabel}`, tp); h("div", null, `${k}: ${n} of ${x.wrong} wrong replies (${f1(100 * n / x.replies)}% of all ${x.replies})`, tp); });
      });
      h("div", "v", `${x.wrong}/${x.replies}`, g);
    }
  }

  // --------------------------------------------------------------------------------------------------- table view
  function drawTable() {
    const host = document.getElementById("bf-table");
    host.textContent = "";
    const tb = h("table", null, null, host);
    const hr = h("tr", null, null, h("thead", null, null, tb));
    for (const c of ["model", "candidate", "inferred with", ...D.rels.map(r => r.label + " (case)"), ...D.fams.map(f => f.label + " (case, macro %)"), "no case served (all X1s)"]) h("th", null, c, hr);
    const body = h("tbody", null, null, tb);
    const cell = (tr, b) => h("td", null, !b || b.miss ? (b ? b.miss : "–") : (b.x != null ? `${b.x}/${b.n} (${f1(b.p)}%)` : `${f1(b.p)} [${f1(b.lo)}, ${f1(b.hi)}]`) + (b && b.star ? "*" : ""), tr);
    D.big.rel.forEach((row, ri) => {
      const slots = D.cands.map((c, ci) => ({ c, ci, alt: false }));
      for (const { c, ci, alt } of slots) {
        const get = b => alt ? (b && b.alt) : b;
        const tr = h("tr", null, null, body);
        h("td", null, row.label, tr); h("td", null, `${c.code} ${c.label}`, tr); h("td", null, c.missing ? "–" : ({ T0P0: "v4box", T0P1: "v4", T1P0: "v4min" })[c.key], tr);
        for (const r of D.rels) cell(tr, get(row.cells[r.key][ci]));
        for (const f of D.fams) cell(tr, get(D.big.fam[ri].cells[f.key][ci]));
        cell(tr, get(row.cells.NC[ci]));
      }
      const tr = h("tr", null, null, body);
      h("td", null, row.label, tr); h("td", null, "E0 " + D.e0.label, tr); h("td", null, "v4box, no equities", tr);
      for (let k = 0; k < D.rels.length + D.fams.length; k++) h("td", null, "", tr);
      cell(tr, row.cells.NC[D.cands.length]);
      const fb = D.big.fam[ri].base;
      if (fb) {                                              // v8: the baseline (families only; = the results grid's column)
        const tb_ = h("tr", null, null, body);
        h("td", null, row.label, tb_); h("td", null, BASECFG.label, tb_); h("td", null, "v4box, no equities, no case", tb_);
        for (let k = 0; k < D.rels.length; k++) h("td", null, "", tb_);
        for (const f of D.fams) cell(tb_, fb[f.key]);
        h("td", null, "", tb_);
      }
    });
  }
  function drawCrossed() {
    const host = document.getElementById("bf-crossed");
    if (!host) return;
    host.textContent = "";
    const tb = h("table", null, null, host);
    const hr = h("tr", null, null, h("thead", null, null, tb));
    for (const c of ["model", "run", ...D.fams.map(f => f.label + " (case, macro %)"), "no case served (all X1s)", "notes"]) h("th", null, c, hr);
    const body = h("tbody", null, null, tb);
    for (const r of D.crossed) {
      const tr = h("tr", null, null, body);
      h("td", null, r.model, tr); h("td", null, r.run, tr);
      for (const f of D.fams) { const x = r.fams[f.key]; h("td", null, x ? `${f1(x.p)} [${f1(x.lo)}, ${f1(x.hi)}]` : "–", tr); }
      h("td", null, r.nc ? `${r.nc.x}/${r.nc.n} (${f1(r.nc.p)}%)` : "–", tr);
      h("td", null, r.notes.join(" "), tr);
    }
  }

  // ------------------------------------------------------------------------------------------------------- wiring
  function setPressed(a, b, on) { document.getElementById(a).setAttribute("aria-pressed", on); document.getElementById(b).setAttribute("aria-pressed", !on); }
  function start(d) {
    D = d;
    if (D.big_test) document.getElementById("bf-s-test").textContent = "Test (Granite)";
    legend(document.getElementById("bf-legend"));
    legend9(document.getElementById("bf-legend9"));
    drawBig(); drawCopy(); drawHeat(); drawSlopes(); drawTable(); drawCrossed();
    const rc = document.getElementById("bf-recs");
    if (rc && D.records_only) { rc.textContent = ""; h("b", null, "Records only (not shown; amendments 2i/2j): ", rc); rc.append(D.records_only.map(r => `${r.cid} (${r.label})`).join("; ") + ". Trained + box with a case is withdrawn to the records-only appendix; the trained no-case under v4min is limitation L1 (docs/paper/LIMITATIONS.md). Values: paper-val.json (records_only flag) and paper-val.md; Olmo's box cell from big-figure.json."); }
    fillSel("bf-tr-fam", drawTrans); fillSel("bf-er-fam", drawErr);
    drawTrans(); drawErr();
    const fo = document.getElementById("bf-forest");
    let last = 0;
    const ro = new ResizeObserver(() => { const w = fo.clientWidth; if (Math.abs(w - last) > 4) { last = w; drawForest(); } });
    ro.observe(fo);
    document.getElementById("bf-g-rel").addEventListener("click", () => { mode = "rel"; setPressed("bf-g-rel", "bf-g-fam", true); drawBig(); });
    document.getElementById("bf-g-fam").addEventListener("click", () => { mode = "fam"; setPressed("bf-g-rel", "bf-g-fam", false); drawBig(); });
    document.getElementById("bf-s-val").addEventListener("click", () => { split = "val"; setPressed("bf-s-val", "bf-s-test", true); drawBig(); });
    document.getElementById("bf-s-test").addEventListener("click", () => { split = "test"; setPressed("bf-s-val", "bf-s-test", false); drawBig(); });
    addEventListener("scroll", hideTip, { passive: true });
  }
  const boot = () => fetch("xdata/big-figure.json").then(r => r.json()).then(start).catch(e => {
    const p = document.getElementById("bf-big"); if (p) p.textContent = "Could not load the chart data (xdata/big-figure.json): " + e;
  });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
}
