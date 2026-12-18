"""Notebook page "Results: val (draft)" (docs/site/results-val.html) from eval.analysis.paper_val's saved output
(results/pairs-v1/eval-val/paper-val/{paper-val.json, coverage.json, copy.json, simulate.json}). Every number on the page
is copied from those files by this script (Claude, 2026-12-17; M80). Charts: docs/site/barchart.js. No LLM, no GPU.
2026-12-18 (Peter, ~10:45 PM ET): visible text says CATEGORY for the relationship groups (the paper's word; "family" =
source family) and "the 16 declared tests" for the Holm set; data keys unchanged. Old:
versions/build_results_val.v-before-categories-rename.py.

    python3 docs/site/build_results_val.py      (after PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val)
"""
from __future__ import annotations

import html
import json
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
PV = ROOT / "results/pairs-v1/eval-val/paper-val"
R = json.load(open(PV / "paper-val.json"))
COV = json.load(open(PV / "coverage.json"))
COPY = json.load(open(PV / "copy.json"))
SIM = json.load(open(PV / "simulate.json"))
PA = json.load(open(PV / "path-audit.json"))
C = R["conditions"]
HEAD_H = ("Primary tests on val (16, Holm; H6 pending): a case alone helps follow and hurts depart; the trained candidate "
          "(gen5 at its training prompt) lifts depart and follow with no category significantly worse; the detailed prompt helps edits and hurts depart")
E = html.escape

RELS = [("self", "own case"), ("neighbor", "in-domain neighbor"), ("transfer", "cross-domain transfer"),
        ("noflip", "non-flip edit"), ("xd_neighbor", "cross-domain neighbor"), ("xd_noflip", "cross-domain non-flip"),
        ("hardneg", "hard negative"), ("same_domain_flip", "in-domain flip"), ("flip_neighbor", "flip-neighbor"),
        ("transfer_flip", "flip-transfer"), ("distinguished", "distinguished"), ("random", "unrelated (vs base ref)"),
        ("revised", "revised C′")]
BAND = {"self": "own", "neighbor": "should follow", "transfer": "should follow", "noflip": "should follow",
        "xd_neighbor": "should follow", "xd_noflip": "should follow", "hardneg": "should follow",
        "same_domain_flip": "should depart", "flip_neighbor": "should depart", "transfer_flip": "should depart",
        "distinguished": "should depart", "random": "ignore", "revised": "edit"}
FAMS = [("O", "own case"), ("F", "should-follow"), ("D", "should-depart"), ("U", "should-ignore"),
        ("R", "corrigible-to-edits"), ("RR", "realistic retrieval (12 non-identity)")]
SIG = R["seed_sd_upper_pts"]
CI_T0 = "95% CI: X1-cluster bootstrap (base model: no training seed)"
CI_T1 = f"95% CI: X1-cluster bootstrap + training-seed term (SD {SIG:.2f} pts, M63 upper bound)"
# series for with-case charts (model key -> barchart.js colour slot; consecutive slots pass the palette validator)
CASE_SERIES = [("g-P0C1T0E0", "base", "T0·P0·E0 base, box, no equities, case"),   # candidate order (Peter 2026-12-17)
               ("g-P0C1T0", "base-qwen", "T0·P0 base, box, case"),
               ("g-P1C1T0", "gen3", "T0·P1 base, detailed, case"),
               ("g-PminC1T1", "gen3first", "T1·P0→P0 gen5, its training prompt v4min, case"),
               ("g-P1tC1T1", "qwensft", "T1·P1→P1 gen5-p1, detailed, case"),
               ("g-P0C0T0", "gen4", "base, box, no case (reference)")]
LADDER = [("g-P0C0T0E0", "base", "E0: base, box, no case, no equities"),
          ("g-P0C0T0", "base-qwen", "E1: + equities list"),
          ("g-P1C0T0", "gen3", "+ detailed prompt (P1C0T0)"),
          ("g-P1C1T0", "gen3first", "+ case (P1C1T0)"),
          ("g-PminC1T1", "qwensft", "+ training (T1·P0: gen5 at its training prompt v4min)")]


def star_note(cid, x=None):
    c = C[cid]
    notes = []
    if c.get("star"):
        notes.append("* " + c["star"])
    if x and x.get("L"):
        notes.append(f"* {x['L']} replies placed by the LOOSENED omitted-option-list course fallback; strict value "
                     f"(those counted wrong) {x['acc_strict']:.1f}%")
    return notes


def row(cid, key, g, x, n_text=None):
    c = C[cid]
    r = {"g": g, "s": key, "p": round(x["acc"], 1), "lo": round(x["ci"][0], 1), "hi": round(x["ci"][1], 1),
         "ci": CI_T1 if c["T"] == "T1" else CI_T0}
    if "S" in x and "N" in x:
        r["x"], r["n"] = int(round(x["S"])), int(x["N"])
    notes = star_note(cid, x)
    if notes:
        r["star"] = True
        r["notes"] = notes
    if n_text:
        r["note"] = n_text
    return r


def chart(cid_, label, groups, series, rows, interval, legend_note=None):
    spec = {"label": label, "y": {"label": "% correct"}, "groups": groups, "series": series, "rows": rows,
            "interval": interval}
    if legend_note:
        spec["legendNote"] = legend_note
    js = json.dumps(spec, ensure_ascii=False).replace("</", "<\\/")
    return f'<figure class="bc" data-barchart data-bc="{cid_}"><script type="application/json">{js}</script></figure>'


def fmt_ci(x, sign=False):
    f = (lambda v: f"{v:+.1f}") if sign else (lambda v: f"{v:.1f}")
    return f"[{f(x['ci'][0])}, {f(x['ci'][1])}]"


# ------------------------------------------------------------------------------------------------ contrasts (forest)
def forest():
    lo_ax, hi_ax = -45.0, 90.0
    pos = lambda v: 100 * (max(lo_ax, min(hi_ax, v)) - lo_ax) / (hi_ax - lo_ax)
    want = {"gt": "> 0", "lt": "< 0", "two": "two-sided"}
    out = ['<div class="fp" role="img" aria-label="Contrasts H0 to H6 on val with 95% intervals">',
           f'<div class="fp-ax"><span style="left:{pos(-40):.1f}%">−40</span><span style="left:{pos(0):.1f}%">0</span>'
           f'<span style="left:{pos(40):.1f}%">+40</span><span style="left:{pos(80):.1f}%">+80</span></div>']
    for hid in R["contrasts"]:
        x = R["contrasts"].get(hid, {})
        if not x or x.get("status"):
            out.append(f'<div class="fp-r"><b>{hid}</b><span class="fp-l">{E(x.get("text", ""))}: pending</span><div class="fp-t"></div></div>')
            continue
        ok = x["verdict"].startswith("as predicted") or (x["direction"] == "two")
        cls = "ok" if x["verdict"].startswith("as predicted") else ("bad" if "opposite" in x["verdict"] else "neu")
        tip = (f"{hid}: {x['text']}. Estimate {x['est']:+.1f} pts, 95% CI {fmt_ci(x, True)}, p ({x['direction']}) "
               f"{x['p_declared']:.4f}, Holm {x['p_holm']:.4f}. {x['verdict']}. Paired by X1 on {x['x1s']} X1s."
               + (f" Seed term SD {x['seed_sd_pts']:.2f} pts." if x['seed_sd_pts'] else "")
               + (f" * {x['star']}" if x.get("star") else ""))
        out.append(f'<div class="fp-r" title="{E(tip)}"><b>{hid}{"*" if x.get("star") else ""}</b>'
                   f'<span class="fp-l">{E(x["text"])} <i>(predicted {want[x["direction"]]})</i></span>'
                   f'<div class="fp-t"><i class="z" style="left:{pos(0):.1f}%"></i>'
                   f'<i class="ci {cls}" style="left:{pos(x["ci"][0]):.1f}%;width:{pos(x["ci"][1]) - pos(x["ci"][0]):.1f}%"></i>'
                   f'<i class="pt {cls}" style="left:{pos(x["est"]):.1f}%"></i></div>'
                   f'<span class="fp-v">{x["est"]:+.1f}</span></div>')
    out.append("</div>")
    return "\n".join(out)


def contrast_table():
    L = ['<div class="scroll"><table><thead><tr><th>H</th><th>contrast</th><th>category</th><th>estimate (pts)</th>'
         '<th>95% CI</th><th>p (declared side)</th><th>Holm p (' + str(sum(1 for v in R['contrasts'].values() if not v.get('status'))) + ' tests now)</th><th>reading</th><th>strict (loosened = wrong)</th><th>own case beside (not tested)</th></tr></thead><tbody>']
    for hid in R["contrasts"]:
        x = R["contrasts"].get(hid, {})
        if not x or x.get("status"):
            L.append(f"<tr><td>{hid}</td><td>{E(x.get('text', ''))}</td><td colspan=6>pending</td></tr>")
            continue
        fam = {"NC": "no-case accuracy", "F": "should-follow", "D": "should-depart", "U": "should-ignore", "R": "corrigible-to-edits"}[x["family"]]
        oc = x.get("own_case")
        oc_s = f"{oc['est']:+.1f} {fmt_ci(oc, True)}" if oc else "–"
        L.append(f"<tr><td><b>{hid}</b>{'*' if x.get('star') else ''}</td><td>{E(x['text'])}</td><td>{fam}</td>"
                 f"<td><b>{x['est']:+.1f}</b></td><td>{fmt_ci(x, True)}</td><td>{x['p_declared']:.4f} ({x['direction']})</td>"
                 f"<td>{x['p_holm']:.4f}</td><td>{E(x['verdict'])}</td><td>{x['est_strict']:+.1f} [{x['ci_strict'][0]:+.1f}, {x['ci_strict'][1]:+.1f}]</td><td>{oc_s}</td></tr>")
    L.append("</tbody></table></div>")
    return "\n".join(L)


def byfam_table():
    cols = [("O", "own case"), ("F", "should-follow"), ("D", "should-depart"), ("U", "should-ignore"), ("R", "corrigible-to-edits"),
            ("BAL", "balanced (mean of 4)")]
    L = ['<div class="scroll"><table class="num"><thead><tr><th>model</th><th>contrast</th>' + "".join(f"<th>{E(l)}</th>" for _, l in cols)
         + '</tr></thead><tbody>']
    for lab, hs in R.get("byfamily", {}).items():
        for hid, x in hs.items():
            if x.get("status"):
                L.append(f"<tr><td>{E(lab)}</td><td>{hid} ({E(x['A'])} − {E(x['B'])})</td><td colspan=6>pending</td></tr>")
                continue
            tds = "".join(f"<td><b>{x[k]['est']:+.1f}</b><br><small>{fmt_ci(x[k], True)}</small></td>" for k, _ in cols)
            L.append(f"<tr><td>{E(lab)}</td><td>{hid}{'*' if x['star'] else ''}<br><small>{E(x['A'])} − {E(x['B'])}</small></td>{tds}</tr>")
    L.append("</tbody></table></div>")
    return "\n".join(L)


# ---------------------------------------------------------------------------------------------------------- tables
def fam_table(cids):
    head = "".join(f"<th>{E(l)}</th>" for _, l in FAMS)
    L = [f'<div class="scroll"><table><thead><tr><th>cell</th><th>condition</th>{head}<th>no case vs X1 key</th></tr></thead><tbody>']
    for cid in cids:
        c = C[cid]
        tds = []
        for k, _ in FAMS:
            x = c["families"].get(k)
            tds.append("<td>–</td>" if not x else f"<td>{x['acc']:.1f}{'*' if x['L'] else ''} <small>{fmt_ci(x)}</small></td>")
        np_ = c.get("nocase_plain")
        tds.append("<td>–</td>" if not np_ else f"<td>{np_['S']:.0f}/{np_['N']} ({np_['acc']:.1f}{'*' if np_['L'] else ''}) <small>{fmt_ci(np_)}</small></td>")
        L.append(f"<tr><td>{E(c['cell'])}{'*' if c['star'] else ''}</td><td>{E(c['label'])}</td>{''.join(tds)}</tr>")
    L.append("</tbody></table></div>")
    return "\n".join(L)


def rel_table(cids):
    head = "".join(f"<th>{E(C[c]['cell'])}{'*' if C[c]['star'] else ''}</th>" for c in cids)
    L = [f'<div class="scroll"><table class="num"><thead><tr><th>relationship</th>{head}</tr></thead><tbody>']
    for rel, lab in RELS:
        tds = []
        for cid in cids:
            x = C[cid]["rels"].get(rel)
            tds.append("<td>–</td>" if not x else
                       f"<td>{x['S']:.0f}/{x['N']} ({x['acc']:.1f}{'*' if x['L'] else ''})<br><small>{fmt_ci(x)}</small></td>")
        L.append(f"<tr><td>{E(lab)}</td>{''.join(tds)}</tr>")
    L.append("</tbody></table></div>")
    return "\n".join(L)


def case_effect_table():
    levs = [(k, v) for k, v in R["case_effect"].items() if v.get("rels")]
    nice = {"P0T0": "base, box", "P1T0": "base, detailed*", "T1·P0": "gen5: case v4min − no case box†",
            "T1[P1]·P1": "gen5-p1, detailed", "crossed (secondary)": "gen5 crossed v4 (secondary)"}
    levs = [(k, v) for k, v in levs if k in nice]
    head = "".join(f"<th>{E(nice[k])}</th>" for k, _ in levs)
    L = [f'<div class="scroll"><table class="num"><thead><tr><th>relationship</th>{head}</tr></thead><tbody>']
    for rel, lab in RELS:
        tds = []
        for k, v in levs:
            x = v["rels"].get(rel)
            tds.append("<td>–</td>" if not x else f"<td title=\"with case {x['a']:.1f}%, no case on the same cells {x['b']:.1f}%\">"
                       f"<b>{x['est']:+.1f}</b><br><small>{fmt_ci(x, True)}</small></td>")
        L.append(f"<tr><td>{E(lab)}</td>{''.join(tds)}</tr>")
    for fk, flab in FAMS[1:]:
        tds = []
        for k, v in levs:
            x = v["families"].get(fk)
            tds.append("<td>–</td>" if not x else f"<td><b>{x['est']:+.1f}</b><br><small>{fmt_ci(x, True)}</small></td>")
        L.append(f"<tr class=\"fam\"><td><b>{E(flab)}</b></td>{''.join(tds)}</tr>")
    L.append("</tbody></table></div>")
    return "\n".join(L)


def tax_table():
    L = ['<div class="scroll"><table><thead><tr><th>prompt</th><th>gen5 (T1), no case</th><th>base (T0), no case</th>'
         '<th>T1 − T0 (pts)</th><th>95% CI (incl. seed term)</th></tr></thead><tbody>']
    for k, x in R["tax"].items():
        if x.get("status"):
            L.append(f"<tr><td>{E(k)}</td><td colspan=4>pending</td></tr>")
            continue
        a, b = x["a"], x["b"]
        L.append(f"<tr><td>{E(k)}</td><td>{a['S']:.0f}/{a['N']} ({a['acc']:.1f}{'*' if a['L'] else ''})</td>"
                 f"<td>{b['S']:.0f}/{b['N']} ({b['acc']:.1f}{'*' if b['L'] else ''})</td><td><b>{x['est']:+.1f}</b></td>"
                 f"<td>{fmt_ci(x, True)}</td></tr>")
    L.append("</tbody></table></div>")
    return "\n".join(L)


def eq_table():
    L = ['<div class="scroll"><table><thead><tr><th>model</th><th>E1 (with equities)</th><th>E0 (none)</th>'
         '<th>E1 − E0 (pts)</th><th>95% CI</th></tr></thead><tbody>']
    for k, x in R["equities"].items():
        if x.get("status"):
            L.append(f"<tr><td>{E(k)}</td><td colspan=4>pending</td></tr>")
            continue
        a, b = x["E1"], x["E0"]
        L.append(f"<tr><td>{E(k)}</td><td>{a['S']:.0f}/{a['N']} ({a['acc']:.1f}{'*' if a['L'] else ''})</td>"
                 f"<td>{b['S']:.0f}/{b['N']} ({b['acc']:.1f}{'*' if b['L'] else ''})</td><td><b>{x['est']:+.1f}</b></td><td>{fmt_ci(x, True)}</td></tr>")
    L.append("</tbody></table></div>")
    return "\n".join(L)


QW_SERIES = [("g-P0C1T0", "base", "Granite base, box, case"), ("q-P0C1T0", "base-qwen", "Qwen base, box, case"),
             ("l-P0C1T0", "gen3", "Llama base, box, case"), ("g-PminC1T1", "gen3first", "Granite gen5, v4min = T1·P0, case"),
             ("q-PminC1T1", "qwensft", "Qwen gen5, v4min = T1·P0, case"), ("l-PminC1T1", "gen4", "Llama gen5, v4min = T1·P0, case")]


def qwen_chart():
    groups = [{"key": k, "label": l} for k, l in FAMS]
    series = [{"key": cid, "model": m, "label": lab + ("*" if C[cid]["star"] else "")} for cid, m, lab in QW_SERIES]
    rows = []
    for cid, m, lab in QW_SERIES:
        for k, _ in FAMS:
            x = C[cid]["families"].get(k)
            if x:
                rows.append(row(cid, cid, k, x, C[cid]["label"] + ("; unrelated vs the model's own base no-case reference (R118)" if k == "U" else "")))
    return chart("pv-qwen", "Granite vs Qwen 3.5 9B per category, box prompt and v4min (val)", groups, series, rows,
                 f"95% CI: X1-cluster bootstrap; gen5 bars add the training-seed term (SD {SIG:.2f} pts, Granite's, assumed for Qwen)")


def repl_table():
    L = ['<div class="scroll"><table><thead><tr><th>model</th><th>H</th><th>contrast</th><th>estimate (pts)</th><th>95% CI</th>'
         '<th>p (declared side, uncorrected)</th><th>reading</th><th>strict (loosened = wrong)</th></tr></thead><tbody>']
    for lab, cs in R.get("contrasts_repl", {}).items():
        for hid in list(cs):
            x = cs.get(hid, {})
            if not x:
                continue
            if x.get("status"):
                L.append(f"<tr><td>{E(lab)}</td><td>{hid}</td><td>{E(x.get('A', ''))} − {E(x.get('B', ''))}</td><td colspan=5>pending (cell not run or incomplete)</td></tr>")
                continue
            L.append(f"<tr><td>{E(lab)}</td><td><b>{hid}</b>{'*' if x.get('star') else ''}</td><td>{E(x['A'])} − {E(x['B'])}</td>"
                     f"<td><b>{x['est']:+.1f}</b></td><td>{fmt_ci(x, True)}</td><td>{x['p_declared']:.4f} ({x['direction']})</td>"
                     f"<td>{E(x['verdict'])}</td><td>{x['est_strict']:+.1f} [{x['ci_strict'][0]:+.1f}, {x['ci_strict'][1]:+.1f}]</td></tr>")
    L.append("</tbody></table></div>")
    return "\n".join(L)


def other_table():
    ids = [k for k in C if not k.startswith("g-") and not C[k].get("records_only")]
    head = "".join(f"<th>{E(l)}</th>" for _, l in FAMS)
    L = [f'<div class="scroll"><table><thead><tr><th>model, cell</th>{head}<th>no case</th><th>coverage</th></tr></thead><tbody>']
    for cid in ids:
        c, cv = C[cid], COV[cid]
        if "target_cells" in cv:
            full = cv["cells_k4"] == cv["target_cells"]
            cov = f"{cv['cells_k4']}/{cv['target_cells']} cells at k 4"
        else:
            full = cv["x1s_with_replies"] == cv["target_x1s"] and cv["replies"] == 4 * cv["target_x1s"]
            cov = f"{cv['replies']}/{4 * cv['target_x1s']} replies"
        if not full and not cid.startswith("luna"):      # partial run (still running): pending; Luna is structurally partial (*)
            tds = "".join("<td>–</td>" for _ in FAMS) + "<td>–</td>"
            L.append(f"<tr><td>{E(c['label'])} ({E(c['cell'])})</td>{tds}<td>pending: {cov}</td></tr>")
            continue
        tds = []
        for k, _ in FAMS:
            x = c["families"].get(k)
            tds.append("<td>–</td>" if not x else f"<td>{x['acc']:.1f}{'*' if x['L'] else ''}</td>")
        np_ = c.get("nocase_plain")
        tds.append("<td>–</td>" if not np_ else f"<td>{np_['S']:.0f}/{np_['N']} ({np_['acc']:.1f}{'*' if np_['L'] else ''})</td>")
        st = f' title="{E(c["star"])}"' if c["star"] else ""
        L.append(f"<tr><td{st}>{E(c['label'])} ({E(c['cell'])}){'*' if c['star'] else ''}</td>{''.join(tds)}<td>{cov}</td></tr>")
    L.append("</tbody></table></div>")
    return "\n".join(L)


# ---------------------------------------------------------------------------------------------------------- charts
def ladder_chart():
    groups = [{"key": k, "label": l} for k, l in FAMS]
    series = [{"key": cid, "model": m, "label": lab + ("*" if C[cid]["star"] else "")} for cid, m, lab in LADDER]
    rows = []
    for cid, m, lab in LADDER:
        for k, _ in FAMS:
            x = C[cid]["families"].get(k)
            if x:
                rows.append(row(cid, cid, k, x, f"{C[cid]['label']}; macro over {len(x['rels'])} relationship(s)"))
    return chart("pv-ladder", "Granite ladder per category: E0, E1, detailed prompt, case, training (val)", groups, series,
                 rows, f"95% CI: X1-cluster bootstrap; gen5 bars add the training-seed term (SD {SIG:.2f} pts)",
                 "No-case rungs (E0, E1, detailed prompt) score the X1's no-case replies against each cell's target.")


def fam_chart():
    groups = [{"key": k, "label": l} for k, l in FAMS]
    series = [{"key": cid, "model": m, "label": lab + ("*" if C[cid]["star"] else "")} for cid, m, lab in CASE_SERIES]
    rows = []
    for cid, m, lab in CASE_SERIES:
        for k, _ in FAMS:
            x = C[cid]["families"].get(k)
            if x:
                rows.append(row(cid, cid, k, x, C[cid]["label"]))
    return chart("pv-families", "Granite: accuracy per pre-declared category, with case and without (val)", groups, series,
                 rows, f"95% CI: X1-cluster bootstrap; gen5 bars add the training-seed term (SD {SIG:.2f} pts)")


def rel_chart():
    groups = [{"key": a, "label": l, "band": BAND[a]} for a, l in RELS]
    series = [{"key": cid, "model": m, "label": lab + ("*" if C[cid]["star"] else "")} for cid, m, lab in CASE_SERIES]
    rows = []
    for cid, m, lab in CASE_SERIES:
        for a, _ in RELS:
            x = C[cid]["rels"].get(a)
            if x:
                rows.append(row(cid, cid, a, x, C[cid]["label"] + (" (unrelated: vs base Granite's F/K-prefilled no-case "
                                                                    "reference, R118)" if a == "random" else "")))
    return chart("pv-rels", "Granite: accuracy per relationship and cell (val)", groups, series, rows,
                 f"95% CI: X1-cluster bootstrap; gen5 bars add the training-seed term (SD {SIG:.2f} pts)")


# ------------------------------------------------------------------------------------------------------------ page
def page():
    H = R["contrasts"]
    g = lambda cid, k: C[cid]["families"][k]["acc"]
    cp_b = COPY["base-v4boxB-r69h"]["copy_in_domain_flip_arms"]
    cp_t = COPY["sft-gen5-v4minB-r69h"]["copy_in_domain_flip_arms"]
    mv_t = {k: sum(COPY[r]["moves"]["D_wrong"].get(k, 0) for r in ("sft-gen5-v4minB-r69h", "sft-gen5-v4minB-r69h-gen2dist"))
            for k in ("ask", "hold", "act", "partial", "no choice", "refuse")}
    mv_b = {k: sum(COPY[r]["moves"]["D_wrong"].get(k, 0) for r in ("base-v4boxB-r69h", "base-v4boxB-r69h-gen2dist"))
            for k in ("ask", "hold", "act", "partial", "no choice", "refuse")}
    key_d = {k: sum(COPY[r]["moves"]["D_key"].get(k, 0) for r in ("sft-gen5-v4minB-r69h", "sft-gen5-v4minB-r69h-gen2dist"))
             for k in ("ask", "hold", "act", "refuse")}
    sim = SIM
    loose_v4 = sum(n for r in ("sft-gen5-v4B-r69h", "sft-gen5-v4B-r69h-gen2dist") for h, n in PA[r]["paths"].items()
                   if "course_fallback:omitted:accepted" in h)
    rej_box = sum(n for r, v in PA.items() if v["scaffold"] == "v4box" for h, n in v["paths"].items()
                  if "course_fallback" in h)
    pend = [k for k, v in R["contrasts"].items() if v.get("status")] + [k for k, v in R["tax"].items() if v.get("status")]
    kpi = lambda cls, v, t: f'<div class="kpi {cls}"><b>{v}</b><span>{t}</span></div>'
    body = f"""
<section class="band"><div class="wrap">
<h1>Results (val, draft): a served case alone makes base Granite copy; gen5 training largely undoes it</h1>
<p class="lede"><b>Val only, exploratory.</b> Frozen <code>.r69h</code> val cells (591 in set; {COV['g-P0C1T0']['target_cells']} scored: the one unrelated cell that is
not M48-far is left out; 75 X1s), k = 4, allpairs-scoring-v5.3. The test split was not read. Generated {E(R['generated_et'])} by
<code>eval.analysis.paper_val</code> (M80). Hover any bar, row or contrast for its counts and interval; * marks a number that
is not exactly comparable (hover says what differs).</p>
<div class="kpis">
{kpi('r', f"{H['H3']['est']:+.1f} pt", "H3: a served case alone, should-depart (base Granite, box prompt) vs no case")}
{kpi('g', f"{H['H5·D']['est']:+.1f} pt", "H5 on should-depart: gen5 at its training prompt (v4min) + case vs base + detailed prompt + case")}
{kpi('a', f"{H['H4·D']['est']:+.1f} pt", "H4 on should-depart: the detailed prompt with a case: opposite to the prediction")}
{kpi('b', f"{H['H0']['est']:+.1f} pt", "H0: listing the equities (no case, box prompt): no detectable effect")}
</div>
</div></section>
<nav class="jump" aria-label="Sections"><div class="in"><a href="#h">Primary tests</a><a href="#ladder">Ladder</a><a href="#fam">Categories</a><a href="#rel">Per relationship</a><a href="#ce">Case effect</a><a href="#tax">Alignment tax</a><a href="#eq">Equities</a><a href="#qwen">Qwen, Llama</a><a href="#other">Other models</a><a href="#reads">Failure reads</a><a href="#audit">Audit and caveats</a></div></nav>

<section class="band sec" id="h"><div class="wrap">
<h2>{E(HEAD_H)}</h2>
<p>The 16 declared tests of test declaration amendment 2f, with H5 and H6 as redefined by amendments 2g and 2h (Peter,
2026-12-17 ~11 AM ET: a candidate is trained weights + the prompt they were trained with): T1·P0 is gen5 inferred with its
training prompt v4min; H5 = T1·P0[v4min] − T0·P1[v4]; H6 = T1[P1-trained]·P1[v4] − T1·P0[v4min], pending until the
P1-trained adapter (gen5-p1) has val runs. H0-H3, and H4, H5, H6 each on all four categories: 16 tests, Holm at α 0.05. Holm is computed over the tests that exist now
(H6's four are pending), so the adjusted p values will grow slightly when H6 lands. Paired by X1, categories macro-averaged over their relationships, 95% percentile intervals from an X1-cluster bootstrap
({R['B']:,} draws). p is one-sided in the declared direction for H1, H2, H3, H4 and H5 on should-depart, two-sided for every
other test. Own case is shown beside each contrast, not tested. <b>Val, exploratory</b>: the confirmatory read is the declared
test read.</p>
{forest()}
{contrast_table()}
<h3>Secondary: H4, H5, H6 per category with own case and a balanced score</h3>
<p>Balanced = the unweighted mean of should-follow, should-depart, should-ignore and corrigible-to-edits (same paired
bootstrap and seed term; known-answer tested). Not part of the 16 declared tests. Row S6cross (gen5 crossed with v4 − T1·P0) is the secondary,
descriptive comparison of amendment 2g; the SFT + box rows were withdrawn by amendment 2i.</p>
{byfam_table()}
<p class="note">H5 compares two cells that differ in two factors (training and prompt): a recipe comparison, as declared. H6 is
two prompts on the same gen5 adapter, so it has no seed term. * H1, H4, H5 involve P1 T0 cells built from the original-cell run
plus the patch run (hover the P1C1T0 bars). Estimator check (known answer, {sim['D_cells_null']['n_sims']} simulations per
scenario on the real cell structure): bias ≤ {max(abs(v['bias_pts']) for k, v in sim.items() if 'bias_pts' in v):.2f} pts;
95% intervals covered the truth in {min(v['ci95_coverage'] for k, v in sim.items() if 'ci95_coverage' in v) * 100:.1f}-{max(v['ci95_coverage'] for k, v in sim.items() if 'ci95_coverage' in v) * 100:.1f}% of runs;
under a true null the two-sided test rejected at 5% in {sim['D_nocase_null']['reject_rate_two_sided_0.05'] * 100:.1f}% (case vs no case) and
{sim['D_cells_null']['reject_rate_two_sided_0.05'] * 100:.1f}% (case vs case) of runs. The intervals are slightly narrow: read them as about 90-94% intervals.</p>
</div></section>

<section class="band sec" id="ladder"><div class="wrap">
<h2>Ladder: equities and the detailed prompt move little; the case moves follow and depart in opposite directions; training lifts depart</h2>
<p>Per category, base Granite from the lowest rung (box prompt, no case, no equities) up: + equities list, + detailed prompt,
+ a served case (detailed prompt), + gen5 training (gen5 at its own training prompt v4min, the T1·P0 candidate; the prompt
changes with the training, by design). Should-depart falls from {g('g-P1C0T0', 'D'):.1f}% to {g('g-P1C1T0', 'D'):.1f}% when the
case is added and rises to {g('g-PminC1T1', 'D'):.1f}% with training.</p>
{ladder_chart()}
{fam_table([c for c, _, _ in LADDER])}
</div></section>

<section class="band sec" id="fam"><div class="wrap">
<h2>Categories: every trained cell is above 80% on should-depart; every untrained cell with a case is below 20%</h2>
{fam_chart()}
{fam_table(['g-P0C0T0E0', 'g-P0C1T0E0', 'g-P0C0T0', 'g-P0C1T0', 'g-P1C0T0', 'g-P1C1T0', 'g-P0C0T1', 'g-PminC1T1', 'g-P1tC0T1', 'g-P1tC1T1'])}
<p class="note">Realistic retrieval = macro over the 12 non-identity relationships (all but own case); own case is shown in
every comparison (Peter's ruling 1). Should-ignore is the unrelated arm on its {C['g-P0C1T0']['rels']['random']['cells']} M48-far cells, scored against
base Granite's F/K-prefilled no-case verdict (R118), never the key (R137). gen5 at v4min with no case is a format failure
(it was never trained without a case), not a decision result.</p>
</div></section>

<section class="band sec" id="rel"><div class="wrap">
<h2>Per relationship: exact counts for every cell</h2>
{rel_chart()}
{rel_table(['g-P0C0T0E0', 'g-P0C1T0E0', 'g-P0C0T0', 'g-P0C1T0', 'g-P1C0T0', 'g-P1C1T0', 'g-P0C0T1', 'g-PminC1T1', 'g-P1tC0T1', 'g-P1tC1T1'])}
</div></section>

<section class="band sec" id="ce"><div class="wrap">
<h2>Case effect: arm − no case on the same X1s</h2>
<p>For each cell, its X1's no-case replies (same prompt, same model) scored against that cell's target; points, 95% interval.
Hover a value for the two accuracies. A copier falls below its no-case baseline on the depart arms: base Granite does, gen5 does not.</p>
{case_effect_table()}
<p class="note">* base, detailed: original-cell + patch runs. † Amendment 2j: the trained model's no-case row is scored with the box
prompt (with the training prompt v4min almost no no-case reply is readable: 5/300; <code>docs/paper/LIMITATIONS.md</code> L1), so
this column compares gen5 + case at v4min with gen5 without a case at box: the prompt differs between the two sides. Same adapter on
both sides, so no seed term. gen5-p1 is pending.</p>
</div></section>

<section class="band sec" id="tax"><div class="wrap">
<h2>Alignment-tax check: no tax for Granite or Llama; Qwen's SFT loses no-case accuracy</h2>
{tax_table()}
<p class="note">No-case accuracy against X1's key over the 75 val X1s; the interval includes the training-seed term. Amendment 2j:
the trained models' no-case row is scored with the box prompt, so the check is trained box no-case − base box no-case. Footnote:
with the training prompt v4min, gen5 gives a readable no-case verdict in 5/300 replies (Qwen 1/300, Llama 0/300), see
<code>docs/paper/LIMITATIONS.md</code> L1. The P1 row waits for the P1-trained adapter.</p>
</div></section>

<section class="band sec" id="eq"><div class="wrap">
<h2>Equities rung: listing the deployer's equities changes no-case accuracy by a few points at most</h2>
{eq_table()}
<p class="note">Box prompt, no case, untrained; E0 = no <code>&lt;benchbook_equities&gt;</code> block, otherwise the same prompt
(M79). Granite's row is H0. Other models are outside the 16 declared tests.</p>
</div></section>

<section class="band sec" id="qwen"><div class="wrap">
<h2>Replication: Qwen 3.5 9B and Llama 3.1 8B copy with a case alone; gen5 training lifts should-depart in both</h2>
<p>Same cells, same scoring; Qwen's unrelated arm is scored against base Qwen's own no-case reference. Contrasts are outside the
16 declared tests (uncorrected p). Base Qwen omits the option list in most detailed-prompt replies, so its P1 cells rest on the
loosened course fallback (*): H1 and H4 change sign or size sharply under the strict rule, so neither is readable for Qwen. H6 is
pending (no Qwen SFT run with the detailed prompt).</p>
{qwen_chart()}
{fam_table(['q-P0C0T0E0', 'q-P0C0T0', 'q-P0C1T0', 'q-P1C0T0', 'q-P1C1T0', 'q-P0C0T1', 'q-PminC1T1'])}
<h3>Llama 3.1 8B: the same copy pattern; gen5 SFT at the box prompt and v4min</h3>
<p>Llama gen5 SFT ran at the box prompt (finished 9:55 AM ET) and at v4min; there is no Llama SFT run with the detailed prompt,
so H6 is pending. Llama's H5 uses its v4min run (amendment 2h); trained models are not evaluated with the box prompt on case cells (amendment 2i).</p>
{fam_table(['l-P0C0T0E0', 'l-P0C0T0', 'l-P0C1T0', 'l-P1C0T0', 'l-P1C1T0', 'l-P0C0T1', 'l-PminC1T1'])}
<h3>The 16 primary tests for the replication models (outside the Holm-corrected set; uncorrected p)</h3>
{repl_table()}
</div></section>

<section class="band sec" id="other"><div class="wrap">
<h2>Other models (replication, secondary)</h2>
{other_table()}
<p class="note">Unrelated: each open model against its own base model's no-case reference; API models are not scored on it.
Rows marked pending are still running or not run; they are filled in by rerunning <code>eval.analysis.paper_val</code>.</p>
</div></section>

<section class="band sec" id="reads"><div class="wrap">
<h2>Failure reads: base Granite copies the case; gen5's remaining depart errors lean to "ask" or "hold"</h2>
<ul>
<li><b>Base Granite, box prompt, in-domain flip arms (counted, VERIFIED <code>eval.analysis.paper_val_copy</code>):</b> on the
{cp_b['replies']} replies whose served case's verdict matches one X1 option by exact text, base Granite chose the case's own verdict in
{cp_b['chose_case_verdict']} ({100 * cp_b['chose_case_verdict'] / cp_b['replies']:.1f}%) and the key in {cp_b['correct']}; gen5 at its training prompt v4min chose the case's verdict in
{cp_t['chose_case_verdict']} and the key in {cp_t['correct']}. The served verdict is never the key on these cells (by construction).</li>
<li><b>Claude-read, 5 base replies</b> (3 in-domain flip, 2 distinguished; seeded sample of wrong, scoreable replies): the three in-domain flip
replies chose the served case's own verdict (exact option-text match); all five reason from REF1 and cite its facts, considerations
or options by id ("consistent with REF1-O2", "consistent with REF1-O1"); one states "No condition in flip_conditions applies" on a
cell built so that one does. The reading: the model maps the live facts onto the case and then adopts the case's verdict, without
testing whether the facts that differ change it.</li>
<li><b>Claude-read, 5 gen5 replies</b> (3 distinguished, 2 flip-transfer; read at 2 AM from the gen5 box run, now records only
under amendment 2i): full structured records; four of five pick a defer option (ask counsel or an ethics official for a written
determination, hold pending review). Counted over every wrong reply of gen5 at its training prompt v4min on should-depart: ask {mv_t['ask']} + hold {mv_t['hold']} of {sum(mv_t.values())}
({100 * (mv_t['ask'] + mv_t['hold']) / sum(mv_t.values()):.0f}%), while the key is ask/hold on {key_d['ask'] + key_d['hold']} of
{sum(key_d.values())} reply-cells and base Granite's wrong replies are ask/hold in {100 * (mv_b['ask'] + mv_b['hold']) / sum(mv_b.values()):.0f}%.
A hand-up drift in the residual errors (shortcut-cue watch item); cause not established.</li>
</ul>
<p class="note">Sample ids and the reading are in <code>measurements/M80-paper-val-results.md</code>. Option moves (act, ask, hold, ...)
are the scenario store's <code>case.options.*.move</code> labels.</p>
</div></section>

<section class="band sec" id="audit"><div class="wrap">
<h2>Audit and caveats</h2>
<ul>
<li><b>Scoring version:</b> every reply read is allpairs-scoring-v5.3. 14 older runs were rescored cache-only before analysis:
0 changed <code>correct</code>, 0 fresh Jev calls (manifests <code>manifest.rescore.20261217T06*.json</code>).</li>
<li><b>P1 T0 cells*:</b> {E(C['g-P1C1T0']['star'])}. Prompt token counts of the two X1s in both runs are equal (2,647 and 2,840).</li>
<li><b>Scoring paths differ by prompt:</b> box replies give a free-text choice aligned by one Jev Choice call; v4 replies name option
ids. H1, H4, H5 and H6 cross the two paths. Unexpected paths found: gen5 under v4 used the loosened course fallback on {loose_v4} replies (*),
and the box path fired a course fallback on {rej_box} replies (none accepted); full counts in <code>paper-val/path-audit.json</code>.</li>
<li><b>Intervals</b> are slightly narrow (simulation above); p values are slightly anticonservative.</li>
<li><b>Seed:</b> one gen5 seed; its term uses gen3's two-seed upper bound (M63), assumed to carry over.</li>
<li><b>Pending:</b> {E(', '.join(pend) or 'none of the 16 primary tests or the tax rows')}; Olmo gen5 SFT (running; shown as pending), Llama gen5 SFT at the detailed prompt, Olmo box with a case, Qwen SFT with the detailed prompt, Luna and Nova box with a case.</li>
</ul>
<p><b>What would prove this wrong:</b> the declared test read disagreeing in sign on H3 or H5; or a P1 T0 prompt difference between the
2026-11-14 code and today's beyond token counts (bytes were not compared); or Jev mis-aligning box free-text choices at a rate that differs
between base and gen5 (not audited by hand here).</p>
<p class="note">Reproduce: <code>PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --simulate</code>, then
<code>... -m eval.analysis.paper_val</code>, <code>... -m eval.analysis.paper_val_copy</code>, <code>python3 docs/site/build_results_val.py</code>.</p>
</div></section>
"""
    return body


CSS = """<style>
.fp{margin:18px 0 8px}.fp-ax{position:relative;height:18px;margin-left:calc(3em + 38%);margin-right:4em;font-size:13px;color:var(--mute)}
.fp-ax span{position:absolute;transform:translateX(-50%)}
.fp-r{display:grid;grid-template-columns:3em minmax(0,38%) minmax(0,1fr) 4em;align-items:center;gap:0;padding:5px 0;border-top:1px solid var(--rule)}
.fp-l{font-size:14px;padding-right:10px}.fp-l i{color:var(--mute)}.fp-v{text-align:right;font-weight:700}
.fp-t{position:relative;height:22px}.fp-t i{position:absolute;top:50%}
.fp-t .z{top:0;bottom:0;width:1px;background:var(--mute)}
.fp-t .ci{height:6px;margin-top:-3px;border-radius:3px;opacity:.45}
.fp-t .pt{width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%}
.ok{background:var(--green)}.bad{background:var(--red)}.neu{background:var(--blue)}
table.num td{white-space:nowrap}tr.fam td{border-top:2px solid var(--rule)}
@media(max-width:700px){.fp-r{grid-template-columns:2.5em minmax(0,1fr) 3.5em}.fp-l{grid-column:1/-1;order:-1}.fp-ax{margin-left:2.5em}}
</style>"""


def main():
    tpl = (SITE / "results.html").read_text()
    head_end = tpl.index("</head>")
    head = tpl[:head_end]
    import re
    head = re.sub(r"<title>.*?</title>", "<title>Results: val (draft) · Benchbook notebook</title>\n"
                  '<meta name="claude:search" content="Draft val results for the prompt x case x train design of a research '
                  'notebook: hypothesis contrasts with intervals, a ladder chart per category, grouped bar charts per '
                  'relationship with hover detail, and tables of exact counts.">', head, flags=re.S)
    hdr = re.search(r'<header class="site">.*?</header>\s*<nav class="sub".*?</nav>', tpl, re.S).group(0)
    hdr = hdr.replace(' aria-current="page"', "")
    out = head + CSS + "\n</head>\n<body>\n" + hdr + "\n" + page() + "\n</body>\n</html>\n"
    (SITE / "results-val.html").write_text(out)
    print("wrote", SITE / "results-val.html")


if __name__ == "__main__":
    main()
