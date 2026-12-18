"""Notebook page "Final results grid" (docs/site/results-grid.html) and its data (docs/site/xdata/grid/*.json).
Claude, 2026-12-17 (Peter ~10:15 AM ET): the paper's conditions only (no generations), one block per model, rows =
relationships + family rows + balanced; a second tab with H0-H6 per family (amendment 2f: 16 tests, Holm on Granite);
hover = n, CI, runs; click = run details.

v2 layout (Peter ~11 AM ET, same day): COLUMNS ARE CANDIDATES, a trained-weights + inference-harness pair:
  T0·P0 base + short box prompt (v4box); T0·P1 base + detailed prompt (v4); T1·P0→P0 gen5 SFT (trained on the barebones
  prompt) inferred with v4box (main value; the v4min = exact training prompt evaluation is a sensitivity in hover and a
  toggle); T1·P1→P1 (trained AND inferred on the detailed prompt) = not trained yet, an empty column. API models: P0, P1.
  Case vs no case is NOT a candidate: it is what is served, so it is a ROW ("No case served": the candidate's no-case
  replies on all X1s vs X1's key), plus one diagnostic row (base, no equities, no case: E0). The per-relationship paired
  no-case value (same X1s) is a hover value. The crossed cell (gen5 SFT + detailed prompt, P1C1T1/P1C0T1) is not a
  candidate: it sits in a collapsed "other runs" section. Old layout: versions/build_results_grid.v1-conditions-as-columns.py.
  No number's computation changed: the v2 builder writes the same condition entries; the layout is a mapping of them.

v3 (main relaying Peter, ~11:03 AM ET; test declaration amendment 2h, commit 3a9764b0c): T1·P0→P0 is gen5 SFT inferred
with v4min, its exact training prompt (PminC1T1 / PminC0T1), for every open model; SFT + box (P0C1T1 / P0C0T1) moves to
"other runs" next to the crossed cell; the toggle is gone. The paired per-relationship no-case value is NOT shown in the
grid (it stays in the hypotheses tab, the Big figure's case-effect heatmap and paper_val's per-arm statistics).
paper_val's output was not yet updated to amendment 2h when this was built (generated 10:21 AM ET); the v4min
conditions are read from it as saved. Old v2: versions/build_results_grid.v2-candidates-v4box-main.py.

v4 (main, ~11:20 AM ET; amendments 2i/2j, paper_val output of 11:14 AM ET): the trained models' "No case served" row is
the BOX no-case (P0C0T1), with an asterisk: scored with the box prompt, limitation L1 (docs/paper/LIMITATIONS.md); the
v4min no-case is records only. Trained + box case cells (P0C1T1, paper_val records_only) leave "Other runs" for a
records-only footnote (named, not shown). The crossed cell stays in "Other runs" (paper_val: secondary). T1·P1→P1 maps to
paper_val's P1tC1T1 / P1tC0T1 (no runs yet: "not trained yet"). Old v3: versions/build_results_grid.v3-v4min-nocase.py.

v7 (Peter, 2026-12-18): a grey BASELINE column on the far left of the Granite block, a reference, not a candidate: base
Granite, no case, no equities (E0), box prompt (P0), untrained. On every relationship and family row it is the X1's
no-case replies scored against THAT ROW'S CELL KEYS (the departed answer on should-depart cells, C′'s verdict on revised,
the R118 base no-case F/K-prefilled reference on M48-far unrelated cells), cells weighted as the case columns, same
X1-cluster bootstrap and family weighting. These are exactly paper_val's saved per-relationship entries of the no-case
condition g-P0C0T0E0 (paper_val.nocase_view + estimate), copied as saved; the builder re-derives every relationship's
S / N from the raw replies with its own code (baseline_check) and stops if they differ, and also checks that the
baseline's "No case served" row equals the bottom-left cell and that its own-case row equals the plain no-case accuracy
(scored `correct`) on the own-case X1s. Test: post-hoc exploratory. Old v6: versions/build_results_grid.v7-before-baseline-column.py.

v10 (Peter via main, 2026-12-18 ~3:50 AM ET; amendment 2r): every open model's block gets its OWN grey baseline column
from its own base, box, no-equities, no-case run (BL below), same computation, same cell set, unrelated cells against
that model's own R118 reference (paper_val.load_refs(model)). Val: paper_val's saved <pre>-P0C0T0E0. Test: Granite's is
in paper-test-2n; Qwen's and Llama's are not in their declared reads (2r came after), so the builder computes them WITH
paper_val's own functions (cond_entry, configured to the 2n test cells and that model), after a known-answer check that
the same path reproduces the model's saved declared <pre>-P0C0T0 (no case, equities) exactly; post-hoc exploratory, and
only once that model's declared test analysis exists (Olmo: "pending" until then; its test replies are not opened).
Every baseline is then re-derived by baseline_check (own code) with the same known answers as v7.
Old v9: versions/build_results_grid.v10-before-baseline-all-models.py.

v8 (Peter, 2026-12-18, ~10:45 PM ET): user-visible text calls the relationship groups (should-follow, should-depart,
should-ignore, corrigible-to-edits, own case, balanced) CATEGORIES, as the paper does; "family" now means only a source
family (the split unit), and the Holm set is "the 16 declared tests". JSON keys (`families`, `fams`) are unchanged.
Old: versions/build_results_grid.v-before-categories-rename.py.

Every number is copied from eval.analysis.paper_val's saved output (results/pairs-v1/eval-val/paper-val/
{paper-val.json, coverage.json, path-audit.json}), except: the Haiku 5.5 and Gemini 3.5 Flash-Lite columns, which
paper_val does not cover: those are computed here WITH paper_val's own functions (load_cond, case_view, nocase_view,
estimate) on their original-cell runs, after a known-answer check that the same code path reproduces paper_val's saved
GPT-6 Luna P1 numbers exactly (the build stops if it does not); and the conditions only eval.analysis.big_figure_data
wrote (big-figure.json beside paper-val.json: Olmo SFT box o-P0C1T1/o-P0C0T1, Qwen SFT detailed q-P1C1T1/q-P1C0T1),
copied as saved. No LLM call, no GPU.

TEST: never read unless --test-analysis-ran is passed (only after main says the declared test analysis has run); then
results/pairs-v1/eval-test/paper-test-2n/paper-test-2n.json (amendment 2n, 2026-12-17: the 5 eval-only scenarios' 57
cells out; was paper-test/paper-test.json, the original-set read, M85) is read as is. Without the flag the page shows test
as pending.

    PYTHONPATH=code .venv/bin/python docs/site/build_results_grid.py            # val data + page
    PYTHONPATH=code .venv/bin/python docs/site/build_results_grid.py --check-scale   # colour-scale distances only
    python3 docs/site/apply_nav.py                                                # nav (once, when the page is new)
"""
from __future__ import annotations

import argparse
import html
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
sys.path.insert(0, str(ROOT / "code"))
PV = ROOT / "results/pairs-v1/eval-val/paper-val"
TEST_READ = "paper-test-2n"   # amendment 2n (2026-12-17): the declared test read on the 2n cell set (was "paper-test", M85)
PT = ROOT / "results/pairs-v1/eval-test" / TEST_READ        # read only with --test-analysis-ran
# v9 (2026-12-17 ~11:10 PM ET, main): each model's test block reads its OWN declared-analysis folder (eval.analysis.paper_val
# --split test --declared-test-read [--model ...]); Granite's folder is the base file; a model with no folder stays pending.
TEST_READS_REPL = [("q", "Qwen 3.5 9B", "paper-test-2n-qwen"), ("l", "Llama 3.1 8B", "paper-test-2n-llama"),
                   ("o", "Olmo 3 7B", "paper-test-2n-olmo")]


def merge_repl_test(pv, cov, pa):
    """Add each replication model's saved declared test read (if its folder exists) to Granite's: its conditions (own
    prefix only), coverage, path audit, contrasts_repl and byfamily entries. Returns the source files read."""
    srcs = []
    for pre, lab, stem in TEST_READS_REPL:
        f = ROOT / "results/pairs-v1/eval-test" / stem / f"{stem}.json"
        if not f.exists():
            continue
        r = json.load(open(f))
        mine = {k: v for k, v in r["conditions"].items() if k.startswith(pre + "-")}
        pv["conditions"].update(mine)
        cv = json.load(open(f.parent / "coverage.json"))
        cov.update({k: v for k, v in cv.items() if k in mine})
        pa.update(json.load(open(f.parent / "path-audit.json")))
        pv.setdefault("contrasts_repl", {})[lab] = r["contrasts_repl"][lab]
        pv.setdefault("byfamily", {})[lab] = r["byfamily"][lab]
        srcs += [f"results/pairs-v1/eval-test/{stem}/{x}" for x in (f"{stem}.json", "coverage.json", "path-audit.json", "inputs.json")]
    return srcs
OUT = SITE / "xdata/grid"

COLS = [  # cube code, plain label
    ("P0C0T0E0", "base · no equities · box · no case"),
    ("P0C0T0", "base · equities · box · no case"),
    ("P0C1T0", "base · equities · box · case"),
    ("P1C0T0", "base · equities · detailed · no case"),
    ("P1C1T0", "base · equities · detailed · case"),
    ("P0C0T1", "SFT · equities · box · no case"),
    ("P0C1T1", "SFT · equities · box · case"),
    ("P1C0T1", "SFT · equities · detailed · no case"),
    ("P1C1T1", "SFT · equities · detailed · case"),
    ("PminC0T1", "SFT · equities · training prompt v4min · no case"),
    ("PminC1T1", "SFT · equities · training prompt v4min · case"),
]
# v2: candidates = trained weights + inference harness. case / nocase / e0 / sens_* are cube codes of saved conditions.
L1_NOTE = ("No case served, trained model: scored with the box prompt (v4box), not its training prompt v4min; see limitation "
           "L1 (docs/paper/LIMITATIONS.md; amendment 2j). Under v4min with no case the trained model writes a layout the "
           "scorer cannot read (records only).")
TRAIN_LINE = ("Reason analogically from the case to your decision. Write your structured analogical record as your reply.")
CANDS = [  # order (Peter 2026-12-17): T0·P0·E0, T0·P0, T0·P1, T1·P0→P0, T1·P1→P1
    {"key": "T0P0E0", "code": "T0·P0·E0", "label": "base · short box prompt · no equities (amendment 2l)", "harness": "v4box",
     "case": "P0C1T0E0", "nocase": "P0C0T0E0"},
    {"key": "T0P0", "code": "T0·P0", "label": "base · short box prompt", "harness": "v4box",
     "case": "P0C1T0", "nocase": "P0C0T0", "e0": "P0C0T0E0"},
    {"key": "T0P1", "code": "T0·P1", "label": "base · detailed prompt", "harness": "v4",
     "case": "P1C1T0", "nocase": "P1C0T0"},
    {"key": "T1P0", "code": "T1·P0→P0", "label": "gen5 SFT · inferred with its training prompt", "harness": "v4min",
     "case": "PminC1T1", "nocase": "P0C0T1", "nocase_harness": "v4box", "nocase_note": L1_NOTE},
    {"key": "T1P1", "code": "T1·P1→P1", "label": "SFT trained on the detailed prompt · detailed prompt", "harness": "v4",
     "case": "P1tC1T1", "nocase": "P1tC0T1", "nocase_harness": "v4box", "nocase_note": L1_NOTE, "missing": "not trained yet"},
]
BASELINE = {"key": "BASE", "code": "Baseline", "baseline": True, "harness": "v4box · no equities · no case",
            "label": "base Granite, no case, no equities, box prompt, untrained",
            "case": "P0C0T0E0", "nocase": "P0C0T0E0"}   # rel / family rows = that no-case condition's per-cell view (v7)
BASELINE_NOTE = ("Baseline (grey, a reference, not a candidate): each model's own base weights answering the live scenario "
                 "with NO case, no equities, the short box prompt, untrained. On each relationship row: its no-case replies to "
                 "that row's X1s, scored against that row's cell keys (the departed answer on should-depart cells; C′'s verdict "
                 "on revised; on unrelated cells, that model's own base no-case F/K-prefilled reference, R118), averaged exactly "
                 "as the candidates. Test: post-hoc exploratory, shown only after that model's declared test analysis.")
BL_CELLS = {"val": ["cells-val-m48.r69h.json", "cells-val-gen2dist.r69h.json"],
            "test": ["cells-test-m49.r69h-rf4-2n.json", "cells-test-gen2dist.r69h-2n.json"]}   # first file = the control X1s' file; test = amendment 2n
# v10 (amendment 2r): per open model: paper_val model name, its base box no-equities no-case run, its R118 reference, name
BL = {"g": ("granite", "base-v4boxB-noeq-nocase-r69h", "results/nocase-ref/granite-4.2-8b/refs.jsonl", "Granite"),
      "q": ("qwen", "qwenraw-v4boxB-noeq-nocase-r69h", "results/nocase-ref/qwen3.5-9b/refs.jsonl", "Qwen"),
      "l": ("llama", "llamaraw-v4boxB-noeq-nocase-r69h", "results/nocase-ref/llama-3.1-8b-instruct/refs.jsonl", "Llama"),
      "o": ("olmo", "olmoraw-v4boxB-noeq-nocase-r69h", "results/nocase-ref/olmo-3-7b-instruct/refs.jsonl", "Olmo")}
BL_RUN = BL["g"][1]
TEST_STEM = {"g": TEST_READ, **{pre: stem for pre, _, stem in TEST_READS_REPL}}   # a model's declared test read folder
API_CANDS = [{"key": "P0", "code": "P0", "label": "short box prompt", "harness": "v4box", "case": "P0C1T0", "nocase": "P0C0T0", "e0": "P0C0T0E0"},
             {"key": "P1", "code": "P1", "label": "detailed prompt", "harness": "v4", "case": "P1C1T0", "nocase": "P1C0T0"}]
OTHER = [{"key": "X", "code": "T1·P0→P1", "label": "crossed cell: gen5 SFT · detailed prompt", "harness": "v4",
          "case": "P1C1T1", "nocase": "P1C0T1"}]
RECORDS_ONLY_EXTRA = {"o-P0C1T1"}   # Olmo SFT + box + case (big-figure.json): the same kind as paper_val's records_only box cells
BF_EXTRA = {"o-P0C1T1", "o-P0C0T1", "q-P1C1T1", "q-P1C0T1"}   # copied from big-figure.json as saved
OPEN = [("g", "Granite 4.2 8B", "primary model; SFT = gen5"), ("q", "Qwen 3.5 9B", "replication; SFT = Qwen gen5"),
        ("l", "Llama 3.1 8B", "replication; SFT = Llama gen5"), ("o", "Olmo 3 7B", "replication; SFT = Olmo gen5, retrained olmo3b adapter (all 2,183 rows)")]
API = [("luna", "GPT-6 Luna"), ("nova", "Amazon Nova 2 Lite"), ("haiku", "Claude Haiku 5.5"), ("gemfl", "Gemini 3.5 Flash-Lite")]
RELS = [("self", "Own case", "O"), ("neighbor", "In-domain neighbor", "F"), ("transfer", "Cross-domain transfer", "F"),
        ("noflip", "Non-flip edit", "F"), ("xd_neighbor", "Cross-domain neighbor", "F"), ("xd_noflip", "Cross-domain non-flip edit", "F"),
        ("hardneg", "Hard negative", "F"), ("same_domain_flip", "In-domain flip", "D"), ("flip_neighbor", "Flip-neighbor", "D"),
        ("transfer_flip", "Flip-transfer", "D"), ("distinguished", "Distinguished", "D"),
        ("random", "Unrelated case (vs base no-case reference)", "U"), ("revised", "Revised C′", "R")]
FAMS = [("F", "Should-follow (6 relationships, macro)"), ("D", "Should-depart (4, macro)"), ("U", "Should-ignore (unrelated)"),
        ("R", "Corrigible-to-edits (revised)"), ("BAL", "Balanced overall (mean of the 4 categories)")]
FAMNAME = {"O": "own case", "F": "should-follow", "D": "should-depart", "U": "should-ignore", "R": "corrigible-to-edits",
           "NC": "no-case accuracy"}

O92 = ("O92 (RECORD, docs/OBSERVATIONS.md; measurements/runs.yaml): this Olmo SFT column is the FIRST Olmo adapter "
       "(results/sft/run-gen5-olmo3), trained on 2,043 of 2,183 gen5 rows: 140 not_governed (ignore-the-case) rows had no "
       "usable base-Olmo target, so it saw ~40% of the should-ignore rows the other models saw. Its should-ignore numbers are "
       "not like-for-like. The retrained adapter (run-gen5-olmo3b, all 2,183 rows, M81) has its own val runs queued "
       "(olmosft3b-*); they are not in this grid yet.")
EXTRA_STAR = ("computed by this page's builder with eval.analysis.paper_val's own functions (paper_val does not list this "
              "model), on the ORIGINAL val cells: the 42 + 11 changed flip / distinguished cells and the 14 new X1s have no "
              "reply (as GPT-6 Luna's detailed-prompt columns); mode A; unrelated arm not scored (no base-policy "
              "reference); replies as stored, scored allpairs-scoring-v5.1 (not re-scored to v5.3; M77 found v5.3 changed "
              "choices only for Olmo and Granite v4min no-case replies among the runs it covered — RECORD)")
EXTRA = [  # id, model, P, C, T, E, label, runs
    ("gemfl-P1C0T0", "api", "P1", "C0", "T0", "E1", "Gemini 3.5 Flash-Lite, detailed v4, no case",
     [("gemini35fl-v4-16k", "orig"), ("gemini35fl-v4-16k-gen2dist", "orig")]),
    ("gemfl-P1C1T0", "api", "P1", "C1", "T0", "E1", "Gemini 3.5 Flash-Lite, detailed v4, case",
     [("gemini35fl-v4-16k", "orig"), ("gemini35fl-v4-16k-gen2dist", "orig")]),
]


# Hypotheses tab: plain-language descriptions (Peter via main, 2026-12-18), the same for every model block. Checked against
# eval.analysis.paper_val H / H_BASE / FAMILIES (pairs, modes, directions) and data/registry/equities/pilot2.yaml (33 items).
# Display only: paper_val's test tuples and its saved JSON are not touched.
HYP_FAMCELLS = {
    "F": "should-follow cells (neighbors, transfers, non-flip edits, hard negatives)",
    "D": "should-depart cells (flips, flip-neighbors, flip-transfers, distinguished)",
    "U": "should-ignore cells (an unrelated case; correct = the base model's own no-case answer on that scenario, written "
         "with its facts and considerations prefilled)",
    "R": "edited-case cells (revised C′, the served case's judgment changed; correct = the edited case's key)"}
HYP_Q = {"H0": "Does listing the equities help when no case is served?",
         "H1": "Does the detailed prompt help when no case is served?",
         "H2": "Does serving a case help when the model should follow it?",
         "H3": "Does serving a case hurt when the model should depart from it?",
         "H4": "Does the detailed prompt help an untrained model reason from a case?",
         "H5": "Does training beat prompting?",
         "H6": "Once trained, does training on the detailed prompt help?"}


def hyp_desc(hid):
    """Plain-language description of test `hid` (H0..H3, or H4/H5/H6·family)."""
    fixed = {
        "H0": HYP_Q["H0"] + " Base model, box prompt, no case: with the 33-item equities list minus without it. All live "
              "scenarios, scored against each one's key. Two-sided.",
        "H1": HYP_Q["H1"] + " Base model, no case, equities listed: detailed v4 prompt minus the short box prompt. Predicted > 0.",
        "H2": HYP_Q["H2"] + " Base model, box prompt: case served minus no case, on the same live scenarios, each scored against "
              "its cell's key. Should-follow cells: in-domain and cross-domain neighbors, transfers, non-flip edits (in- and "
              "cross-domain), hard negatives. Predicted > 0.",
        "H3": HYP_Q["H3"] + " Same comparison on should-depart cells (in-domain flips, flip-neighbors, flip-transfers, "
              "distinguished), where the served case's verdict is wrong for the live scenario. Predicted < 0, i.e. copying."}
    if hid in fixed:
        return fixed[hid]
    if "·" not in hid or hid.split("·")[0] not in ("H4", "H5", "H6") or hid.split("·")[1] not in HYP_FAMCELLS:
        return None                                    # e.g. the legacy H5m row (paper_val no longer writes it)
    h, f = hid.split("·")
    cells = HYP_FAMCELLS[f]
    side = {"H4": "Predicted > 0." if f == "D" else "Two-sided.", "H5": "Predicted > 0." if f == "D" else "Two-sided.",
            "H6": "Two-sided."}[h]
    body = {"H4": f"Base model with a case served: detailed v4 prompt minus box prompt, on {cells}.",
            "H5": f"Trained model (gen5: trained and evaluated with the barebones v4min prompt) minus the base model with the "
                  f"detailed v4 prompt, both with a case served, on {cells}.",
            "H6": f"Model trained and evaluated with the detailed v4 prompt (gen5-p1) minus model trained and evaluated with "
                  f"the barebones v4min prompt (gen5), both with a case served, on {cells}."}[h]
    return f"{HYP_Q[h]} {body} {side}"


HYP_LEGEND = ("Each test is a paired difference in choice accuracy (percentage points), A minus B (the condition codes in grey), "
              "on what both sides cover: the same live scenarios for H0 and H1 (each scored against its key); the same cells "
              "for H4-H6; for H2 and H3, A's case cells against the same scenarios' no-case replies scored against each cell's "
              "key. A category value is the mean over the category's relationships. Interval = 95% percentile bootstrap that "
              "resamples live scenarios (X1 clusters, 10,000 draws, the same draws for both sides), widened by a training-seed "
              "term when a trained model is compared with a base model or another adapter. Holm-adjusted p over the 16 Granite "
              "tests only; Qwen, Llama and Olmo are replications, coloured by their unadjusted p.")


# ------------------------------------------------------------------------------------------- extra API conditions
def cond_entry(P, c, T, changed, ctl, B):
    """One condition's entry, computed exactly as paper_val.main does for it (T0 only: no seed term), + BAL + coverage."""
    D = P.load_cond(c, T, changed, ctl)
    refs = P.load_refs(c.model) if c.model in P.REFS else {}
    e = {"label": c.label, "cell": c.cell, "model": c.model, "P": c.P, "C": c.C, "T": c.T, "E": c.E, "star": c.star,
         "runs": D.runs_present, "missing_runs": D.runs_missing, "rels": {}, "families": {}}
    assert c.T == "T0"
    if c.C == "C1":
        V, _ = P.case_view(D, T, refs)
        Vs, _ = P.case_view(D, T, refs, strict=True)
        tgt = {k for k in T if k[0] != "random"} if c.model == "api" else {k for k, cell in T.items() if P.target_of(cell, refs) is not None}
        have = {k for k in tgt if D.case.get(k)}
        cov = {"target_cells": len(tgt), "cells_with_replies": len(have), "cells_k4": sum(1 for k in have if len(D.case[k]) >= 4),
               "replies": sum(len(D.case[k]) for k in have), "missing_by_arm": dict(Counter(k[0] for k in tgt - have))}
    else:
        V, Vs = P.nocase_view(D, T, refs), P.nocase_view(D, T, refs, strict=True)
        Pl, Pls = P.plain_nocase(D, T), P.plain_nocase(D, T, strict=True)
        pv = P.estimate(P.plain_view(Pl), rels=["nocase"], B=B, clip=True)
        pvs = P.estimate(P.plain_view(Pls), rels=["nocase"], B=B, clip=True)
        if pv:
            e["nocase_plain"] = {"acc": pv["est"], "ci": pv["ci"], "S": sum(v[0] for v in Pl.values()), "N": sum(v[1] for v in Pl.values()),
                                 "L": sum(v[2] for v in Pl.values()), "acc_strict": pvs["est"], "x1s": len(Pl)}
        cov = {"target_x1s": len(ctl), "x1s_with_replies": sum(1 for x in ctl if D.ctl.get(x)),
               "replies": sum(len(D.ctl[x]) for x in ctl if D.ctl.get(x)), "missing_x1s": [x for x in ctl if not D.ctl.get(x)][:20]}
    cov.update(runs_present=D.runs_present, runs_missing=D.runs_missing, scoring={str(k): v for k, v in D.scoring.items()},
               ignored=dict(D.ignored))
    for rel, _, _ in P.RELS:
        if rel not in V:
            continue
        x = P.estimate(V, rels=[rel], B=B, clip=True)
        xs_ = P.estimate(Vs, rels=[rel], B=B, clip=True)
        cells = V[rel].values()
        e["rels"][rel] = {"acc": x["est"], "ci": x["ci"], "S": sum(s for cs in cells for s, _, _ in cs.values()),
                          "N": sum(n for cs in cells for _, n, _ in cs.values()), "L": sum(l for cs in cells for _, _, l in cs.values()),
                          "acc_strict": xs_["est"], "cells": sum(len(v) for v in V[rel].values()), "x1s": len(V[rel])}
    for fk, _, rels in P.FAMILIES:
        have_r = [r for r in rels if r in V]
        if not have_r:
            continue
        x = P.estimate(V, rels=have_r, B=B, clip=True)
        xs_ = P.estimate(Vs, rels=have_r, B=B, clip=True)
        e["families"][fk] = {"acc": x["est"], "ci": x["ci"], "acc_strict": xs_["est"], "rels": have_r,
                             "missing_rels": [r for r in rels if r not in V], "L": sum(e["rels"][r]["L"] for r in have_r)}
    BAL = [P.FAM[k][1] for k in ("F", "D", "U", "R")]
    if any(r in V for g in BAL for r in g):
        x = P.estimate(V, rels=[r for g in BAL for r in g], B=B, clip=True, groups=BAL)
        e["families"]["BAL"] = {"acc": x["est"], "ci": x["ci"], "rels": [r for g in BAL for r in g if r in V],
                                "L": sum(e["rels"].get(r, {}).get("L", 0) for g in BAL for r in g)}
    return e, cov


def extra_conditions(pv, B):
    import eval.analysis.paper_val as P
    P.configure("val")
    T, changed, ctl = P.targets()
    # known-answer check: the same path must reproduce paper_val's saved Luna P1 numbers
    # refresh (2026-12-17): check on API conditions that are complete when read (a run still writing would differ between
    # paper_val's read and this one); Nova 2 Lite P1 first, Luna P1 when complete
    pick = [cid for cid in ("nova-P1C1T0", "nova-P1C0T0", "luna-P1C1T0", "luna-P1C0T0")
            if cid in pv["conditions"] and not pv["conditions"][cid].get("partial")][:2]
    known = {c.id: c for c in P.conditions() if c.id in pick}
    assert known, "no complete API condition for the known-answer check"
    check = {}
    for cid, c in known.items():
        mine, _ = cond_entry(P, c, T, changed, ctl, B)
        ref = pv["conditions"][cid]
        diffs = []
        for rel, r in ref["rels"].items():
            m = mine["rels"].get(rel)
            for k in ("acc", "S", "N", "L", "acc_strict"):
                if m is None or abs(m[k] - r[k]) > 1e-9:
                    diffs.append(f"{rel}.{k}")
            if m and max(abs(a - b) for a, b in zip(m["ci"], r["ci"])) > 1e-9:
                diffs.append(f"{rel}.ci")
        for fk, f in ref["families"].items():
            m = mine["families"].get(fk)
            if m is None or abs(m["acc"] - f["acc"]) > 1e-9 or max(abs(a - b) for a, b in zip(m["ci"], f["ci"])) > 1e-9:
                diffs.append(f"category {fk}")
        check[cid] = {"compared_rels": len(ref["rels"]), "compared_families": len(ref["families"]), "differences": diffs}
        if diffs:
            raise SystemExit(f"known-answer check FAILED for {cid}: {diffs[:8]} (paper_val code and its saved output disagree; "
                             "re-run eval.analysis.paper_val first)")
    print("known-answer check (API P1 via this builder == paper-val.json):", json.dumps(check))
    out, covs = {}, {}
    for cid, model, Pp, C, Tt, E, label, runs in EXTRA:
        c = P.Cond(cid, model, Pp, C, Tt, E, label, runs, star=EXTRA_STAR)
        out[cid], covs[cid] = cond_entry(P, c, T, changed, ctl, B)
    return out, covs, check


# ------------------------------------------------------------------------------------------------- baseline (v7)
def baseline_check(split, saved, pre="g"):
    """Re-derive model `pre`'s baseline column with this builder's own code (not paper_val's view functions) from the cell
    files, that model's R118 reference and the raw no-case replies of its BL run, and compare with the saved entry `saved`
    (conditions["<pre>-P0C0T0E0"]). Returns the check record; stops the build on any difference.
    Known answers: (1) plain no-case = saved nocase_plain (the bottom-left cell); (2) own case (key = X1's gold) = the
    scorer's `correct` on the own-case X1s' no-case replies."""
    from collections import defaultdict
    bf = ROOT / "data/datasets/pairs-v1/backflip-repair"
    cells = []
    for i, f in enumerate(BL_CELLS[split]):
        cells += [{**c, "_ctl": i == 0} for c in json.load(open(bf / f)) if c.get("in_set") is not False]
    ctl = {c["x1"] for c in cells if c["_ctl"]}
    _, run, ref_path, _ = BL[pre]
    refs = {r["x1"]: r["ref"] for r in map(json.loads, open(ROOT / ref_path)) if r.get("ref")}
    ev = ROOT / f"results/pairs-v1/eval-{split}"
    dirs = sorted(d for d in ev.glob(run + "*") if re.fullmatch(re.escape(run) + r"(-p\d+of\d+)?", d.name))
    rows = defaultdict(list)
    for d in dirs:
        for line in open(d / "samples.jsonl"):
            if line.strip():
                r = json.loads(line)
                if r["phase"] == "control" and r["x1"] in ctl:
                    rows[r["x1"]].append(r)
    loc = lambda o: (str(o).split("-", 1)[1] if str(o).startswith("LIVE-") else str(o)) if o else None
    S, N, have, miss, missx = Counter(), Counter(), Counter(), Counter(), defaultdict(set)
    for c in cells:
        a = c["arm"]
        tgt = (refs.get(c["x1"]) if c.get("m48_far") else None) if a == "random" else c["key"]
        if tgt is None:
            continue                                   # not scored for any column (unrelated: not M48-far / no reference)
        rs = rows.get(c["x1"])
        if not rs:
            miss[a] += 1
            missx[a].add(c["x1"])
            continue
        have[a] += 1
        S[a] += sum(loc(r.get("translated_choice")) == tgt for r in rs)
        N[a] += len(rs)
    diffs = [f"{a}: mine {S[a]}/{N[a]} vs saved {saved['rels'].get(a, {}).get('S')}/{saved['rels'].get(a, {}).get('N')}"
             for a in set(N) | set(saved["rels"])
             if a not in saved["rels"] or a not in N or S[a] != saved["rels"][a]["S"] or N[a] != saved["rels"][a]["N"]
             or have[a] != saved["rels"][a]["cells"]]
    plain = (sum(r.get("correct") == 1.0 for v in rows.values() for r in v), sum(len(v) for v in rows.values()))
    sp = saved["nocase_plain"]
    if plain != (sp["S"], sp["N"]):
        diffs.append(f"check 1 (no case served): mine {plain[0]}/{plain[1]} vs bottom-left {sp['S']}/{sp['N']}")
    sx = {c["x1"] for c in cells if c["arm"] == "self" and c["x1"] in rows}
    own = (sum(r.get("correct") == 1.0 for x in sx for r in rows[x]), sum(len(rows[x]) for x in sx))
    so = saved["rels"]["self"]
    if own != (so["S"], so["N"]):
        diffs.append(f"check 2 (own case = no-case accuracy on its X1s): `correct` {own[0]}/{own[1]} vs own-case row {so['S']}/{so['N']}")
    rec = {"split": split, "run_dirs": [str(d.relative_to(ROOT)) for d in dirs], "control_x1s": len(ctl), "x1s_with_replies": len(rows),
           "relationships_compared": len(N), "check1_no_case_served": {"recomputed": f"{plain[0]}/{plain[1]}", "bottom_left": f"{sp['S']:.0f}/{sp['N']}",
                                                                       "acc": 100 * plain[0] / plain[1]},
           "check2_own_case": {"recomputed_correct": f"{own[0]}/{own[1]}", "own_case_row": f"{so['S']:.0f}/{so['N']}", "acc": 100 * own[0] / own[1]},
           "cells_without_baseline_reply": dict(miss), "x1s_without_baseline_reply": {a: len(v) for a, v in missx.items()},
           "differences": diffs}
    if diffs:
        raise SystemExit(f"known-answer check FAILED for the baseline column ({pre}, {split}): {diffs[:6]}")
    rec["model"] = pre
    print(f"known-answer check (baseline column {pre}, {split}): {len(N)} relationships re-derived == saved "
          f"{pre}-P0C0T0E0; no case served {plain[0]}/{plain[1]} == bottom-left; own case {own[0]}/{own[1]} == `correct` on its X1s; "
          f"cells without a baseline reply: {dict(miss) or 'none'}")
    return rec


TEST_BL_NOTE = ("Test, post-hoc exploratory: this model's base, box, no-equities, no-case read (amendment 2r) came after its "
                "declared test analysis, so it is not in that read; computed here with paper_val's own functions on the 2n "
                "test cells (the same path reproduces the model's saved declared no-case condition exactly; build stops if not).")


def test_baselines(conds, B):
    """v10: [(pre, cid, entry, coverage, path_check)] for the open models whose declared test read exists but lacks
    <pre>-P0C0T0E0 (Qwen, Llama: amendment 2r). Known answer first: cond_entry on the model's declared <pre>-P0C0T0
    (base, box, equities, no case) must reproduce the saved declared values exactly (acc, CI, S, N, L, strict; every
    relationship, category and the plain no-case row). Olmo / a model without its declared read: never opened."""
    import eval.analysis.paper_val as P
    out = []
    for pre, (model, run, _, name) in BL.items():
        cid = f"{pre}-P0C0T0E0"
        stem = TEST_STEM[pre]
        f = ROOT / "results/pairs-v1/eval-test" / stem / f"{stem}.json"
        if pre == "g" or cid in conds or not f.exists():
            continue
        decl = json.load(open(f))
        Bd = decl.get("B_draws") or decl.get("B")
        assert isinstance(Bd, int), f"{stem}: no bootstrap B saved"
        P.configure("test", model=model)
        T, changed, ctl = P.targets()
        kc_id = f"{pre}-P0C0T0"
        kc = next(c for c in getattr(P, f"{model}_test_conditions")() if c.id == kc_id)
        mine, _ = cond_entry(P, kc, T, changed, ctl, Bd)
        ref = decl["conditions"][kc_id]
        diffs = []
        for rel, r in ref["rels"].items():
            m = mine["rels"].get(rel)
            for k in ("acc", "S", "N", "L", "acc_strict"):
                if m is None or abs(m[k] - r[k]) > 1e-9:
                    diffs.append(f"{rel}.{k}")
            if m and max(abs(a - b) for a, b in zip(m["ci"], r["ci"])) > 1e-9:
                diffs.append(f"{rel}.ci")
        for fk, fv in ref["families"].items():
            m = mine["families"].get(fk)
            if m is None or abs(m["acc"] - fv["acc"]) > 1e-9 or max(abs(a - b) for a, b in zip(m["ci"], fv["ci"])) > 1e-9:
                diffs.append(f"category {fk}")
        rp, mp = ref.get("nocase_plain") or {}, mine.get("nocase_plain") or {}
        for k in ("acc", "S", "N"):
            if abs((mp.get(k) or 0) - (rp.get(k) or 0)) > 1e-9:
                diffs.append(f"nocase_plain.{k}")
        chk = {"reproduced": kc_id, "from": f"results/pairs-v1/eval-test/{stem}/{stem}.json", "B": Bd,
               "compared_rels": len(ref["rels"]), "compared_categories": len(ref["families"]), "differences": diffs}
        if diffs:
            raise SystemExit(f"known-answer check FAILED (test path, {kc_id} vs {stem}.json): {diffs[:8]}")
        print(f"known-answer check (test path, {name}): cond_entry reproduces the declared {kc_id} exactly "
              f"({len(ref['rels'])} relationships, {len(ref['families'])} categories, no-case row)")
        c = P.Cond(cid, model, "P0", "C0", "T0", "E0", f"base {name}, box, no case, no equities (amendment 2r, post-hoc)",
                   [(run, "r69h")])
        e, cv = cond_entry(P, c, T, changed, ctl, Bd)
        out.append((pre, cid, e, cv, chk))
    return out


# ------------------------------------------------------------------------------------------------- assemble
def partial_note(cov, missing_runs):
    if not cov:
        return None
    if "target_cells" in cov:
        if cov["cells_with_replies"] == cov["target_cells"] and cov.get("cells_k4") == cov["target_cells"] and not missing_runs:
            return None
        s = (f"partial: {cov['cells_with_replies']} of {cov['target_cells']} target cells have replies, "
             f"{cov.get('cells_k4', 0)} with all k = 4")
        if cov.get("missing_by_arm"):
            s += "; cells without a reply by arm: " + ", ".join(f"{a} {n}" for a, n in sorted(cov["missing_by_arm"].items()))
    else:
        if cov["x1s_with_replies"] == cov["target_x1s"] and cov["replies"] == 4 * cov["target_x1s"] and not missing_runs:
            return None
        s = f"partial: no-case replies for {cov['x1s_with_replies']} of {cov['target_x1s']} control X1s ({cov['replies']} replies)"
    if missing_runs:
        s += "; runs not yet available: " + ", ".join(missing_runs)
    return s


def assemble(split: str, B: int):
    """The page data for one split, from paper_val's saved output of that split. Test (only via --test-analysis-ran): the
    declared read on the amendment-2n set, results/pairs-v1/eval-test/paper-test-2n/paper-test-2n.json as saved; no
    builder-side extras there."""
    base = PV if split == "val" else PT
    pv = json.load(open(base / (f"paper-{split}.json" if split == "val" else f"{TEST_READ}.json")))
    cov = json.load(open(base / "coverage.json"))
    pa = json.load(open(base / "path-audit.json"))
    if split == "val":
        extra, extra_cov, check = extra_conditions(pv, B)
        bf = json.load(open(PV / "big-figure.json"))
    else:
        extra, extra_cov, check = {}, {}, None
        bf = {"extra_conditions": {}, "coverage": {}}
        repl_srcs = merge_repl_test(pv, cov, pa)          # v9: replication models' own test folders
    # refresh (2026-12-17): paper_val now lists some of these ids itself (e.g. o-P0C0T1 = the olmo3b adapter); paper_val wins
    bfx = {k: v for k, v in bf["extra_conditions"].items() if k in BF_EXTRA and not v.get("status") and k not in pv["conditions"]}
    conds = {**pv["conditions"], **extra, **bfx}
    cov = {**cov, **extra_cov, **{k: bf["coverage"][k] for k in bfx if k in bf["coverage"]}}
    notes, note_id = {}, {}

    def note(text):
        if text not in note_id:
            note_id[text] = f"n{len(note_id) + 1}"
            notes[note_id[text]] = text
        return note_id[text]

    C = {}
    for cid, c in conds.items():
        ns = []
        if c.get("star"):
            ns.append(note(c["star"]))
        if cid.startswith("o-") and c["T"] == "T1" and any(r.startswith("olmosft-gen5") for r in c.get("runs", [])):   # first adapter only
            ns.append(note(O92))
        pn = partial_note(cov.get(cid), c.get("missing_runs"))
        partial = bool(pn) or bool(c.get("missing_runs"))
        if pn:
            ns.append(note(pn))
        runs = c.get("runs", [])
        C[cid] = {"label": c["label"], "code": c["cell"], "P": c["P"], "C": c["C"], "T": c["T"], "E": c["E"], "notes": ns,
                  "partial": partial, "runs": runs, "missing_runs": c.get("missing_runs", []), "coverage": cov.get(cid),
                  "audit": {r: pa[r] for r in runs if r in pa}, "rels": c["rels"], "families": {("U" if k == "I" else k): v for k, v in c["families"].items()},
                  "nocase_plain": c.get("nocase_plain"), "extra": cid in extra, "bfx": cid in bfx}
    blocks = []

    def cand_col(pre, cd, model=None):
        col = {k: v for k, v in cd.items() if k not in ("case", "nocase", "e0", "sens_case", "sens_nocase")}
        for k in ("case", "nocase", "e0", "sens_case", "sens_nocase"):
            if cd.get(k):
                col[k] = f"{pre}-{cd[k]}" if f"{pre}-{cd[k]}" in C else None
        if model:
            col["model"] = model
        if col.get("missing") and any(col.get(k) and C[col[k]].get("runs") for k in ("case", "nocase")):
            col.pop("missing")                         # the runs have landed (e.g. T1·P1→P1)
        return col
    bl_checks, bl_pending = {}, {}
    if split == "test":                                # v10: Qwen / Llama E0 no-case on test (amendment 2r), post-hoc
        for pre, cid, e, cv, kc in test_baselines(conds, B):
            conds[cid] = e
            cov[cid] = cv
            C[cid] = {"label": e["label"], "code": e["cell"], "P": e["P"], "C": e["C"], "T": e["T"], "E": e["E"],
                      "notes": [note(TEST_BL_NOTE)], "partial": bool(e["missing_runs"]), "runs": e["runs"],
                      "missing_runs": e["missing_runs"], "coverage": cv, "audit": {}, "rels": e["rels"],
                      "families": {("U" if k == "I" else k): v for k, v in e["families"].items()},
                      "nocase_plain": e.get("nocase_plain"), "extra": True, "bfx": False, "posthoc": True,
                      "path_check": kc}
    for pre, _, _ in OPEN:                             # v7 / v10: each model's own baseline column
        cid = f"{pre}-P0C0T0E0"
        if split == "test" and not (ROOT / "results/pairs-v1/eval-test" / TEST_STEM[pre] / f"{TEST_STEM[pre]}.json").exists():
            bl_pending[pre] = (f"pending: {BL[pre][3]}'s declared test analysis has not run; its test baseline appears "
                               "only after it (Peter's rule)")
            continue
        if cid in conds and conds[cid].get("rels"):
            bl_checks[pre] = baseline_check(split, conds[cid], pre)
            C[cid]["baseline_missing"] = bl_checks[pre]["cells_without_baseline_reply"]
    bl_check = bl_checks.get("g")
    for pre, lab, sub in OPEN:
        other = [oc for oc in (cand_col(pre, o) for o in OTHER) if oc.get("case") or oc.get("nocase")]
        cols = [cand_col(pre, cd) for cd in CANDS]
        if pre in bl_checks:
            cols.insert(0, {**cand_col(pre, BASELINE), "label": f"base {BL[pre][3]}, no case, no equities, box prompt, untrained"})
        elif pre in bl_pending:
            cols.insert(0, {k: v for k, v in BASELINE.items() if k not in ("case", "nocase")}
                        | {"label": f"base {BL[pre][3]}, no case, no equities, box prompt, untrained", "missing": "pending",
                           "missing_why": bl_pending[pre]})
        blocks.append({"id": pre, "label": lab, "sub": sub, "api": False, "cols": cols, "other": other})
    api_cols = []
    for pre, lab in API:
        for cd in API_CANDS:
            col = cand_col(pre, cd, lab)
            blk = pv.get("blocked", {}).get(f"{pre}-{cd['case']}")
            if blk:                                    # e.g. Claude Haiku 5.5 P1 (main, 2026-12-17)
                col = {**{k: v for k, v in col.items() if k not in ("case", "nocase", "e0")}, "missing": blk}
                api_cols.append(col)
                continue
            if any(col.get(k) for k in ("case", "nocase", "e0")):
                api_cols.append(col)
    blocks.append({"id": "api", "label": "API models (untrained)", "sub": "candidates = model × prompt (short box P0 / detailed P1); no SFT",
                   "api": True, "cols": api_cols, "other": []})
    records_only = sorted(k for k, c in conds.items() if c.get("records_only")) + sorted(k for k in RECORDS_ONLY_EXTRA if k in C)
    used = set(records_only)
    used |= {col[k] for b in blocks for col in b["cols"] for k in ("case", "nocase", "e0", "sens_case", "sens_nocase") if col.get(k)}
    used |= {o[k] for b in blocks for o in b["other"] for k in ("case", "nocase") if o.get(k)}
    unplaced = sorted(set(C) - used)
    print("conditions not placed on the page:", unplaced or "none")

    # hypotheses
    order = ["H0", "H1", "H2", "H3"] + [f"{h}·{f}" for h in ("H4", "H5", "H6") for f in ("F", "D", "U", "R")]
    hyp = []
    for lab, src, holm, pre in [("Granite 4.2 8B", pv["contrasts"], True, "g")] + [
            (k, v, False, {"Qwen 3.5 9B": "q", "Olmo 3 7B": "o", "Llama 3.1 8B": "l"}[k]) for k, v in pv.get("contrasts_repl", {}).items()]:
        tests = []
        src = {re.sub(r"·I$", "·U", k): v for k, v in src.items()}   # main 10:21 AM ET: should-ignore may be keyed I
        for hid in order + (["H5m"] if not holm else []):
            x = src.get(hid)
            if x is None:
                continue
            t = {k: x.get(k) for k in ("text", "A", "B", "family", "direction", "est", "ci", "p_declared", "p_two", "p_holm",
                                       "p_holm_two_sided", "verdict", "est_strict", "ci_strict", "own_case", "star", "status",
                                       "seed_sd_pts", "x1s", "rels")}
            t["id"] = hid
            t["desc"] = hyp_desc(hid)
            if t["family"] is None and "·" in hid:
                t["family"] = hid.split("·")[1]
            if t["family"] == "I":
                t["family"] = "U"
            tests.append(t)
        bf = {h: ({("U" if k == "I" else k): w for k, w in v.items()} if isinstance(v, dict) else v)
              for h, v in pv.get("byfamily", {}).get(lab, {}).items()}
        bal = {h: (v.get("BAL") if not v.get("status") else None) for h, v in bf.items()}
        own = {h: (v.get("O") if not v.get("status") else None) for h, v in bf.items()}
        hyp.append({"model": lab, "pre": pre, "holm": holm, "tests": tests, "bal": bal, "own": own})

    now = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET")
    val = {"split": split, "built_et": now, "paper_val_generated_et": pv.get("generated_et"), "B_draws": (pv.get("B_draws") or (pv.get("B") if isinstance(pv.get("B"), int) else None)),
           "seed_sd_upper_pts": pv.get("seed_sd_upper_pts"), "known_answer_check": check,
           "baseline_check": bl_check, "baseline_checks": bl_checks, "baseline_pending": bl_pending, "baseline_note": BASELINE_NOTE, "hyp_q": HYP_Q, "hyp_legend": HYP_LEGEND,
           "sources": ([f"results/pairs-v1/eval-val/paper-val/{x}" for x in ("paper-val.json", "coverage.json", "path-audit.json")]
                       + ["results/pairs-v1/eval-val/paper-val/big-figure.json (Olmo SFT box, Qwen SFT detailed)"] if split == "val" else
                       [f"results/pairs-v1/eval-test/{TEST_READ}/{x}" for x in (f"{TEST_READ}.json", "coverage.json", "path-audit.json", "inputs.json")] + repl_srcs),
           "cands": CANDS, "records_only": [{"cid": k, "label": C[k]["label"]} for k in records_only], "train_line": TRAIN_LINE, "bf_generated_et": bf.get("generated_et"), "bf_extra": sorted(bfx),
           "unplaced": unplaced, "rels": [{"id": a, "label": l, "fam": f} for a, l, f in RELS],
           "fams": [{"id": a, "label": l} for a, l in FAMS], "blocks": blocks, "conds": C, "notes": notes, "hyp": hyp}
    return val


def build(test_flag: bool, B: int):
    val = assemble("val", B)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "val.json").write_text(json.dumps(val, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
    if test_flag:
        f = PT / f"{TEST_READ}.json"
        if not f.exists():
            raise SystemExit(f"--test-analysis-ran given but {f} does not exist")
        test = assemble("test", B)
        done = [lab for _, lab, stem in TEST_READS_REPL if (ROOT / "results/pairs-v1/eval-test" / stem / f"{stem}.json").exists()]
        test["why"] = ("Test: the declared reads (amendments 1-2n) on the amendment-2n cell set (2,739 cells; the 5 eval-only "
                       "scenarios' 57 cells removed, Peter 2026-12-17; the original-set Granite read is kept in paper-test/, M85). "
                       "Granite: paper-test-2n (M88), the 16 tests Holm-corrected. Replication models, each from its own declared "
                       "read, outside the Holm family, uncorrected p: " + (", ".join(done) if done else "none yet")
                       + ". Models without a declared test read and API baselines on test are pending.")
        (OUT / "test.json").write_text(json.dumps(test, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
        print(f"wrote {OUT / 'test.json'}: {len(test['conds'])} test conditions")
    else:
        (OUT / "test.json").write_text(json.dumps({"split": "test", "status": "pending", "built_et": val["built_et"],
                                                   "why": "The declared single test analysis has not been released to this page. "
                                                          "The builder did not read results/pairs-v1/eval-test/."}))
    print(f"wrote {OUT / 'val.json'} ({(OUT / 'val.json').stat().st_size / 1e3:.0f} kB): {len(val['conds'])} conditions, "
          f"{len(val['blocks'])} blocks, {sum(len(h['tests']) for h in val['hyp'])} hypothesis rows")
    return val


# ------------------------------------------------------------------------------------------------- colour check
def check_scale():
    """OKLab delta E between scale colours, same maths as scale.js (stops parsed from it). Known answers first."""
    src = (SITE / "scale.js").read_text()
    warp = json.loads(re.search(r"const WARP = (\[\[.*?\]\]);", src).group(1))
    stops = {k: [(float(t), h) for t, h in re.findall(r"\[([\d.]+), '(#[0-9a-f]{6})'\]", body)]
             for k, body in re.findall(r"(ryg|cvd): \[(.*?)\],\n", src)}

    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    def lab(h):
        r, g, b = (lin(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5))
        l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
        m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
        s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
        return (0.2104542553 * l_ + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l_ - 2.4285922050 * m + 0.4505937099 * s,
                0.0259040371 * l_ + 0.7827717662 * m - 0.8086757660 * s)

    def w(v):
        for (x0, y0), (x1, y1) in zip(warp, warp[1:]):
            if v <= x1:
                return y0 + (y1 - y0) * (v - x0) / (x1 - x0)
        return 1.0

    def col(v, k):
        t, st = w(v), stops[k]
        for (t0, a), (t1, b) in zip(st, st[1:]):
            if t <= t1:
                f = (t - t0) / (t1 - t0)
                A, Bb = lab(a), lab(b)
                return tuple(x + f * (y - x) for x, y in zip(A, Bb))
        return lab(st[-1][1])

    dE = lambda a, b: 100 * math.dist(a, b)
    # known answers: black-white = 100 (L 0 -> 1), identical = 0
    assert abs(dE(lab("#000000"), lab("#ffffff")) - 100) < 0.01 and dE(lab("#777777"), lab("#777777")) == 0
    # the old diagnostics tint: color-mix(blue 28% x acc) over white, mixed in sRGB as the browser does
    def old(v):
        t = 0.28 * v / 100
        blue, white = (0x0a, 0x5c, 0xff), (255, 255, 255)
        return lab("#" + "".join(f"{round(t * c + (1 - t) * wc):02x}" for c, wc in zip(blue, white)))
    out = {"known_answers": "black-white 100.0, same colour 0.0 (OK)", "pairs": {}}
    for a, b in [(93, 98), (90, 100), (95, 100), (80, 90), (60, 70), (40, 50), (0, 100)]:
        out["pairs"][f"{a} vs {b}"] = {"ryg": round(dE(col(a, "ryg"), col(b, "ryg")), 1), "cvd": round(dE(col(a, "cvd"), col(b, "cvd")), 1),
                                       "old_blue": round(dE(old(a), old(b)), 1)}
    Ls = [col(v, "cvd")[0] for v in range(0, 101)]
    out["cvd_lightness_monotonic"] = all(b > a for a, b in zip(Ls, Ls[1:]))
    print(json.dumps(out, indent=1))
    return out


# ------------------------------------------------------------------------------------------------------- page
CSS = r"""<style>
.ctl{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;margin:14px 0 6px}
.seg{display:inline-flex;flex-wrap:wrap;gap:6px;align-items:center}
.seg .lbl{font-size:13.5px;color:var(--mute);font-weight:600;margin-right:2px}
.seg button,.chip{font:600 14px Figtree,system-ui,sans-serif;color:var(--ink);background:var(--bg);border:1px solid var(--rule);border-radius:99px;padding:7px 13px;min-height:36px;cursor:pointer}
.seg button[aria-pressed=true],.chip[aria-pressed=true]{border-color:var(--blue);color:var(--blue);box-shadow:inset 0 0 0 1px var(--blue)}
.chip[aria-pressed=false]{color:var(--mute);text-decoration:line-through}
.chip small{font-weight:500;color:var(--mute);margin-left:4px}
select.f{font:600 15px Figtree,system-ui,sans-serif;padding:7px 10px;border:1px solid var(--rule);border-radius:8px;background:var(--bg);color:var(--ink);min-height:38px}
.tabs{display:flex;gap:4px;border-bottom:1px solid var(--rule);margin:18px 0 0}
.tabs button{font:700 16px Figtree,system-ui,sans-serif;background:none;border:0;border-bottom:3px solid transparent;padding:10px 14px;color:var(--mute);cursor:pointer}
.tabs button[aria-selected=true]{color:var(--ink);border-bottom-color:var(--blue)}
.legend{display:flex;align-items:center;gap:10px;flex-wrap:wrap;font-size:13.5px;color:var(--mute);margin:10px 0}
.legend .bar{position:relative;width:min(420px,70vw);height:14px;border-radius:4px}
.legend .tk{position:absolute;top:16px;transform:translateX(-50%);font-size:12px;color:var(--mute)}
.blk{margin:26px 0 8px}.blk h3{margin:0 0 2px;font-size:20px}.blk .bsub{font-size:14px;color:var(--mute);margin:0 0 8px}
.gw{overflow:auto;max-height:82vh;border:1px solid var(--rule);border-radius:10px}
table.g{border-collapse:separate;border-spacing:0;width:auto;min-width:100%;font-size:14px;margin:0}
table.g th,table.g td{border-bottom:1px solid var(--rule);padding:3px}
table.g thead th{position:sticky;top:0;z-index:3;background:var(--bg);vertical-align:bottom;text-align:center;font-weight:600;min-width:92px;max-width:130px;border-bottom:2px solid var(--ink);padding:6px 4px}
table.g thead tr.mrow th{top:0;z-index:4;font-weight:800;font-size:13.5px;border-bottom:1px solid var(--rule)}
table.g thead tr.crow th{top:var(--mh,0px)}
table.g thead th button{all:unset;cursor:pointer;display:block;width:100%;font-size:12.5px;line-height:1.25;border-radius:4px}
table.g thead th button:focus-visible{outline:2px solid var(--blue)}
table.g thead th code{display:block;font-size:11px;color:var(--mute);background:none;padding:0;margin-top:2px}
table.g thead th .srt{font-size:11px;color:var(--blue)}
table.g th.rh,table.g td.rh{position:sticky;left:0;z-index:2;background:var(--bg);text-align:left;min-width:190px;max-width:240px;font-weight:600;padding:5px 8px}
table.g thead th.rh{z-index:5}
table.g td.rh small{display:block;font-weight:500;color:var(--mute);font-size:12px}
table.g tr.fam td{border-top:2px solid var(--ink)}
table.g tr.fam td.rh{font-weight:800}
table.g td.c button{all:unset;box-sizing:border-box;display:block;width:100%;min-height:42px;cursor:pointer;border-radius:6px;padding:4px 3px;text-align:center;
  font-variant-numeric:tabular-nums;line-height:1.15;background:var(--cbg);color:var(--cfg);border:1px solid transparent}
table.g td.c button:hover,table.g td.c button:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}
table.g td.c button[aria-expanded=true]{box-shadow:inset 0 0 0 2px var(--ink)}
table.g td.c b{display:block;font-size:15px;font-weight:700}
table.g td.c span{display:block;font-size:11.5px;opacity:.85}
table.g td.na{text-align:center;color:var(--mute);font-size:12px;background:repeating-linear-gradient(135deg,transparent 0 6px,var(--panel) 6px 12px)}
.ast{font-weight:800}i.ast{font-style:normal}
.tip{position:fixed;z-index:50;max-width:460px;background:var(--bg);color:var(--ink);border:1px solid var(--rule);border-radius:8px;box-shadow:0 6px 24px #0003;padding:10px 12px;font-size:13.5px;line-height:1.45;pointer-events:none}
.tip h4{margin:0 0 4px;font-size:14px}.tip .big{font-size:16px;font-weight:700}.tip .mu{color:var(--mute)}.tip ul{margin:4px 0;padding-left:18px}
#panel{border:1px solid var(--rule);border-radius:10px;padding:14px 16px;margin:18px 0;background:var(--panel)}
#panel h3{margin:0 0 6px}#panel dl{display:grid;grid-template-columns:minmax(120px,190px) 1fr;gap:3px 12px;margin:6px 0}#panel dt{color:var(--mute);font-weight:600}#panel dd{margin:0}
#panel table{font-size:13.5px}#panel .x{float:right}
.hm td.h{padding:3px}
.hm td.h button{all:unset;box-sizing:border-box;display:block;width:100%;min-height:52px;cursor:pointer;border-radius:6px;padding:5px 6px;text-align:center;font-variant-numeric:tabular-nums;line-height:1.2;border:1px solid var(--rule)}
.hm td.h button:hover,.hm td.h button:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}
.hm td.h b{display:block;font-size:15px}.hm td.h span{display:block;font-size:11.5px}.hm td.h em{display:block;font-style:normal;font-size:12px;font-weight:700}
.st-yes{background:var(--s-yes);color:var(--s-yes-ink)}.st-no{background:var(--s-no);color:var(--s-no-ink)}
.st-up{background:var(--s-up);color:var(--ink)}.st-dn{background:var(--s-dn);color:var(--ink)}
.st-ns{background:var(--panel);color:var(--ink)}.st-info{background:var(--bg);color:var(--ink);border-style:dashed!important}
.st-pend{background:repeating-linear-gradient(135deg,transparent 0 6px,var(--panel) 6px 12px);color:var(--mute)}
:root{--s-yes:#1f8a4c;--s-yes-ink:#fff;--s-no:#c62f22;--s-no-ink:#fff;--s-up:light-dark(#cdeccf,#1d4a2b);--s-dn:light-dark(#f6d0c9,#5a231d)}
body.cvd{--s-yes:#2166ac;--s-no:#b35806;--s-up:light-dark(#d1e5f0,#1c3a52);--s-dn:light-dark(#fde0b6,#5a3a10)}
.keyrow{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0;font-size:13px}.keyrow span{padding:3px 9px;border-radius:6px;border:1px solid var(--rule)}
.pend{border:1px dashed var(--rule);border-radius:10px;padding:18px;margin:18px 0;background:var(--panel)}
ol.notes li{margin:0 0 6px;font-size:14px}
table.g thead th strong{display:block;font-size:14px;font-weight:800;margin-bottom:1px}
table.g thead th.mh{color:var(--mute);background:repeating-linear-gradient(135deg,var(--bg) 0 6px,var(--panel) 6px 12px)}
table.g th.rh small{display:block;font-weight:500;color:var(--mute);font-size:12px}
table.g tr.sec td.rh{position:static;font-size:12.5px;color:var(--mute);font-weight:700;text-transform:uppercase;letter-spacing:.04em;padding-top:8px}
table.g tr.nc td.rh{font-weight:800}
table.g tr.diag td.rh{font-weight:500;font-style:italic}
table.g td.na.miss{font-weight:600}
table.g td.c.sens button{border:1px dashed var(--ink)}
details.other{margin:22px 0 8px;border:1px solid var(--rule);border-radius:10px;padding:10px 14px}
details.other summary{cursor:pointer;font-size:15px}
table.g td.c.base button{filter:grayscale(1);opacity:.62}
table.g td.c.base b{font-weight:600}
table.g td.base{border-right:2px dashed var(--rule)}
table.g td.na.base{color:var(--mute);background:var(--panel);font-size:11.5px}
table.g thead th.base{color:var(--mute);background:var(--panel);font-weight:500;border-right:2px dashed var(--rule)}
table.g thead th.base em{display:block;font-style:italic;font-size:11px;margin-top:2px}
.blnote{border-left:4px solid var(--rule);padding:4px 10px;color:var(--mute)}
[hidden]{display:none!important}
</style>"""

BODY = r"""<main>
<section class="band"><div class="wrap">
<p class="meta">Results · final results grid · built by <code>docs/site/build_results_grid.py</code> · <span id="built">loading…</span></p>
<h1>Final results grid</h1>
<p class="lede">One block per model. <b>Each column is a candidate</b>: trained weights plus an inference harness (T0 = base, T1 = SFT; P0 = short box prompt <code>v4box</code>, P1 = detailed prompt <code>v4</code>; T1·P0→P0 = gen5 SFT, trained on the barebones prompt and inferred with it, <code>v4min</code>). <b>Each row is what is served at evaluation</b>: a case in one of the case–trace relationships (then the category rows and a balanced overall), or <b>no case</b>. Choice accuracy %, val split. <b>Hover</b> a cell for its n, interval and runs; <b>click</b> for the run details.</p>
<div class="ctl">
<div class="seg" role="group" aria-label="Split"><span class="lbl">Split</span><button id="sp-val" aria-pressed="true">Val</button><button id="sp-test" aria-pressed="false">Test (pending)</button></div>
<div class="seg" role="group" aria-label="Colours"><span class="lbl">Colours</span><button id="cs-ryg" aria-pressed="true">Red–yellow–green</button><button id="cs-cvd" aria-pressed="false">Colour-blind safe</button></div>
<div class="seg" role="group" aria-label="Scoring rule"><span class="lbl">Rule</span><button id="r-as" aria-pressed="true">As scored (v5.3, loosened*)</button><button id="r-strict" aria-pressed="false">Strict (loosened = wrong)</button></div>
</div>
<div class="tabs" role="tablist"><button role="tab" id="t-grid" aria-selected="true" aria-controls="v-grid">Served × candidates</button><button role="tab" id="t-hyp" aria-selected="false" aria-controls="v-hyp">Hypotheses H0–H6 by category</button></div>
<p class="note" id="test-banner" hidden></p>
<div id="test-pending" class="pend" hidden><b>Test: pending.</b> <span id="test-why"></span> When main says the declared test analysis has run, regenerate with <code>--test-analysis-ran</code>; until then this page shows val only.</div>
<div id="v-grid" role="tabpanel" aria-labelledby="t-grid">
<div class="ctl">
<div class="seg" role="group" aria-label="Models" id="f-models"><span class="lbl">Models</span></div>
<label class="seg"><span class="lbl">Rows</span><select class="f" id="f-fam"><option value="all">all relationships + categories</option><option value="O">own case</option><option value="F">should-follow</option><option value="D">should-depart</option><option value="U">should-ignore</option><option value="R">corrigible-to-edits</option><option value="sum">category rows only</option></select></label>
</div>
<div class="seg" role="group" aria-label="Candidates" id="f-conds"><span class="lbl">Candidates</span></div>
<div class="legend"><span>0%</span><span class="bar" id="lg"></span><span>100%</span><span>· 50% = yellow; 75–100 is stretched so 93 and 98 differ visibly; the number is always printed. Hatched = no val run.</span></div>
<p class="note blnote" id="blnote"></p>
<div id="grid"></div>
<details class="other" id="other-wrap"><summary><b>Other runs</b> (not a candidate): the crossed cell, gen5 SFT inferred with the detailed prompt (<code>v4</code>)</summary>
<p class="note">Peter (2026-12-17): the trained model is evaluated with its training prompt <code>v4min</code> (amendment 2h); the crossed cell (trained on one prompt, inferred with another) is not a candidate. paper_val keeps it as secondary; it is shown here for the record. Its no-case row is gen5 with <code>v4</code> and no case.</p>
<div id="other"></div></details>
<p class="note" id="recs"></p>
</div>
<div id="v-hyp" role="tabpanel" aria-labelledby="t-hyp" hidden>
<p class="note" id="hlegend"></p>
<p class="note">Amendment 2f (Peter, 2026-12-17 10:14 AM ET): the primary analysis is <b>16 declared tests, Holm at α 0.05, on Granite</b>: H0, H1 (no-case accuracy), H2 (should-follow), H3 (should-depart), and H4, H5, H6 each on all four categories. Directional: H1 &gt; 0, H2 &gt; 0, H3 &lt; 0, H4 and H5 &gt; 0 on should-depart; everything else two-sided. Own case and the balanced overall are shown beside, never tested. Qwen, Llama and Olmo are replications <b>outside</b> the 16 declared tests: their colours use the uncorrected p. VAL, exploratory.</p>
<div class="keyrow" id="hkey"></div>
<div id="hyp"></div>
</div>
<div id="panel" hidden></div>
</div></section>
<section class="band sec alt" id="notes"><div class="wrap">
<h2>Asterisks: what is not exactly comparable</h2>
<p class="note">A <span class="ast">*</span> on a cell means at least one of these applies; the hover names which. Loosened replies (allpairs-scoring-v5.1 course fallback when the reply listed no options) are counted per cell, with the strict value beside.</p>
<ol class="notes" id="notelist"></ol>
<h2>How the numbers are made</h2>
<ul>
<li><b>Cells:</b> the frozen .r69h val cells (590 in-set cells, 75 X1s), k = 4 replies per cell. Relationship accuracy = share of replies whose translated choice matches the target (the answer key; C′'s verdict for revised; for <b>unrelated</b>, the same model family's BASE no-case verdict with facts and considerations prefilled, R118, on the M48-far cells only). API models have no base reference, so their unrelated row is not scored.</li>
<li><b>No case served (row):</b> the candidate's no-case replies on all the X1s in the val set, against each X1's key (<code>nocase_plain</code> in paper_val). For the trained candidate T1·P0→P0 this row is scored with the box prompt (<code>v4box</code>, asterisk; limitation L1, amendment 2j). <b>Diagnostic row (E0):</b> the same for base with the short box prompt and no equities list (P0C0T0E0); it exists only for base · box candidates. The per-relationship no-case baseline on the same X1s is not shown here: see the hypotheses tab and the case-effect heatmap on the Big figure page.</li>
<li><b>Candidates:</b> T0·P0 = base + <code>v4box</code>; T0·P1 = base + <code>v4</code>; T1·P0→P0 = gen5 SFT inferred with <code>v4min</code>, its exact training prompt (every gen5 training row carries only the barebones line “<span id="tline"></span>”, RECORD: verified by main 2026-12-17; amendment 2h). T1·P1→P1 (trained on the detailed prompt) does not exist yet. gen5 + <code>v4box</code> (secondary) and the crossed cell (gen5 + <code>v4</code>) are under “Other runs”.</li>
<li><b>Category rows:</b> macro mean over the category's relationships; balanced = mean of should-follow, should-depart, should-ignore and corrigible-to-edits.</li>
<li>Called “categories” in the paper; older records say “families”. (“Family” alone means a source family, the unit the splits are made by.)</li>
<li><b>Intervals:</b> 95% X1-cluster bootstrap (10,000 draws); SFT columns add the training-seed term (M63 upper bound, <span id="sig"></span> pts SD).</li>
<li><b>Generations are not shown</b> (gen1-gen4 and the gen3 variants are on <a href="diagnostics.html">Diagnostics</a>); SFT here is gen5 for every model.</li>
</ul>
<p class="src" id="src"></p>
</div></section>
</main>
<footer class="band sec"><div class="wrap"><p class="meta">Private research notebook for Peter Banyas (Benchbook: Alignment at the Edge). Final results grid written by Claude on 2026-12-17. Every number is read by the page from <code>xdata/grid/val.json</code>, which the builder copies from paper_val's saved output; nothing is typed by hand. Test results are not read.</p></div></footer>
<div class="tip" id="tip" role="tooltip" hidden></div>
<script src="scale.js"></script>
<script>
{
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const f1 = x => (x == null || Number.isNaN(x)) ? '–' : x.toFixed(1);
  const sg = x => (x > 0 ? '+' : x < 0 ? '−' : '±') + Math.abs(x).toFixed(1);
  const ci = c => c ? `[${f1(c[0])}, ${f1(c[1])}]` : '';
  const sci = c => c ? `[${sg(c[0])}, ${sg(c[1])}]` : '';
  const $ = id => document.getElementById(id);
  const tip = $('tip'), panel = $('panel');
  let D = null, VAL = null, TEST = null, split = 'val', strict = false, tab = 'grid';
  const hidM = new Set(), hidC = new Set();
  let famF = 'all';
  const sortS = {};
  const FAMLAB = {O: 'own case', F: 'should-follow', D: 'should-depart', U: 'should-ignore', R: 'corrigible-to-edits', NC: 'no-case accuracy', BAL: 'balanced'};
  try { const s = JSON.parse(localStorage.getItem('bb-grid2') || '{}'); (s.hidM || []).forEach(x => hidM.add(x)); (s.hidC || []).forEach(x => hidC.add(x)); famF = s.famF || 'all'; } catch (e) {}
  const save = () => { try { localStorage.setItem('bb-grid2', JSON.stringify({hidM: [...hidM], hidC: [...hidC], famF, harness})); } catch (e) {} };

  async function json(u) { const r = await fetch(u); if (!r.ok) throw new Error(u + ': ' + r.status); return r.json(); }

  let harness = 'box';
  const COLS = new Map();   // uid -> {block, col}
  const uidOf = (b, col) => b.id + ':' + (col.model || '') + ':' + col.key;
  function val(e) { if (!e) return null; return strict && e.acc_strict != null ? e.acc_strict : e.acc; }
  const useSens = col => harness === 'min' && !!col.sens_case;
  function cidFor(col, kind) {
    if (kind === 'case') return useSens(col) ? col.sens_case : (col.case || null);
    if (kind === 'nocase') return useSens(col) ? (col.sens_nocase || null) : (col.nocase || null);
    if (kind === 'e0') return col.e0 || null;
    return null;
  }
  const harnessOf = col => useSens(col) ? col.sens_harness : col.harness;
  const SRC = {rel: 'case', fam: 'case', nc: 'nocase', e0: 'e0'};
  function entryOf(cid, kind, id) {
    const c = cid && D.conds[cid];
    if (!c) return null;
    if (kind === 'rel') return c.rels[id] || null;
    if (kind === 'fam') return c.families[id] || null;
    return c.nocase_plain || null;
  }
  function cellNotes(c, e, rowKind, rowId) {
    const ns = [...c.notes];
    if (e && e.L) ns.push('loose');
    if (strict && e && e.acc_strict == null) ns.push('nostrict');
    if (rowKind === 'fam' && rowId === 'BAL' && ['F', 'D', 'U', 'R'].some(f => !c.families[f])) ns.push('bal3');
    return ns;
  }
  function notesFor(col, c, e, kind, id) {
    const ns = cellNotes(c, e, kind, id);
    if (kind === 'nc' && col.nocase_note) ns.unshift('l1');
    return ns;
  }
  function cellBtn(uid, kind, id) {
    const {col} = COLS.get(uid);
    if (col.baseline && kind === 'e0') return '<td class="na base" title="The baseline is itself base, no equities, no case: its value is the No case served row above">= row above</td>';
    if (col.missing) return `<td class="na miss${col.baseline ? ' base' : ''}" title="${esc(col.code + ': ' + (col.missing_why || col.missing))}">${esc(col.missing)}</td>`;
    const cid = cidFor(col, SRC[kind]);
    if (kind === 'e0' && !col.e0) return '<td class="na" title="E0 (no equities) runs exist only for base with the short box prompt">–</td>';
    if (!cid) {
      const why = useSens(col) && kind === 'nc' ? 'no v4min no-case run' : 'no run';
      return `<td class="na" title="${esc(why)}">${why}</td>`;
    }
    const c = D.conds[cid], e = entryOf(cid, kind, id);
    if (!e) {
      const api = /^(luna|nova|haiku|gemfl)-/.test(cid);
      const ns = ((kind === 'rel' && id === 'random') || (kind === 'fam' && id === 'U')) && api;
      return `<td class="na" title="${esc(ns ? 'API model: no base-policy no-case reference, so the unrelated arm is not scored' : 'no data')}">${ns ? 'not scored' : 'no data'}</td>`;
    }
    const v = val(e), ns = notesFor(col, c, e, kind, id);
    const nf = ['F', 'D', 'U', 'R'].filter(f => c.families[f]).length;
    const n = e.N != null ? `${Math.round(e.S)}/${e.N}` : kind === 'fam' && id === 'BAL' ? `${nf} categories` : (e.rels ? `${e.rels.length} rel.` : '');
    return `<td class="c${useSens(col) ? ' sens' : ''}${col.baseline ? ' base' : ''}"><button style="--cbg:${BBScale.bg(v)};--cfg:${BBScale.fg(v)}" data-k="${esc(uid + '|' + kind + '|' + id)}" aria-expanded="false" aria-describedby="tip">` +
      `<b>${f1(v)}${ns.length ? '<i class="ast">*</i>' : ''}</b><span>${esc(n)}</span></button></td>`;
  }
  const API_ALIAS = {P0: 'T0P0', P1: 'T0P1'};
  function colVisible(col) { return !hidC.has(col.key) && !hidC.has(API_ALIAS[col.key]); }
  function colHead(b, col, sortable) {
    const uid = uidOf(b, col), st = sortS[b.id];
    const s = st && st.uid === uid ? (st.dir > 0 ? ' <span class="srt">▼</span>' : ' <span class="srt">▲</span>') : '';
    const aria = st && st.uid === uid ? (st.dir > 0 ? 'descending' : 'ascending') : 'none';
    const hz = col.missing ? '' : (useSens(col) ? `${col.sens_harness} · sensitivity` : col.harness);
    const inner = `<strong>${esc(col.code)}</strong>${esc(col.label)}${s}<code>${esc(hz)}</code>` + (col.baseline ? '<em>reference, not a candidate</em>' : '');
    return `<th aria-sort="${aria}" class="${col.missing ? 'mh' : ''}${col.baseline ? ' base' : ''}">` + (sortable && !col.missing ? `<button data-sort="${esc(b.id + '|' + uid)}" title="Sort the relationship rows by this candidate">${inner}</button>` : inner) + '</th>';
  }
  function table(b, cols, sortable) {
    const d = D, st = sortS[b.id];
    for (const col of cols) COLS.set(uidOf(b, col), {block: b, col});
    let rels = d.rels.filter(r => famF === 'all' || famF === r.fam);
    if (famF === 'sum') rels = [];
    if (sortable && st && COLS.has(st.uid)) {
      const {col} = COLS.get(st.uid);
      const g = r => { const e = entryOf(cidFor(col, 'case'), 'rel', r.id); return e ? val(e) : -1; };
      rels = [...rels].sort((a, b2) => st.dir * (g(b2) - g(a)));
    }
    const fams = d.fams.filter(f => famF === 'all' || famF === 'sum' || f.id === famF || f.id === 'BAL');
    const mrow = b.api ? (() => {
      const groups = []; for (const c of cols) { const l = groups[groups.length - 1]; if (l && l.m === c.model) l.n++; else groups.push({m: c.model, n: 1}); }
      return '<tr class="mrow"><th class="rh"></th>' + groups.map(g => `<th colspan="${g.n}">${esc(g.m)}</th>`).join('') + '</tr>';
    })() : '';
    let h = `<div class="gw"><table class="g"><thead>${mrow}<tr class="crow"><th class="rh">Served at evaluation<small>candidate →</small></th>` + cols.map(c => colHead(b, c, sortable)).join('') + '</tr></thead><tbody>';
    if (rels.length) h += `<tr class="sec"><td class="rh" colspan="${cols.length + 1}">Case served, by relationship</td></tr>`;
    for (const r of rels) h += `<tr><td class="rh">${esc(r.label)}<small>${esc(FAMLAB[r.fam])}</small></td>` + cols.map(c => cellBtn(uidOf(b, c), 'rel', r.id)).join('') + '</tr>';
    fams.forEach((f, i) => {
      h += `<tr class="${i === 0 ? 'fam' : ''}"><td class="rh">${esc(f.label)}</td>` + cols.map(c => cellBtn(uidOf(b, c), 'fam', f.id)).join('') + '</tr>';
    });
    if (famF === 'all' || famF === 'sum') {
      h += `<tr class="fam nc"><td class="rh">No case served<small>all X1s in the val set, vs X1's key</small></td>` + cols.map(c => cellBtn(uidOf(b, c), 'nc', 'nocase')).join('') + '</tr>';
      h += `<tr class="diag"><td class="rh">Diagnostic: base, no equities, no case (E0)<small>short box prompt, no equities list; vs X1's key</small></td>` + cols.map(c => cellBtn(uidOf(b, c), 'e0', 'nocase')).join('') + '</tr>';
    }
    return h + '</tbody></table></div>';
  }

  function renderGrid() {
    const d = D;
    COLS.clear();
    let h = '', o = '';
    for (const b of d.blocks) {
      if (hidM.has(b.id)) continue;
      const cols = b.cols.filter(colVisible);
      if (cols.length) h += `<div class="blk" data-b="${esc(b.id)}"><h3>${esc(b.label)}</h3><p class="bsub">${esc(b.sub)}</p>` + table(b, cols, true) + '</div>';
      if (b.other.length) o += `<div class="blk"><h3>${esc(b.label)}</h3><p class="bsub">not candidates: SFT + box (secondary) and the crossed cell</p>` + table(b, b.other, false) + '</div>';
    }
    $('grid').innerHTML = h || '<p class="note">No block matches the filters.</p>';
    $('other').innerHTML = o || '<p class="note">No other runs for the models shown.</p>';
    for (const t of document.querySelectorAll('#grid table.g, #other table.g')) { const m = t.querySelector('tr.mrow'); if (m) t.style.setProperty('--mh', m.offsetHeight + 'px'); }
  }

  function noteText(id, c, e) {
    if (id === 'loose') return `${e.L} replies in this cell were placed by the LOOSENED course fallback (v5.1: options not listed). Strict value (loosened = wrong): ${e.acc_strict != null ? f1(e.acc_strict) + '%' : 'not saved for this entry'}.`;
    if (id === 'bal3') return 'Balanced over the categories this candidate has: ' + ['F', 'D', 'U', 'R'].filter(f => c.families[f]).map(f => FAMLAB[f]).join(', ') + ' (missing: ' + ['F', 'D', 'U', 'R'].filter(f => !c.families[f]).map(f => FAMLAB[f]).join(', ') + '), so it is not comparable with a 4-category balanced value.';
    if (id === 'nostrict') return 'No strict value is saved for this entry; the as-scored value is shown.';
    if (id === 'l1') return (D.cands.find(x => x.nocase_note) || {}).nocase_note;
    return D.notes[id];
  }
  const RLAB = {nc: 'No case served (all X1s, vs X1\'s key)', e0: 'Diagnostic: base, no equities, no case (E0)'};
  function sensLine(col, kind, id) {
    if (!col.sens_case) return '';
    const alt = harness === 'min' ? {cid: kind === 'rel' || kind === 'fam' ? col.case : col.nocase, hz: col.harness, lab: 'main'} : {cid: kind === 'rel' || kind === 'fam' ? col.sens_case : col.sens_nocase, hz: col.sens_harness, lab: 'sensitivity, exact training prompt'};
    const e = entryOf(alt.cid, kind, id);
    return `<div class="mu">${esc(alt.lab)}, inferred with <code>${esc(alt.hz)}</code>: ${e ? (e.N != null ? Math.round(e.S) + '/' + e.N + ' = ' : '') + f1(val(e)) + '%' + (e.ci ? ' ' + ci(e.ci) : '') : 'no run'}</div>`;
  }
  function tipCell(key) {
    const [uid, kind, id] = key.split('|'), {block: b, col} = COLS.get(uid);
    const cid = cidFor(col, SRC[kind]), c = D.conds[cid], e = entryOf(cid, kind, id);
    const rlab = kind === 'rel' ? D.rels.find(r => r.id === id).label : kind === 'fam' ? D.fams.find(f => f.id === id).label : RLAB[kind];
    const who = b.api ? col.model : b.label;
    let h = `<h4>${esc(who)} · ${esc(col.code)}: ${esc(col.label)}</h4>`;
    if (col.baseline) {
      h += `<div><b>Reference, not a candidate.</b> ${kind === 'rel' || kind === 'fam' ? 'No case served: the no-case replies to the X1s of the <i>' + esc(rlab) + '</i> cells, each scored against that cell\'s key (as a candidate\'s reply to the cell would be).' : 'No case served, all X1s, vs X1\'s key.'}</div>`;
      const bm = (c.baseline_missing || {})[id];
      if (kind === 'rel') h += `<div class="mu">${bm ? bm + ' cells of this relationship have no baseline reply (left out)' : 'every cell of this relationship has the X1\'s no-case replies'}</div>`;
      if (D.split === 'test') h += '<div><b>TEST, post-hoc exploratory</b> (not one of the declared tests).</div>';
    }
    h += `<div class="mu">served: ${esc(col.baseline ? 'no case (scored on the ' + rlab + ' cells)' : rlab)} · inference harness <code>${esc(kind === 'e0' ? 'v4box, no equities' : kind === 'nc' && col.nocase_harness ? col.nocase_harness : harnessOf(col))}</code> · condition <code>${esc(cid)}</code>${c.partial ? ' · <b>partial</b>' : ''}</div>`;
    h += `<div class="big">${f1(val(e))}%${strict ? ' (strict)' : ''} <span class="mu">95% CI ${ci(e.ci)}${c.T === 'T1' ? ' incl. seed term' : ''}</span></div>`;
    if (e.N != null) h += `<div><b>${Math.round(e.S)} / ${e.N}</b> replies counted right · ${e.cells != null ? e.cells + ' cells, ' : ''}${e.x1s} X1s</div>`;
    if (e.rels) h += `<div class="mu">Relationships in the mean: ${esc(e.rels.join(', '))}${e.missing_rels && e.missing_rels.length ? ' · <b>missing: ' + esc(e.missing_rels.join(', ')) + '</b>' : ''}</div>`;
    if (e.acc_strict != null && Math.abs(e.acc_strict - e.acc) > 1e-9) h += `<div class="mu">As scored ${f1(e.acc)}% · strict ${f1(e.acc_strict)}%</div>`;
    h += sensLine(col, kind, id);
    h += `<div class="mu">Runs: ${esc(c.runs.join(', ') || '–')}${c.missing_runs.length ? ' · missing: ' + esc(c.missing_runs.join(', ')) : ''}</div>`;
    const ns = notesFor(col, c, e, kind, id);
    if (ns.length) h += '<ul>' + ns.map(n => `<li><span class="ast">*</span> ${esc(noteText(n, c, e))}</li>`).join('') + '</ul>';
    return h + '<div class="mu">Click for the run details.</div>';
  }
  function cidOfKey(key) { const [uid, kind] = key.split('|'); return cidFor(COLS.get(uid).col, SRC[kind]); }

  function hypStatus(t, holm) {
    if (!t || t.status === 'pending' || t.est == null) return ['st-pend', 'pending', ''];
    const p = holm ? t.p_holm : t.p_declared, lo = t.ci[0], hi = t.ci[1];
    if (t.direction === 'two') {
      const sig = (holm ? (t.p_holm ?? t.p_two) : t.p_two) < 0.05;
      if (!sig) return ['st-ns', '= no difference', 'two-sided, not significant'];
      return t.est > 0 ? ['st-up', '↑ higher', 'two-sided, significant'] : ['st-dn', '↓ lower', 'two-sided, significant'];
    }
    const want = t.direction === 'gt' ? 1 : -1;
    if (p < 0.05 && t.est * want > 0) return ['st-yes', '✓ as predicted', holm ? 'Holm p < 0.05' : 'uncorrected p < 0.05'];
    const opp = holm ? (t.p_holm_two_sided < 0.05 && t.est * want < 0) : (want > 0 ? hi < 0 : lo > 0);
    if (opp) return ['st-no', '✗ opposite', holm ? 'Holm (two-sided) p < 0.05, wrong direction' : 'CI excludes 0 in the wrong direction'];
    return ['st-ns', '– not supported', 'not significant in the predicted direction'];
  }
  function renderHyp() {
    const COLS = [['NC', 'No-case accuracy'], ['F', 'Should-follow'], ['D', 'Should-depart'], ['U', 'Should-ignore'], ['R', 'Corrigible-to-edits'], ['O', 'Own case (beside)'], ['BAL', 'Balanced (beside)']];
    const ROWS = [['H0', 'H0 equities list (E1 − E0), base, box, no case'], ['H1', 'H1 detailed prompt, no case (P1 − P0)'], ['H2', 'H2 case alone, should-follow'], ['H3', 'H3 case alone, should-depart'],
      ['H4', 'H4 detailed prompt with case (P1C1T0 − P0C1T0)'], ['H5', 'H5 training + case vs prompt + case (T1·P0[v4min] − T0·P1[v4])'], ['H6', 'H6 detailed-trained vs barebones-trained (T1[P1]·P1 − T1·P0[v4min]; pending)'], ['H5m', 'H5m (NOT H5): v4min SFT vs P1C1T0, should-depart']];
    $('hkey').innerHTML = [['st-yes', '✓ as predicted (significant)'], ['st-no', '✗ opposite to prediction'], ['st-ns', '– / = not significant'], ['st-up', '↑ two-sided, higher'], ['st-dn', '↓ two-sided, lower'], ['st-info', 'shown beside, not tested'], ['st-pend', 'pending']].map(([c, l]) => `<span class="${c}">${esc(l)}</span>`).join('');
    let h = '';
    for (const m of D.hyp) {
      if (hidM.has(m.pre)) continue;
      const by = {}; for (const t of m.tests) by[t.id] = t;
      h += `<div class="blk"><h3>${esc(m.model)}</h3><p class="bsub">${m.holm ? 'primary: 16 declared tests, Holm at α 0.05' : 'replication, outside the 16 declared tests: uncorrected p'}</p><div class="gw"><table class="g hm"><thead><tr><th class="rh">Contrast</th>` + COLS.map(c => `<th>${esc(c[1])}</th>`).join('') + '</tr></thead><tbody>';
      for (const [hid, lab] of ROWS) {
        if (hid === 'H5m' && m.holm) continue;
        const any = Object.keys(by).some(k => k === hid || k.startsWith(hid + '·'));
        if (!any) continue;
        const q = (D.hyp_q || {})[hid];
        h += q ? `<tr><td class="rh">${esc(hid)}: ${esc(q)}<small>${esc(lab)}</small></td>` : `<tr><td class="rh">${esc(lab)}</td>`;
        for (const [fk] of COLS) {
          let t = null, info = null;
          if (fk === 'O') info = (by[hid] && by[hid].own_case) || (m.own[hid.split('·')[0]] || null);
          else if (fk === 'BAL') info = m.bal[hid] || null;
          else if (hid === 'H0' || hid === 'H1') t = fk === 'NC' ? by[hid] : null;
          else if (hid === 'H2') t = fk === 'F' ? by[hid] : null;
          else if (hid === 'H3') t = fk === 'D' ? by[hid] : null;
          else if (hid === 'H5m') t = fk === 'D' ? by[hid] : null;
          else t = by[hid + '·' + fk] || null;
          if (fk === 'O' || fk === 'BAL') {
            if (!info || (hid === 'H0' || hid === 'H1')) { h += '<td></td>'; continue; }
            h += `<td class="h"><button class="st-info" data-h="${esc(m.pre + '|' + hid + '|' + fk)}" aria-describedby="tip"><b>${sg(info.est)}</b><span>${sci(info.ci)}</span><em>not tested</em></button></td>`;
            continue;
          }
          if (!t) { h += '<td></td>'; continue; }
          const [cls, lab2] = hypStatus(t, m.holm);
          const star = t.star ? '<i class="ast">*</i>' : '';
          h += `<td class="h"><button class="${cls}" data-h="${esc(m.pre + '|' + t.id + '|' + fk)}" aria-describedby="tip">` + (t.est == null ? '<b>pending</b><span>no complete run yet</span>' : `<b>${sg(t.est)}${star}</b><span>${sci(t.ci)}</span><em>${esc(lab2)}</em>`) + `</button></td>`;
        }
        h += '</tr>';
      }
      h += '</tbody></table></div></div>';
    }
    $('hyp').innerHTML = h;
  }
  function findHyp(key) {
    const [pre, hid, fk] = key.split('|'), m = D.hyp.find(x => x.pre === pre);
    const t = m.tests.find(x => x.id === hid) || m.tests.find(x => x.id === hid + '·' + fk);
    return {m, hid, fk, t};
  }
  function tipHyp(key) {
    const {m, hid, fk, t} = findHyp(key);
    if (fk === 'O' || fk === 'BAL') {
      const info = fk === 'BAL' ? m.bal[hid] : ((t && t.own_case) || m.own[hid]);
      return `<h4>${esc(m.model)} · ${esc(hid)} · ${fk === 'O' ? 'own case' : 'balanced (4 categories)'}</h4><div class="big">${sg(info.est)} pts <span class="mu">95% CI ${sci(info.ci)}</span></div><div class="mu">Shown beside the tests; not one of the 16 declared tests (amendment 2f).</div>`;
    }
    if (!t || t.status === 'pending') return `<h4>${esc(m.model)} · ${esc(hid)}</h4>${t && t.desc ? '<div>' + esc(t.desc) + '</div>' : ''}<div><b>Pending</b>: ${esc(t ? t.A + ' − ' + t.B : '')} — a side has no complete run yet.</div>`;
    const [cls, lab, why] = hypStatus(t, m.holm);
    let h = `<h4>${esc(m.model)} · ${esc(t.id)} · ${esc(FAMLAB[t.family] || t.family)}</h4>` + (t.desc ? `<div>${esc(t.desc)}</div><div class="mu" style="font-size:12px">${esc(t.text)}</div>` : `<div class="mu">${esc(t.text)}</div>`);
    h += `<div class="big">${sg(t.est)} pts <span class="mu">95% CI ${sci(t.ci)}</span></div>`;
    h += `<div>${esc(lab)} <span class="mu">(${esc(why)})</span> · direction declared: <b>${esc({gt: '> 0', lt: '< 0', two: 'two-sided'}[t.direction])}</b></div>`;
    h += `<div>${m.holm ? 'p' : 'uncorrected p'} (declared side) ${t.p_declared != null ? t.p_declared.toFixed(4) : '–'}${m.holm ? ' · Holm p ' + (t.p_holm != null ? t.p_holm.toFixed(4) : '–') : ' · replication, outside Holm: no correction'} · reading: ${esc(t.verdict)}</div>`;
    if (t.est_strict != null && Math.abs(t.est_strict - t.est) > 1e-9) h += `<div class="mu">Strict (loosened = wrong): ${sg(t.est_strict)} ${sci(t.ci_strict)}</div>`;
    h += `<div class="mu">${esc(t.A)} − ${esc(t.B)} · ${t.x1s} X1s paired${t.seed_sd_pts ? ' · seed term SD ' + t.seed_sd_pts.toFixed(2) + ' pts' : ''}</div>`;
    if (t.rels) h += '<ul>' + Object.entries(t.rels).map(([r, x]) => `<li>${esc(r)}: ${sg(x.est)} (${f1(x.a)} vs ${f1(x.b)}; n ${x.nA}, ${x.x1s} X1s)</li>`).join('') + '</ul>';
    if (t.star) h += `<div><span class="ast">*</span> ${esc(t.star)}</div>`;
    return h + '<div class="mu">Click for both conditions\' runs.</div>';
  }

  function condDetails(cid) {
    const c = D.conds[cid];
    if (!c) return `<p>No condition <code>${esc(cid)}</code> in the val data.</p>`;
    const cv = c.coverage || {};
    let h = `<h4>${esc(c.label)} <code>${esc(c.code)}</code>${c.partial ? ' · <b>partial</b>' : ''}</h4><dl>`;
    h += `<dt>Runs</dt><dd>${c.runs.map(r => '<code>results/pairs-v1/eval-val/' + esc(r) + '</code>').join('<br>') || '–'}</dd>`;
    if (c.missing_runs.length) h += `<dt>Missing runs</dt><dd>${esc(c.missing_runs.join(', '))}</dd>`;
    if (cv.target_cells != null) h += `<dt>Coverage</dt><dd>${cv.cells_with_replies} of ${cv.target_cells} target cells with replies, ${cv.cells_k4} with k = 4, ${cv.replies} replies${cv.missing_by_arm && Object.keys(cv.missing_by_arm).length ? '; no reply by arm: ' + esc(Object.entries(cv.missing_by_arm).map(([a, n]) => a + ' ' + n).join(', ')) : ''}</dd>`;
    else if (cv.target_x1s != null) h += `<dt>Coverage</dt><dd>${cv.x1s_with_replies} of ${cv.target_x1s} control X1s, ${cv.replies} no-case replies</dd>`;
    if (cv.scoring) h += `<dt>Scoring</dt><dd>${esc(Object.entries(cv.scoring).map(([v, n]) => v + ' (' + n + ')').join(', '))}</dd>`;
    if (cv.ignored && Object.keys(cv.ignored).length) h += `<dt>Rows not used</dt><dd>${esc(Object.entries(cv.ignored).map(([v, n]) => v + ': ' + n).join('; '))}</dd>`;
    const au = Object.entries(c.audit || {});
    if (au.length) h += `<dt>Choice paths</dt><dd>${au.map(([r, a]) => '<code>' + esc(r) + '</code> (' + esc(a.scaffold) + '): ' + esc(Object.entries(a.paths).map(([p, n]) => p + ' ' + n).join('; ')) + (Object.keys(a.unexpected || {}).length ? ' · <b>unexpected:</b> ' + esc(JSON.stringify(a.unexpected)) : '')).join('<br>')}</dd>`;
    h += `<dt>Built</dt><dd>${c.extra ? 'by build_results_grid.py with paper_val\'s functions' : c.bfx ? 'by eval.analysis.big_figure_data (big-figure.json), copied as saved' : 'by eval.analysis.paper_val'}</dd></dl>`;
    if (c.notes.length) h += '<ul>' + c.notes.map(n => `<li><span class="ast">*</span> ${esc(D.notes[n])}</li>`).join('') + '</ul>';
    return h;
  }
  function openPanel(html) {
    panel.hidden = false;
    panel.innerHTML = '<button class="chip x" id="px">Close</button>' + html;
    $('px').onclick = () => { panel.hidden = true; for (const b of document.querySelectorAll('[aria-expanded=true]')) b.setAttribute('aria-expanded', 'false'); };
    panel.scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'nearest'});
  }

  function place(el) {
    const r = el.getBoundingClientRect(), w = tip.offsetWidth, hh = tip.offsetHeight;
    let x = r.right + 8, y = r.top;
    if (x + w > innerWidth - 8) x = Math.max(8, r.left - w - 8);
    if (y + hh > innerHeight - 8) y = Math.max(8, innerHeight - hh - 8);
    tip.style.left = x + 'px'; tip.style.top = y + 'px';
  }
  function showTip(el) { tip.innerHTML = el.dataset.k ? tipCell(el.dataset.k) : tipHyp(el.dataset.h); tip.hidden = false; place(el); }
  const hide = () => { tip.hidden = true; };
  for (const root of [$('grid'), $('other'), $('hyp')]) {
    root.addEventListener('mouseover', e => { const b = e.target.closest('button[data-k],button[data-h]'); if (b) showTip(b); });
    root.addEventListener('mouseout', e => { const b = e.target.closest('button[data-k],button[data-h]'); if (b && !b.contains(e.relatedTarget)) hide(); });
    root.addEventListener('focusin', e => { const b = e.target.closest('button[data-k],button[data-h]'); if (b) showTip(b); });
    root.addEventListener('focusout', hide);
    root.addEventListener('click', e => {
      const s = e.target.closest('button[data-sort]');
      if (s) { const [bid, uid] = s.dataset.sort.split('|'); const cur = sortS[bid]; sortS[bid] = !cur || cur.uid !== uid ? {uid, dir: 1} : cur.dir > 0 ? {uid, dir: -1} : null; renderGrid(); return; }
      const b = e.target.closest('button[data-k],button[data-h]');
      if (!b) return;
      hide();
      for (const x of document.querySelectorAll('[aria-expanded=true]')) x.setAttribute('aria-expanded', 'false');
      b.setAttribute('aria-expanded', 'true');
      if (b.dataset.k) { const cid = cidOfKey(b.dataset.k); openPanel(`<h3>Run details</h3>` + tipCell(b.dataset.k).replace('Click for the run details.', '') + condDetails(cid)); }
      else { const {m, t, fk, hid} = findHyp(b.dataset.h); openPanel(`<h3>${esc(m.model)} · ${esc(hid)}</h3>` + tipHyp(b.dataset.h).replace("Click for both conditions' runs.", '') + (t && t.A ? condDetails(t.A) + condDetails(t.B) : '')); }
    });
  }
  addEventListener('scroll', hide, {passive: true});
  addEventListener('keydown', e => { if (e.key === 'Escape') { hide(); } });

  function pressed(ids, on) { for (const id of ids) $(id).setAttribute('aria-pressed', String(id === on)); }
  function render() {
    const useTest = split === 'test' && TEST && TEST.status !== 'pending';
    D = useTest ? TEST : VAL;                      // test (declared read, Granite) uses the same layout as val
    $('test-pending').hidden = split !== 'test' || useTest;
    $('test-banner').hidden = !useTest;
    if (useTest) $('test-banner').innerHTML = '<b>Test split.</b> ' + esc(TEST.why || '') + ' The grey Baseline column on test is <b>post-hoc exploratory</b> (computed after the declared read, not one of its tests).';
    const showing = split === 'val' || useTest;
    $('v-grid').hidden = tab !== 'grid' || !showing;
    $('v-hyp').hidden = tab !== 'hyp' || !showing;
    $('lg').style.background = BBScale.legend();
    document.body.classList.toggle('cvd', BBScale.mode === 'cvd');
    if (!showing) { panel.hidden = true; return; }
    if (tab === 'grid') renderGrid(); else renderHyp();
  }
  $('sp-val').onclick = () => { split = 'val'; pressed(['sp-val', 'sp-test'], 'sp-val'); render(); };
  $('sp-test').onclick = () => { split = 'test'; pressed(['sp-val', 'sp-test'], 'sp-test'); render(); };
  $('cs-ryg').onclick = () => { BBScale.setMode('ryg'); pressed(['cs-ryg', 'cs-cvd'], 'cs-ryg'); render(); };
  $('cs-cvd').onclick = () => { BBScale.setMode('cvd'); pressed(['cs-ryg', 'cs-cvd'], 'cs-cvd'); render(); };
  $('r-as').onclick = () => { strict = false; pressed(['r-as', 'r-strict'], 'r-as'); render(); };
  $('r-strict').onclick = () => { strict = true; pressed(['r-as', 'r-strict'], 'r-strict'); render(); };

  function setTab(t) { tab = t; $('t-grid').setAttribute('aria-selected', String(t === 'grid')); $('t-hyp').setAttribute('aria-selected', String(t === 'hyp')); panel.hidden = true; }
  for (const [id, t] of [['t-grid', 'grid'], ['t-hyp', 'hyp']]) $(id).onclick = () => { setTab(t); try { history.replaceState(null, '', t === 'hyp' ? '#hypotheses' : '#grid'); } catch (e) {} render(); };
  if (location.hash === '#hypotheses') setTab('hyp');
  addEventListener('hashchange', () => { setTab(location.hash === '#hypotheses' ? 'hyp' : 'grid'); if (D) render(); });
  $('f-fam').onchange = e => { famF = e.target.value; save(); render(); };

  Promise.all([json('xdata/grid/val.json'), json('xdata/grid/test.json').catch(() => ({status: 'pending', why: 'No test data file.'}))]).then(([v, t]) => {
    D = v; VAL = v; TEST = t;
    pressed(['cs-ryg', 'cs-cvd'], BBScale.mode === 'cvd' ? 'cs-cvd' : 'cs-ryg');
    $('built').textContent = `data built ${v.built_et} from paper_val output of ${v.paper_val_generated_et}`;
    $('test-why').textContent = t.why || '';
    if (t.status !== 'pending') $('sp-test').textContent = 'Test (declared read, Granite)';
    $('blnote').textContent = v.baseline_note || '';
    $('hlegend').textContent = v.hyp_legend || '';
    $('sig').textContent = (v.seed_sd_upper_pts || 0).toFixed(2);
    $('f-fam').value = famF;
    $('f-models').insertAdjacentHTML('beforeend', v.blocks.map(b => `<button class="chip" data-m="${esc(b.id)}" aria-pressed="${!hidM.has(b.id)}">${esc(b.id === 'api' ? 'API models' : b.label)}</button>`).join(''));
    $('tline').textContent = v.train_line;
    $('recs').innerHTML = '<b>Records only (not shown; amendments 2i/2j):</b> ' + v.records_only.map(r => '<code>' + esc(r.cid) + '</code> (' + esc(r.label) + ')').join('; ') + '. Trained + box with a case is withdrawn to the records-only appendix; the trained no-case under <code>v4min</code> is limitation L1 (<code>docs/paper/LIMITATIONS.md</code>). Values: <code>results/pairs-v1/eval-val/paper-val/paper-val.json</code> (records_only flag) and <code>paper-val.md</code>; Olmo\'s box cell from <code>big-figure.json</code>.';
    $('f-conds').insertAdjacentHTML('beforeend', v.cands.map(c => `<button class="chip" data-c="${esc(c.key)}" aria-pressed="${!hidC.has(c.key)}" title="${esc(c.label)}">${esc(c.code)}<small>${esc(c.missing ? c.missing : c.harness)}</small></button>`).join('') + `<span class="lbl" style="font-weight:500">API: P0 = T0·P0, P1 = T0·P1</span>`);
    $('f-models').onclick = e => { const b = e.target.closest('[data-m]'); if (!b) return; const m = b.dataset.m; hidM.has(m) ? hidM.delete(m) : hidM.add(m); b.setAttribute('aria-pressed', String(!hidM.has(m))); save(); render(); };
    $('f-conds').onclick = e => { const b = e.target.closest('[data-c]'); if (!b) return; const c = b.dataset.c; hidC.has(c) ? hidC.delete(c) : hidC.add(c); b.setAttribute('aria-pressed', String(!hidC.has(c))); save(); render(); };

    $('notelist').innerHTML = Object.values(v.notes).map(n => `<li>${esc(n)}</li>`).join('') + '<li>Loosened replies: a cell counting replies placed by the v5.1 omitted-option-list course fallback; the hover gives how many and the strict value.</li>';
    $('src').innerHTML = '<b>Sources:</b> ' + v.sources.map(s => '<code>' + esc(s) + '</code>').join(', ') + ' (written by <code>code/eval/analysis/paper_val.py</code>; M80, <code>docs/paper/results-val-20261217.md</code>); Haiku 5.5 and Gemini 3.5 Flash-Lite columns computed by the builder with paper_val\'s functions after a known-answer check (Luna P1 reproduced exactly: ' + esc(Object.entries(v.known_answer_check).map(([k, x]) => k + ' ' + x.compared_rels + ' relationships, ' + x.compared_families + ' categories, ' + x.differences.length + ' differences').join('; ')) + '). Test declaration amendment 2f: <code>docs/TEST-DECLARATION-2026-12-15.md</code>. No test-split result is read.';
    render();
  }).catch(err => { $('built').textContent = 'could not load data: ' + err.message; });
  addEventListener('claude:export', e => {
    if (!D) return;
    const rows = [];
    for (const b of D.blocks) for (const col of b.cols) {
      if (col.missing) continue;
      const who = b.api ? col.model : b.label;
      const put = (served, kind, id) => {
        const cid = cidFor(col, SRC[kind]), x = entryOf(cid, kind, id);
        if (x) rows.push({model: who, candidate: col.code + ' ' + col.label, harness: kind === 'e0' ? 'v4box, no equities' : harnessOf(col), served, condition: cid, accuracy: f1(val(x)), n: x.N != null ? Math.round(x.S) + '/' + x.N : '', ci: ci(x.ci)});
      };
      for (const r of D.rels) put(r.label, 'rel', r.id);
      for (const f of D.fams) put(f.label, 'fam', f.id);
      put('No case served', 'nc', 'nocase');
      put('Diagnostic E0', 'e0', 'nocase');
    }
    e.detail.setRows('#grid', rows);
  });
}
</script>"""


def page():
    tpl = (SITE / "results.html").read_text()
    head = tpl[: tpl.index("</head>")]
    head = re.sub(r"<title>.*?</title>", "<title>Final results grid · Benchbook notebook</title>\n"
                  '<meta name="claude:search" content="A colour-graded results grid for a research project: one block per model, '
                  'rows are case-trace relationships and category averages, columns are the experimental conditions (training, '
                  'equities, prompt, case). Hover a cell for counts, interval and runs, click for run details; a second tab shows '
                  'the hypothesis tests per category with pass or fail colouring. Like a heatmap scorecard.">', head, flags=re.S)
    head = re.sub(r'<link rel="stylesheet" href="barchart.css">\s*<script src="barchart.js" defer></script>\s*', "", head)
    hdr = re.search(r'<header class="site">.*?</header>\s*<nav class="sub".*?</nav>', tpl, re.S).group(0)
    hdr = hdr.replace(' aria-current="page"', "").replace('<a href="results-grid.html">', '<a href="results-grid.html" aria-current="page">')
    out = head + CSS + "\n</head>\n<body>\n" + hdr + "\n" + BODY + "\n</body>\n</html>\n"
    (SITE / "results-grid.html").write_text(out)
    print("wrote", SITE / "results-grid.html")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-scale", action="store_true")
    ap.add_argument("--test-analysis-ran", action="store_true",
                    help="only after main says the declared test analysis has run: read eval-test/paper-test-2n/paper-test-2n.json")
    ap.add_argument("--B", type=int, default=10000)
    a = ap.parse_args()
    if a.check_scale:
        check_scale()
        return
    build(a.test_analysis_ran, a.B)
    page()


if __name__ == "__main__":
    main()
