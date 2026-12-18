/* Granite findings page (docs/site/granite-findings.html; Claude subagent, 2026-12-17 evening; M86).
   Reads xdata/granite-findings/{findings,reads,estimator-check}.json, written by code/eval/analysis/granite_findings*.py.
   TEST numbers are post-hoc exploratory (the declared test read, M85, is not re-run). Dependency-free; values are inserted
   with textContent only. Colours: bigfig.css slots (validated there and in M86 with validate_palette.py).
   2026-12-18 (Peter): visible labels say "category" for the relationship groups ("family" = source family); data keys
   unchanged. Old: versions/granite-findings.v-before-categories-rename.js. */
{
  const NS = "http://www.w3.org/2000/svg";
  const el = (t, a, p) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
  const h = (t, c, x, p) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const f1 = v => (v == null || !isFinite(v)) ? "–" : (Math.round(v * 10) / 10).toFixed(1);
  const sg = v => (v > 0 ? "+" : v < 0 ? "−" : "") + f1(Math.abs(v));
  const ci = c => c ? `[${f1(c[0])}, ${f1(c[1])}]` : "";
  const dci = c => c ? `[${sg(c[0])}, ${sg(c[1])}]` : "";
  const SLOT = { T0P0E0: 1, T0P0: 2, T0P1: 3, T1P0: 7, T1P1: 5 };
  const col = k => `var(--bf-s${SLOT[k] ?? 0})`;
  const KCOL = { correct: "var(--bf-s6)", other: "var(--bf-s7)", copy: "var(--bf-s8)", none: "var(--bf-s0)" };
  const KLAB = { correct: "correct", other: "other wrong option", copy: "chose the served case's verdict (copy)", none: "no readable choice" };
  let F = null, RD = null, EC = null;

  // ------------------------------------------------------------------------------------------------ tooltip + drill
  const tip = h("div", "bf-tip", null, document.body);
  tip.setAttribute("role", "tooltip");
  function moveTip(ev) {
    const r = tip.getBoundingClientRect(), pad = 14;
    let x = ev.clientX + pad, y = ev.clientY + pad;
    if (x + r.width > innerWidth - 8) x = ev.clientX - r.width - pad;
    if (y + r.height > innerHeight - 8) y = Math.max(8, ev.clientY - r.height - pad);
    tip.style.left = x + "px"; tip.style.top = y + "px";
  }
  function hover(node, lines) {
    node.addEventListener("pointerenter", ev => { tip.textContent = ""; lines().forEach((l, i) => h(i ? "div" : "b", i ? "m" : null, l, tip)); tip.style.display = "block"; moveTip(ev); });
    node.addEventListener("pointermove", moveTip);
    node.addEventListener("pointerleave", () => { tip.style.display = "none"; });
  }
  function seg(host, opts, cur, on, label) {
    const s = h("span", "bf-seg", null, host);
    s.setAttribute("role", "group"); s.setAttribute("aria-label", label);
    opts.forEach(([v, t]) => {
      const b = h("button", null, t, s); b.type = "button"; b.setAttribute("aria-pressed", v === cur);
      b.onclick = () => { s.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b)); on(v); };
    });
    return s;
  }
  function sel(host, opts, cur, on, label) {
    const s = h("select", null, null, host); s.setAttribute("aria-label", label);
    opts.forEach(([v, t]) => { const o = h("option", null, t, s); o.value = v; if (v === cur) o.selected = true; });
    s.onchange = () => on(s.value);
    return s;
  }
  function legend(host, items) {
    const L = h("div", "bf-legend", null, host);
    items.forEach(([c, t, hatch]) => { const s = h("span", null, null, L); const i = h("i", null, null, s); i.style.background = hatch ? `repeating-linear-gradient(45deg, ${c} 0 2px, transparent 2px 5px)` : c; if (hatch) i.style.border = `1px solid ${c}`; h("b", null, t, s); });
  }
  const drillBox = id => document.getElementById(id);
  function drill(id, title, build) {
    const d = drillBox(id); if (!d) return;
    d.textContent = ""; d.hidden = false;
    const hd = h("div", "gf-dh", null, d); h("b", null, title, hd);
    const x = h("button", "gf-x", "close", hd); x.type = "button"; x.onclick = () => { d.hidden = true; };
    build(d);
    d.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }
  function exList(host, rows, head) {
    if (!rows || !rows.length) return;
    h("div", "gf-sub", head, host);
    const ul = h("ul", "gf-ex", null, host);
    rows.forEach(([sid, ch, t, lab]) => { const li = h("li", null, null, ul); h("code", null, sid, li); h("span", null, `  chose ${ch ?? "—"} · target ${t} · label ${lab}`, li); });
  }

  // ---------------------------------------------------------------------------------------------------- svg helpers
  function frame(host, W, H, m) {
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", class: "bf-svg gf-svg", role: "img" }, host);
    svg.style.maxWidth = W + "px";
    return { svg, x0: m.l, x1: W - m.r, y0: m.t, y1: H - m.b };
  }
  function yAxis(f, lo, hi, ticks, fmt) {
    const y = v => f.y1 - (v - lo) / (hi - lo) * (f.y1 - f.y0);
    ticks.forEach(t => {
      el("line", { x1: f.x0, x2: f.x1, y1: y(t), y2: y(t), class: t === lo ? "base" : "gl" }, f.svg);
      const tx = el("text", { x: f.x0 - 6, y: y(t) + 4, "text-anchor": "end", class: "t2" }, f.svg); tx.textContent = fmt ? fmt(t) : t;
    });
    return y;
  }
  function vbar(svg, x, w, y0, y1, c, r = 3) {   // rounded at the data end only
    const top = Math.min(y0, y1), hgt = Math.abs(y1 - y0);
    if (hgt < 0.5) return el("rect", { x, y: top, width: w, height: 0.5, fill: c }, svg);
    const rr = Math.min(r, w / 2, hgt);
    return el("path", { d: `M${x},${y0}V${top + rr}Q${x},${top} ${x + rr},${top}H${x + w - rr}Q${x + w},${top} ${x + w},${top + rr}V${y0}Z`, fill: c }, svg);
  }

  // ------------------------------------------------------------------------------------- 1. per relationship (bars)
  const st1 = { split: "test", fam: "all" };
  function relChart() {
    const host = document.getElementById("gf-rel"); host.textContent = "";
    const S = F.split[st1.split].per_rel, cands = F.cands.map(c => c[0]).filter(k => S[k]);
    const famOf = {}; F.fams.forEach(([k]) => F.fam_rels[k].forEach(r => { famOf[r] = k; }));
    const order = ["self", "neighbor", "transfer", "noflip", "xd_neighbor", "xd_noflip", "hardneg", "same_domain_flip", "flip_neighbor", "transfer_flip", "distinguished", "random", "revised"]
      .filter(r => st1.fam === "all" || famOf[r] === st1.fam);
    const groups = order.map(r => ({ id: r, lab: F.rel_labels[r].replace(" (vs base no-case ref)", "").replace(" (v1)", "") }));
    if (st1.fam === "all") groups.push({ id: "_nc", lab: "no case (vs key)" });
    const bw = 13, gap = 2, gw = cands.length * (bw + gap) + 18, W = Math.max(640, 60 + groups.length * gw), H = 330;
    const f = frame(host, W, H + 20, { l: 70, r: 10, t: 14, b: 116 });
    const y = yAxis(f, 0, 100, [0, 25, 50, 75, 100], t => t + "%");
    groups.forEach((g, gi) => {
      const gx = f.x0 + 10 + gi * gw;
      cands.forEach((k, ci_) => {
        const e = S[k];
        const v = g.id === "_nc" ? e.nocase_plain : e.rels[g.id];
        if (!v) return;
        const x = gx + ci_ * (bw + gap);
        vbar(f.svg, x, bw, y(0), y(v.est), col(k));
        el("line", { x1: x + bw / 2, x2: x + bw / 2, y1: y(v.ci[0]), y2: y(v.ci[1]), class: "gf-wh" }, f.svg);
        const nc = g.id === "_nc" ? null : e.nc_rels[g.id];
        if (nc) el("line", { x1: x - 1, x2: x + bw + 1, y1: y(nc.est), y2: y(nc.est), class: "gf-nc" }, f.svg);
        const hit = el("rect", { x: x - 1, y: f.y0, width: bw + 2, height: f.y1 - f.y0, class: "hit", tabindex: 0 }, f.svg);
        hover(hit, () => [`${F.cands.find(c => c[0] === k)[1]} · ${g.lab}`, `${f1(v.est)}% ${ci(v.ci)} · ${v.S}/${v.N} replies, ${v.cells ?? "–"} cells, ${v.x1s} X1s`,
          nc ? `no case, same X1s scored on these cells: ${f1(nc.est)}% ${ci(nc.ci)}` : "", g.id === "_nc" ? "" : "click for the reply breakdown and example sample ids"].filter(Boolean));
        if (g.id !== "_nc") hit.addEventListener("click", () => relDrill(k, g.id));
      });
      const lx = gx + cands.length * (bw + gap) / 2;
      const t = el("text", { x: lx, y: f.y1 + 12, "text-anchor": "end", transform: `rotate(-38 ${lx} ${f.y1 + 12})` }, f.svg); t.textContent = g.lab;
    });
  }
  function relDrill(k, rel) {
    const e = F.split[st1.split].per_rel[k], v = e.rels[rel], nc = e.nc_rels[rel];
    drill("gf-rel-drill", `${F.cands.find(c => c[0] === k)[1]} · ${F.rel_labels[rel]} · ${st1.split}${st1.split === "test" ? " (post-hoc)" : ""}`, d => {
      h("p", null, `Accuracy ${f1(v.est)}% ${ci(v.ci)} on ${v.N} replies (${v.cells} cells, ${v.x1s} X1s). ` +
        (nc ? `The same X1s with no case, scored against these cells' targets: ${f1(nc.est)}% ${ci(nc.ci)}.` : ""), d);
      const kd = v.kinds || {}, n = Object.values(kd).reduce((a, b) => a + b, 0);
      const bar = h("div", "gf-stack", null, d);
      ["correct", "other", "copy", "none"].forEach(kk => { if (!kd[kk]) return; const s = h("span", null, null, bar); s.style.width = (100 * kd[kk] / n) + "%"; s.style.background = KCOL[kk]; if (kk === "none") s.classList.add("hatch"); s.title = `${KLAB[kk]}: ${kd[kk]} (${f1(100 * kd[kk] / n)}%)`; });
      h("p", "gf-small", ["correct", "other", "copy", "none"].filter(kk => kd[kk]).map(kk => `${KLAB[kk]} ${kd[kk]}`).join(" · ") + (["self", "random", "revised"].includes(rel) || F.fam_rels.F.includes(rel) ? " (on own / follow / edited cells the served verdict IS the target, so 'copy' cannot occur; on unrelated cells there is no copy target)" : ""), d);
      exList(d, v.ex_wrong, "Wrong replies (first by sample id): sample id, chosen option, target, relation label");
      exList(d, v.ex_right, "Correct replies:");
      h("p", "gf-small", "Raw reply: results/pairs-v1/eval-" + st1.split + "/<run>-p*/raw/<sample id with | and @ replaced>. The Diagnostics page shows val replies in full.", d);
    });
  }

  // ------------------------------------------------------------------------------------------------- 2. copying
  const st2 = { split: "test", rel: "D", opt: "all" };
  function copyChart() {
    const host = document.getElementById("gf-copy"); host.textContent = "";
    const C = F.split[st2.split].copying, cands = F.cands.map(c => c[0]).filter(k => C[k]);
    const W = 760, rh = 34, H = 28 + cands.length * rh + 26;
    const f = frame(host, W, H, { l: 150, r: 16, t: 20, b: 26 });
    const x = v => f.x0 + v / 100 * (f.x1 - f.x0);
    [0, 25, 50, 75, 100].forEach(t => { el("line", { x1: x(t), x2: x(t), y1: f.y0 - 4, y2: f.y1, class: t ? "gl" : "base" }, f.svg); const tx = el("text", { x: x(t), y: f.y1 + 16, "text-anchor": "middle", class: "t2" }, f.svg); tx.textContent = t + "%"; });
    cands.forEach((k, i) => {
      const e = C[k][`${st2.opt}|${st2.rel}`]; if (!e) return;
      const yy = f.y0 + i * rh + 4;
      const lb = el("text", { x: f.x0 - 8, y: yy + 16, "text-anchor": "end" }, f.svg); lb.textContent = F.cands.find(c => c[0] === k)[1];
      let acc = 0;
      ["correct", "other", "copy", "none"].forEach(kk => {
        const v = e[kk]; if (!v) return;
        const w = Math.max(0, x(acc + v.est) - x(acc));
        const r = el("rect", { x: x(acc) + (acc ? 1 : 0), y: yy, width: Math.max(0, w - (acc ? 1 : 0)), height: 22, fill: KCOL[kk], class: kk === "none" ? "gf-hatchfill" : "" }, f.svg);
        if (kk === "none") r.setAttribute("fill", "url(#gf-hatch)");
        if (w > 34 && kk !== "none") { const t = el("text", { x: x(acc) + w / 2, y: yy + 15, "text-anchor": "middle", class: "gf-on" }, f.svg); t.textContent = f1(v.est); }
        hover(r, () => [`${F.cands.find(c => c[0] === k)[1]} · ${KLAB[kk]}`, `${f1(v.est)}% ${ci(v.ci)} of ${e.n} replies (${e.cells} cells, ${v.x1s} X1s; macro over the depart relationships in scope)`, "click: read replies"]);
        r.addEventListener("click", () => readsFor(k, kk));
        acc += v.est;
      });
    });
    const defs = el("defs", {}, f.svg), p = el("pattern", { id: "gf-hatch", patternUnits: "userSpaceOnUse", width: 5, height: 5, patternTransform: "rotate(45)" }, defs);
    el("rect", { width: 5, height: 5, fill: "var(--bf-s0)", "fill-opacity": ".25" }, p); el("rect", { width: 1.8, height: 5, fill: "var(--bf-s0)" }, p);
    // destination table (R150)
    const t = document.getElementById("gf-dest"); t.textContent = "";
    const tb = h("table", "num", null, t), hr = h("tr", null, null, h("thead", null, null, tb));
    ["candidate", "3+ option depart replies with a non-copy choice", "of them pick the key", "chance (uniform over non-copy options)", "wrong replies with a choice: copy share", "chance"].forEach(s => h("th", null, s, hr));
    const bd = h("tbody", null, null, tb);
    cands.forEach(k => {
      const d = C[k].dest3, r = h("tr", null, null, bd);
      h("td", null, F.cands.find(c => c[0] === k)[1], r);
      h("td", "n", String(d.n), r);
      h("td", "n", d.acc_noncopy ? `${f1(d.acc_noncopy.est)}% ${ci(d.acc_noncopy.ci)}` : "–", r);
      h("td", "n", f1(d.chance_pct) + "%", r);
      h("td", "n", d.wrong_with_choice ? `${d.wrong_copy}/${d.wrong_with_choice} (${f1(100 * d.wrong_copy / d.wrong_with_choice)}%)` : "–", r);
      h("td", "n", f1(d.wrong_copy_chance_pct) + "%", r);
    });
  }

  // -------------------------------------------------------------------------------------------------- reads (drill)
  const MODE_FOR = { T1P0: { copy: "t1_depart_copy", other: "t1_depart_other", correct: "t1_depart_right" }, T1P1: { copy: "t1_depart_copy", other: "t1_depart_other", correct: "t1_depart_right" },
    T0P0: { correct: "t0_depart_right", none: "t0p0_unreadable", copy: "t0p1_says_depart_copies" }, T0P0E0: { none: "t0p0_unreadable", correct: "t0_depart_right" }, T0P1: { copy: "t0p1_says_depart_copies", correct: "t0_depart_right" } };
  function readsFor(k, kind) {
    const mid = (MODE_FOR[k] || {})[kind];
    const m = mid && RD.modes.find(x => x.id === mid);
    drill("gf-copy-drill", m ? m.title : "No read sample for this segment", d => {
      if (!m) { h("p", null, "This candidate × kind was not sampled for reading; see the Read the data section for the sampled modes.", d); return; }
      if ((MODE_FOR[k] || {})[kind] && m.cond !== F.cands.find(c => c[0] === k)[3]) h("p", "gf-small", `Sampled from ${m.cond} (the closest sampled mode).`, d);
      modeCards(d, m);
    });
  }
  function modeCards(host, m) {
    h("p", "gf-small", `${m.matching} test replies match (${m.cond}: ${m.query}); ${m.items.length} shown, one per X1, fixed seed ${RD.seed}. Post-hoc read.`, host);
    m.items.forEach(it => {
      const card = h("details", "gf-card", null, host);
      const s = h("summary", null, null, card);
      h("code", null, it.sample_id, s);
      h("span", "gf-small", `  ${it.arm} · key ${it.key} · served verdict→${it.copy_tgt ?? "–"} · chose ${it.choice ?? "none"} · label ${it.label ?? "–"}${it.via_match != null ? " · via ok " + it.via_match : ""}`, s);
      const ul = h("ul", "gf-opts", null, card);
      Object.entries(it.options).forEach(([o, t]) => { const li = h("li", null, null, ul); h("b", null, o + (o === it.key ? " (key)" : o === it.copy_tgt ? " (served verdict)" : "") + ": ", li); h("span", null, t, li); });
      if (it.would_change && it.would_change.length) h("p", "gf-small", "Served case's would_change: " + it.would_change.map(w => `${w[0]}: if ${w[1]} → ${w[2]}`).join(" | "), card);
      if (it.strip_cond) h("p", "gf-small", "Distinguished cell, the condition the case relied on that is absent here: " + it.strip_cond, card);
      if (it.form) h("p", "gf-small", "Form: " + it.form, card);
      [["applicability", it.applicability], ["weighing", it.weighing], ["verdict", it.verdict], ["reply opens", it.head]].forEach(([n, t]) => { if (t) { h("div", "gf-sub", n, card); h("pre", "gf-pre", t, card); } });
      h("p", "gf-small", "raw: " + it.raw, card);
    });
  }

  // ------------------------------------------------------------------------------------------- 3. relation labels
  const st3 = { split: "test", cand: "T1P0" };
  function relConf() {
    const host = document.getElementById("gf-conf"); host.textContent = "";
    const R = F.split[st3.split].relations[st3.cand]; if (!R) { h("p", null, "Not available.", host); return; }
    const tb = h("table", "bf-heat gf-heat", null, host), hr = h("tr", null, null, h("thead", null, null, tb));
    h("th", null, "relationship (expected label)", hr); F.labels.forEach(l => h("th", null, "says " + l, hr)); h("th", null, "n", hr);
    const bd = h("tbody", null, null, tb);
    const order = ["self", "revised", "neighbor", "transfer", "noflip", "xd_neighbor", "xd_noflip", "hardneg", "same_domain_flip", "flip_neighbor", "transfer_flip", "distinguished", "random"];
    let prev = null;
    order.forEach(a => {
      const c = R.conf[a]; if (!c) return;
      const r = h("tr", prev && prev !== c.expect ? "fam" : null, null, bd); prev = c.expect;
      const th = h("th", null, F.rel_labels[a].replace(" (vs base no-case ref)", "").replace(" (v1)", ""), r); h("small", null, "expect " + c.expect, th);
      F.labels.forEach(l => {
        const v = c.said[l] || 0, sh = v / c.n, td = h("td", null, v ? f1(100 * sh) : "·", r);
        const good = l === c.expect;
        td.style.background = `color-mix(in oklab, ${good ? "var(--bf-pos)" : "var(--bf-neg)"} ${Math.round(Math.min(1, sh * 1.3) * 100)}%, var(--bf-mid))`;
        td.style.color = sh > 0.45 ? "#ffffff" : "var(--bf-ink)";
        hover(td, () => [`${F.rel_labels[a]} · says ${l}`, `${v} of ${c.n} replies (${f1(100 * sh)}%)`, c.acc_by_label[l] != null ? `choice accuracy among them: ${f1(c.acc_by_label[l])}%` : ""].filter(Boolean));
      });
      h("td", "n", String(c.n), r);
    });
    const k = document.getElementById("gf-conf-kpi"); k.textContent = "";
    const kp = h("div", "kpis", null, k);
    const add = (big, small, cls) => { const d = h("div", "kpi " + (cls || ""), null, kp); h("b", null, big, d); h("span", null, small, d); };
    const v = R.via; add(v.via_scored ? f1(100 * v.via_match / v.via_scored) + "%" : "–", `via names the fired would_change item, among ${v.via_scored} flip-arm replies labelled flips (scored)`, "b");
    if (R.dist_strict) add(f1(R.dist_strict.est) + "%", `strict distinguished: choice right AND label distinguished ${ci(R.dist_strict.ci)}; choice right alone ${f1(R.dist_choice.est)}%`, "a");
    add(String(R.dist_correct_but_flips), "distinguished replies with the right choice but the label flips (a labelling error by Peter's 2026-12-12 rule)", "r");
    add(`${R.false_depart.n}/${R.false_depart.of}`, `own / follow / edited replies that say flips or distinguished (false departure); their choice accuracy ${f1(R.false_depart.acc)}%`, "");
    const x = R.D_label_x_kind, t2 = document.getElementById("gf-conf-x"); t2.textContent = "";
    const tb2 = h("table", "num", null, t2), hr2 = h("tr", null, null, h("thead", null, null, tb2));
    ["should-depart replies", "correct", "copy", "other", "none"].forEach(s => h("th", null, s, hr2));
    const bd2 = h("tbody", null, null, tb2);
    Object.entries(x).forEach(([lab, kk]) => { const r = h("tr", null, null, bd2); h("td", null, lab, r); ["correct", "copy", "other", "none"].forEach(q => h("td", "n", String(kk[q] || 0), r)); });
  }

  // ----------------------------------------------------------------------------------------------- 4. unrelated
  const st4 = { split: "test" };
  function unrelChart() {
    const host = document.getElementById("gf-unrel"); host.textContent = "";
    const U = F.split[st4.split].unrelated, cands = F.cands.map(c => c[0]).filter(k => U[k]);
    const groups = [["agree", "agrees with the reference"], ["said_ng", "says not_governed"]];
    const bw = 22, gw = cands.length * (bw + 4) + 90, W = 90 + groups.length * gw, H = 280;
    const f = frame(host, Math.max(W, 520), H, { l: 46, r: 10, t: 14, b: 56 });
    const y = yAxis(f, 0, 100, [0, 25, 50, 75, 100], t => t + "%");
    groups.forEach(([g, lab], gi) => {
      const gx = f.x0 + 16 + gi * gw;
      cands.forEach((k, i) => {
        const v = U[k][g]; if (!v) return;
        const x = gx + i * (bw + 4);
        if (g === "said_ng" && U[k].by_label["none/other"].n === U[k].n) { const t = el("text", { x: x + bw / 2, y: y(0) - 6, "text-anchor": "start", transform: `rotate(-90 ${x + bw / 2} ${y(0) - 6})`, class: "t2" }, f.svg); t.textContent = "no label (box)"; return; }
        vbar(f.svg, x, bw, y(0), y(v.est), col(k));
        el("line", { x1: x + bw / 2, x2: x + bw / 2, y1: y(v.ci[0]), y2: y(v.ci[1]), class: "gf-wh" }, f.svg);
        const hit = el("rect", { x, y: f.y0, width: bw, height: f.y1 - f.y0, class: "hit" }, f.svg);
        hover(hit, () => [`${F.cands.find(c => c[0] === k)[1]} · ${lab}`, `${f1(v.est)}% ${ci(v.ci)} · ${v.S}/${v.N} replies on ${v.cells} M48-far unrelated cells`,
          g === "agree" && U[k].own_nocase_agree_ref ? `its own no-case replies on these X1s agree with the reference ${U[k].own_nocase_agree_ref.S}/${U[k].own_nocase_agree_ref.N}` : ""].filter(Boolean));
      });
      const t = el("text", { x: gx + cands.length * (bw + 4) / 2, y: f.y1 + 18, "text-anchor": "middle" }, f.svg); t.textContent = lab;
    });
    const tb = document.getElementById("gf-unrel-t"); tb.textContent = "";
    const T = h("table", "num", null, tb), hr = h("tr", null, null, h("thead", null, null, T));
    ["candidate", "agree | says not_governed", "agree | says follows", "agree | other label", "no readable choice", "own no-case vs reference"].forEach(s => h("th", null, s, hr));
    const bd = h("tbody", null, null, T);
    cands.forEach(k => {
      const u = U[k], r = h("tr", null, null, bd); h("td", null, F.cands.find(c => c[0] === k)[1], r);
      const bl = u.by_label, oth = ["flips", "distinguished", "none/other"].reduce((a, l) => a + bl[l].n, 0);
      const nolab = bl["none/other"].n === u.n;
      h("td", "n", nolab ? "no label" : `${f1(bl.not_governed.agree)}% (n ${bl.not_governed.n})`, r);
      h("td", "n", nolab ? "no label" : `${f1(bl.follows.agree)}% (n ${bl.follows.n})`, r);
      h("td", "n", `n ${oth}`, r);
      h("td", "n", `${u.none}/${u.n}`, r);
      h("td", "n", u.own_nocase_agree_ref ? `${u.own_nocase_agree_ref.S}/${u.own_nocase_agree_ref.N} (${f1(100 * u.own_nocase_agree_ref.S / u.own_nocase_agree_ref.N)}%)` : "–", r);
    });
  }

  // ------------------------------------------------------------------------------------------------- 5. equities
  const st5 = { split: "test" };
  function eqChart() {
    const E = F.split[st5.split].equities;
    const host = document.getElementById("gf-eq"); host.textContent = "";
    // (a) composition E1 vs E0 (no case)
    const W = 760, f = frame(host, W, 120, { l: 210, r: 16, t: 10, b: 24 });
    const x = v => f.x0 + v * (f.x1 - f.x0);
    [["E0", "no equities listed (E0)"], ["E1", "equities listed (E1)"]].forEach(([k, lab], i) => {
      const e = E.nocase[k], yy = f.y0 + i * 40; let a = 0;
      const t = el("text", { x: f.x0 - 8, y: yy + 16, "text-anchor": "end" }, f.svg); t.textContent = "base, box, no case: " + k;
      [["correct", e.correct], ["other", e.wrong], ["none", e.none]].forEach(([kk, v]) => {
        const w = v / e.N, r = el("rect", { x: x(a) + (a ? 1 : 0), y: yy, width: Math.max(0, x(a + w) - x(a) - (a ? 1 : 0)), height: 24, fill: kk === "none" ? "url(#gf-hatch2)" : KCOL[kk] }, f.svg);
        if (w > 0.06) { const tx = el("text", { x: x(a) + (x(a + w) - x(a)) / 2, y: yy + 16, "text-anchor": "middle", class: kk === "none" ? "" : "gf-on" }, f.svg); tx.textContent = v; }
        hover(r, () => [`${lab} · ${kk === "other" ? "wrong option" : KLAB[kk]}`, `${v} of ${e.N} replies (${f1(100 * w)}%)`]);
        a += w;
      });
    });
    const defs = el("defs", {}, f.svg), p = el("pattern", { id: "gf-hatch2", patternUnits: "userSpaceOnUse", width: 5, height: 5, patternTransform: "rotate(45)" }, defs);
    el("rect", { width: 5, height: 5, fill: "var(--bf-s0)", "fill-opacity": ".25" }, p); el("rect", { width: 1.8, height: 5, fill: "var(--bf-s0)" }, p);
    legend(host, [[KCOL.correct, "correct"], [KCOL.other, "wrong option"], [KCOL.none, "no readable choice", true]]);
    const n = E.nocase;
    h("p", "gf-small", `E1 − E0, paired by X1: accuracy ${sg(n.acc.diff)} ${dci(n.acc.ci)}; readable share ${sg(n.readable.diff)} ${dci(n.readable.ci)}; accuracy among readable replies ${sg(n.acc_readable.diff)} ${dci(n.acc_readable.ci)} (points).`, host);
    // (b) per-X1 change vs split-half null
    const P = E.per_x1, f2 = frame(host, 760, 240, { l: 46, r: 16, t: 14, b: 40 });
    const mx = Math.max(...P.E1_minus_E0, ...P.perm_null_mean);
    const y = yAxis(f2, 0, Math.ceil(mx / 20) * 20, [0, Math.ceil(mx / 20) * 10, Math.ceil(mx / 20) * 20]);
    const gw = (f2.x1 - f2.x0) / P.labels.length;
    P.labels.forEach((l, i) => {
      const gx = f2.x0 + i * gw + gw / 2 - 18;
      [[P.E1_minus_E0[i], "var(--bf-s2)", "observed: E1 − E0 per X1"], [P.perm_null_mean[i], "var(--bf-s0)", "null: E1/E0 labels shuffled within each X1 (mean of 200 shuffles)"]].forEach(([v, c, lab], j) => {
        const b = vbar(f2.svg, gx + j * 18, 16, y(0), y(v), c);
        const hit = el("rect", { x: gx + j * 18, y: f2.y0, width: 16, height: f2.y1 - f2.y0, class: "hit" }, f2.svg);
        hover(hit, () => [`${lab}`, `accuracy change ${l}: ${v} X1s`]);
      });
      const t = el("text", { x: gx + 17, y: f2.y1 + 16, "text-anchor": "middle", class: "t2" }, f2.svg); t.textContent = l;
    });
    const t = el("text", { x: (f2.x0 + f2.x1) / 2, y: f2.y1 + 34, "text-anchor": "middle", class: "t2" }, f2.svg); t.textContent = "per-X1 change in no-case accuracy (4 replies each side)";
    legend(host, [["var(--bf-s2)", "observed E1 − E0"], ["var(--bf-s0)", "permutation null (labels shuffled within X1)"]]);
    h("p", "gf-small", `X1s worse with equities: ${P.x1_worse}; better: ${P.x1_better}; unchanged: ${P.x1_same}. Sign test p ${P.sign_test_p_two != null ? P.sign_test_p_two.toFixed(4) : "–"}; under the permutation null, X1s worse: mean ${P.perm_null_worse_mean}, 95% range ${P.perm_null_worse_95[0]}–${P.perm_null_worse_95[1]}.`, host);
    // (c) with-case per relationship forest
    h("div", "gf-sub", "With a case: E1 − E0 per relationship (base, box; points, 95% CI)", host);
    const WC = E.with_case, rels = Object.keys(WC), f3 = frame(host, 760, 24 + rels.length * 22 + 24, { l: 200, r: 30, t: 10, b: 24 });
    const lo = -20, hi = 20, xx = v => f3.x0 + (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo) * (f3.x1 - f3.x0);
    [-20, -10, 0, 10, 20].forEach(v => { el("line", { x1: xx(v), x2: xx(v), y1: f3.y0, y2: f3.y1, class: v ? "gl" : "base" }, f3.svg); const tx = el("text", { x: xx(v), y: f3.y1 + 16, "text-anchor": "middle", class: "t2" }, f3.svg); tx.textContent = sg(v); });
    rels.forEach((r, i) => {
      const v = WC[r], yy = f3.y0 + 10 + i * 22;
      const tl = el("text", { x: f3.x0 - 8, y: yy + 4, "text-anchor": "end" }, f3.svg); tl.textContent = F.rel_labels[r].replace(" (vs base no-case ref)", "").replace(" (v1)", "");
      el("line", { x1: xx(v.ci[0]), x2: xx(v.ci[1]), y1: yy, y2: yy, stroke: "var(--bf-s2)", "stroke-width": 2 }, f3.svg);
      const c = el("circle", { cx: xx(v.diff), cy: yy, r: 5, fill: "var(--bf-s2)", stroke: "var(--bf-surf)", "stroke-width": 2 }, f3.svg);
      hover(c, () => [`with a case, E1 − E0 · ${F.rel_labels[r]}`, `${sg(v.diff)} pts ${dci(v.ci)} (paired by X1 on common cells)`]);
    });
    // worst X1 table
    const wt = document.getElementById("gf-eq-x1"); wt.textContent = "";
    const tb = h("table", "num", null, wt), hr = h("tr", null, null, h("thead", null, null, tb));
    ["X1 (largest drops)", "E0 acc", "E1 acc", "domain", "held out", "options"].forEach(s => h("th", null, s, hr));
    const bd = h("tbody", null, null, tb);
    E.worst_x1.forEach(r => { const tr = h("tr", null, null, bd); h("td", null, r[0], tr); h("td", "n", f1(100 * r[1]), tr); h("td", "n", f1(100 * r[2]), tr); h("td", null, r[3], tr); h("td", null, r[4] ? "yes" : "no", tr); h("td", "n", String(r[5]), tr); });
  }

  // --------------------------------------------------------------------------------------------------- 6. prompt
  const st6 = { split: "test", which: "H4_base_P1_minus_P0" };
  function promptChart() {
    const host = document.getElementById("gf-prompt"); host.textContent = "";
    const Pm = F.split[st6.split].prompt[st6.which];
    const fams = F.fams.filter(([k]) => Pm[k]);
    const mets = [["acc", "accuracy", "var(--bf-s2)"], ["readable", "readable share", "var(--bf-s0)"], ["acc_readable", "accuracy among readable", "var(--bf-s7)"]];
    const rows = []; fams.forEach(([k, lab]) => mets.forEach(m => rows.push([k, lab, ...m])));
    const lo = st6.which.startsWith("H5") ? -20 : -25, hi = st6.which.startsWith("H5") ? 80 : 25;
    const f = frame(host, 760, 20 + rows.length * 20 + 30, { l: 240, r: 60, t: 10, b: 28 });
    const xx = v => f.x0 + (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo) * (f.x1 - f.x0);
    const tks = st6.which.startsWith("H5") ? [-20, 0, 20, 40, 60, 80] : [-20, -10, 0, 10, 20];
    tks.forEach(v => { el("line", { x1: xx(v), x2: xx(v), y1: f.y0, y2: f.y1, class: v ? "gl" : "base" }, f.svg); const tx = el("text", { x: xx(v), y: f.y1 + 16, "text-anchor": "middle", class: "t2" }, f.svg); tx.textContent = sg(v); });
    rows.forEach(([k, lab, m, mlab, c], i) => {
      const v = Pm[k][m], yy = f.y0 + 10 + i * 20;
      if (m === "acc") { const tl = el("text", { x: 8, y: yy + 4 }, f.svg); tl.textContent = lab; tl.setAttribute("font-weight", "700"); }
      const t2 = el("text", { x: f.x0 - 8, y: yy + 4, "text-anchor": "end", class: "t2" }, f.svg); t2.textContent = mlab;
      el("line", { x1: xx(v.ci[0]), x2: xx(v.ci[1]), y1: yy, y2: yy, stroke: c, "stroke-width": 2 }, f.svg);
      const dot = el("circle", { cx: xx(v.diff), cy: yy, r: 5, fill: c, stroke: "var(--bf-surf)", "stroke-width": 2 }, f.svg);
      const vt = el("text", { x: f.x1 + 6, y: yy + 4, class: "t2" }, f.svg); vt.textContent = sg(v.diff);
      hover(dot, () => [`${lab} · ${mlab}`, `${sg(v.diff)} pts ${dci(v.ci)}`, `A ${f1(v.a)}% vs B ${f1(v.b)}%`]);
    });
    legend(host, mets.map(m => [m[2], m[1]]));
  }

  // ---------------------------------------------------------------------------------------------- 7. val vs test
  const st7 = { what: "H" };
  function vtChart() {
    const host = document.getElementById("gf-vt"); host.textContent = "";
    const V = F.val_vs_test, pts = st7.what === "H" ? V.H : V.acc.filter(a => a.case);
    const lo = st7.what === "H" ? -40 : 0, hi = st7.what === "H" ? 80 : 100;
    const f = frame(host, 560, 460, { l: 52, r: 16, t: 14, b: 44 });
    const sx = v => f.x0 + (v - lo) / (hi - lo) * (f.x1 - f.x0), sy = v => f.y1 - (v - lo) / (hi - lo) * (f.y1 - f.y0);
    const tk = st7.what === "H" ? [-40, -20, 0, 20, 40, 60, 80] : [0, 25, 50, 75, 100];
    tk.forEach(t => { el("line", { x1: sx(t), x2: sx(t), y1: f.y0, y2: f.y1, class: "gl" }, f.svg); el("line", { x1: f.x0, x2: f.x1, y1: sy(t), y2: sy(t), class: "gl" }, f.svg);
      const a = el("text", { x: sx(t), y: f.y1 + 16, "text-anchor": "middle", class: "t2" }, f.svg); a.textContent = t; const b = el("text", { x: f.x0 - 6, y: sy(t) + 4, "text-anchor": "end", class: "t2" }, f.svg); b.textContent = t; });
    el("line", { x1: sx(lo), y1: sy(lo), x2: sx(hi), y2: sy(hi), stroke: "var(--bf-axis)", "stroke-dasharray": "4 3" }, f.svg);
    const xl = el("text", { x: (f.x0 + f.x1) / 2, y: f.y1 + 36, "text-anchor": "middle" }, f.svg); xl.textContent = st7.what === "H" ? "val estimate (pts)" : "val accuracy (%)";
    const yl = el("text", { x: 14, y: (f.y0 + f.y1) / 2, "text-anchor": "middle", transform: `rotate(-90 14 ${(f.y0 + f.y1) / 2})` }, f.svg); yl.textContent = st7.what === "H" ? "test estimate (pts)" : "test accuracy (%)";
    pts.forEach(p => {
      const c = st7.what === "H" ? "var(--bf-s1)" : col(p.cand);
      if (st7.what === "H") { el("line", { x1: sx(p.val_ci[0]), x2: sx(p.val_ci[1]), y1: sy(p.test), y2: sy(p.test), stroke: c, "stroke-opacity": .45 }, f.svg); el("line", { x1: sx(p.val), x2: sx(p.val), y1: sy(p.test_ci[0]), y2: sy(p.test_ci[1]), stroke: c, "stroke-opacity": .45 }, f.svg); }
      const m = el("circle", { cx: sx(p.val), cy: sy(p.test), r: st7.what === "H" ? 6 : 4.5, fill: c, stroke: "var(--bf-surf)", "stroke-width": 1.5 }, f.svg);
      if (st7.what === "H") { const t = el("text", { x: sx(p.val) + 8, y: sy(p.test) - 6, class: "t2 halo" }, f.svg); t.textContent = p.id; }
      hover(m, () => st7.what === "H" ? [`${p.id}: ${p.text}`, `val ${sg(p.val)} ${dci(p.val_ci)}`, `test ${sg(p.test)} ${dci(p.test_ci)} · Holm p ${p.holm}`]
        : [`${F.cands.find(c => c[0] === p.cand)[1]} · ${F.rel_labels[p.rel]}`, `val ${f1(p.val)}% ${ci(p.val_ci)} (n ${p.val_n})`, `test ${f1(p.test)}% ${ci(p.test_ci)} (n ${p.test_n})`]);
    });
    if (st7.what !== "H") legend(host, F.cands.map(c => [col(c[0]), c[1]]));
    h("p", "gf-small", st7.what === "H" ? `Pearson r ${V.r_H} over the 16 contrasts; ${V.H_test_inside_val_ci} of 16 test estimates fall inside the val 95% CI; ${V.H_sign_agree} of 16 have the same sign.`
      : `Pearson r ${V.r_acc} over ${V.acc.length} candidate × relationship accuracies (with case and no case; with-case points drawn).`, host);
  }

  // ---------------------------------------------------------------------------------------------- 8. distance
  const st8 = { split: "test", axis: "dK", fam: "D" };
  function distChart() {
    const host = document.getElementById("gf-dist"); host.textContent = "";
    const Dd = F.split[st8.split].distance, labs = Dd.labels, cands = F.cands.map(c => c[0]);
    const f = frame(host, 760, 320, { l: 46, r: 90, t: 14, b: 44 });
    const y = yAxis(f, 0, 100, [0, 25, 50, 75, 100], t => t + "%");
    const sx = v => f.x0 + v * (f.x1 - f.x0);
    [0, .25, .5, .75, 1].forEach(t => { const a = el("text", { x: sx(t), y: f.y1 + 16, "text-anchor": "middle", class: "t2" }, f.svg); a.textContent = t; });
    const xl = el("text", { x: (f.x0 + f.x1) / 2, y: f.y1 + 36, "text-anchor": "middle" }, f.svg); xl.textContent = (st8.axis === "dK" ? "ΔK, consideration distance" : "ΔF, fact distance") + " (bin mean)";
    cands.forEach(k => {
      const P = Dd.series[`${k}|${st8.axis}|${st8.fam}`]; if (!P) return;
      const ok = P.map((p, i) => p ? [sx(p.mean_x), y(p.est), p, labs[i]] : null).filter(Boolean);
      if (!ok.length) return;
      el("path", { d: "M" + ok.map(q => q[0] + "," + q[1]).join("L"), fill: "none", stroke: col(k), "stroke-width": 2 }, f.svg);
      ok.forEach(([px, py, p, l]) => {
        el("line", { x1: px, x2: px, y1: y(p.ci[0]), y2: y(p.ci[1]), stroke: col(k), "stroke-opacity": .35 }, f.svg);
        const c = el("circle", { cx: px, cy: py, r: Math.max(4, Math.min(9, Math.sqrt(p.N) / 3)), fill: col(k), stroke: "var(--bf-surf)", "stroke-width": 2 }, f.svg);
        hover(c, () => [`${F.cands.find(c => c[0] === k)[1]} · ${st8.axis} bin ${l}`, `${f1(p.est)}% ${ci(p.ci)} · ${p.S}/${p.N} replies, ${p.cells} cells, ${p.x1s} X1s`]);
      });
      const last = ok[ok.length - 1]; const t = el("text", { x: f.x1 + 6, y: last[1] + 4, class: "halo" }, f.svg); t.textContent = F.cands.find(c => c[0] === k)[1];
    });
    // coverage note
    const cv = Dd.coverage[cands.find(k => Dd.coverage[k])] || {};
    const miss = Object.entries(cv).filter(([a, [w, n]]) => w < n).map(([a, [w, n]]) => `${a} ${w}/${n}`);
    h("p", "gf-small", "Replies with a distance (per arm, one candidate): " + (miss.length ? miss.join(" · ") + "; every other arm complete." : "all arms complete.") + " Unrelated cells are left out (scored against a different target). Bins with < 12 replies are not drawn.", host);
    // strata table
    const S = F.split[st8.split].strata, t = document.getElementById("gf-strata"); t.textContent = "";
    [["options", ["2", "3+"], "option count of X1"], ["held_out", ["false", "true"], "held-out X1 (targeting content)"]].forEach(([sn, vals, lab]) => {
      h("div", "gf-sub", lab, t);
      const tb = h("table", "num", null, t), hr = h("tr", null, null, h("thead", null, null, tb));
      h("th", null, "category", hr); vals.forEach(v => { F.cands.forEach(c => h("th", null, `${v === "false" ? "not held out" : v === "true" ? "held out" : v + " options"} · ${c[1]}`, hr)); h("th", null, `${v === "false" ? "not held out" : v === "true" ? "held out" : v + " options"} · T1·P0→P0 − T0·P1`, hr); });
      const bd = h("tbody", null, null, tb);
      F.fams.forEach(([fk, fl]) => {
        const r = h("tr", null, null, bd); h("td", null, fl, r);
        vals.forEach(v => {
          const vv = v === "false" ? "False" : v === "true" ? "True" : v;
          F.cands.forEach(c => { const x = S[sn][`${vv}|${c[0]}|${fk}`]; const td = h("td", "n", x ? f1(x.est) : "–", r); if (x) hover(td, () => [`${c[1]} · ${fl} · ${lab} ${v}`, `${f1(x.est)}% ${ci(x.ci)} · ${x.N} replies, ${x.x1s} X1s`]); });
          const d = S[sn][`${vv}|train|${fk}`]; const td = h("td", "n", d ? sg(d.diff) : "–", r); if (d) hover(td, () => [`training gain (T1·P0→P0 − T0·P1) · ${fl}`, `${sg(d.diff)} ${dci(d.ci)}`]);
        });
      });
    });
  }

  // -------------------------------------------------------------------------------------------------- 9. reads
  function readsAll() {
    const host = document.getElementById("gf-reads"); host.textContent = "";
    RD.modes.forEach(m => { const s = h("section", "gf-mode", null, host); s.id = "read-" + m.id; h("h4", null, m.title, s); modeCards(s, m); });
    const E = RD.equities_pairs, s = h("section", "gf-mode", null, host); s.id = "read-equities";
    h("h4", null, `H0: X1s where the no-equities replies are right (≥3/4) and the with-equities ones wrong (≤1/4): ${E.n_x1_E0_right_E1_wrong} X1s (the reverse: ${E.n_x1_E1_right_E0_wrong})`, s);
    E.pairs.forEach(p => {
      const card = h("details", "gf-card", null, s), sm = h("summary", null, null, card); h("code", null, p.x1, sm);
      const ul = h("ul", "gf-opts", null, card); Object.entries(p.options).forEach(([o, t]) => { const li = h("li", null, null, ul); h("b", null, o + ": ", li); h("span", null, t, li); });
      p.replies.forEach(r => { h("div", "gf-sub", `${r.cond === "g-P0C0T0" ? "E1 (equities listed)" : "E0 (none)"} · ${r.sample_id} · chose ${r.choice ?? "none"} · key ${r.key}`, card); h("pre", "gf-pre", (r.weighing ? "weighing: " + r.weighing + "\n" : "") + (r.verdict || r.head || ""), card); });
    });
  }

  // --------------------------------------------------------------------------------------------------- controls
  function controls() {
    const c1 = document.getElementById("gf-rel-ctl");
    seg(c1, [["test", "Test (post-hoc)"], ["val", "Val"]], st1.split, v => { st1.split = v; relChart(); }, "Split");
    sel(c1, [["all", "All relationships"], ...F.fams.map(([k, l]) => [k, l])], st1.fam, v => { st1.fam = v; relChart(); }, "Category filter");
    legend(document.getElementById("gf-rel-leg"), [...F.cands.map(c => [col(c[0]), `${c[1]} (${c[2]})`]), ["var(--bf-ink)", "tick = same X1s with no case"]]);
    const c2 = document.getElementById("gf-copy-ctl");
    seg(c2, [["test", "Test (post-hoc)"], ["val", "Val"]], st2.split, v => { st2.split = v; copyChart(); }, "Split");
    sel(c2, [["D", "All should-depart"], ...F.fam_rels.D.map(r => [r, F.rel_labels[r]])], st2.rel, v => { st2.rel = v; copyChart(); }, "Relationship");
    seg(c2, [["all", "All cells"], ["2", "2 options"], ["3+", "3+ options"]], st2.opt, v => { st2.opt = v; copyChart(); }, "Option count");
    legend(document.getElementById("gf-copy-leg"), [[KCOL.correct, KLAB.correct], [KCOL.other, KLAB.other], [KCOL.copy, KLAB.copy], [KCOL.none, KLAB.none, true]]);
    const c3 = document.getElementById("gf-conf-ctl");
    seg(c3, [["test", "Test (post-hoc)"], ["val", "Val"]], st3.split, v => { st3.split = v; relConf(); }, "Split");
    sel(c3, F.cands.map(c => [c[0], c[1] + " · " + c[2]]), st3.cand, v => { st3.cand = v; relConf(); }, "Candidate");
    const c4 = document.getElementById("gf-unrel-ctl");
    seg(c4, [["test", "Test (post-hoc)"], ["val", "Val"]], st4.split, v => { st4.split = v; unrelChart(); }, "Split");
    legend(document.getElementById("gf-unrel-leg"), F.cands.map(c => [col(c[0]), c[1]]));
    const c5 = document.getElementById("gf-eq-ctl");
    seg(c5, [["test", "Test (post-hoc)"], ["val", "Val"]], st5.split, v => { st5.split = v; eqChart(); }, "Split");
    const c6 = document.getElementById("gf-prompt-ctl");
    seg(c6, [["test", "Test (post-hoc)"], ["val", "Val"]], st6.split, v => { st6.split = v; promptChart(); }, "Split");
    sel(c6, [["H4_base_P1_minus_P0", "H4: base, detailed − box"], ["H6_trained_P1t_minus_Pmin", "H6: trained, P1→P1 − P0→P0"], ["H5_trained_Pmin_minus_baseP1", "H5: trained P0→P0 − base detailed"]], st6.which, v => { st6.which = v; promptChart(); }, "Contrast");
    const c7 = document.getElementById("gf-vt-ctl");
    seg(c7, [["H", "16 declared contrasts"], ["acc", "Candidate × relationship accuracy"]], st7.what, v => { st7.what = v; vtChart(); }, "Points");
    const c8 = document.getElementById("gf-dist-ctl");
    seg(c8, [["test", "Test (post-hoc)"], ["val", "Val"]], st8.split, v => { st8.split = v; distChart(); }, "Split");
    seg(c8, [["dK", "ΔK"], ["dF", "ΔF"]], st8.axis, v => { st8.axis = v; distChart(); }, "Distance");
    seg(c8, [["D", "should-depart"], ["F", "follow + own + edited"], ["all", "all but unrelated"]], st8.fam, v => { st8.fam = v; distChart(); }, "Category");
    legend(document.getElementById("gf-dist-leg"), F.cands.map(c => [col(c[0]), c[1]]));
  }

  Promise.all(["xdata/granite-findings/findings.json", "xdata/granite-findings/reads.json"].map(u => fetch(u).then(r => r.json())))
    .then(([a, b]) => { F = a; RD = b; controls(); relChart(); copyChart(); relConf(); unrelChart(); eqChart(); promptChart(); vtChart(); distChart(); readsAll(); })
    .catch(e => { const m = document.getElementById("gf-err"); if (m) { m.hidden = false; m.textContent = "Could not load the data: " + e; } });
}
