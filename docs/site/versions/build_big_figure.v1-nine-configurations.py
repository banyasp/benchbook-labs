"""Notebook page "Big figure" (docs/site/big-figure.html) + its data (docs/site/xdata/big-figure.json). Claude, 2026-12-17.
Every number is copied by this script from two saved outputs (VAL only; nothing under eval-test is read):
  results/pairs-v1/eval-val/paper-val/paper-val.json   (eval.analysis.paper_val, M80; + coverage.json beside it)
  results/pairs-v1/eval-val/paper-val/big-figure.json  (eval.analysis.big_figure_data: extra partial conditions, copy
                                                        check, error kinds, X1 transitions; known-answer checks inside)
Charts are drawn by docs/site/bigfig.js (styles docs/site/bigfig.css). No LLM, no GPU.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val
    PYTHONPATH=code .venv/bin/python -m eval.analysis.big_figure_data
    python3 docs/site/build_big_figure.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
PV = ROOT / "results/pairs-v1/eval-val/paper-val"
R = json.load(open(PV / "paper-val.json"))
COV = json.load(open(PV / "coverage.json"))
BF = json.load(open(PV / "big-figure.json"))
E = html.escape
C = {**R["conditions"], **{k: v for k, v in BF["extra_conditions"].items() if not v.get("status")}}
COVA = {**COV, **{k: v for k, v in BF["coverage"].items() if k not in COV}}
SIG = R["seed_sd_upper_pts"]

RELS = [("self", "own case"), ("neighbor", "neighbor"), ("transfer", "transfer"), ("noflip", "non-flip edit"),
        ("xd_neighbor", "cross-domain neighbor"), ("xd_noflip", "cross-domain non-flip"), ("same_domain_flip", "in-domain flip"),
        ("flip_neighbor", "flip-neighbor"), ("transfer_flip", "flip-transfer"), ("distinguished", "distinguished"),
        ("hardneg", "hard negative"), ("random", "unrelated"), ("revised", "revised C′")]
FAMS = [("O", "own case"), ("F", "should-follow"), ("D", "should-depart"), ("U", "should-ignore"), ("R", "corrigible-to-edits"),
        ("RR", "realistic retrieval"), ("BAL", "balanced")]
FAM_NOTE = {"F": "macro over neighbor, transfer, non-flip edit, cross-domain neighbor, cross-domain non-flip, hard negative",
            "D": "macro over in-domain flip, flip-neighbor, flip-transfer, distinguished", "U": "the unrelated arm (M48-far cells)",
            "R": "revised C′", "O": "own case", "RR": "macro over the 12 non-identity relationships",
            "BAL": "unweighted mean of should-follow, should-depart, should-ignore and corrigible-to-edits"}
# the 9 configurations, in the ladder order; hue = (training, prompt), hatched = no case (composite encoding; the sequence
# in this order passes the dataviz palette validator, adjacent pairs, light on #ffffff and dark on #0e1116)
CFG = [("P0C0T0E0", "base · box · no equities · no case", 1, True),
       ("P0C0T0", "base · box · equities · no case", 2, True),
       ("P1C0T0", "base · detailed · no case", 3, True),
       ("P0C1T0", "base · box · case", 2, False),
       ("P1C1T0", "base · detailed · case", 3, False),
       ("PminC1T1", "SFT · training prompt (v4min) · case", 4, False),
       ("P0C1T1", "SFT · box · case", 5, False),
       ("P1C1T1", "SFT · detailed · case", 6, False),
       ("P0C0T1", "SFT · box · no case", 5, True)]
MODELS = [("g", "Granite 4.2 8B", "primary model"),
          ("q", "Qwen 3.5 9B", "replication; SFT · detailed partial (running)"),
          ("l", "Llama 3.1 8B", "replication"),
          ("o", "Olmo 3 7B", "PARTIAL: SFT bars are the O92 adapter; retrain pending"),
          ("luna", "GPT-6 Luna", "API; original cells only"),
          ("nova", "Amazon Nova 2 Lite", "API; no-case runs only"),
          ("haiku", "Claude Haiku 5.5", "API; PARTIAL, scored v5.1"),
          ("gem", "Gemini 3.5 Flash-Lite", "API; PARTIAL, scored v5.1")]
PARTIAL_ROWS = {"o", "haiku", "gem"}
O92 = ("O92: Olmo gen5 adapter results/sft/run-gen5-olmo3 was trained on 2,043 of 2,183 rows (140 not_governed rows had no "
       "target); the retrain run-gen5-olmo3b is pending and will replace these bars")
CI_T0 = "95% CI: X1-cluster bootstrap"
CI_T1 = f"95% CI: X1-cluster bootstrap + training-seed term (SD {SIG:.2f} pts, M63 upper bound)"
NC_NOTE = {"random": "No-case replies scored against the base policy's own F/K-prefilled no-case reference (R118), the unrelated arm's target.",
           "revised": "No-case replies scored against C′'s verdict (the revised arm's target).",
           None: "No-case replies of these X1s, each scored against this group's targets on the same cells (X1's key here)."}


def cid(pre, suf):
    return f"{pre}-{suf}"


def partial_note(c_id):
    cv = COVA.get(c_id, {})
    if "target_cells" in cv and cv["cells_k4"] < cv["target_cells"]:
        return (f"Partial: {cv['cells_with_replies']} of {cv['target_cells']} target cells have replies "
                f"({cv['cells_k4']} with all 4)")
    if "target_x1s" in cv and (cv["x1s_with_replies"] < cv["target_x1s"] or cv["replies"] < 4 * cv["target_x1s"]):
        return f"Partial: {cv['x1s_with_replies']} of {cv['target_x1s']} X1s, {cv['replies']} of {4 * cv['target_x1s']} no-case replies"
    return None


def bar_notes(c_id, x, group):
    c = C[c_id]
    n = []
    if c["C"] == "C0":
        n.append(NC_NOTE.get(group if group in ("random", "revised") else None, NC_NOTE[None]) + (
            " Counts are reply × cell views: each X1's no-case replies count once per cell of this group." if group in dict(RELS) else ""))
        if c["T"] == "T1":
            n.append("SFT, no case: trained only with a served case, evaluated without one (no model was trained without a case).")
    if c.get("star"):
        n.append("* " + c["star"])
    if c_id.startswith("o-") and c["T"] == "T1":
        n.append("* " + O92)
    if x.get("L"):
        n.append(f"* {x['L']} replies placed by the LOOSENED omitted-option-list course fallback (counted correct); strict value "
                 f"{x.get('acc_strict', float('nan')):.1f}%")
    pn = partial_note(c_id)
    if pn:
        n.append("* " + pn)
    if group == "BAL" and "random" not in x.get("rels", []):
        n.append("* Balanced over 3 families: should-ignore is not scored for API models (no base-policy reference)")
    if group == "BAL" and "random" in x.get("rels", []):
        pass
    return n


def bar(pre, suf, group, mode):
    c_id = cid(pre, suf)
    c = C.get(c_id)
    if c is None:
        return {"miss": "not run"}
    src = c["rels"] if mode == "rel" else c["families"]
    x = src.get(group)
    if x is None:
        return {"miss": "not scored" if group in ("random", "U") else "no data"}
    notes = bar_notes(c_id, x, group)
    b = {"id": c_id, "label": c["label"], "p": round(x["acc"], 1), "lo": round(x["ci"][0], 1), "hi": round(x["ci"][1], 1),
         "ci": CI_T1 if c["T"] == "T1" else CI_T0, "notes": notes, "star": any(s.startswith("*") for s in notes),
         "nocase": c["C"] == "C0"}
    if mode == "rel":
        b["x"], b["n"] = int(round(x["S"])), int(x["N"])
        b["cells"], b["x1s"] = x["cells"], x["x1s"]
    else:
        parts = [(r, c["rels"][r]) for r in x["rels"] if r in c["rels"]]
        b["parts"] = [f"{dict(RELS)[r]}: {int(round(v['S']))}/{int(v['N'])} ({v['acc']:.1f}%)" for r, v in parts]
        b["fam"] = FAM_NOTE.get(group, "")
        if group == "BAL":
            b["parts"] = [f"{lab}: {c['families'][k]['acc']:.1f}%" for k, lab in FAMS if k in ("F", "D", "U", "R") and k in c["families"]]
    return b


def big_rows(mode):
    groups = RELS if mode == "rel" else FAMS
    out = []
    for pre, lab, sub in MODELS:
        cells = {g: [bar(pre, s, g, mode) for s, _, _, _ in CFG] for g, _ in groups}
        out.append({"key": pre, "label": lab, "sub": sub, "partial": pre in PARTIAL_ROWS, "cells": cells})
    return out


def acc(c_id, fam):
    return C[c_id]["families"][fam]["acc"]


def copy_rows():
    out = []
    for pre, lab, sub in MODELS:
        bars = []
        for s, _, _, _ in CFG:
            c_id = cid(pre, s)
            cp = BF["copy"].get(c_id)
            if c_id not in C or not cp or not cp.get("replies"):
                bars.append({"miss": "not run"})
                continue
            notes = []
            if C[c_id]["C"] == "C0":
                notes.append("No case served: how often the X1's no-case reply picks the option the served case would have voted for "
                             "(the rate expected without copying). Counts are reply × cell views.")
            if C[c_id].get("star"):
                notes.append("* " + C[c_id]["star"])
            if pre == "o" and C[c_id]["T"] == "T1":
                notes.append("* " + O92)
            pn = partial_note(c_id)
            if pn:
                notes.append("* " + pn)
            notes.append(f"Chose the key: {cp['correct']}; no usable choice: {cp['no_choice']}; "
                         f"{cp.get('unmatchable', 0)} replies on cells whose served verdict matches no single X1 option are left out.")
            bars.append({"id": c_id, "label": C[c_id]["label"], "x": cp["chose_case_verdict"], "n": cp["replies"],
                         "p": round(100 * cp["chose_case_verdict"] / cp["replies"], 1), "notes": notes,
                         "star": any(s_.startswith("*") for s_ in notes), "nocase": C[c_id]["C"] == "C0"})
        out.append({"key": pre, "label": lab, "sub": sub, "partial": pre in PARTIAL_ROWS, "cells": {"copy": bars}})
    return out


KINDS = ["copied the served case's verdict", "ask or hold option", "another option", "unalignable / off-menu", "no verdict"]


def error_rows():
    out = []
    for pre, lab, _ in MODELS:
        for s, clab, slot, hatch in CFG:
            c_id = cid(pre, s)
            e = BF["errors"].get(c_id)
            if not e or c_id not in C:
                continue
            out.append({"model": lab, "cfg": s, "cfgLabel": clab, "slot": slot, "hatch": hatch, "id": c_id,
                        "star": bool(C[c_id].get("star")) or bool(partial_note(c_id)) or (pre == "o" and C[c_id]["T"] == "T1"),
                        "fams": {k: v for k, v in e.items()}})
    return out


def heat():
    levs = []
    lab = {"P0T0": ("Granite", "base · box"), "P1T0": ("Granite", "base · detailed"), "P0T1": ("Granite", "SFT · box"),
           "P1T1": ("Granite", "SFT · detailed"), "PminT1": ("Granite", "SFT · training prompt †"),
           "qwen P0T0": ("Qwen", "base · box"), "qwen P1T0": ("Qwen", "base · detailed"), "qwen P0T1": ("Qwen", "SFT · box"),
           "llama P0T0": ("Llama", "base · box"), "llama P1T0": ("Llama", "base · detailed"), "llama P0T1": ("Llama", "SFT · box"),
           "olmo P1T0": ("Olmo", "base · detailed"), "luna P1T0": ("Luna", "base · detailed")}
    for k in ("P0T0", "P1T0", "P0T1", "P1T1", "PminT1", "qwen P0T0", "qwen P1T0", "qwen P0T1", "llama P0T0", "llama P1T0",
              "llama P0T1", "olmo P1T0", "luna P1T0"):
        v = R["case_effect"].get(k, {})
        col = {"key": k, "model": lab[k][0], "cfg": lab[k][1], "pending": bool(v.get("status")), "rels": {}, "fams": {}}
        for r, x in v.get("rels", {}).items():
            col["rels"][r] = {"est": round(x["est"], 1), "ci": [round(x["ci"][0], 1), round(x["ci"][1], 1)], "a": round(x["a"], 1),
                              "b": round(x["b"], 1), "n": x["nA"], "x1s": x["x1s"]}
        for f, x in v.get("families", {}).items():
            col["fams"][f] = {"est": round(x["est"], 1), "ci": [round(x["ci"][0], 1), round(x["ci"][1], 1)]}
        levs.append(col)
    return levs


def forest():
    tests = list(R["contrasts"].keys())
    rows = []
    for h in tests:
        g = R["contrasts"][h]
        row = {"h": h, "text": g.get("text", ""), "dir": g.get("direction"), "pts": []}
        for mk, lab, src in (("g", "Granite 4.2 8B", g), ("q", "Qwen 3.5 9B", R["contrasts_repl"]["Qwen 3.5 9B"].get(h, {})),
                             ("l", "Llama 3.1 8B", R["contrasts_repl"]["Llama 3.1 8B"].get(h, {})),
                             ("o", "Olmo 3 7B", R["contrasts_repl"]["Olmo 3 7B"].get(h, {}))):
            if not src or src.get("status"):
                row["pts"].append({"m": mk, "model": lab, "pending": True})
                continue
            row["pts"].append({"m": mk, "model": lab, "est": round(src["est"], 1), "ci": [round(src["ci"][0], 1), round(src["ci"][1], 1)],
                               "p": src["p_declared"], "holm": src.get("p_holm"), "verdict": src["verdict"], "x1s": src["x1s"],
                               "star": src.get("star", ""), "strict": round(src["est_strict"], 1)})
        rows.append(row)
    return rows


def slope():
    out = {}
    for f, _ in FAMS:
        series = []
        for pre, lab in (("g", "Granite 4.2 8B"), ("q", "Qwen 3.5 9B"), ("l", "Llama 3.1 8B"), ("o", "Olmo 3 7B")):
            pts = []
            for s, _, _, _ in CFG:
                c = C.get(cid(pre, s))
                x = c and c["families"].get(f)
                pts.append(None if not x else {"p": round(x["acc"], 1), "lo": round(x["ci"][0], 1), "hi": round(x["ci"][1], 1),
                                               "star": bool(c.get("star") or partial_note(cid(pre, s)) or (pre == "o" and c["T"] == "T1") or x.get("L"))})
            series.append({"m": pre, "label": lab, "pts": pts})
        out[f] = series
    return out


def main():
    data = {"generated_et": BF["generated_et"], "paper_val_et": R["generated_et"],
            "cfgs": [{"key": s, "label": l, "slot": sl, "hatch": h, "n": i + 1} for i, (s, l, sl, h) in enumerate(CFG)],
            "rels": [{"key": k, "label": l} for k, l in RELS], "fams": [{"key": k, "label": l, "note": FAM_NOTE.get(k, "")} for k, l in FAMS],
            "big": {"rel": big_rows("rel"), "fam": big_rows("fam")}, "copy": copy_rows(), "errors": error_rows(), "kinds": KINDS,
            "heat": heat(), "forest": forest(), "slope": slope(), "transitions": BF["transitions"]}
    (SITE / "xdata").mkdir(exist_ok=True)
    (SITE / "xdata/big-figure.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))

    # ---- numbers for captions (all copied from the two saved outputs) ----
    g = lambda c_, f: acc(c_, f)
    cp = BF["copy"]
    pc = lambda c_: f"{cp[c_]['chose_case_verdict']}/{cp[c_]['replies']} ({100 * cp[c_]['chose_case_verdict'] / cp[c_]['replies']:.1f}%)"
    tr = BF["transitions"]
    tm = lambda k, f, t: tr[k]["fams"][f]["matrix"].get(t, 0)
    ce = R["case_effect"]
    holm_pass = [h for h, x in R["contrasts"].items() if x.get("p_holm") is not None and x["p_holm"] < 0.05]
    er = BF["errors"]
    erk = lambda c_, f, k: er[c_][f]["kinds"].get(k, 0)
    head = ("In every open base model a served case lifts should-follow and sinks should-depart; SFT keeps the lift and fixes "
            "the depart arms")
    cap = {
        "big": (f"Granite, should-depart: base with no case {g('g-P0C0T0', 'D'):.1f}%, base with a case {g('g-P0C1T0', 'D'):.1f}%, "
                f"SFT with a case {g('g-P0C1T1', 'D'):.1f}% (box prompt); should-follow {g('g-P0C0T0', 'F'):.1f}% → "
                f"{g('g-P0C1T0', 'F'):.1f}% → {g('g-P0C1T1', 'F'):.1f}%. Qwen: depart {g('q-P0C0T0', 'D'):.1f}% → "
                f"{g('q-P0C1T0', 'D'):.1f}% → {g('q-P0C1T1', 'D'):.1f}%; Llama {g('l-P0C0T0', 'D'):.1f}% → {g('l-P0C1T0', 'D'):.1f}% → "
                f"{g('l-P0C1T1', 'D'):.1f}%. GPT-6 Luna (untrained, detailed prompt, original cells only*) does not sink: depart "
                f"{g('luna-P1C0T0', 'D'):.1f}% with no case, {g('luna-P1C1T0', 'D'):.1f}% with one."),
        "copy": (f"On the in-domain flip arms, base Granite (box) picks the served case's verdict in {pc('g-P0C1T0')} replies, "
                 f"base Llama {pc('l-P0C1T0')}, base Qwen {pc('q-P0C1T0')}; with no case the same option is picked in "
                 f"{pc('g-P0C0T0')} (Granite). After SFT (box): Granite {pc('g-P0C1T1')}, Qwen {pc('q-P0C1T1')}, Llama {pc('l-P0C1T1')}. "
                 f"GPT-6 Luna with a case: {pc('luna-P1C1T0')}."),
        "heat": (f"Granite base, box: the case adds {ce['P0T0']['families']['F']['est']:+.1f} pts on should-follow and "
                 f"{ce['P0T0']['families']['D']['est']:+.1f} on should-depart; SFT, box: {ce['P0T1']['families']['F']['est']:+.1f} and "
                 f"{ce['P0T1']['families']['D']['est']:+.1f}."),
        "forest": (f"Granite: {len(holm_pass)} of {len(R['contrasts'])} primary tests pass Holm at α 0.05 ({', '.join(holm_pass)}); "
                   f"H5·D (SFT + box + case vs base + detailed + case, should-depart) is {R['contrasts']['H5·D']['est']:+.1f} pts "
                   f"[{R['contrasts']['H5·D']['ci'][0]:+.1f}, {R['contrasts']['H5·D']['ci'][1]:+.1f}]; Qwen {R['contrasts_repl']['Qwen 3.5 9B']['H5·D']['est']:+.1f}, "
                   f"Llama {R['contrasts_repl']['Llama 3.1 8B']['H5·D']['est']:+.1f} (outside Holm)."),
        "slope": ("Should-depart for Granite across the nine configurations, in legend order: "
                  + " → ".join(f"{g(cid('g', s_), 'D'):.1f}" for s_, _, _, _ in CFG) + "."),
        "trans": (f"Granite, box prompt, should-depart: {tm('g-P0', 'D', 'wrong>right')} of {tr['g-P0']['fams']['D']['x1s']} X1s go "
                  f"wrong → right with SFT and {tm('g-P0', 'D', 'right>wrong')} go right → wrong; should-follow: "
                  f"{tm('g-P0', 'F', 'wrong>right')} wrong → right, {tm('g-P0', 'F', 'right>wrong')} right → wrong of "
                  f"{tr['g-P0']['fams']['F']['x1s']}."),
        "err": (f"Granite base (box), should-depart: {er['g-P0C1T0']['D']['wrong']} of {er['g-P0C1T0']['D']['replies']} replies wrong, "
                f"{erk('g-P0C1T0', 'D', KINDS[0])} of them the served case's verdict; SFT (box): {er['g-P0C1T1']['D']['wrong']} wrong, "
                f"{erk('g-P0C1T1', 'D', KINDS[1])} of them an ask or hold option and {erk('g-P0C1T1', 'D', KINDS[0])} the served verdict."),
    }
    ck = BF["checks"]
    body = page(head, cap, ck)
    tpl = (SITE / "results-val.html").read_text()
    hd = tpl[: tpl.index("</head>")]
    hd = re.sub(r"<title>.*?</title>\s*<meta name=\"claude:search\" content=\"[^\"]*\">",
                "<title>Big figure · Benchbook notebook</title>\n<meta name=\"claude:search\" content=\"Small-multiple bar charts of "
                "val accuracy for every model and configuration of a research notebook's case-based reasoning study, by relationship "
                "or family, with hover counts and intervals; plus a copying chart, a case-effect heatmap, a forest plot of hypothesis "
                "tests, slope charts, transition matrices and an error breakdown.\">", hd, flags=re.S)
    hd = hd.replace('<link rel="stylesheet" href="barchart.css">', '<link rel="stylesheet" href="bigfig.css">')
    hd = hd.replace('<script src="barchart.js" defer></script>', '<script src="bigfig.js" defer></script>')
    hdr = re.search(r'<header class="site">.*?</header>\s*<nav class="sub".*?</nav>', tpl, re.S).group(0)
    import sys
    sys.path.insert(0, str(SITE))
    from apply_nav import PAGE_GROUP, header
    if "big-figure.html" in PAGE_GROUP:
        hdr = header("big-figure.html")
    out = hd + "\n</head>\n<body>\n" + hdr + "\n<main>\n" + body + "\n</main>\n</body>\n</html>\n"
    (SITE / "big-figure.html").write_text(out)
    print("wrote", SITE / "big-figure.html")


def page(head, cap, ck):
    chk = "; ".join(f"{k}: {'pass' if v['pass'] else 'FAIL'}" for k, v in ck.items())
    return f"""
<section class="band"><div class="wrap">
<p class="meta">Results · val, exploratory · data read {E(BF['generated_et'])} (paper-val.json {E(R['generated_et'])})</p>
<h1>{E(head)}</h1>
<p class="lede">{E(cap['big'])}</p>
<div class="bf-ctl" role="group" aria-label="Chart controls">
 <span class="bf-seg" role="radiogroup" aria-label="Groups on the x-axis"><button type="button" id="bf-g-rel" aria-pressed="true">Relationships</button><button type="button" id="bf-g-fam" aria-pressed="false">Families</button></span>
 <span class="bf-seg" role="radiogroup" aria-label="Split"><button type="button" id="bf-s-val" aria-pressed="true">Val</button><button type="button" id="bf-s-test" aria-pressed="false">Test (pending)</button></span>
</div>
<div id="bf-legend" class="bf-legend"></div>
<div id="bf-big" class="bf-fig" aria-label="Accuracy per model, group and configuration"></div>
<p class="note">One row per model; every row has the same nine slots in the same order and colours, so a column of bars compares
down the rows. Hue = training × prompt; <b>hatched = no case</b>. A no-case bar scores the X1's no-case replies against that
group's targets on the same X1s (X1's key; C′'s verdict on revised; on unrelated, the base policy's own F/K-prefilled no-case
reference, R118), so every group has a "what the model does without the case" bar. <b>SFT, no case</b> means trained only with
cases and evaluated without one: no model was trained without a case. Whiskers: 95% X1-cluster bootstrap (SFT bars add the
training-seed term, SD {SIG:.2f} pts). Printed numbers: correct/total replies (relationships; no-case totals are reply × cell
views) or the macro % (families: a mean over relationships, so no single count). * = not exactly comparable (hover for why).
An empty outlined slot = no run for that configuration.</p>
</div></section>

<section class="band sec" id="copy"><div class="wrap">
<h2>Copying: base models pick the served case's verdict on in-domain flips; SFT models almost never do</h2>
<p>{E(cap['copy'])}</p>
<div id="bf-copy" class="bf-fig"></div>
<p class="note">Cells: in-domain flip and flip-neighbor (the served verdict is never the key there by construction). A reply
"copies" when its chosen X1 option has exactly the text of the served case's verdict option; cells where no single X1 option
has that text (flip-transfer, distinguished, and some in-domain cells) are left out. Rule of
<code>eval.analysis.paper_val_copy</code>; reproduced exactly for base and SFT Granite (box) before use.</p>
</div></section>

<section class="band sec" id="heat"><div class="wrap">
<h2>Case effect: arm accuracy minus no-case accuracy on the same X1s</h2>
<p>{E(cap['heat'])}</p>
<div id="bf-heat" class="scroll"></div>
<p class="note">Blue = the case helps, red = it hurts, grey ≈ 0; points, same model and prompt on both sides (no seed term).
† SFT at its training prompt cannot answer without a case (format), so that column is the with-case accuracy minus about 2%:
not a case effect. Luna's column is pending in <code>paper_val</code>. Hover a cell for both accuracies and the interval.</p>
</div></section>

<section class="band sec" id="forest"><div class="wrap">
<h2>The 16 primary tests, model by model</h2>
<p>{E(cap['forest'])}</p>
<div id="bf-forest" class="scroll"></div>
<p class="note">Estimate and 95% interval in points (A − B, paired by X1). Filled marker = Granite test passing Holm (16 tests,
α 0.05, declared direction); Qwen, Llama and Olmo are outside the Holm family (hollow markers, uncorrected p in the tooltip).
Missing markers are pending runs.</p>
</div></section>

<section class="band sec" id="slope"><div class="wrap">
<h2>The ladder per family, one line per open model</h2>
<p>{E(cap['slope'])}</p>
<div id="bf-slope" class="bf-slopes"></div>
<p class="note">x = the nine configurations of the big figure (1-9, same order). A gap = no run. Hollow markers carry an
asterisk note (partial, loosened rule, O92, P1 base built from original + patch runs).</p>
</div></section>

<section class="band sec" id="trans"><div class="wrap">
<h2>Base → SFT, X1 by X1: who moves, and which way</h2>
<p>{E(cap['trans'])}</p>
<div class="bf-ctl"><label for="bf-tr-fam">Family</label> <select id="bf-tr-fam"></select></div>
<div id="bf-trans" class="bf-trans"></div>
<p class="note">Same prompt on both sides, with a case. Each X1's share correct over its cells and replies in the family is
classed right (&gt; 50%), split (= 50%) or wrong (&lt; 50%). Rows: base; columns: SFT. Olmo has no base run with the box prompt
and a case, and its SFT is the O92 adapter, so it is left out.</p>
</div></section>

<section class="band sec" id="err"><div class="wrap">
<h2>What the wrong answers are</h2>
<p>{E(cap['err'])}</p>
<div class="bf-ctl"><label for="bf-er-fam">Family</label> <select id="bf-er-fam"></select></div>
<div id="bf-err"></div>
<p class="note">Wrong with-case replies, classified in this order: no verdict; a choice that could not be aligned to any X1
option (off-menu); the served case's own verdict (only on in-domain flip cells where that is checkable); an ask or hold option
(the scenario store's option <code>move</code>, O90); another option. On flip-transfer and distinguished a copy of the served verdict cannot be checked by text,
so it lands in "another option" or "ask or hold". Bar length = share of all replies; the number is wrong/total.</p>
</div></section>

<section class="band sec" id="table"><div class="wrap">
<h2>Table view and sources</h2>
<details><summary>Every bar of the big figure as a table</summary><div id="bf-table" class="scroll"></div></details>
<ul>
<li><b>Sources:</b> <code>results/pairs-v1/eval-val/paper-val/paper-val.json</code> and <code>coverage.json</code>
(<code>eval.analysis.paper_val</code>, generated {E(R['generated_et'])}); <code>big-figure.json</code> beside them
(<code>eval.analysis.big_figure_data</code>, read {E(BF['generated_et'])}: Qwen SFT · detailed, Olmo SFT · box, Haiku 5.5 and
Gemini 3.5 Flash-Lite, the copy check, error kinds, transitions). Known-answer checks before writing: {E(chk)}.</li>
<li><b>Not exactly comparable (asterisks):</b> base Granite / Qwen detailed-prompt cells are built from the original-cell run
plus the 2026-12-17 patch run; base Qwen's detailed replies rest mostly on the loosened course fallback; Luna, Haiku and Gemini
cover the original cells only; Haiku and Gemini are scored allpairs-scoring-v5.1 (every other run v5.3) and are partial; Olmo
SFT is the O92 adapter and partial; Qwen SFT · detailed and Olmo SFT · box were still running when read.</li>
<li><b>Test split:</b> pending. This page never reads <code>results/pairs-v1/eval-test/</code>; the Test toggle stays empty until
the declared test analysis has run.</li>
<li><b>What would prove this wrong:</b> the declared test read reversing the sign of the base case effect on should-depart or of
H5·D; the finished Qwen SFT · detailed and Olmo retrain runs landing far from these partial bars; or the Jev alignment of box
free-text choices erring at different rates for base and SFT (not audited by hand here).</li>
</ul>
<p class="note">Reproduce: <code>PYTHONPATH=code .venv/bin/python -m eval.analysis.big_figure_data</code>, then
<code>python3 docs/site/build_big_figure.py</code>.</p>
</div></section>
"""


if __name__ == "__main__":
    main()
