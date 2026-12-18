/* Results pack page (docs/site/results-pack.html; Claude subagent, 2026-12-18). Reads xdata/results-pack/results-pack.json
   and reads.json, written by code/eval/analysis/results_pack*.py. TEST numbers built from replies are post-hoc exploratory;
   the replication table is copied from the declared analyses. Olmo is VAL only. Dependency-free; text via textContent. */
{
  const NS = "http://www.w3.org/2000/svg";
  const el = (t, a, p) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
  const h = (t, c, x, p) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const f1 = v => (v == null || !isFinite(v)) ? "–" : (Math.round(v * 10) / 10).toFixed(1);
  const sg = v => v == null ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + f1(Math.abs(v));
  const ci = c => c ? `[${f1(c[0])}, ${f1(c[1])}]` : "";
  const dci = c => c ? `[${sg(c[0])}, ${sg(c[1])}]` : "";
  const ML = { granite: "Granite 4.2 8B", qwen: "Qwen 3.5 9B", llama: "Llama 3.1 8B", olmo: "Olmo 3 7B" };
  const CATS = [["O", "Own case"], ["F", "Should follow"], ["D", "Should depart"], ["U", "Should ignore"], ["R", "Corrigible to edits"], ["BAL", "Balanced (F, D, U, R)"]];
  const SLOTS = [["BASE", "Baseline (untrained, no case)", "#a3a3a3"], ["T0P0E0", "T0·P0·E0 untrained, short, no equities", "#b6d2f2"],
    ["T0P0", "T0·P0 untrained, short prompt", "#5b9be6"], ["T0P1", "T0·P1 untrained, detailed prompt", "#1d4f91"],
    ["T1P0", "T1·P0→P0 trained, short prompt", "#f6a25a"], ["T1P1", "T1·P1→P1 trained, detailed prompt", "#c4520c"]];
  const KCOL = { correct: "#2e8b57", other: "#f2a600", copy: "#d1495b", none: "#b5b5b5" };
  const KLAB = { correct: "correct", copy: "kept the served case's verdict (copy)", other: "another wrong option", none: "no readable choice" };
  let P = null, RD = null;

  const tip = h("div", "bf-tip", null, document.body);
  function moveTip(ev) { const r = tip.getBoundingClientRect(), pad = 14; let x = ev.clientX + pad, y = ev.clientY + pad;
    if (x + r.width > innerWidth - 8) x = ev.clientX - r.width - pad; if (y + r.height > innerHeight - 8) y = Math.max(8, ev.clientY - r.height - pad);
    tip.style.left = x + "px"; tip.style.top = y + "px"; }
  function hover(node, lines) {
    node.addEventListener("pointerenter", ev => { tip.textContent = ""; lines().forEach((l, i) => h(i ? "div" : "b", i ? "m" : null, l, tip)); tip.style.display = "block"; moveTip(ev); });
    node.addEventListener("pointermove", moveTip); node.addEventListener("pointerleave", () => { tip.style.display = "none"; });
  }
  function seg(host, opts, cur, on, label) {
    const s = h("span", "bf-seg", null, host); s.setAttribute("aria-label", label);
    opts.forEach(([v, t]) => { const b = h("button", null, t, s); b.type = "button"; b.setAttribute("aria-pressed", v === cur);
      b.onclick = () => { s.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b)); on(v); }; });
  }
  const blocks = () => { const out = []; for (const m of ["granite", "qwen", "llama", "olmo"]) for (const s of ["test", "val"]) { const R = P.models[m] && P.models[m][s]; if (R && R.acc) out.push([`${m}|${s}`, `${ML[m]} · ${s}`]); } return out; };
  const R_ = key => { const [m, s] = key.split("|"); return P.models[m][s]; };

  // ------------------------------------------------------------------------------------------------ replication
  function replication() {
    const host = document.getElementById("rp-rep"); if (!host) return;
    const t = h("table", "rp-t", null, host);
    const hr = h("tr", null, null, h("thead", null, null, t));
    ["test", "contrast", "Granite test (Holm p)", "Qwen test (p)", "Qwen verdict", "Llama test (p)", "Llama verdict", "val: G / Q / L / O"].forEach(x => h("th", null, x, hr));
    const tb = h("tbody", null, null, t);
    const vc = v => v.startsWith("replicates") ? "v-ok" : v.startsWith("reversed") ? "v-bad" : v.startsWith("does not") ? "v-warn" : v.startsWith("agrees") ? "v-null" : v.includes("only") ? "v-warn" : "v-na";
    for (const r of P.replication.rows) {
      const tr = h("tr", null, null, tb);
      h("td", null, r.id, tr); h("td", "rp-small", r.text, tr);
      const g = r.granite; const gc = h("td", g.p_holm < 0.05 ? "v-sig" : null, `${sg(g.est)} ${dci(g.ci)} (${g.p_holm.toFixed(4)})`, tr);
      hover(gc, () => [`Granite ${r.id}`, `estimate ${sg(g.est)} pts, 95% CI ${dci(g.ci)}`, `p (declared side, ${r.direction}) ${g.p.toFixed(4)}; Holm ${g.p_holm.toFixed(4)}`, `strict (loosened = wrong) ${sg(g.est_strict)} ${dci(g.ci_strict)}`, `${g.A} − ${g.B}; X1s ${g.x1s}`]);
      for (const m of ["qwen", "llama"]) {
        const q = r[m];
        const c = h("td", q && q.p < 0.05 ? "v-sig" : null, q ? `${sg(q.est)} ${dci(q.ci)} (${q.p.toFixed(4)})` : "–", tr);
        if (q) hover(c, () => [`${ML[m]} ${r.id}`, `estimate ${sg(q.est)}, CI ${dci(q.ci)}, p uncorrected ${q.p.toFixed(4)}`, `strict (loosened = wrong) ${sg(q.est_strict)} ${dci(q.ci_strict)}`, q.star ? `note: ${q.star}` : "", `${q.A} − ${q.B}; X1s ${q.x1s}`]);
        h("td", vc(r[m + "_verdict"]), r[m + "_verdict"], tr);
      }
      h("td", "rp-small", ["granite", "qwen", "llama", "olmo"].map(m => r.val[m] ? sg(r.val[m].est) : "–").join(" / "), tr);
    }
  }

  // ------------------------------------------------------------------------------------------------ accuracy bars
  let accKey = null;
  function accuracy() {
    const ctl = document.getElementById("rp-acc-ctl"), host = document.getElementById("rp-acc"), drill = document.getElementById("rp-acc-drill");
    if (!host) return;
    const bl = blocks(); accKey = accKey || bl[0][0];
    seg(ctl, bl, accKey, v => { accKey = v; draw(); }, "model and split");
    const leg = document.getElementById("rp-acc-leg");
    SLOTS.forEach(([k, lab, c]) => { const s = h("span", "rp-leg", null, leg); const sw = h("i", null, null, s); sw.style.background = c; h("span", null, lab, s); });
    const s2 = h("span", "rp-leg", null, leg); const sw2 = h("i", "dash", null, s2); h("span", null, "chance", s2);
    function draw() {
      host.textContent = ""; drill.textContent = "";
      const R = R_(accKey), A = R.acc, W = 980, H = 300, L = 40, B = 40, T = 10;
      const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, class: "rp-svg", role: "img", "aria-label": "accuracy per category" }, host);
      const gw = (W - L - 10) / CATS.length, bw = gw * 0.8 / SLOTS.length;
      const y = v => T + (H - T - B) * (1 - v / 100);
      [0, 25, 50, 75, 100].forEach(v => { el("line", { x1: L, x2: W - 10, y1: y(v), y2: y(v), class: "grid" }, svg); const tx = el("text", { x: L - 6, y: y(v) + 4, "text-anchor": "end", class: "t2" }, svg); tx.textContent = v; });
      CATS.forEach(([c, lab], gi) => {
        const x0 = L + gi * gw + gw * 0.1;
        const tx = el("text", { x: L + gi * gw + gw / 2, y: H - B + 16, "text-anchor": "middle" }, svg); tx.textContent = lab;
        SLOTS.forEach(([k, , col], si) => {
          const src = k === "BASE" ? A.baseline : A.cands[k];
          const v = src && src.fams && src.fams[c];
          const x = x0 + si * bw;
          if (!v) { const t2 = el("text", { x: x + bw / 2, y: y(0) - 3, "text-anchor": "middle", class: "t2" }, svg); t2.textContent = "–"; return; }
          el("rect", { x: x + 1, y: y(v.est), width: bw - 2, height: y(0) - y(v.est), fill: col, rx: 2 }, svg);
          el("line", { x1: x + bw / 2, x2: x + bw / 2, y1: y(v.ci[0]), y2: y(v.ci[1]), class: "wh" }, svg);
          const hit = el("rect", { x, y: T, width: bw, height: H - T - B, class: "hit" }, svg);
          hover(hit, () => [`${SLOTS[si][1]} · ${lab}`, `${f1(v.est)}% ${ci(v.ci)}`, v.N ? `${v.S}/${v.N} replies over ${v.cells} cells, ${v.x1s} live scenarios` : "", k === "BASE" ? `${A.baseline.cond}: ${A.baseline.label}` : `${src.case_cond} (no case: ${src.nocase_cond})`, (src.nc_fams && src.nc_fams[c]) ? `same candidate with no case: ${f1(src.nc_fams[c].est)}%` : "", "click for every relationship"]);
          hit.addEventListener("click", () => relTable(drill, R, k));
        });
        const ch = A.chance.fams[c];
        if (ch != null) el("line", { x1: x0 - 2, x2: x0 + SLOTS.length * bw + 2, y1: y(ch), y2: y(ch), class: "chance" }, svg);
      });
    }
    draw();
  }
  function relTable(host, R, k) {
    host.textContent = "";
    const A = R.acc, src = k === "BASE" ? A.baseline : A.cands[k];
    const box = h("div", "gf-drill", null, host);
    h("b", null, `${k === "BASE" ? "Baseline" : src.code}: per relationship (accuracy % [95% CI], replies)`, box);
    const t = h("table", "rp-t", null, box); const hr = h("tr", null, null, h("thead", null, null, t));
    ["relationship", "accuracy", "no case, same cells", "chance", "options per cell", "kinds (correct / copy / other / none)", "wrong examples (sample id: choice → key, label)"].forEach(x => h("th", null, x, hr));
    const tb = h("tbody", null, null, t);
    for (const [r, lab] of Object.entries(P.rel_labels)) {
      const v = src.rels[r]; if (!v) continue;
      const tr = h("tr", null, null, tb);
      h("td", null, lab, tr); h("td", null, `${f1(v.est)} ${ci(v.ci)} · ${v.S}/${v.N}`, tr);
      h("td", null, src.nc_rels && src.nc_rels[r] ? f1(src.nc_rels[r].est) : "–", tr);
      h("td", null, f1(A.chance.rels[r]), tr);
      h("td", "rp-small", JSON.stringify(A.chance.n_options[r] || {}), tr);
      h("td", "rp-small", v.kinds ? ["correct", "copy", "other", "none"].map(x => v.kinds[x] || 0).join(" / ") : "", tr);
      const td = h("td", "rp-small", null, tr);
      (v.ex_wrong || []).slice(0, 3).forEach(([sid, ch, tg, lb]) => { h("code", null, `${sid}: ${ch} → ${tg}, ${lb}`, td); h("br", null, null, td); });
    }
  }

  // ------------------------------------------------------------------------------------------------ copying
  let cpScope = "all";
  function copying() {
    const host = document.getElementById("rp-copy"), ctl = document.getElementById("rp-copy-ctl"); if (!host) return;
    seg(ctl, [["all", "all should-depart cells"], ["2", "2-option cells"], ["3+", "3+ option cells"]], cpScope, v => { cpScope = v; draw(); }, "option count");
    const leg = document.getElementById("rp-copy-leg");
    Object.entries(KLAB).forEach(([k, l]) => { const s = h("span", "rp-leg", null, leg); const sw = h("i", null, null, s); sw.style.background = KCOL[k]; h("span", null, l, s); });
    function draw() {
      host.textContent = "";
      for (const [key, lab] of blocks()) {
        const R = R_(key); const C = R.copying;
        h("div", "gf-sub", lab, host);
        for (const [ck, code] of R.cands.map(c => [c[0], c[1]])) {
          const e = C[ck] && C[ck][`${cpScope}|D`]; if (!e) continue;
          const row = h("div", "rp-row", null, host);
          h("span", "rp-rl", code, row);
          const bar = h("div", "gf-stack", null, row);
          for (const k of ["correct", "copy", "other", "none"]) {
            const v = e[k]; if (!v || v.est <= 0) continue;
            const s = h("span", null, null, bar); s.style.width = v.est + "%"; s.style.background = KCOL[k];
            hover(s, () => [`${code} · ${KLAB[k]}`, `${f1(v.est)}% ${ci(v.ci)} of should-depart replies (${cpScope})`, `${v.S} of ${v.N} replies, ${v.cells} cells`]);
          }
          const d3 = C[ck].dest3, cg = C[ck].copy_given_readable;
          h("span", "rp-small", ` copy ${f1(e.copy ? e.copy.est : null)}%` + (cg ? `; among readable ${f1(cg.est)}%` : "") +
            (cpScope !== "2" && d3 && d3.acc_noncopy ? ` · 3+ options, non-copy picks hit the key ${f1(d3.acc_noncopy.est)}% (chance ${f1(d3.chance_pct)}%)` : ""), row);
        }
      }
    }
    draw();
  }

  // ------------------------------------------------------------------------------------------------ parse
  function parse() {
    const host = document.getElementById("rp-parse"); if (!host) return;
    const t = h("table", "rp-t", null, host); const hr = h("tr", null, null, h("thead", null, null, t));
    ["model · split", "condition", "replies", "direct %", "verdict from reasoning %", "fallback, unparsed list %", "fallback, omitted list (loosened) %", "no readable choice %", "accuracy (counted / strict)", "stopped at length"].forEach(x => h("th", null, x, hr));
    const tb = h("tbody", null, null, t);
    for (const [key, lab] of blocks()) {
      const Pp = R_(key).parse.paths;
      for (const [cid, v] of Object.entries(Pp)) {
        const tr = h("tr", null, null, tb); const pc = x => f1(100 * v[x] / v.n);
        h("td", null, lab, tr); h("td", null, cid, tr); h("td", null, v.n, tr);
        ["direct", "reasoning_block", "fallback_unparsed", "fallback_omitted", "none"].forEach(x => h("td", (x === "fallback_omitted" && v[x] / v.n > 0.1) || (x === "none" && v[x] / v.n > 0.15) ? "v-warn" : null, pc(x), tr));
        h("td", null, `${f1(v.acc)} / ${f1(v.acc_strict)}`, tr); h("td", null, v.length_stop, tr);
      }
    }
    const d = document.getElementById("rp-decomp"); if (!d) return;
    const t2 = h("table", "rp-t", null, d); const hr2 = h("tr", null, null, h("thead", null, null, t2));
    ["model · split", "contrast", "category", "accuracy diff", "readable-share diff", "accuracy among readable, diff"].forEach(x => h("th", null, x, hr2));
    const tb2 = h("tbody", null, null, t2);
    for (const [key, lab] of blocks()) {
      const D = R_(key).parse.decomp;
      for (const [hid, rows] of Object.entries(D)) for (const [fk, v] of Object.entries(rows)) {
        if (fk === "_pair") continue;
        const tr = h("tr", null, null, tb2);
        h("td", null, lab, tr); h("td", null, `${hid} (${(rows._pair || v._pair || []).join(" − ")})`, tr); h("td", null, fk, tr);
        for (const x of ["acc", "readable", "acc_readable"]) { const z = v[x]; h("td", z && (z.ci[0] > 0 || z.ci[1] < 0) ? "v-sig" : null, z ? `${sg(z.diff)} ${dci(z.ci)}` : "–", tr); }
      }
    }
  }

  // ------------------------------------------------------------------------------------------------ relations
  let relKey = null, relCand = "T1P0";
  function relations() {
    const host = document.getElementById("rp-rel"), ctl = document.getElementById("rp-rel-ctl"); if (!host) return;
    relKey = blocks()[0][0];
    seg(ctl, blocks(), relKey, v => { relKey = v; draw(); }, "model");
    seg(ctl, [["T0P1", "T0·P1"], ["T1P0", "T1·P0→P0"], ["T1P1", "T1·P1→P1"]], relCand, v => { relCand = v; draw(); }, "candidate");
    function draw() {
      host.textContent = "";
      const X = R_(relKey).relations[relCand];
      if (!X) { h("p", null, "This candidate has no run here (the short prompt asks for no relation label, so T0·P0 is not shown).", host); return; }
      const t = h("table", "rp-t", null, host); const hr = h("tr", null, null, h("thead", null, null, t));
      ["cell relationship", "expected label", "n", "follows", "flips", "distinguished", "not_governed", "none / other"].forEach(x => h("th", null, x, hr));
      const tb = h("tbody", null, null, t);
      for (const [r, v] of Object.entries(X.conf)) {
        const tr = h("tr", null, null, tb); h("td", null, P.rel_labels[r], tr); h("td", null, v.expect, tr); h("td", null, v.n, tr);
        for (const l of P.labels) { const n = v.said[l] || 0; const c = h("td", l === v.expect ? "v-ok" : (n / v.n > 0.2 ? "v-warn" : null), `${n} (${f1(100 * n / v.n)}%)`, tr);
          hover(c, () => [`${P.rel_labels[r]} · said ${l}`, `${n} of ${v.n} replies`, `choice accuracy when saying ${l}: ${f1(v.acc_by_label[l])}%`]); }
      }
      const via = X.via;
      h("p", "rp-small", `Flips cells labelled flips: via names the fired condition in ${via.via_match}/${via.via_scored}. Distinguished cells: choice right ${f1(X.dist_choice && X.dist_choice.est)}%; choice right AND label distinguished ${f1(X.dist_strict && X.dist_strict.est)}% ${ci(X.dist_strict && X.dist_strict.ci)}; ${X.dist_correct_but_flips} right-choice replies say flips. Departure labels on follow / own / revised cells: ${X.false_depart.n} of ${X.false_depart.of}.`, host);
    }
    draw();
  }

  // ------------------------------------------------------------------------------------------------ robustness
  function robust() {
    const host = document.getElementById("rp-rob"); if (!host) return;
    const t = h("table", "rp-t", null, host); const hr = h("tr", null, null, h("thead", null, null, t));
    ["model · split", "candidate", "stratum", "category", "A", "B", "A − B [95% CI]", "replies A / B"].forEach(x => h("th", null, x, hr));
    const tb = h("tbody", null, null, t);
    const SN = { held_out: "held-out flag: military-operational domain + targeting content (A) vs rest (B)", milop: "military-operational domain (A) vs other domains (B)", options: "3+ options (A) vs 2 (B)", cross: "cross-domain (A) vs in-domain relationships (B)" };
    for (const [key, lab] of blocks()) {
      const Rb = R_(key).robust;
      for (const sn of ["milop", "held_out", "options", "cross"]) for (const [k, v] of Object.entries(Rb[sn] || {})) {
        if (!v) continue; const [cand, fk] = k.split("|");
        const tr = h("tr", null, null, tb);
        [lab, cand, SN[sn], fk, f1(v.a), f1(v.b)].forEach(x => h("td", null, x, tr));
        h("td", (v.ci[0] > 0 || v.ci[1] < 0) ? "v-sig" : null, `${sg(v.diff)} ${dci(v.ci)}`, tr);
        h("td", null, v.n_a != null ? `${v.n_a} / ${v.n_b}` : "", tr);
      }
    }
  }

  // ------------------------------------------------------------------------------------------------ reads
  function reads() {
    const host = document.getElementById("rp-reads"); if (!host || !RD) return;
    for (const [m, M] of Object.entries(RD.models)) {
      h("h3", null, `${ML[m]} (${M.split})`, host);
      for (const md of M.modes) {
        const d = h("details", "gf-card", null, host);
        h("summary", null, `${md.title} — ${md.matching} of ${md.of} replies (${md.cond})`, d);
        for (const it of md.items) {
          const c = h("div", "gf-mode", null, d);
          h("code", null, it.sample_id, c);
          h("div", "rp-small", `relationship ${it.arm} · options ${it.n_options} · key ${it.key} · served verdict mapped ${it.copy_tgt || "–"} · chose ${it.choice || "none"} · label ${it.label || "–"} · parse ${it.parse}`, c);
          const ul = h("ul", "gf-opts", null, c); Object.entries(it.options).forEach(([k, v]) => h("li", null, `${k}: ${v}`, ul));
          if (it.would_change && it.would_change.length) h("div", "rp-small", "served case would_change: " + it.would_change.map(w => `${w[0]} (then ${w[2]}): ${w[1]}`).join(" | "), c);
          for (const f of ["applicability", "weighing", "verdict", "head"]) if (it[f]) { h("div", "gf-sub", f, c); h("pre", "gf-pre", it[f], c); }
        }
      }
    }
  }

  Promise.all([fetch("xdata/results-pack/results-pack.json").then(r => r.json()), fetch("xdata/results-pack/reads.json").then(r => r.json()).catch(() => null)])
    .then(([p, rd]) => { P = p; RD = rd; replication(); accuracy(); copying(); parse(); relations(); robust(); reads(); })
    .catch(e => { const m = document.getElementById("rp-err"); if (m) m.textContent = "Could not load the data: " + e; });
}
