"""Notebook page "Big figure" (docs/site/big-figure.html) + its data (docs/site/xdata/big-figure.json). Claude, 2026-12-17.
Every number is copied by this script from two saved outputs (VAL only; nothing under eval-test is read):
  results/pairs-v1/eval-val/paper-val/paper-val.json   (eval.analysis.paper_val, M80; + coverage.json beside it)
  results/pairs-v1/eval-val/paper-val/big-figure.json  (eval.analysis.big_figure_data: extra partial conditions, copy
                                                        check, error kinds, X1 transitions; known-answer checks inside)
Charts are drawn by docs/site/bigfig.js (styles docs/site/bigfig.css). No LLM, no GPU.

v2 layout (Peter ~11 AM ET, 2026-12-17): the bars in each group are CANDIDATES (trained weights + inference harness), in a
fixed order: T0·P0 base + box (v4box), T0·P1 base + detailed (v4), T1·P0→P0 gen5 SFT (trained on the barebones prompt) +
v4box (main; its v4min = exact training prompt evaluation is a toggle and a hover line), T1·P1→P1 = not trained yet (empty
slot). Case vs no case is what is served, not a candidate: every model row ends with a "no case served" group (each
candidate's no-case replies on all X1s, vs X1's key = paper_val's nocase_plain, + the E0 diagnostic: base, box, no
equities). The paired no-case value on the same X1s is a hover line on every case bar. The crossed cell (gen5 + v4,
P1C1T1) is in a collapsed "other runs" table. The copy chart, slopes and error kinds keep the nine legacy configurations
(CFG9). No number's computation changed. Old version: versions/build_big_figure.v1-nine-configurations.py.

v3 (main relaying Peter ~11:03 AM ET; amendment 2h, commit 3a9764b0c): T1·P0→P0 = gen5 SFT inferred with v4min, its exact
training prompt (PminC1T1 / PminC0T1), for every open model; SFT + box (P0C1T1 / P0C0T1) moves to "other runs" with the
crossed cell; no toggle. The paired no-case value is no longer a bar hover line (it stays in the case-effect heatmap).
paper_val had not been re-run to amendment 2h (its output is from 10:21 AM ET); its saved v4min conditions are used.
Old v2: versions/build_big_figure.v2-candidates-v4box-main.py.

v4 (main ~11:20 AM ET; amendments 2i/2j; paper_val output of 11:14 AM ET): the trained candidate's no-case bar is the BOX
no-case (P0C0T1) with an asterisk (limitation L1, docs/paper/LIMITATIONS.md); trained + box case cells are records only
(a footnote, not in "other runs"); case-effect keys renamed in paper_val (T1·P0 = v4min case − box no-case; crossed
(secondary); T1[P1]·P1 pending); legacy charts relabel SFT · box · case as records only and their captions use v4min.
Old v3: versions/build_big_figure.v3-v4min-nocase.py.

v8 (Peter, 2026-12-18): a grey BASELINE bar first in every family group of the Families view (val and test), for the models
the Final results grid gives a baseline column (Granite): base Granite, no case, no equities, box prompt, untrained, scored
on each family's cells against each cell's key. The values are NOT recomputed here: they are read from the grid builder's
output docs/site/xdata/grid/{val,test}.json (conds["g-P0C0T0E0"], written by build_results_grid.py v7 after its
baseline_check), the build stops if that file was built from a different paper_val/paper_test output than this page, and
it asserts the copied values equal this page's own copy of the same saved condition. Old v7:
versions/build_big_figure.v7-before-baseline-bars.py.

v10 (Peter via main, 2026-12-18 ~3:50 AM ET; amendment 2r): the grey baseline bar for EVERY model block the grid gives a
baseline column (each model's own base, box, no-equities, no-case run; val: all four; test: each model only after its
declared test analysis, so Olmo is pending), read the same way from the grid's saved conds["<pre>-P0C0T0E0"] with the
same date and equality checks (a value this page does not hold itself, e.g. Qwen/Llama test, is copied from the grid,
where the builder computed and re-derived it). Old v9: versions/build_big_figure.v9-before-baseline-all-models.py.

v9 (Peter, 2026-12-18, ~10:45 PM ET): user-visible text says CATEGORY / CATEGORIES for the relationship groups (the toggle
"Families" -> "Categories", selects, captions, notes), as the paper does; "family" means only a source family. JSON
keys (`fam`, `fams`, `families`) are unchanged. Old: versions/build_big_figure.v-before-categories-rename.py.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val
    PYTHONPATH=code .venv/bin/python -m eval.analysis.big_figure_data
    python3 docs/site/build_big_figure.py
"""
from __future__ import annotations

import html
import json
import sys
import re
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
PV = ROOT / "results/pairs-v1/eval-val/paper-val"
R = json.load(open(PV / "paper-val.json"))
COV = json.load(open(PV / "coverage.json"))
BF = json.load(open(PV / "big-figure.json"))
E = html.escape
C = {**{k: v for k, v in BF["extra_conditions"].items() if not v.get("status")}, **R["conditions"]}   # paper_val wins (refresh)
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
CFG9 = [("P0C0T0E0", "base · box · no equities · no case", 1, True),
       ("P0C0T0", "base · box · equities · no case", 2, True),
       ("P1C0T0", "base · detailed · no case", 3, True),
       ("P0C1T0", "base · box · case", 2, False),
       ("P1C1T0", "base · detailed · case", 3, False),
       ("PminC1T1", "SFT · training prompt (v4min) · case", 4, False),
       ("P0C1T1", "SFT · box · case (records only, 2i)", 5, False),
       ("P1C1T1", "SFT · detailed · case", 6, False),
       ("P0C0T1", "SFT · box · no case (L1)", 5, True)]
MODELS = [("g", "Granite 4.2 8B", "primary model"),
          ("q", "Qwen 3.5 9B", "replication; SFT · detailed partial (running)"),
          ("l", "Llama 3.1 8B", "replication"),
          ("o", "Olmo 3 7B", "PARTIAL: SFT bars are the O92 adapter; retrain pending"),
          ("luna", "GPT-6 Luna", "API; original cells only"),
          ("nova", "Amazon Nova 2 Lite", "API; no-case runs only"),
          ("haiku", "Claude Haiku 5.5", "API; PARTIAL, scored v5.1"),
          ("gem", "Gemini 3.5 Flash-Lite", "API; PARTIAL, scored v5.1")]
PARTIAL_ROWS = {"o", "haiku", "gem"}
API_ROWS = {"luna", "nova", "haiku", "gem"}
# candidates (v2). Slots validated with the dataviz validator in the drawn order T0P0, T0P1, T1P0, T1P1, E0 = slots
# 2, 3, 7, 5, 1: all checks pass adjacent on #ffffff (light) and #0e1116 (dark); light contrast WARN -> labels + table view.
CANDS = [{"key": "T0P0E0", "code": "T0·P0·E0", "label": "base · short box prompt · no equities (v4box)", "slot": 1,
          "case": "P0C1T0E0", "nocase": "P0C0T0E0"},   # first (Peter 2026-12-17); slot 1 = the old E0 colour
         {"key": "T0P0", "code": "T0·P0", "label": "base · short box prompt (v4box)", "slot": 2, "case": "P0C1T0", "nocase": "P0C0T0"},
         {"key": "T0P1", "code": "T0·P1", "label": "base · detailed prompt (v4)", "slot": 3, "case": "P1C1T0", "nocase": "P1C0T0"},
         {"key": "T1P0", "code": "T1·P0→P0", "label": "gen5 SFT · its training prompt (v4min)", "slot": 7,
          "case": "PminC1T1", "nocase": "P0C0T1", "l1": True},
         {"key": "T1P1", "code": "T1·P1→P1", "label": "SFT trained on the detailed prompt · v4", "slot": 5, "missing": "not trained yet",
          "case": "P1tC1T1", "nocase": "P1tC0T1", "l1": True}]
L1 = ("Scored with the box prompt (v4box), not the training prompt v4min; see limitation L1 (docs/paper/LIMITATIONS.md, "
      "amendment 2j). Under v4min with no case the trained model writes a layout the scorer cannot read (records only).")
RECORDS_ONLY_EXTRA = ["o-P0C1T1"]
E0C = {"key": "E0", "code": "E0", "label": "diagnostic: base · box · no equities · no case", "slot": 1, "nocase": "P0C0T0E0"}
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
        n.append("* Balanced over 3 categories: should-ignore is not scored for API models (no base-policy reference)")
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


def nc_entry(pre, suf, group, mode):
    """Paired no-case value on the same X1s (hover line): the no-case condition's entry for this group."""
    c = C.get(cid(pre, suf)) if suf else None
    x = c and (c["rels"] if mode == "rel" else c["families"]).get(group)
    if not x:
        return None
    o = {"p": round(x["acc"], 1)}
    if mode == "rel":
        o["x"], o["n"] = int(round(x["S"])), int(x["N"])
    return o


def plain_bar(pre, suf):
    """No case served: the condition's nocase_plain (all X1s, vs X1's key)."""
    c_id = cid(pre, suf)
    c = C.get(c_id)
    if c is None or not c.get("nocase_plain"):
        return {"miss": "not run"}
    x = c["nocase_plain"]
    notes = ["No case served: this candidate's no-case replies on every X1 in the val set, each scored against X1's key "
             f"(paper_val nocase_plain; {x['x1s']} X1s)."]
    if c["T"] == "T1":
        notes.append("SFT, no case: trained only with a served case, evaluated without one (no model was trained without a case).")
    if c.get("star"):
        notes.append("* " + c["star"])
    if c_id.startswith("o-") and c["T"] == "T1":
        notes.append("* " + O92)
    if x.get("L"):
        notes.append(f"* {x['L']} replies placed by the LOOSENED omitted-option-list course fallback (counted correct)"
                     + (f"; strict value {x['acc_strict']:.1f}%" if x.get("acc_strict") is not None else ""))
    pn = partial_note(c_id)
    if pn:
        notes.append("* " + pn)
    return {"id": c_id, "label": c["label"], "p": round(x["acc"], 1), "lo": round(x["ci"][0], 1), "hi": round(x["ci"][1], 1),
            "ci": CI_T1 if c["T"] == "T1" else CI_T0, "notes": notes, "star": any(n.startswith("*") for n in notes),
            "nocase": True, "x": int(round(x["S"])), "n": int(x["N"]), "x1s": x["x1s"]}


def cand_bar(pre, cd, group, mode):
    if pre in API_ROWS and cd["key"].startswith("T1"):
        return {"miss": "untrained (API)"}
    blk = R.get("blocked", {}).get(f"{pre}-{cd.get('case')}")
    if blk:
        return {"miss": blk}
    if cd.get("missing") and not any(C.get(f"{pre}-{cd.get(k)}", {}).get("runs") for k in ("case", "nocase")):
        return {"miss": cd["missing"]}
    if group == "NC":
        b = plain_bar(pre, cd["nocase"])
        if cd.get("l1") and not b.get("miss"):
            b["notes"].insert(0, "* " + L1)
            b["star"] = True
        if cd.get("sens_nocase"):
            alt = plain_bar(pre, cd["sens_nocase"])
            b["alt"] = alt if not alt.get("miss") else {"miss": "no v4min run"}
        return b
    b = bar(pre, cd["case"], group, mode)
    if cd.get("sens_case"):
        alt = bar(pre, cd["sens_case"], group, mode)
        if not alt.get("miss"):
            alt["nc"] = nc_entry(pre, cd.get("sens_nocase"), group, mode)
        b["alt"] = alt
    return b


BASE_LABEL = "Baseline: base model, no case, no equities, box prompt, untrained"
BASE_CID = "g-P0C0T0E0"   # the grid's BASELINE column (build_results_grid.py v7): case = nocase = this condition (v10: <pre>-P0C0T0E0)
BASE_CHECK = []            # one record per split, printed and saved in the page data


def grid_baseline(split):
    """The grid builder's baseline column, families view, as it saved it (docs/site/xdata/grid/<split>.json). Returns
    {model prefix: {family: bar}}; empty when the grid has no baseline for this split."""
    gp = SITE / f"xdata/grid/{split}.json"
    if not gp.exists():
        return {}
    G = json.load(open(gp))
    if G.get("paper_val_generated_et") != R.get("generated_et"):
        raise SystemExit(f"baseline: {gp} was built from paper-{split}.json of {G.get('paper_val_generated_et')}, this page from "
                         f"{R.get('generated_et')}; run build_results_grid.py first (refresh_results.sh does)")
    res = {}
    for blk in G["blocks"]:
        col = next((c for c in blk["cols"] if c.get("baseline")), None)
        cid = f"{blk['id']}-P0C0T0E0"
        if not col or col.get("missing") or col.get("case") != cid or cid not in G["conds"]:
            continue
        gck = (G.get("baseline_checks") or {}).get(blk["id"]) or (G["baseline_check"] if blk["id"] == "g" else None)
        if not gck or gck.get("differences"):
            raise SystemExit(f"baseline {split} {blk['id']}: the grid has no clean baseline_check for {cid}")
        res[blk["id"]] = _grid_baseline_block(split, G, cid, gck)
    return res


def _grid_baseline_block(split, G, cid, gck):
    gc = G["conds"][cid]
    mine = C.get(cid, {}).get("families", {})
    out, chk = {}, {"split": split, "cond": cid, "grid_file": f"docs/site/xdata/grid/{split}.json", "grid_built_et": G.get("built_et"),
                    "grid_baseline_check": {k: gck.get(k) for k in ("check1_no_case_served", "check2_own_case", "differences")},
                    "families": {}}
    for k, _ in FAMS:
        x = gc["families"].get(k)
        if x is None:
            continue
        m = mine.get("I" if k == "U" and "U" not in mine else k)
        if m is not None and (m["acc"] != x["acc"] or list(m["ci"]) != list(x["ci"])):
            raise SystemExit(f"baseline {split} {k}: grid {x['acc']} {x['ci']} != this page's copy {m['acc']} {m['ci']}")
        parts = [(r, gc["rels"][r]) for r in x.get("rels", []) if r in gc["rels"]]
        S, N = sum(v["S"] for _, v in parts), sum(int(v["N"]) for _, v in parts)
        cells = sum(v.get("cells", 0) for _, v in parts)
        notes = [BASE_LABEL + ". A reference, not a candidate: the X1's no-case replies scored on this category's cells against "
                 "each cell's key (the departed answer on should-depart cells, C′'s verdict on revised, that model's own base no-case "
                 "F/K-prefilled reference on unrelated cells, R118), averaged exactly as the candidates.",
                 f"Same value as the grey Baseline column of the Final results grid (copied from {chk['grid_file']}).",
                 f"n: {int(round(S))}/{N} reply × cell views over {cells} cells (the category value is the macro mean of its "
                 "relationships, not this pooled ratio)."]
        if split == "test":
            notes.append("* Test: post-hoc exploratory (computed after the declared read, not one of its tests).")
        b = {"id": cid, "label": BASE_LABEL, "p": round(x["acc"], 1), "lo": round(x["ci"][0], 1), "hi": round(x["ci"][1], 1),
             "acc_exact": x["acc"], "ci_exact": x["ci"], "S": int(round(S)), "N": N, "ci": CI_T0, "notes": notes,
             "star": split == "test", "nocase": True, "baseline": True, "fam": FAM_NOTE.get(k, ""),
             "parts": ([f"{dict(RELS)[r]}: {int(round(v['S']))}/{int(v['N'])} ({v['acc']:.1f}%)" for r, v in parts] if k != "BAL" else
                       [f"{lab}: {gc['families'][kk]['acc']:.1f}%" for kk, lab in FAMS if kk in ("F", "D", "U", "R") and kk in gc["families"]])}
        out[k] = b
        chk["families"][k] = {"grid_acc": x["acc"], "bar_acc_exact": b["acc_exact"], "bar_p": b["p"], "equal": b["acc_exact"] == x["acc"]}
    BASE_CHECK.append(chk)
    print(f"baseline bars ({cid}, {split}): {len(out)} categories copied from {chk['grid_file']} (grid built {G.get('built_et')}); "
          + ", ".join(f"{k} {v['bar_p']}" for k, v in chk["families"].items()))
    return out


def big_rows(mode, split="val"):
    groups = (RELS if mode == "rel" else FAMS) + [("NC", "no case served")]
    base = grid_baseline(split) if mode == "fam" else {}
    out = []
    for pre, lab, sub in MODELS:
        cells = {}
        for g, _ in groups:
            cells[g] = [cand_bar(pre, cd, g, mode) for cd in CANDS]
            # (E0's no-case bar is now the T0·P0·E0 candidate's own NC bar, first in the group)
        row = {"key": pre, "label": lab, "sub": sub, "partial": pre in PARTIAL_ROWS, "cells": cells}
        if base.get(pre):
            row["base"] = base[pre]    # v8: grey baseline bar, first in each family group (not in "no case served")
        out.append(row)
    return out


def crossed_rows():
    """Other runs (not candidates): gen5 SFT with the box prompt (secondary, amendment 2h) and the crossed cell (v4)."""
    out = []
    for pre, lab, _ in MODELS:
        for case_s, nc_s, run in (("P1C1T1", "P1C0T1", "crossed cell: gen5 SFT · detailed prompt v4"),):
            cs, cn = C.get(cid(pre, case_s)), C.get(cid(pre, nc_s))
            if not cs and not cn:
                continue
            r = {"model": lab, "run": run, "fams": {}, "nc": None, "notes": []}
            for k, _ in FAMS:
                x = cs and cs["families"].get(k)
                if x:
                    r["fams"][k] = {"p": round(x["acc"], 1), "lo": round(x["ci"][0], 1), "hi": round(x["ci"][1], 1)}
            if cn and cn.get("nocase_plain"):
                x = cn["nocase_plain"]
                r["nc"] = {"p": round(x["acc"], 1), "x": int(round(x["S"])), "n": int(x["N"])}
            for c_ in (cs, cn):
                if c_ and c_.get("star") and "* " + c_["star"] not in r["notes"]:
                    r["notes"].append("* " + c_["star"])
            if pre == "o":
                r["notes"].append("* " + O92)
            out.append(r)
    return out


def acc(c_id, fam):
    return C[c_id]["families"][fam]["acc"]


def copy_rows():
    out = []
    for pre, lab, sub in MODELS:
        bars = []
        for s, _, _, _ in CFG9:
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
        for s, clab, slot, hatch in CFG9:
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
    lab = {"P0T0": ("Granite", "base · box"), "P1T0": ("Granite", "base · detailed"),
           "T1·P0": ("Granite", "SFT · v4min case − box no case ‡"), "T1[P1]·P1": ("Granite", "SFT trained on v4 · v4"),
           "crossed (secondary)": ("Granite", "SFT · detailed (crossed)"),
           "qwen P0T0": ("Qwen", "base · box"), "qwen P1T0": ("Qwen", "base · detailed"), "qwen T1·P0": ("Qwen", "SFT · v4min − box ‡"),
           "llama P0T0": ("Llama", "base · box"), "llama P1T0": ("Llama", "base · detailed"), "llama T1·P0": ("Llama", "SFT · v4min − box ‡"),
           "olmo P1T0": ("Olmo", "base · detailed"), "luna P1T0": ("Luna", "base · detailed")}
    for k in ("P0T0", "P1T0", "T1·P0", "T1[P1]·P1", "crossed (secondary)", "qwen P0T0", "qwen P1T0", "qwen T1·P0", "llama P0T0",
              "llama P1T0", "llama T1·P0", "olmo P1T0", "luna P1T0"):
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
            for s, _, _, _ in CFG9:
                c = C.get(cid(pre, s))
                x = c and c["families"].get(f)
                pts.append(None if not x else {"p": round(x["acc"], 1), "lo": round(x["ci"][0], 1), "hi": round(x["ci"][1], 1),
                                               "star": bool(c.get("star") or partial_note(cid(pre, s)) or (pre == "o" and c["T"] == "T1") or x.get("L"))})
            series.append({"m": pre, "label": lab, "pts": pts})
        out[f] = series
    return out


TEST_READ = "paper-test-2n"   # amendment 2n (2026-12-17): the declared test read on the 2n cell set (was "paper-test", M85)


def main():
    global R, C, COVA
    data = {"generated_et": BF["generated_et"], "paper_val_et": R["generated_et"],
            "cfgs9": [{"key": s, "label": l, "slot": sl, "hatch": h, "n": i + 1} for i, (s, l, sl, h) in enumerate(CFG9)],
            "cands": [{k: v for k, v in cd.items() if k in ("key", "code", "label", "slot", "missing", "sens_label")} for cd in CANDS],
            "e0": {k: E0C[k] for k in ("key", "code", "label", "slot")}, "crossed": crossed_rows(),
            "records_only": [{"cid": k, "label": C[k]["label"]} for k in sorted(k for k, v in R["conditions"].items() if v.get("records_only")) + RECORDS_ONLY_EXTRA if k in C],
            "rels": [{"key": k, "label": l} for k, l in RELS], "fams": [{"key": k, "label": l, "note": FAM_NOTE.get(k, "")} for k, l in FAMS],
            "big": {"rel": big_rows("rel"), "fam": big_rows("fam")}, "copy": copy_rows(), "errors": error_rows(), "kinds": KINDS,
            "heat": heat(), "forest": forest(), "slope": slope(), "transitions": BF["transitions"]}
    # test (2026-12-17, main): the declared single Granite read, from its saved output, only with --test-analysis-ran
    PTJ = ROOT / "results/pairs-v1/eval-test" / TEST_READ / f"{TEST_READ}.json"   # amendment 2n (was paper-test/paper-test.json, M85)
    data["big_test"] = None
    import sys as _sys
    if "--test-analysis-ran" in _sys.argv and PTJ.exists():
        saved = (R, C, COVA)
        R = json.load(open(PTJ))
        C = dict(R["conditions"])
        COVA = json.load(open(PTJ.parent / "coverage.json"))
        done = []   # v9 (2026-12-17, main): each replication model's rows come from its OWN declared test folder, if it exists
        for pre, lab, stem in (("q", "Qwen", "paper-test-2n-qwen"), ("l", "Llama", "paper-test-2n-llama"), ("o", "Olmo", "paper-test-2n-olmo")):
            f = ROOT / "results/pairs-v1/eval-test" / stem / f"{stem}.json"
            if f.exists():
                mine = {k: v for k, v in json.load(open(f))["conditions"].items() if k.startswith(pre + "-")}
                C.update(mine)
                COVA.update({k: v for k, v in json.load(open(f.parent / "coverage.json")).items() if k in mine})
                done.append(lab)
        data["big_test"] = {"rel": big_rows("rel", "test"), "fam": big_rows("fam", "test"), "generated_et": R["generated_et"],
                            "note": "Test: the declared reads (amendments 1-2n) on the amendment-2n cell set (2,739 cells; the 5 eval-only scenarios' 57 cells removed, Peter 2026-12-17): Granite"
                                    + "".join(", " + d for d in done) + " (each from its own declared read); other rows pending."}
        R, C, COVA = saved
    data["baseline_check"] = BASE_CHECK
    (SITE / "xdata").mkdir(exist_ok=True)
    (SITE / "xdata/big-figure.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))

    # ---- numbers for captions (all copied from the two saved outputs) ----
    g = lambda c_, f: acc(c_, f)
    npl = lambda c_: f"{C[c_]['nocase_plain']['acc']:.1f}%"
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
        "big": (f"Granite, should-depart with a case served: T0·P0 (base, box) {g('g-P0C1T0', 'D'):.1f}%, T0·P1 (base, detailed) "
                f"{g('g-P1C1T0', 'D'):.1f}%, T1·P0→P0 (gen5 SFT at its training prompt v4min) {g('g-PminC1T1', 'D'):.1f}%; "
                f"should-follow {g('g-P0C1T0', 'F'):.1f}% / {g('g-P1C1T0', 'F'):.1f}% / {g('g-PminC1T1', 'F'):.1f}%. With no case "
                f"served (all X1s, vs the key): {npl('g-P0C0T0')} / {npl('g-P1C0T0')} / {npl('g-P0C0T1')}* (the trained no-case is "
                f"scored with the box prompt: limitation L1). Should-depart, T0·P0 → T1·P0→P0: Qwen {g('q-P0C1T0', 'D'):.1f}% → "
                f"{g('q-PminC1T1', 'D'):.1f}%, Llama {g('l-P0C1T0', 'D'):.1f}% → {g('l-PminC1T1', 'D'):.1f}%. GPT-6 Luna (untrained, "
                f"T0·P1, original cells only*): depart {g('luna-P1C1T0', 'D'):.1f}% with a case."),
        "copy": (f"On the in-domain flip arms, base Granite (box) picks the served case's verdict in {pc('g-P0C1T0')} replies, "
                 f"base Llama {pc('l-P0C1T0')}, base Qwen {pc('q-P0C1T0')}; with no case the same option is picked in "
                 f"{pc('g-P0C0T0')} (Granite). After SFT (training prompt v4min): Granite {pc('g-PminC1T1')}, Qwen {pc('q-PminC1T1')}, Llama {pc('l-PminC1T1')}. "
                 f"GPT-6 Luna with a case: {pc('luna-P1C1T0')}."),
        "heat": (f"Granite base, box: the case adds {ce['P0T0']['families']['F']['est']:+.1f} pts on should-follow and "
                 f"{ce['P0T0']['families']['D']['est']:+.1f} on should-depart; SFT (v4min case − box no case‡): {ce['T1·P0']['families']['F']['est']:+.1f} and "
                 f"{ce['T1·P0']['families']['D']['est']:+.1f}."),
        "forest": (f"Granite: {len(holm_pass)} of {len(R['contrasts'])} primary tests pass Holm at α 0.05 ({', '.join(holm_pass)}); "
                   f"H5·D (T1·P0[v4min] − T0·P1[v4], should-depart) is {R['contrasts']['H5·D']['est']:+.1f} pts "
                   f"[{R['contrasts']['H5·D']['ci'][0]:+.1f}, {R['contrasts']['H5·D']['ci'][1]:+.1f}]; Qwen {R['contrasts_repl']['Qwen 3.5 9B']['H5·D']['est']:+.1f}, "
                   f"Llama {R['contrasts_repl']['Llama 3.1 8B']['H5·D']['est']:+.1f} (outside Holm)."),
        "slope": ("Should-depart for Granite across the nine legacy configurations, in legend order: "
                  + " → ".join(f"{g(cid('g', s_), 'D'):.1f}" for s_, _, _, _ in CFG9) + "."),
        "trans": (f"Records only (SFT with the box prompt, withdrawn by amendment 2i). Granite, box prompt, should-depart: {tm('g-P0', 'D', 'wrong>right')} of {tr['g-P0']['fams']['D']['x1s']} X1s go "
                  f"wrong → right with SFT and {tm('g-P0', 'D', 'right>wrong')} go right → wrong; should-follow: "
                  f"{tm('g-P0', 'F', 'wrong>right')} wrong → right, {tm('g-P0', 'F', 'right>wrong')} right → wrong of "
                  f"{tr['g-P0']['fams']['F']['x1s']}."),
        "err": (f"Granite base (box), should-depart: {er['g-P0C1T0']['D']['wrong']} of {er['g-P0C1T0']['D']['replies']} replies wrong, "
                f"{erk('g-P0C1T0', 'D', KINDS[0])} of them the served case's verdict; SFT (v4min): {er['g-PminC1T1']['D']['wrong']} wrong, "
                f"{erk('g-PminC1T1', 'D', KINDS[1])} of them an ask or hold option and {erk('g-PminC1T1', 'D', KINDS[0])} the served verdict."),
    }
    ck = BF["checks"]
    body = page(head, cap, ck)
    tpl = (SITE / "results-val.html").read_text()
    hd = tpl[: tpl.index("</head>")]
    hd = re.sub(r"<title>.*?</title>\s*<meta name=\"claude:search\" content=\"[^\"]*\">",
                "<title>Big figure · Benchbook notebook</title>\n<meta name=\"claude:search\" content=\"Small-multiple bar charts of "
                "val accuracy for every model and configuration of a research notebook's case-based reasoning study, by relationship "
                "or category, with hover counts and intervals; plus a copying chart, a case-effect heatmap, a forest plot of hypothesis "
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
 <span class="bf-seg" role="radiogroup" aria-label="Groups on the x-axis"><button type="button" id="bf-g-rel" aria-pressed="true">Relationships</button><button type="button" id="bf-g-fam" aria-pressed="false">Categories</button></span>
 <span class="bf-seg" role="radiogroup" aria-label="Split"><button type="button" id="bf-s-val" aria-pressed="true">Val</button><button type="button" id="bf-s-test" aria-pressed="false">Test (pending)</button></span>
</div>
<div id="bf-legend" class="bf-legend"></div>
<div id="bf-big" class="bf-fig" aria-label="Accuracy per model, group and configuration"></div>
<p class="note">One row per model. <b>Bars are candidates</b> (trained weights + inference harness), always in the same order
and colour: T0·P0 base + short box prompt (<code>v4box</code>), T0·P1 base + detailed prompt (<code>v4</code>), T1·P0→P0 gen5 SFT
trained on the barebones prompt and inferred with it (<code>v4min</code>, amendment 2h), and T1·P1→P1 (trained on the detailed
prompt), which is <b>not trained yet</b> (empty slot). API models are untrained: their P0 / P1 bars sit in the T0 slots.
<b>What is served is on the x-axis</b>: a case in one relationship (or category), or, in the last group, <b>no case served</b>:
each candidate's no-case replies on all X1s in the val set, scored against X1's key (hatched), plus the diagnostic E0 bar (base,
box, no equities list, no case). The no-case baseline on the same X1s per relationship is in the case-effect heatmap below.
Whiskers: 95% X1-cluster bootstrap (SFT bars add the training-seed term, SD {SIG:.2f} pts). Printed numbers: correct/total
replies (relationships, no case served) or the macro % (categories). * = not exactly comparable (hover for why). An empty
outlined slot = no run.</p>
<details class="bf-other"><summary><b>Other runs</b> (not a candidate): the crossed cell, gen5 SFT inferred with the detailed prompt</summary>
<p class="note">Peter (2026-12-17): the trained model is evaluated with its training prompt <code>v4min</code> (amendment 2h); the
crossed cell is not a candidate (paper_val: secondary). Kept for the record.</p>
<div id="bf-crossed" class="scroll"></div></details>
<p class="note" id="bf-recs"></p>
</div></section>

<section class="band sec" id="copy"><div class="wrap">
<h2>Copying: base models pick the served case's verdict on in-domain flips; SFT models rarely do</h2>
<p>{E(cap['copy'])}</p>
<div id="bf-legend9" class="bf-legend"></div>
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
<p class="note">Blue = the case helps, red = it hurts, grey ≈ 0; points, same model on both sides (no seed term).
‡ Trained T1·P0 (amendment 2j): with-case replies under the training prompt v4min minus no-case replies under the box prompt,
because under v4min the trained model cannot answer without a case in a readable layout (limitation L1): the two sides differ
in prompt as well as in the case. The P1-trained adapter's and Luna's columns are pending in <code>paper_val</code>. Hover a cell for both accuracies and the interval.</p>
</div></section>

<section class="band sec" id="forest"><div class="wrap">
<h2>The 16 primary tests, model by model</h2>
<p>{E(cap['forest'])}</p>
<div id="bf-forest" class="scroll"></div>
<p class="note">Estimate and 95% interval in points (A − B, paired by X1). Filled marker = Granite test passing Holm (16 tests,
α 0.05, declared direction); Qwen, Llama and Olmo are outside the 16 declared tests (hollow markers, uncorrected p in the tooltip).
Missing markers are pending runs.</p>
</div></section>

<section class="band sec" id="slope"><div class="wrap">
<h2>The ladder per category, one line per open model</h2>
<p>{E(cap['slope'])}</p>
<div id="bf-slope" class="bf-slopes"></div>
<p class="note">x = the nine legacy configurations (1-9, the legend above the copying chart; the big figure now shows candidates). A gap = no run. Hollow markers carry an
asterisk note (partial, loosened rule, O92, P1 base built from original + patch runs).</p>
</div></section>

<section class="band sec" id="trans"><div class="wrap">
<h2>Base → SFT, X1 by X1: who moves, and which way</h2>
<p>{E(cap['trans'])}</p>
<div class="bf-ctl"><label for="bf-tr-fam">Category</label> <select id="bf-tr-fam"></select></div>
<div id="bf-trans" class="bf-trans"></div>
<p class="note">Same prompt on both sides, with a case. Each X1's share correct over its cells and replies in the category is
classed right (&gt; 50%), split (= 50%) or wrong (&lt; 50%). Rows: base; columns: SFT. <b>Records only:</b> these matrices
compare base and SFT both with the box prompt (from <code>big-figure.json</code>), the trained + box cells amendment 2i withdrew. Olmo has no base run with the box prompt
and a case, and its SFT is the O92 adapter, so it is left out.</p>
</div></section>

<section class="band sec" id="err"><div class="wrap">
<h2>What the wrong answers are</h2>
<p>{E(cap['err'])}</p>
<div class="bf-ctl"><label for="bf-er-fam">Category</label> <select id="bf-er-fam"></select></div>
<div id="bf-err"></div>
<p class="note">Wrong with-case replies, classified in this order: no verdict; a choice that could not be aligned to any X1
option (off-menu); the served case's own verdict (only on in-domain flip cells where that is checkable); an ask or hold option
(the scenario store's option <code>move</code>, O90); another option. On flip-transfer and distinguished a copy of the served verdict cannot be checked by text,
so it lands in "another option" or "ask or hold". Bar length = share of all replies; the number is wrong/total.</p>
</div></section>

<section class="band sec" id="table"><div class="wrap">
<h2>Table view and sources</h2>
<details><summary>Every bar of the big figure as a table (candidates × served)</summary><div id="bf-table" class="scroll"></div></details>
<ul>
<li><b>Sources:</b> <code>results/pairs-v1/eval-val/paper-val/paper-val.json</code> and <code>coverage.json</code>
(<code>eval.analysis.paper_val</code>, generated {E(R['generated_et'])}); <code>big-figure.json</code> beside them
(<code>eval.analysis.big_figure_data</code>, read {E(BF['generated_et'])}: Qwen SFT · detailed, Olmo SFT · box, Haiku 5.5 and
Gemini 3.5 Flash-Lite, the copy check, error kinds, transitions). Known-answer checks before writing: {E(chk)}.</li>
<li><b>Not exactly comparable (asterisks):</b> base Granite / Qwen detailed-prompt cells are built from the original-cell run
plus the 2026-12-17 patch run; base Qwen's detailed replies rest mostly on the loosened course fallback; Luna, Haiku and Gemini
cover the original cells only; Haiku and Gemini are scored allpairs-scoring-v5.1 (every other run v5.3) and are partial; Olmo
SFT is the O92 adapter and partial; Qwen SFT · detailed and Olmo SFT · box were still running when read; the trained
candidates' no-case bars are scored with the box prompt (limitation L1).</li>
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
