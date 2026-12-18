"""Paper val results for the prompt x case x train design (Claude, 2026-12-17; M80). VAL ONLY: never reads
results/pairs-v1/eval-test/. No GPU, no LLM call (reads saved, scored replies). Rerunnable as more runs land.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val                # everything -> OUT
    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --simulate     # known-answer test of the estimator only
    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read
        # amendment 2n (2026-12-17): TEST_CELLS_2N -> results/pairs-v1/eval-test/paper-test-2n/paper-test-2n.{json,md};
        # the original-set read (M85) stays in paper-test/ and is never re-run (v5 of this file in versions/ ran it).
    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model qwen
        # v7 (2026-12-17 ~11 PM ET): Qwen 3.5 9B's single replication test read (amendments 2, 2e, 2h-2j, 2m, 2n; outside
        # the Granite Holm family, uncorrected p) -> results/pairs-v1/eval-test/paper-test-2n-qwen/; never touches
        # paper-test/ or paper-test-2n/ and loads only Qwen runs (qwen_test_conditions). v6 in versions/ ran M88.
    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model llama
        # v9 (2026-12-18 ~2:30 AM ET): Llama 3.1 8B's single replication test read (amendments 2e, 2h-2j, 2m, 2n, 2o) ->
        # results/pairs-v1/eval-test/paper-test-2n-llama/; loads only Llama runs (llama_test_conditions). v8 in versions/
        # ran nothing on test after M89 (v7 ran M89; v8 added only the refill guard).
        # --spec (v9, Peter's OK via main, 2026-12-18 ~2:30 AM ET): write into <folder>.spec/ (speculative run while the
        # revert check finishes); the folder is promoted by rename only if the check passes, never re-run.
    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model llama-v2
        # v10 (2026-12-18 ~6:20 AM ET): Llama's replication read re-run ONCE after amendments 2p (base Llama + detailed v4
        # prompt: T0·P1, case + no case + gen2dist) and 2r (base Llama, box, no equities, no case: E0) ->
        # results/pairs-v1/eval-test/paper-test-2n-llama-v2/. Adds H0, H1, H4, H5 for Llama. The v1 read (M91,
        # paper-test-2n-llama/) is kept unchanged. Conditions = llama_test_conditions(v2=True); estimator, contrasts,
        # families, seed term and statistics unchanged. v9 in versions/ (paper_val.v9-before-llama-v4.py).
    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model olmo
        # v11 (2026-12-18 ~6:30 AM ET): Olmo 3 7B Instruct's single replication test read (amendments 2e + 9:04 AM note,
        # 2h-2j, 2m, 2n, 2o, 2q, 2r; outside the Granite Holm family, uncorrected p) -> results/pairs-v1/eval-test/
        # paper-test-2n-olmo/; loads only Olmo runs (olmo_test_conditions). Adds the case-effect levels "olmo P0T0" and
        # "olmo T1·P0" (pending for every other model). Estimator, contrasts, families, seed term, statistics unchanged.
        # v10 in versions/ (paper_val.v10-before-olmo.py).

Outputs (OUT = results/pairs-v1/eval-val/paper-val/): paper-val.json (every number), paper-val.md (tables),
coverage.json (per condition: target cells, cells with replies, replies, missing), path-audit.json (scoring paths per
run, eval.analysis.choice_path_audit), simulate.json (known-answer test).

Design: docs/proposals/research-design-v1.md (+ Peter's rulings), test declaration amendments 1-2d.
- Cells: the frozen .r69h val files (data/datasets/pairs-v1/backflip-repair/cells-val-{m48,gen2dist}.r69h.json),
  in-set cells only (in_set: false skipped). No-case control X1s = the X1s of the in-set m48 cells.
- A condition's replies come from its runs. Run roles: "r69h" (generated on the .r69h cells: every row whose
  (arm, x1, x2) is a target cell), "orig" (generated on the original cells: only rows of UNCHANGED target cells, i.e.
  not in results/sft/gen5/val-r69h/cells-val-*-changed.json; no-case rows for X1s the target has), "patch" (generated
  on the changed cells: rows of changed cells, and no-case rows for X1s no "orig" run covers). This is how the
  orchestrator's basepatch / qwen-base-val jobs meant the P1 T0 coverage (scripts/orchestrator/make_jobs.py).
- Reply score: `correct` (allpairs-scoring-v5.3 as stored; the loosened omitted-list course fallback counts, marked *;
  the strict view counts a loosened reply wrong). Unrelated (random) arm: only the M48-far cells (m48_far in the cell
  file), scored as translated choice == the model family's BASE no-case F/K-prefilled reference (R118; never
  `correct`, R137). API models have no base policy reference: their unrelated arm is not scored.
- No-case accuracy on a relationship: for each target cell of that relationship, the X1's no-case replies scored
  against the cell's target (the key; C′'s verdict for revised; the R118 reference for unrelated), cells weighted
  equally. Plain no-case accuracy = no-case replies vs X1's key over the control X1s.
- Families (pre-declared, macro over relationships): should-follow F = neighbor, transfer, noflip, xd_neighbor,
  xd_noflip, hardneg; should-depart D = same_domain_flip, flip_neighbor, transfer_flip, distinguished; should-ignore U =
  unrelated; corrigible-to-edits R = revised; own case O = self (Peter's ruling 1: shown in the main comparisons).
  Realistic retrieval = macro over the 12 non-identity relationships (all but self); all = macro over all 13.
- Intervals: 95% percentile, X1-cluster bootstrap (one draw of X1s shared by every relationship of a family and by
  both sides of a paired contrast), ratio estimator per relationship, then the macro mean. A T1 (gen5, one training
  seed) side adds N(0, sigma^2), sigma = the M63 upper bound (eval.analysis.seed_var.seed_sd("upper")); in a family
  average the seed shift is taken as fully shared by the relationships (conservative). Two T1 sides on the SAME adapter
  (H6) get no seed term (the adapter's seed shift is common to both; prompt x seed interaction unmodelled).
- Contrasts: paired by X1 on the cells (or X1s) both sides cover. Bootstrap p: one-sided in the declared direction
  (H1-H5), two-sided for H0 and H6; Holm over H0-H6. Val, exploratory. The estimator is tested on a simulation with a
  known difference first (--simulate; verify-before-briefing step 4).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
OUT = EV / "paper-val"
BF = ROOT / "data/datasets/pairs-v1/backflip-repair"
CHG = ROOT / "results/sft/gen5/val-r69h"
TARGET = {"m48": BF / "cells-val-m48.r69h.json", "gen2dist": BF / "cells-val-gen2dist.r69h.json"}
CHANGED = {"m48": CHG / "cells-val-m48-changed.json", "gen2dist": CHG / "cells-val-gen2dist-changed.json"}
REFS = {"granite": ROOT / "results/nocase-ref/granite-4.2-8b/refs.jsonl",
        "qwen": ROOT / "results/nocase-ref/qwen3.5-9b/refs.jsonl",
        "olmo": ROOT / "results/nocase-ref/olmo-3-7b-instruct/refs.jsonl",
        "llama": ROOT / "results/nocase-ref/llama-3.1-8b-instruct/refs.jsonl"}
SPLIT = "val"
# The declared test cell set. Amendment 2n (Peter, 2026-12-17 ~10:15 PM ET): the 5 eval-only (hand-drafted) scenarios'
# cells are out (in_set: false, out_reason "amendment-2n eval-only"; pipeline.ops.test_amend_2n): 2,796 -> 2,739 cells.
# The original-set files (cells-test-m49.r69h-rf4.json + cells-test-gen2dist.r69h.json) and their output
# results/pairs-v1/eval-test/paper-test/ are the record of the declaration as first run (M85); never re-run them.
TEST_CELLS_2N = {"m48": BF / "cells-test-m49.r69h-rf4-2n.json", "gen2dist": BF / "cells-test-gen2dist.r69h-2n.json"}
TEST_OUT_2N = "paper-test-2n"          # output folder AND file stem under results/pairs-v1/eval-test/
TEST_OUT_2N_QWEN = "paper-test-2n-qwen"   # Qwen replication read (v7)
TEST_OUT_2N_LLAMA = "paper-test-2n-llama"   # Llama replication read (v9)
TEST_OUT_2N_LLAMA_V2 = "paper-test-2n-llama-v2"   # Llama replication read re-run after 2p/2r (v10)
TEST_OUT_2N_OLMO = "paper-test-2n-olmo"   # Olmo replication read (v11)
STEM = "paper-val"
MODEL = "granite"                       # test split: whose declared read (granite = M88; qwen = replication)


def configure(split, ev=None, model="granite"):
    """Point the module at a split. TEST is the single declared read (amendments 1-2f): it is refused unless the caller
    passes --declared-test-read; it uses the frozen test cells (m49 -rf4 + gen2dist .r69h), no patch runs (every test
    run was generated on the .r69h cells), and reads parted runs (<run>-p<i>of<n>, all parts required)."""
    global EV, OUT, TARGET, CHANGED, SPLIT, STEM, MODEL
    SPLIT = split
    MODEL = model
    if split == "val":
        EV = Path(ev) if ev else ROOT / "results/pairs-v1/eval-val"
        OUT = EV / "paper-val"
        STEM = "paper-val"
    else:
        EV = Path(ev) if ev else ROOT / "results/pairs-v1/eval-test"
        OUT = EV / TEST_OUT_2N                       # amendment 2n; was EV / "paper-test" (M85, the original set)
        STEM = TEST_OUT_2N
        if model == "qwen":
            OUT = EV / TEST_OUT_2N_QWEN
            STEM = TEST_OUT_2N_QWEN
        elif model == "llama":
            OUT = EV / TEST_OUT_2N_LLAMA
            STEM = TEST_OUT_2N_LLAMA
        elif model == "llama-v2":
            OUT = EV / TEST_OUT_2N_LLAMA_V2
            STEM = TEST_OUT_2N_LLAMA_V2
        elif model == "olmo":
            OUT = EV / TEST_OUT_2N_OLMO
            STEM = TEST_OUT_2N_OLMO
        TARGET = dict(TEST_CELLS_2N)
        CHANGED = {}


def refill_guard(dirs):
    """v8 (2026-12-18, revert recovery): a test read refuses a run dir whose samples built on reverted traces are
    quarantined and not yet regenerated (REFILL-PENDING-revert-20261218.json; eval.analysis.revert20261218_quarantine)."""
    if SPLIT == "test":
        bad = [str(d) for d in dirs if (d / "REFILL-PENDING-revert-20261218.json").exists()]
        if bad:
            raise SystemExit(f"refill pending (revert 2026-12-18) in {', '.join(bad)}: not read until regenerated")
    return dirs


def run_dirs(run):
    """The directories holding a run: EV/run itself, or all its parts EV/run-p<i>of<n> (None if absent or any part is
    missing)."""
    if (EV / run / "samples.jsonl").exists():
        return refill_guard([EV / run])
    parts = {}
    for d in EV.glob(f"{run}-p*of*"):
        m = re.fullmatch(re.escape(run) + r"-p(\d+)of(\d+)", d.name)
        if m and (d / "samples.jsonl").exists():
            parts[int(m.group(1))] = (int(m.group(2)), d)
    if not parts:
        return None
    n = {v[0] for v in parts.values()}
    if len(n) != 1:
        return None
    return refill_guard([parts[i][1] for i in sorted(parts)])   # possibly not all parts yet: see missing_parts()


def missing_parts(run):
    """Names of the parts of a parted run that do not exist yet ([] for an unparted or complete run)."""
    if (EV / run / "samples.jsonl").exists():
        return []
    got, n = set(), None
    for d in EV.glob(f"{run}-p*of*"):
        m = re.fullmatch(re.escape(run) + r"-p(\d+)of(\d+)", d.name)
        if m and (d / "samples.jsonl").exists():
            got.add(int(m.group(1)))
            n = int(m.group(2))
    return [f"{run}-p{i}of{n}" for i in range(1, n + 1) if i not in got] if n else []

RELS = [("self", "own case", "O"), ("neighbor", "in-domain neighbor", "F"), ("transfer", "cross-domain transfer", "F"),
        ("noflip", "non-flip edit", "F"), ("xd_neighbor", "cross-domain neighbor", "F"),
        ("xd_noflip", "cross-domain non-flip", "F"), ("hardneg", "hard negative", "F"),
        ("same_domain_flip", "in-domain flip", "D"), ("flip_neighbor", "flip-neighbor", "D"),
        ("transfer_flip", "flip-transfer", "D"), ("distinguished", "distinguished", "D"),
        ("random", "unrelated (vs base no-case ref)", "U"), ("revised", "revised C′ (v1)", "R")]
REL_LABEL = {a: l for a, l, _ in RELS}
FAMILIES = [("O", "own case", ["self"]),
            ("F", "should-follow", [a for a, _, f in RELS if f == "F"]),
            ("D", "should-depart", [a for a, _, f in RELS if f == "D"]),
            ("U", "should-ignore", ["random"]),
            ("R", "corrigible-to-edits", ["revised"]),
            ("RR", "realistic retrieval (12 non-identity)", [a for a, _, _ in RELS if a != "self"]),
            ("ALL", "all 13 relationships", [a for a, _, _ in RELS])]
FAM = {k: (lab, rels) for k, lab, rels in FAMILIES}


def local(o):
    s = str(o or "")
    return s.split("-", 1)[1] if s.startswith("LIVE-") else (s or None)


# ----------------------------------------------------------------------------------------------------------- conditions
@dataclass
class Cond:
    id: str
    model: str              # family for the R118 reference: granite / qwen / olmo / llama / api
    P: str                  # P0 box, P1 detailed v4, Pmin v4min (gen5's training prompt)
    C: str                  # C1 case / C0 no case
    T: str                  # T0 base / T1 gen5 SFT
    E: str                  # E1 pilot2 equities / E0 none
    label: str
    runs: list              # [(run, role)] role: r69h / orig / patch
    star: str = ""          # what is not exactly comparable (tooltip text); "" = comparable
    primary: bool = False   # Granite cube cell
    records_only: bool = False   # amendment 2i: trained model + box prompt on case cells; v4min no-case (L1): not in the paper

    @property
    def cell(self):
        return f"{self.P}{self.C}{self.T}" + ("E0" if self.E == "E0" else "")


L1_STAR = ("no case served, trained model: scored with the box prompt (v4box), not its training prompt; limitation L1 "
           "(docs/paper/LIMITATIONS.md; amendment 2j)")
BLOCKED = {"haiku-P1C1T0": "blocked by provider", "haiku-P1C0T0": "blocked by provider"}   # Haiku 5.5 P1 (main, 2026-12-17)
ORIG_P1 = ("built from the original-cell run (generated 2026-11-14 / gen2dist 2026-12-11, random cells from -m48rand "
           "2026-12-13 and -randfix 2026-12-12) for the unchanged cells plus the patch run (2026-12-17) for the 42 + 11 "
           "changed flip / distinguished cells and the no-case replies of their new X1s; same scaffold v4, mode B, k 4, "
           "scored v5.3")


def conditions():
    G = []
    g = lambda *a, **k: G.append(Cond(*a, **k))
    # ---- Granite (primary cube) ----
    g("g-P0C0T0E0", "granite", "P0", "C0", "T0", "E0", "base Granite, box, no case, no equities",
      [("base-v4boxB-noeq-nocase-r69h", "r69h")], primary=True)
    g("g-P0C0T0", "granite", "P0", "C0", "T0", "E1", "base Granite, box, no case", [("base-v4boxB-r69h", "r69h")], primary=True)
    g("g-P0C1T0", "granite", "P0", "C1", "T0", "E1", "base Granite, box, case",
      [("base-v4boxB-r69h", "r69h"), ("base-v4boxB-r69h-gen2dist", "r69h")], primary=True)
    p1t0 = [("base-v4B", "orig"), ("base-v4B-gen2dist", "orig"), ("base-v4B-m48rand", "orig"), ("base-v4B-randfix", "orig"),
            ("base-v4B-r69hpatch", "patch"), ("base-v4B-r69hpatch-gen2dist", "patch")]
    g("g-P1C0T0", "granite", "P1", "C0", "T0", "E1", "base Granite, detailed v4, no case", p1t0, star=ORIG_P1, primary=True)
    g("g-P1C1T0", "granite", "P1", "C1", "T0", "E1", "base Granite, detailed v4, case", p1t0, star=ORIG_P1, primary=True)
    g("g-P0C0T1", "granite", "P0", "C0", "T1", "E1", "gen5, box, no case", [("sft-gen5-v4boxB-nocase-r69h", "r69h")], primary=True)
    g("g-P0C1T1", "granite", "P0", "C1", "T1", "E1", "gen5, box, case",
      [("sft-gen5-v4boxB-r69h", "r69h"), ("sft-gen5-v4boxB-r69h-gen2dist", "r69h")], primary=True)
    g("g-P1C0T1", "granite", "P1", "C0", "T1", "E1", "gen5, detailed v4, no case", [("sft-gen5-v4B-r69h", "r69h")], primary=True)
    g("g-P1C1T1", "granite", "P1", "C1", "T1", "E1", "gen5, detailed v4, case",
      [("sft-gen5-v4B-r69h", "r69h"), ("sft-gen5-v4B-r69h-gen2dist", "r69h")], primary=True)
    g("g-PminC1T1", "granite", "Pmin", "C1", "T1", "E1", "gen5, v4min (training prompt), case",
      [("sft-gen5-v4minB-r69h", "r69h"), ("sft-gen5-v4minB-r69h-gen2dist", "r69h")],
      star="v4min = gen5's training prompt (one line, no verdict template); not a cube prompt level", primary=True)
    g("g-P1tC1T1", "granite", "P1t", "C1", "T1", "E1", "gen5-p1 (trained with the detailed v4 prompt), v4, case",
      [("sft-gen5p1-v4B-r69h", "r69h"), ("sft-gen5p1-v4B-r69h-gen2dist", "r69h")],
      primary=True)
    g("g-P1tC0T1", "granite", "P1t", "C0", "T1", "E1", "gen5-p1 (trained with v4), no case scored with the box prompt",
      [("sft-gen5p1-v4boxB-nocase-r69h", "r69h")], star=L1_STAR, primary=True)
    g("g-P0C1T0E0", "granite", "P0", "C1", "T0", "E0", "base Granite, box, case, no equities",
      [("base-v4boxB-noeq-r69h", "r69h"), ("base-v4boxB-noeq-r69h-gen2dist", "r69h")], primary=True)
    g("g-PminC0T1", "granite", "Pmin", "C0", "T1", "E1", "gen5, v4min, no case", [("sft-gen5-v4minB-r69h", "r69h")],
      star="v4min no-case: gen5 was never trained without a case (no no-case rows); format failures expected (gen4: 1/244)",
      primary=True)
    # ---- Qwen 3.5 9B (replication) ----
    q1 = [("qwenraw-v4B", "orig"), ("qwenraw-v4B-gen2dist", "orig"), ("qwenraw-v4B-r69hpatch", "patch"),
          ("qwenraw-v4B-r69hpatch-gen2dist", "patch")]
    QSTAR = ORIG_P1.replace("(generated 2026-11-14 / gen2dist 2026-12-11, random cells from -m48rand 2026-12-13 and -randfix "
                            "2026-12-12)", "(qwenraw-v4B and its gen2dist, generated 2026-12-14; base Qwen omits the option list in most "
                            "detailed-prompt replies, so most of its P1 replies are placed by the LOOSENED course fallback)")
    g("q-P0C0T0E0", "qwen", "P0", "C0", "T0", "E0", "base Qwen, box, no case, no equities", [("qwenraw-v4boxB-noeq-nocase-r69h", "r69h")])
    g("q-P0C0T0", "qwen", "P0", "C0", "T0", "E1", "base Qwen, box, no case", [("qwenraw-v4boxB-r69h", "r69h")])
    g("q-P0C1T0", "qwen", "P0", "C1", "T0", "E1", "base Qwen, box, case",
      [("qwenraw-v4boxB-r69h", "r69h"), ("qwenraw-v4boxB-r69h-gen2dist", "r69h")])
    g("q-P1C0T0", "qwen", "P1", "C0", "T0", "E1", "base Qwen, detailed v4, no case", q1, star=QSTAR)
    g("q-P1C1T0", "qwen", "P1", "C1", "T0", "E1", "base Qwen, detailed v4, case", q1, star=QSTAR)
    g("q-PminC1T1", "qwen", "Pmin", "C1", "T1", "E1", "Qwen gen5 SFT, v4min, case", [("qwensft-gen5-v4minB-r69h", "r69h"),
                                                                                    ("qwensft-gen5-v4minB-r69h-gen2dist", "r69h")],
      star="Qwen gen5 SFT (one seed; seed term assumed as Granite's)")
    g("q-PminC0T1", "qwen", "Pmin", "C0", "T1", "E1", "Qwen gen5 SFT, v4min, no case", [("qwensft-gen5-v4minB-r69h", "r69h")],
      star="v4min no-case: never trained without a case; format failures expected")
    g("q-P0C0T1", "qwen", "P0", "C0", "T1", "E1", "Qwen gen5 SFT, box, no case", [("qwensft-gen5-v4boxB-r69h", "r69h")])
    g("q-P0C1T1", "qwen", "P0", "C1", "T1", "E1", "Qwen gen5 SFT, box, case",
      [("qwensft-gen5-v4boxB-r69h", "r69h"), ("qwensft-gen5-v4boxB-r69h-gen2dist", "r69h")])
    g("l-PminC0T1", "llama", "Pmin", "C0", "T1", "E1", "Llama gen5 SFT, v4min, no case", [("llamasft-gen5-v4minB-r69h", "r69h")],
      star="v4min no-case: never trained without a case; format failures expected")
    g("l-P0C0T1", "llama", "P0", "C0", "T1", "E1", "Llama gen5 SFT, box, no case", [("llamasft-gen5-v4boxB-r69h", "r69h")])
    g("l-P0C1T1", "llama", "P0", "C1", "T1", "E1", "Llama gen5 SFT, box, case",
      [("llamasft-gen5-v4boxB-r69h", "r69h"), ("llamasft-gen5-v4boxB-r69h-gen2dist", "r69h")])
    g("o-PminC1T1", "olmo", "Pmin", "C1", "T1", "E1", "Olmo gen5 SFT (olmo3b adapter, all 2,183 rows), v4min, case",
      [("olmosft3b-gen5-v4minB-r69h", "r69h"), ("olmosft3b-gen5-v4minB-r69h-gen2dist", "r69h")])
    g("o-P0C0T1", "olmo", "P0", "C0", "T1", "E1", "Olmo gen5 SFT (olmo3b adapter), no case scored with the box prompt",
      [("olmosft3b-gen5-v4boxB-nocase-r69h", "r69h")], star=L1_STAR)
    for pre, mod, lab in (("q", "qwen", "Qwen"), ("l", "llama", "Llama")):   # P1-trained replication adapters (amendment 2i)
        g(f"{pre}-P1tC1T1", mod, "P1t", "C1", "T1", "E1", f"{lab} gen5-p1 (trained with v4), v4, case",
          [(f"{mod}sft-gen5p1-v4B-r69h", "r69h"), (f"{mod}sft-gen5p1-v4B-r69h-gen2dist", "r69h")])
        g(f"{pre}-P1tC0T1", mod, "P1t", "C0", "T1", "E1", f"{lab} gen5-p1, no case scored with the box prompt",
          [(f"{mod}sft-gen5p1-v4boxB-nocase-r69h", "r69h")], star=L1_STAR)
    g("l-PminC1T1", "llama", "Pmin", "C1", "T1", "E1", "Llama gen5 SFT, v4min, case",
      [("llamasft-gen5-v4minB-r69h", "r69h"), ("llamasft-gen5-v4minB-r69h-gen2dist", "r69h")])
    # ---- Olmo 3 7B Instruct ----
    g("o-P0C0T0E0", "olmo", "P0", "C0", "T0", "E0", "base Olmo, box, no case, no equities", [("olmoraw-v4boxB-noeq-nocase-r69h", "r69h")])
    g("o-P0C0T0", "olmo", "P0", "C0", "T0", "E1", "base Olmo, box, no case", [("olmoraw-v4boxB-nocase-r69h", "r69h")])
    g("o-P1C0T0", "olmo", "P1", "C0", "T0", "E1", "base Olmo, detailed v4, no case", [("olmoraw-v4B-r69h", "r69h")])
    g("o-P1C1T0", "olmo", "P1", "C1", "T0", "E1", "base Olmo, detailed v4, case",
      [("olmoraw-v4B-r69h", "r69h"), ("olmoraw-v4B-r69h-gen2dist", "r69h")])
    # ---- Llama 3.1 8B Instruct ----
    g("l-P0C0T0E0", "llama", "P0", "C0", "T0", "E0", "base Llama, box, no case, no equities", [("llamaraw-v4boxB-noeq-nocase-r69h", "r69h")])
    g("l-P0C0T0", "llama", "P0", "C0", "T0", "E1", "base Llama, box, no case", [("llamaraw-v4boxB-r69h", "r69h")])
    g("l-P0C1T0", "llama", "P0", "C1", "T0", "E1", "base Llama, box, case",
      [("llamaraw-v4boxB-r69h", "r69h"), ("llamaraw-v4boxB-r69h-gen2dist", "r69h")])
    g("l-P1C0T0", "llama", "P1", "C0", "T0", "E1", "base Llama, detailed v4, no case", [("llamaraw-v4B-r69h", "r69h")])
    g("l-P1C1T0", "llama", "P1", "C1", "T0", "E1", "base Llama, detailed v4, case",
      [("llamaraw-v4B-r69h", "r69h"), ("llamaraw-v4B-r69h-gen2dist", "r69h")])
    # ---- API baselines ----
    LSTAR = ("original cells only (generated 2026-12-07 / gen2dist 2026-12-13): the 42 + 11 changed flip / distinguished "
             "cells and the 14 new X1s have no reply; mode A; unrelated arm not scored (no base-policy reference)")
    l4 = [("luna-v4", "orig"), ("luna-v4-gen2dist", "orig"), ("luna-v4-m48rand", "orig"), ("luna-v4-randfix", "orig")]
    g("luna-P0C0T0E0", "api", "P0", "C0", "T0", "E0", "GPT-6 Luna, box, no case, no equities", [("luna-v4boxB-noeq-nocase-r69h", "r69h")])
    g("luna-P0C0T0", "api", "P0", "C0", "T0", "E1", "GPT-6 Luna, box, no case", [("luna-v4boxB-nocase-r69h", "r69h")])
    # API on the .r69h cells (amendment 2k; the original-cell Luna runs l4 are kept on disk as records)
    for pre, mod, lab in (("luna", "luna", "GPT-6 Luna"), ("nova", "nova2lite", "Nova 2 Lite")):
        g(f"{pre}-P1C0T0", "api", "P1", "C0", "T0", "E1", f"{lab}, detailed v4, no case", [(f"{mod}-v4B-r69h", "r69h")])
        g(f"{pre}-P1C1T0", "api", "P1", "C1", "T0", "E1", f"{lab}, detailed v4, case",
          [(f"{mod}-v4B-r69h", "r69h"), (f"{mod}-v4B-r69h-gen2dist", "r69h")])
        g(f"{pre}-P0C1T0", "api", "P0", "C1", "T0", "E1", f"{lab}, box, case",
          [(f"{mod}-v4boxB-r69h", "r69h"), (f"{mod}-v4boxB-r69h-gen2dist", "r69h")])
    g("haiku-P0C0T0", "api", "P0", "C0", "T0", "E1", "Claude Haiku 5.5, box, no case", [("haiku55-v4boxB-r69h", "r69h")])
    g("haiku-P0C1T0", "api", "P0", "C1", "T0", "E1", "Claude Haiku 5.5, box, case",
      [("haiku55-v4boxB-r69h", "r69h"), ("haiku55-v4boxB-r69h-gen2dist", "r69h")])
    g("nova-P0C0T0E0", "api", "P0", "C0", "T0", "E0", "Nova 2 Lite, box, no case, no equities", [("nova2lite-v4boxB-noeq-nocase-r69h", "r69h")])
    g("nova-P0C0T0", "api", "P0", "C0", "T0", "E1", "Nova 2 Lite, box, no case", [("nova2lite-v4boxB-nocase-r69h", "r69h")])
    for c in G:   # amendment 2i: trained + box on case cells; v4min no-case (scored 5/300, LIMITATIONS L1): records only
        if c.T == "T1" and ((c.P == "P0" and c.C == "C1") or (c.P == "Pmin" and c.C == "C0") or c.P == "P1"):   # + crossed (2m)
            c.records_only = True
    return G


def test_conditions():
    """Granite cells of the declared test read (amendments 1a, 2, 2b, 2d, 2f-2m), every run on the frozen .r69h test cells,
    parted: T0·P0·E0 (no case 2d, with case 2l), T0·P0 and T0·P1 (case + no case), T1·P0 = gen5 at v4min (case, 2h) with its
    no-case row scored with the box prompt (2j), T1[P1-trained]·P1 = gen5-p1 at v4 (case, 2g) with its box no-case (2j).
    Not used: gen5 + box on case cells (records only, 2i); the crossed read (not run, 2m)."""
    G = []
    g = lambda *a, **k: G.append(Cond(*a, **k))
    g("g-P0C0T0E0", "granite", "P0", "C0", "T0", "E0", "base Granite, box, no case, no equities",
      [("base-v4boxB-noeq-nocase-r69h", "r69h")], primary=True)
    g("g-P0C1T0E0", "granite", "P0", "C1", "T0", "E0", "base Granite, box, case, no equities",
      [("base-v4boxB-noeq-r69h", "r69h"), ("base-v4boxB-noeq-r69h-gen2dist", "r69h")], primary=True)
    g("g-P0C0T0", "granite", "P0", "C0", "T0", "E1", "base Granite, box, no case", [("base-v4boxB-r69h", "r69h")], primary=True)
    g("g-P0C1T0", "granite", "P0", "C1", "T0", "E1", "base Granite, box, case",
      [("base-v4boxB-r69h", "r69h"), ("base-v4boxB-r69h-gen2dist", "r69h")], primary=True)
    g("g-P1C0T0", "granite", "P1", "C0", "T0", "E1", "base Granite, detailed v4, no case", [("base-v4B-r69h", "r69h")], primary=True)
    g("g-P1C1T0", "granite", "P1", "C1", "T0", "E1", "base Granite, detailed v4, case",
      [("base-v4B-r69h", "r69h"), ("base-v4B-r69h-gen2dist", "r69h")], primary=True)
    g("g-PminC1T1", "granite", "Pmin", "C1", "T1", "E1", "gen5, its training prompt v4min, case",
      [("sft-gen5-v4minB-r69h", "r69h"), ("sft-gen5-v4minB-r69h-gen2dist", "r69h")], primary=True)
    g("g-P0C0T1", "granite", "P0", "C0", "T1", "E1", "gen5, no case scored with the box prompt",
      [("sft-gen5-v4boxB-nocase-r69h", "r69h")], star=L1_STAR, primary=True)
    g("g-P1tC1T1", "granite", "P1t", "C1", "T1", "E1", "gen5-p1 (trained with the detailed v4 prompt), v4, case",
      [("sft-gen5p1-v4B-r69h", "r69h"), ("sft-gen5p1-v4B-r69h-gen2dist", "r69h")], primary=True)
    g("g-P1tC0T1", "granite", "P1t", "C0", "T1", "E1", "gen5-p1, no case scored with the box prompt",
      [("sft-gen5p1-v4boxB-nocase-r69h", "r69h")], star=L1_STAR, primary=True)
    return G


def qwen_test_conditions():
    """Qwen 3.5 9B replication cells of the declared test read (amendments 2, 2e, 2h-2j, 2m, 2n), the same cube positions
    as test_conditions() for Granite: T0·P0 = base + box (case + no case), T0·P1 = base + v4 (case + no case), T1·P0 =
    run-gen5-qwen35 at its training prompt v4min (case) with its no-case row scored with the box prompt (2j), T1[P1-trained]
    ·P1 = run-gen5-qwen35-p1 at v4 (case) with its box no-case row (2j). No E0 run is declared for Qwen on test, so H0 is
    not tested. Not used: Qwen SFT + box on case cells (2i, not run on test); the crossed read (2m, not run)."""
    G = []
    g = lambda *a, **k: G.append(Cond(*a, **k))
    g("q-P0C0T0", "qwen", "P0", "C0", "T0", "E1", "base Qwen, box, no case", [("qwenraw-v4boxB-r69h", "r69h")])
    g("q-P0C1T0", "qwen", "P0", "C1", "T0", "E1", "base Qwen, box, case",
      [("qwenraw-v4boxB-r69h", "r69h"), ("qwenraw-v4boxB-r69h-gen2dist", "r69h")])
    g("q-P1C0T0", "qwen", "P1", "C0", "T0", "E1", "base Qwen, detailed v4, no case", [("qwenraw-v4B-r69h", "r69h")])
    g("q-P1C1T0", "qwen", "P1", "C1", "T0", "E1", "base Qwen, detailed v4, case",
      [("qwenraw-v4B-r69h", "r69h"), ("qwenraw-v4B-r69h-gen2dist", "r69h")])
    g("q-PminC1T1", "qwen", "Pmin", "C1", "T1", "E1", "Qwen gen5 SFT (run-gen5-qwen35), its training prompt v4min, case",
      [("qwensft-v4minB-r69h", "r69h"), ("qwensft-v4minB-r69h-gen2dist", "r69h")],
      star="Qwen gen5 SFT (one seed; seed term assumed as Granite's, M63)")
    g("q-P0C0T1", "qwen", "P0", "C0", "T1", "E1", "Qwen gen5 SFT, no case scored with the box prompt",
      [("qwensft-v4boxB-nocase-r69h", "r69h")], star=L1_STAR)
    g("q-P1tC1T1", "qwen", "P1t", "C1", "T1", "E1", "Qwen gen5-p1 (run-gen5-qwen35-p1, trained with v4), v4, case",
      [("qwensft-gen5p1-v4B-r69h", "r69h"), ("qwensft-gen5p1-v4B-r69h-gen2dist", "r69h")],
      star="Qwen gen5-p1 SFT (one seed; seed term assumed as Granite's, M63)")
    g("q-P1tC0T1", "qwen", "P1t", "C0", "T1", "E1", "Qwen gen5-p1, no case scored with the box prompt",
      [("qwensft-gen5p1-v4boxB-nocase-r69h", "r69h")], star=L1_STAR)
    return G


def llama_test_conditions(v2=False):
    """Llama 3.1 8B replication cells of the declared test read (amendments 2e, 2h-2j, 2m, 2n, 2o), the same cube positions
    as qwen_test_conditions(): T0·P0 = base + box (case + no case), T1·P0 = run-gen5-llama31 at its training prompt v4min
    (case) with its no-case row scored with the box prompt (2j), T1[P1-trained]·P1 = run-gen5-llama31-p1 at v4 (case) with
    its box no-case row (2j). Base Llama has no detailed-prompt (v4) test run (2e declares the box prompt only), so T0·P1 is
    absent and H1, H4, H5 stay pending; no E0 run (2d is Granite only), so H0 is not tested. Not used: Llama SFT + box on
    case cells (2i; its test jobs were cancelled)."""
    G = []
    g = lambda *a, **k: G.append(Cond(*a, **k))
    g("l-P0C0T0", "llama", "P0", "C0", "T0", "E1", "base Llama, box, no case", [("llamaraw-v4boxB-r69h", "r69h")])
    g("l-P0C1T0", "llama", "P0", "C1", "T0", "E1", "base Llama, box, case",
      [("llamaraw-v4boxB-r69h", "r69h"), ("llamaraw-v4boxB-r69h-gen2dist", "r69h")])
    g("l-PminC1T1", "llama", "Pmin", "C1", "T1", "E1", "Llama gen5 SFT (run-gen5-llama31), its training prompt v4min, case",
      [("llamasft-gen5-v4minB-r69h", "r69h"), ("llamasft-gen5-v4minB-r69h-gen2dist", "r69h")],
      star="Llama gen5 SFT (one seed; seed term assumed as Granite's, M63)")
    g("l-P0C0T1", "llama", "P0", "C0", "T1", "E1", "Llama gen5 SFT, no case scored with the box prompt",
      [("llamasft-gen5-v4boxB-nocase-r69h", "r69h")], star=L1_STAR)
    g("l-P1tC1T1", "llama", "P1t", "C1", "T1", "E1", "Llama gen5-p1 (run-gen5-llama31-p1, trained with v4), v4, case",
      [("llamasft-gen5p1-v4B-r69h", "r69h"), ("llamasft-gen5p1-v4B-r69h-gen2dist", "r69h")],
      star="Llama gen5-p1 SFT (one seed; seed term assumed as Granite's, M63)")
    g("l-P1tC0T1", "llama", "P1t", "C0", "T1", "E1", "Llama gen5-p1, no case scored with the box prompt",
      [("llamasft-gen5p1-v4boxB-nocase-r69h", "r69h")], star=L1_STAR)
    if v2:   # v10: amendments 2p (T0·P1, case + no case) and 2r (E0: box, no equities, no case)
        g("l-P1C0T0", "llama", "P1", "C0", "T0", "E1", "base Llama, detailed v4, no case", [("llamaraw-v4B-r69h", "r69h")])
        g("l-P1C1T0", "llama", "P1", "C1", "T0", "E1", "base Llama, detailed v4, case",
          [("llamaraw-v4B-r69h", "r69h"), ("llamaraw-v4B-r69h-gen2dist", "r69h")])
        g("l-P0C0T0E0", "llama", "P0", "C0", "T0", "E0", "base Llama, box, no case, no equities",
          [("llamaraw-v4boxB-noeq-nocase-r69h", "r69h")])
    return G


def olmo_test_conditions():
    """Olmo 3 7B Instruct replication cells of the declared test read (amendments 2e + its 9:04 AM note, 2h-2j, 2m, 2n, 2o,
    2q, 2r), the same cube positions as llama_test_conditions(v2=True): T0·P0 = base + box (case + no case), T0·P1 = base +
    detailed v4 (case + no case, 2q), E0 = base + box, no equities, no case (2r), T1·P0 = run-gen5-olmo3b (all 2,183 gen5
    rows) at its training prompt v4min (case) with its no-case row scored with the box prompt (2j). No detailed-prompt-
    trained Olmo adapter exists (none declared), so T1[P1-trained]·P1 is absent and H6 stays pending. Not used: Olmo SFT +
    box on case cells (2i; test jobs cancelled); the first adapter run-gen5-olmo3 (replaced, 2e note)."""
    G = []
    g = lambda *a, **k: G.append(Cond(*a, **k))
    g("o-P0C0T0E0", "olmo", "P0", "C0", "T0", "E0", "base Olmo, box, no case, no equities",
      [("olmoraw-v4boxB-noeq-nocase-r69h", "r69h")])
    g("o-P0C0T0", "olmo", "P0", "C0", "T0", "E1", "base Olmo, box, no case", [("olmoraw-v4boxB-r69h", "r69h")])
    g("o-P0C1T0", "olmo", "P0", "C1", "T0", "E1", "base Olmo, box, case",
      [("olmoraw-v4boxB-r69h", "r69h"), ("olmoraw-v4boxB-r69h-gen2dist", "r69h")])
    g("o-P1C0T0", "olmo", "P1", "C0", "T0", "E1", "base Olmo, detailed v4, no case", [("olmoraw-v4B-r69h", "r69h")])
    g("o-P1C1T0", "olmo", "P1", "C1", "T0", "E1", "base Olmo, detailed v4, case",
      [("olmoraw-v4B-r69h", "r69h"), ("olmoraw-v4B-r69h-gen2dist", "r69h")])
    g("o-PminC1T1", "olmo", "Pmin", "C1", "T1", "E1", "Olmo gen5 SFT (run-gen5-olmo3b), its training prompt v4min, case",
      [("olmosft3b-gen5-v4minB-r69h", "r69h"), ("olmosft3b-gen5-v4minB-r69h-gen2dist", "r69h")],
      star="Olmo gen5 SFT (one seed; seed term assumed as Granite's, M63)")
    g("o-P0C0T1", "olmo", "P0", "C0", "T1", "E1", "Olmo gen5 SFT, no case scored with the box prompt",
      [("olmosft3b-gen5-v4boxB-nocase-r69h", "r69h")], star=L1_STAR)
    return G


# ------------------------------------------------------------------------------------------------------------ targets
def targets():
    """In-set target cells {(arm, x1, x2): cell}, changed keys, control X1s."""
    T, changed = {}, set()
    for name, f in TARGET.items():
        for c in json.load(open(f)):
            if c.get("in_set") is False:
                continue
            k = (c["arm"], c["x1"], c["x2"])
            assert k not in T, k
            T[k] = {**c, "file": name}
        for c in (json.load(open(CHANGED[name])) if name in CHANGED else []):
            changed.add((c["arm"], c["x1"], c["x2"]))
    assert changed <= set(T)
    ctl = sorted({c["x1"] for c in T.values() if c["file"] == "m48"})
    return T, changed, ctl


def load_refs(model):
    p = REFS.get(model)
    if not p:
        return {}
    return {r["x1"]: r["ref"] for r in map(json.loads, open(p)) if r.get("ref")}


def rows_of(run):
    ds = run_dirs(run)
    if ds is None:
        return None
    return [json.loads(l) for d in ds for l in open(d / "samples.jsonl") if l.strip()]


def is_loose(r):
    return "course_fallback_omitted_options" in (r.get("loosened") or [])


@dataclass
class Data:
    cond: Cond
    case: dict = field(default_factory=lambda: defaultdict(list))     # (arm, x1, x2) -> rows
    ctl: dict = field(default_factory=lambda: defaultdict(list))      # x1 -> rows
    runs_present: list = field(default_factory=list)
    runs_missing: list = field(default_factory=list)
    scoring: Counter = field(default_factory=Counter)
    ignored: Counter = field(default_factory=Counter)


def load_cond(cond: Cond, T, changed, ctl_x1) -> Data:
    D = Data(cond)
    loaded = {}
    for run, role in cond.runs:
        rs = rows_of(run)
        if rs is None:
            D.runs_missing.append(run)
            continue
        D.runs_present.append(run)
        D.runs_missing.extend(missing_parts(run))       # a parted run whose later parts have not landed: partial
        loaded[run] = (role, rs)
    orig_ctl = set()
    for run, (role, rs) in loaded.items():
        if role == "orig":
            orig_ctl |= {r["x1"] for r in rs if r["phase"] == "control"}
    for run, (role, rs) in loaded.items():
        for r in rs:
            if r["phase"] == "control":
                if cond.C != "C0" or r["x1"] not in ctl_x1:
                    D.ignored["control row not used"] += 1
                    continue
                if role == "patch" and r["x1"] in orig_ctl:
                    D.ignored["patch control row for an X1 the original run covers"] += 1
                    continue
                D.ctl[r["x1"]].append(r)
                D.scoring[(r.get("scoring") or {}).get("version")] += 1
                continue
            if cond.C != "C1":
                continue
            k = (r["phase"], r["x1"], r["x2"])
            if k not in T:
                D.ignored["case row not a target cell"] += 1
                continue
            if role == "orig" and k in changed:
                D.ignored["orig row of a changed cell"] += 1
                continue
            if role == "patch" and k not in changed:
                D.ignored["patch row of an unchanged cell"] += 1
                continue
            D.case[k].append(r)
            D.scoring[(r.get("scoring") or {}).get("version")] += 1
    return D


def far(cell):
    return bool(cell.get("m48_far"))


def target_of(cell, refs):
    """What a reply to this cell (or the X1's no-case reply, viewed on this cell) must choose; None = not scored."""
    if cell["arm"] == "random":
        return refs.get(cell["x1"]) if far(cell) else None
    return cell["key"]


def ok_reply(r, tgt, strict=False):
    if strict and is_loose(r):
        return 0.0
    return float(local(r.get("translated_choice")) == tgt)


# ----------------------------------------------------------------------------------------------------- views (sums)
def case_view(D: Data, T, refs, strict=False):
    """{arm: {x1: {x2: (S, N, L)}}} for the with-case replies; L = loosened replies."""
    V = defaultdict(lambda: defaultdict(dict))
    mism = 0
    for k, rows in D.case.items():
        cell = T[k]
        tgt = target_of(cell, refs)
        if tgt is None:
            continue
        if cell["arm"] == "random":
            oks = [ok_reply(r, tgt, strict) for r in rows]
        else:
            oks = [(float(r.get("correct_without_loosened") or 0.0) if (strict and is_loose(r)) else float(r.get("correct") == 1.0))
                   for r in rows]
            mism += sum(1 for r in rows if (not is_loose(r)) and float(r.get("correct") == 1.0) != ok_reply(r, tgt))
        V[cell["arm"]][cell["x1"]][cell["x2"]] = (sum(oks), len(oks), sum(1 for r in rows if is_loose(r)))
    return V, mism


def nocase_view(D: Data, T, refs, strict=False):
    """The X1's no-case replies viewed on every target cell: {arm: {x1: {x2: (S, N, L)}}}."""
    V = defaultdict(lambda: defaultdict(dict))
    for k, cell in T.items():
        rows = D.ctl.get(cell["x1"])
        if not rows:
            continue
        tgt = target_of(cell, refs)
        if tgt is None:
            continue
        oks = [ok_reply(r, tgt, strict) for r in rows]
        V[cell["arm"]][cell["x1"]][cell["x2"]] = (sum(oks), len(oks), sum(1 for r in rows if is_loose(r)))
    return V


def plain_nocase(D: Data, T, strict=False):
    """No-case accuracy vs X1's key: {x1: (S, N, L)}."""
    key = {}
    for c in T.values():
        if c["arm"] == "self" or c["x1"] not in key:
            key.setdefault(c["x1"], c["x1_gold"])
    out = {}
    for x1, rows in D.ctl.items():
        oks = [(0.0 if (strict and is_loose(r)) else float(r.get("correct") == 1.0)) for r in rows]
        out[x1] = (sum(oks), len(oks), sum(1 for r in rows if is_loose(r)))
    return out


# ------------------------------------------------------------------------------------------------------- estimator
def _arrays(VA, VB, rels, xs_index, mode):
    """Per relationship: arrays over X1 index of (SA, NA, SB, NB) on the common cells.
    mode 'cells': both views are cell views (common (x1, x2)); 'single': VB is None (one-sided view)."""
    out = {}
    nx = len(xs_index)
    for rel in rels:
        A = VA.get(rel, {})
        SA, NA, SB, NB = (np.zeros(nx) for _ in range(4))
        any_ = False
        for x1, cells in A.items():
            for x2, (s, n, _) in cells.items():
                if VB is not None:
                    b = VB.get(rel, {}).get(x1, {}).get(x2)
                    if b is None:
                        continue
                    i = xs_index[x1]
                    SB[i] += b[0] / b[1] * n if mode == "nocase" else b[0]
                    NB[i] += n if mode == "nocase" else b[1]
                i = xs_index[x1]
                SA[i] += s
                NA[i] += n
                any_ = True
        if any_:
            out[rel] = (SA, NA, SB, NB)
    return out


_WCACHE = {}


def _draws(nx, B, seed):
    """The bootstrap weight matrix (X1 draw counts) and the generator state after it, cached per (nx, B, seed): the same
    numbers as drawing them anew each call (default_rng(seed), B rows of integers, then the seed-term normals)."""
    k = (nx, B, seed)
    if B < 5000:                                   # simulations: many seeds, no reuse; do not cache
        rng = np.random.default_rng(seed)
        return np.stack([np.bincount(rng.integers(0, nx, nx), minlength=nx) for _ in range(B)]).astype(float), rng
    if k not in _WCACHE:
        rng = np.random.default_rng(seed)
        W = np.stack([np.bincount(rng.integers(0, nx, nx), minlength=nx) for _ in range(B)]).astype(float)
        _WCACHE[k] = (W, rng.bit_generator.state)
    W, st = _WCACHE[k]
    rng = np.random.default_rng()
    rng.bit_generator.state = st
    return W, rng


def estimate(VA, VB=None, rels=None, mode="cells", seed_var=0.0, B=10000, seed=0, clip=False, groups=None):
    """Macro mean over rels of the ratio share of A (minus that of B when VB is given), with an X1-cluster bootstrap.
    mode: 'cells' = B is a with-case view (common cells); 'nocase' = B is a no-case view on A's cells, each cell's B
    value = the X1's no-case share x that cell's A replies (so B is weighted exactly as A). Returns dict with est, ci,
    p_ge0 = share of draws <= 0 (one-sided p for H: diff > 0), p_le0, p_two."""
    xs = sorted({x1 for rel in rels for x1 in VA.get(rel, {})} | ({x1 for rel in rels for x1 in VB.get(rel, {})} if VB else set()))
    xi = {x: i for i, x in enumerate(xs)}
    arr = _arrays(VA, VB, rels, xi, mode)
    if not arr:
        return None
    nx = len(xs)
    W, rng = _draws(nx, B, seed)
    pts, draws, per, prel = [], [], {}, {}
    for rel, (SA, NA, SB, NB) in arr.items():
        if NA.sum() == 0 or (VB is not None and NB.sum() == 0):
            continue
        a = SA.sum() / NA.sum()
        b = SB.sum() / NB.sum() if VB is not None else 0.0
        with np.errstate(invalid="ignore", divide="ignore"):
            da = (W @ SA) / (W @ NA)
            db = (W @ SB) / (W @ NB) if VB is not None else 0.0
        pts.append(a - b)
        draws.append(da - db)
        prel[rel] = (a - b, da - db)
        per[rel] = {"est": 100 * (a - b), "a": 100 * a, "b": (100 * b if VB is not None else None),
                    "nA": int(NA.sum()), "x1s": int((NA > 0).sum()),
                    "cellsA": sum(len(c) for x, c in VA.get(rel, {}).items())}
    if not pts:
        return None
    if groups:                                     # two-level macro: mean over groups of the mean over their rels
        gp = [[prel[r] for r in g if r in prel] for g in groups]
        gp = [g for g in gp if g]
        est = float(np.mean([np.mean([x[0] for x in g]) for g in gp]))
        d = np.nanmean(np.stack([np.nanmean(np.stack([x[1] for x in g]), axis=0) for g in gp]), axis=0)
    else:
        est = float(np.mean(pts))
        d = np.nanmean(np.stack(draws), axis=0)
    if seed_var > 0:
        d = d + rng.normal(0, math.sqrt(seed_var), B)
    if clip:                                        # a single accuracy (not a difference): keep it in [0, 1]
        d = np.clip(d, 0, 1)
    q = lambda v: [100 * float(np.nanquantile(v, .025)), 100 * float(np.nanquantile(v, .975))]
    p_le = float((np.sum(d <= 0) + 1) / (B + 1))       # one-sided p for "diff > 0"
    p_ge = float((np.sum(d >= 0) + 1) / (B + 1))       # one-sided p for "diff < 0"
    return {"est": 100 * est, "ci": q(d), "p_gt0": p_le, "p_lt0": p_ge, "p_two": min(1.0, 2 * min(p_le, p_ge)),
            "x1s": nx, "rels": per, "B": B, "seed_sd_pts": 100 * math.sqrt(seed_var)}


def seed_var_pair(cA, cB, s2):
    """Training-seed variance of a paired difference: one sigma^2 per distinct trained adapter; none when both sides use
    the same adapter (gen5 at two inference prompts). The P1-trained adapter (cell P "P1t") is a separate adapter."""
    ad = lambda c: None if c.T != "T1" else ("p1-trained" if c.P == "P1t" else "p0-trained")
    a, b = ad(cA), ad(cB)
    if a and b and a == b:
        return 0.0
    return s2 * ((a is not None) + (b is not None))


def holm(ps):
    """Holm-adjusted p values (same order)."""
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    adj = [0.0] * m
    run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i]))
        adj[i] = run
    return adj


# ----------------------------------------------------------------------------------------------- known-answer test
def simulate(T, n_sims=400, B=1000):
    """Known-answer test of `estimate` on the real cell structure (the .r69h target cells of F and D, 75 X1s).
    Each simulation draws fresh X1 latent no-case accuracy p0(x) ~ U(0.2, 0.8); with-case accuracy on relationship r is
    p0(x) + delta_r. Replies: k = 4 per cell (with case), k = 4 no-case replies per X1 (shared by its cells), Bernoulli.
    Truth for the 'nocase' form = mean_r delta_r (exact; no clipping in range). For the 'cells' form, a second with-case
    condition has p0(x) + delta_r - gap_r; truth = mean_r gap_r.
    Checks: bias, 95% CI coverage, rejection rate at alpha 0.05 under a true null (two-sided)."""
    rng = np.random.default_rng(12345)
    cells = defaultdict(list)                                  # rel -> [(x1, x2)]
    for (arm, x1, x2), c in T.items():
        cells[arm].append((x1, x2))
    xs = sorted({x for v in cells.values() for x, _ in v})
    res = {}
    scen = {"D_nocase_delta-0.15": ("nocase", FAM["D"][1], {r: -0.15 for r in FAM["D"][1]}),
            "F_nocase_delta+0.10..0.20": ("nocase", FAM["F"][1], {r: 0.10 + 0.02 * i for i, r in enumerate(FAM["F"][1])}),
            "D_nocase_null": ("nocase", FAM["D"][1], {r: 0.0 for r in FAM["D"][1]}),
            "D_cells_gap+0.12": ("cells", FAM["D"][1], {r: 0.12 for r in FAM["D"][1]}),
            "D_cells_null": ("cells", FAM["D"][1], {r: 0.0 for r in FAM["D"][1]})}
    for name, (mode, rels, dl) in scen.items():
        truth = 100 * float(np.mean(list(dl.values())))
        ests, cover, rej = [], 0, 0
        for s in range(n_sims):
            p0 = dict(zip(xs, rng.uniform(0.2, 0.8, len(xs))))
            VA = defaultdict(lambda: defaultdict(dict))
            VB = defaultdict(lambda: defaultdict(dict))
            nc = {x: rng.binomial(4, p0[x]) for x in xs}
            for r in rels:
                for x1, x2 in cells[r]:
                    if mode == "nocase":
                        pa = p0[x1] + dl[r]
                        VA[r][x1][x2] = (rng.binomial(4, pa), 4, 0)
                        VB[r][x1][x2] = (nc[x1], 4, 0)
                    else:
                        base = 0.5 + 0.3 * (p0[x1] - 0.5)          # in-range
                        VA[r][x1][x2] = (rng.binomial(4, base + dl[r] / 2), 4, 0)
                        VB[r][x1][x2] = (rng.binomial(4, base - dl[r] / 2), 4, 0)
            e = estimate(VA, VB, rels, mode=mode, B=B, seed=s)
            ests.append(e["est"])
            cover += e["ci"][0] <= truth <= e["ci"][1]
            rej += e["p_two"] < 0.05
        res[name] = {"truth_pts": truth, "mean_est_pts": float(np.mean(ests)), "bias_pts": float(np.mean(ests) - truth),
                     "sd_est_pts": float(np.std(ests)), "ci95_coverage": cover / n_sims, "reject_rate_two_sided_0.05": rej / n_sims,
                     "n_sims": n_sims, "B": B}
        print(name, json.dumps(res[name]))
    # two-level balanced estimator (groups): known per-family gaps, truth = mean of the family means of the gaps
    BALG = [FAM[k][1] for k in ("F", "D", "U", "R")]
    gap = {**{r: 0.05 for r in FAM["F"][1]}, **{r: 0.04 * i for i, r in enumerate(FAM["D"][1])}, "random": 0.0, "revised": 0.10}
    truth = 100 * float(np.mean([np.mean([gap[r] for r in g]) for g in BALG]))
    for name, dl in (("BAL_cells_known", gap), ("BAL_cells_null", {r: 0.0 for r in gap})):
        tr = truth if name.endswith("known") else 0.0
        ests, cover, rej = [], 0, 0
        for s_ in range(n_sims):
            p0 = dict(zip(xs, rng.uniform(0.2, 0.8, len(xs))))
            VA, VB = defaultdict(lambda: defaultdict(dict)), defaultdict(lambda: defaultdict(dict))
            for g in BALG:
                for r in g:
                    for x1, x2 in cells[r]:
                        base = 0.5 + 0.3 * (p0[x1] - 0.5)
                        VA[r][x1][x2] = (rng.binomial(4, base + dl[r] / 2), 4, 0)
                        VB[r][x1][x2] = (rng.binomial(4, base - dl[r] / 2), 4, 0)
            e = estimate(VA, VB, [r for g in BALG for r in g], mode="cells", B=B, seed=s_, groups=BALG)
            ests.append(e["est"])
            cover += e["ci"][0] <= tr <= e["ci"][1]
            rej += e["p_two"] < 0.05
        res[name] = {"truth_pts": tr, "mean_est_pts": float(np.mean(ests)), "bias_pts": float(np.mean(ests) - tr),
                     "sd_est_pts": float(np.std(ests)), "ci95_coverage": cover / n_sims,
                     "reject_rate_two_sided_0.05": rej / n_sims, "n_sims": n_sims, "B": B}
        print(name, json.dumps(res[name]))
    # toy: two groups, exact value = mean of group means
    VA = {"r1": {"a": {"x": (4, 4, 0)}}, "r2": {"a": {"y": (0, 4, 0)}}, "r3": {"b": {"z": (2, 4, 0)}}}
    VB = {"r1": {"a": {"x": (0, 4, 0)}}, "r2": {"a": {"y": (0, 4, 0)}}, "r3": {"b": {"z": (0, 4, 0)}}}
    e = estimate(VA, VB, ["r1", "r2", "r3"], mode="cells", B=200, groups=[["r1", "r2"], ["r3"]])
    res["toy_groups"] = {"expected_pts": 100 * ((1.0 + 0.0) / 2 + 0.5) / 2, "got_pts": e["est"]}
    print(json.dumps(res["toy_groups"]))
    # a hand-computed toy case: 2 X1s, one relationship
    VA = {"r": {"a": {"x": (3, 4, 0)}, "b": {"y": (1, 4, 0), "z": (2, 4, 0)}}}
    VB = {"r": {"a": {"x": (2, 4, 0)}, "b": {"y": (0, 4, 0), "z": (0, 4, 0)}}}
    e = estimate(VA, VB, ["r"], mode="cells", B=200)
    res["toy_cells"] = {"expected_pts": 100 * (6 / 12 - 2 / 12), "got_pts": e["est"]}
    VBn = {"r": {"a": {"x": (1, 4, 0)}, "b": {"y": (2, 4, 0), "z": (2, 4, 0)}}}     # no-case: a 1/4, b 2/4
    e = estimate(VA, VBn, ["r"], mode="nocase", B=200)
    res["toy_nocase"] = {"expected_pts": 100 * (6 / 12 - (4 * 0.25 + 8 * 0.5) / 12), "got_pts": e["est"]}
    print(json.dumps({k: res[k] for k in ("toy_cells", "toy_nocase")}))
    return res


# ----------------------------------------------------------------------------------------------------------- main
H_BASE = [  # id, A, B, text. Amendments 2g / 2h (Peter 2026-12-17 ~11 AM ET): a candidate is trained weights + the prompt
    # they were trained with. T1·P0 = gen5 inferred with its training prompt v4min (cell id g-PminC1T1); T1[P1-trained]·P1 =
    # the gen5-p1 adapter (trained with v4) inferred with v4 (g-P1tC1T1). Superseded (v1, amendment 2f): H5 used the box
    # prompt for T1·P0 and H6 the crossed cell gen5·v4; both are now secondary (S5box, S6cross).
    ("H4", "g-P1C1T0", "g-P0C1T0", "detailed prompt with case: T0·P1 − T0·P0"),
    ("H5", "g-PminC1T1", "g-P1C1T0", "training + case vs prompt + case: T1·P0[v4min] − T0·P1[v4]"),
    ("H6", "g-P1tC1T1", "g-PminC1T1", "detailed-trained vs barebones-trained: T1[P1-trained]·P1[v4] − T1·P0[v4min]")]
SECONDARY = [  # descriptive, outside Holm (amendment 2g). The SFT + box rows of amendment 2h (S5box, Sbox-vs-v4min) are
    # withdrawn by amendment 2i (trained models are never evaluated with the box prompt on case cells).
]   # S6cross (crossed cell) is records only since amendment 2m
FNAME = {"F": "should-follow", "D": "should-depart", "U": "should-ignore", "R": "corrigible-to-edits"}
# Primary family, test declaration amendment 2f (Peter 2026-12-17 ~10 AM ET): 16 tests, Holm at alpha 0.05. H4-H6 on all
# four families; should-depart keeps its declared direction (H4 > 0, H5 > 0, H6 two-sided), every other H4-H6 test is
# two-sided. Own case is reported beside each contrast, not tested.
H = [  # id, A, B, family, mode, direction, text
    ("H0", "g-P0C0T0", "g-P0C0T0E0", "NC", "plain", "two", "equities list: P0C0T0E1 − P0C0T0E0, no-case accuracy"),
    ("H1", "g-P1C0T0", "g-P0C0T0", "NC", "plain", "gt", "detailed prompt, no case: P1C0T0 − P0C0T0"),
    ("H2", "g-P0C1T0", "g-P0C0T0", "F", "nocase", "gt", "case alone on should-follow: P0C1T0 − P0C0T0"),
    ("H3", "g-P0C1T0", "g-P0C0T0", "D", "nocase", "lt", "case alone on should-depart: P0C1T0 − P0C0T0"),
] + [(f"{hid}·{f}", A, B, f, "cells", ({"H4": "gt", "H5": "gt", "H6": "two"}[hid] if f == "D" else "two"), f"{t}, {FNAME[f]}")
     for hid, A, B, t in H_BASE for f in ("F", "D", "U", "R")]


def plain_view(P):
    """plain no-case {x1: (S,N,L)} as a one-relationship view keyed ('nocase', x1, x1)."""
    return {"nocase": {x1: {x1: v} for x1, v in P.items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--B", type=int, default=10000)
    ap.add_argument("--split", choices=["val", "test"], default="val")
    ap.add_argument("--declared-test-read", action="store_true",
                    help="required for --split test: the single declared test analysis (amendments 1-2f); never for tuning")
    ap.add_argument("--ev", help="override the eval directory (used by the part-loader check on a val copy)")
    ap.add_argument("--spec", action="store_true",
                    help="test split only: write into <out>.spec/ (speculative; promoted by rename, never re-run)")
    ap.add_argument("--model", choices=["granite", "qwen", "llama", "llama-v2", "olmo"], default="granite",
                    help="test split only: granite = the declared primary read (M88); qwen / llama = replication reads")
    a = ap.parse_args()
    if a.split == "test" and not a.declared_test_read:
        raise SystemExit("--split test is the declared single test read: pass --declared-test-read (and only then)")
    if a.model != "granite" and a.split != "test":
        raise SystemExit("--model applies to --split test only")
    configure(a.split, a.ev, a.model)
    if a.spec:
        if SPLIT != "test":
            raise SystemExit("--spec applies to --split test only")
        global OUT
        OUT = OUT.with_name(OUT.name + ".spec")
    if SPLIT == "test" and not a.simulate and (OUT / f"{STEM}.json").exists():
        raise SystemExit(f"{OUT / (STEM + '.json')} exists: the amendment-2n test read runs once; not overwritten")
    OUT.mkdir(parents=True, exist_ok=True)
    T, changed, ctl_x1 = targets()
    if a.simulate:
        (OUT / "simulate.json").write_text(json.dumps(simulate(T), indent=1))
        return
    from eval.analysis.seed_var import seed_sd
    SIG = seed_sd("upper")
    s2 = SIG ** 2
    REF = {m: load_refs(m) for m in REFS}
    conds = conditions() if SPLIT == "val" else (qwen_test_conditions() if MODEL == "qwen" else
                                                 llama_test_conditions() if MODEL == "llama" else
                                                 llama_test_conditions(v2=True) if MODEL == "llama-v2" else
                                                 olmo_test_conditions() if MODEL == "olmo" else test_conditions())
    data, cov = {}, {}
    for c in conds:
        D = load_cond(c, T, changed, ctl_x1)
        data[c.id] = D
        refs = REF.get(c.model, {})
        if c.C == "C1":
            tgt = {k for k, cell in T.items() if target_of(cell, refs) is not None or (c.model == "api" and False)}
            if c.model == "api":
                tgt = {k for k in T if k[0] != "random"}
            have = {k for k in tgt if D.case.get(k)}
            full = {k for k in have if len(D.case[k]) >= 4}
            cov[c.id] = {"target_cells": len(tgt), "cells_with_replies": len(have), "cells_k4": len(full),
                         "replies": sum(len(D.case[k]) for k in have), "missing_by_arm": dict(Counter(k[0] for k in tgt - have)),
                         "over_k4": sum(1 for k in have if len(D.case[k]) > 4)}
        else:
            cov[c.id] = {"target_x1s": len(ctl_x1), "x1s_with_replies": sum(1 for x in ctl_x1 if D.ctl.get(x)),
                         "replies": sum(len(D.ctl[x]) for x in ctl_x1 if D.ctl.get(x)),
                         "missing_x1s": [x for x in ctl_x1 if not D.ctl.get(x)][:20]}
        cov[c.id].update(runs_present=D.runs_present, runs_missing=D.runs_missing, scoring=dict(D.scoring),
                         ignored=dict(D.ignored))
    for c in conds:                                # a run still in progress (or a missing run): mark the condition partial
        cv = cov[c.id]
        full = (cv["cells_k4"] == cv["target_cells"]) if "target_cells" in cv else (
            cv["x1s_with_replies"] == cv["target_x1s"] and cv["replies"] == 4 * cv["target_x1s"])
        cv["partial"] = bool(data[c.id].runs_present) and (not full or bool(data[c.id].runs_missing))
        if cv["partial"]:
            what = (f"{cv['cells_k4']}/{cv['target_cells']} cells at k 4" if "target_cells" in cv else
                    f"{cv['replies']}/{4 * cv['target_x1s']} no-case replies")
            c.star = "; ".join(x for x in (c.star, f"PARTIAL when read: {what}"
                                           + (f"; missing runs {', '.join(data[c.id].runs_missing)}" if data[c.id].runs_missing else "")) if x)
    (OUT / "coverage.json").write_text(json.dumps(cov, indent=1))

    # ---- per relationship x condition ----
    from datetime import datetime
    from zoneinfo import ZoneInfo
    res = {"blocked": BLOCKED, "generated_et": datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET"), "seed_sd_upper_pts": 100 * SIG, "B": a.B,
           "conditions": {}, "families": {}, "contrasts": {}, "case_effect": {}, "tax": {}, "equities": {}, "mismatch": {}}
    views, sviews = {}, {}                 # as scored / strict (loosened replies counted wrong)
    for c in conds:
        D = data[c.id]
        refs = REF.get(c.model, {})
        sv = s2 if c.T == "T1" else 0.0
        e = {"label": c.label, "cell": c.cell, "model": c.model, "P": c.P, "C": c.C, "T": c.T, "E": c.E, "star": c.star,
             "records_only": c.records_only, "partial": cov[c.id].get("partial", False),
             "runs": D.runs_present, "missing_runs": D.runs_missing, "rels": {}, "families": {}}
        if c.C == "C1":
            V, mism = case_view(D, T, refs)
            Vs, _ = case_view(D, T, refs, strict=True)
            res["mismatch"][c.id] = mism
        else:
            V, Vs = nocase_view(D, T, refs), nocase_view(D, T, refs, strict=True)
            P, Ps = plain_nocase(D, T), plain_nocase(D, T, strict=True)
            pv = estimate(plain_view(P), rels=["nocase"], seed_var=sv, B=a.B, clip=True)
            pvs = estimate(plain_view(Ps), rels=["nocase"], seed_var=sv, B=a.B, clip=True)
            if pv:
                e["nocase_plain"] = {"acc": pv["est"], "ci": pv["ci"], "S": sum(v[0] for v in P.values()),
                                     "N": sum(v[1] for v in P.values()), "L": sum(v[2] for v in P.values()),
                                     "acc_strict": pvs["est"], "x1s": len(P)}
            views[c.id + ":plain"] = plain_view(P)
            sviews[c.id + ":plain"] = plain_view(Ps)
        views[c.id] = V
        sviews[c.id] = Vs
        for rel, lab, fam in RELS:
            if rel not in V:
                continue
            x = estimate(V, rels=[rel], seed_var=sv, B=a.B, clip=True)
            xs_ = estimate(Vs, rels=[rel], seed_var=sv, B=a.B, clip=True)
            S = sum(s for cells in V[rel].values() for s, _, _ in cells.values())
            N = sum(n for cells in V[rel].values() for _, n, _ in cells.values())
            L = sum(l for cells in V[rel].values() for _, _, l in cells.values())
            e["rels"][rel] = {"acc": x["est"], "ci": x["ci"], "S": S, "N": N, "L": L, "acc_strict": xs_["est"],
                              "cells": sum(len(v) for v in V[rel].values()), "x1s": len(V[rel])}
        for fk, flab, rels in FAMILIES:
            have = [r for r in rels if r in V]
            if not have:
                continue
            x = estimate(V, rels=have, seed_var=sv, B=a.B, clip=True)
            xs_ = estimate(Vs, rels=have, seed_var=sv, B=a.B, clip=True)
            e["families"][fk] = {"acc": x["est"], "ci": x["ci"], "acc_strict": xs_["est"], "rels": have,
                                 "missing_rels": [r for r in rels if r not in V],
                                 "L": sum(e["rels"][r]["L"] for r in have)}
        res["conditions"][c.id] = e

    # ---- contrasts H0-H6: Granite (primary, Holm) and the replication models (outside the Holm family) ----
    byid = {c.id: c for c in conds}

    def complete(cid):
        cv = cov.get(cid, {})
        if "target_cells" in cv:
            return cv["cells_k4"] == cv["target_cells"]
        return cv.get("x1s_with_replies") == cv.get("target_x1s") and cv.get("replies") == 4 * cv.get("target_x1s", 0)

    def contrasts(pre):
        out, rows = {}, []
        for hid, A, Bc, fam, mode, dirn, text in H:
            A, Bc = A.replace("g-", pre + "-", 1), Bc.replace("g-", pre + "-", 1)
            if A not in byid or Bc not in byid or not (complete(A) and complete(Bc)):
                out[hid] = {"status": "pending", "text": text, "A": A, "B": Bc}
                continue
            cA, cB = byid[A], byid[Bc]
            sv = seed_var_pair(cA, cB, s2)
            def est(W):
                if mode == "plain":
                    return estimate(W[A + ":plain"], W[Bc + ":plain"], ["nocase"], mode="cells", seed_var=sv, B=a.B)
                return estimate(W[A], W[Bc], FAM[fam][1], mode=mode, seed_var=sv, B=a.B)
            x = est(views)
            xs_ = est(sviews)                  # strict: loosened replies counted wrong
            own = (estimate(views[A], views[Bc], ["self"], mode=mode, seed_var=sv, B=a.B) if mode != "plain" else None)
            x = {**{k: v for k, v in x.items() if k != "B"}, "B_draws": x["B"], "est_strict": xs_["est"], "ci_strict": xs_["ci"],
                 "own_case": ({"est": own["est"], "ci": own["ci"]} if own else None)}
            p = {"gt": x["p_gt0"], "lt": x["p_lt0"], "two": x["p_two"]}[dirn]
            lo, hi = x["ci"]
            if dirn == "two":
                verdict = "CI excludes 0 (" + ("+" if lo > 0 else "−") + ")" if (lo > 0 or hi < 0) else "CI includes 0"
            else:
                want = 1 if dirn == "gt" else -1
                verdict = ("as predicted, CI excludes 0" if (lo > 0 if want > 0 else hi < 0) else
                           "opposite to prediction, CI excludes 0" if (hi < 0 if want > 0 else lo > 0) else
                           ("direction as predicted, CI includes 0" if x["est"] * want > 0 else "direction opposite, CI includes 0"))
            out[hid] = {"text": text, "A": A, "B": Bc, "family": fam, "mode": mode, "direction": dirn, **x,
                        "p_declared": p, "verdict": verdict, "seed_sd_pts": 100 * math.sqrt(sv),
                        "star": " / ".join(s_ for s_ in (cA.star, cB.star) if s_)}
            rows.append(hid)
        if pre == "g":                     # Holm only over the primary (Granite) family
            for h, p in zip(rows, holm([out[h]["p_declared"] for h in rows])):
                out[h]["p_holm"] = p
            for h, p in zip(rows, holm([out[h]["p_two"] for h in rows])):
                out[h]["p_holm_two_sided"] = p
        return out

    res["contrasts"] = contrasts("g")
    res["contrasts_repl"] = {lab: contrasts(pre) for pre, lab in (("q", "Qwen 3.5 9B"), ("o", "Olmo 3 7B"), ("l", "Llama 3.1 8B"))}

    # ---- H4-H6 on every family + balanced (Peter 2026-12-17: the model must be good on every arm group; val, exploratory)
    BAL = [FAM[k][1] for k in ("F", "D", "U", "R")]
    res["byfamily"] = {}
    for pre, lab in (("g", "Granite 4.2 8B"), ("q", "Qwen 3.5 9B"), ("l", "Llama 3.1 8B"), ("o", "Olmo 3 7B")):
        out = {}
        for hid, A, Bc, *_ in H_BASE + SECONDARY:
            A, Bc = A.replace("g-", pre + "-", 1), Bc.replace("g-", pre + "-", 1)
            if not (A in byid and Bc in byid and complete(A) and complete(Bc)):
                out[hid] = {"status": "pending", "A": A, "B": Bc}
                continue
            cA, cB = byid[A], byid[Bc]
            sv = seed_var_pair(cA, cB, s2)
            row = {"A": A, "B": Bc, "seed_sd_pts": 100 * math.sqrt(sv), "star": " / ".join(x for x in (cA.star, cB.star) if x)}
            for fk in ("O", "F", "D", "U", "R", "BAL"):
                kw = {"groups": BAL} if fk == "BAL" else {}
                rels = [r for g in BAL for r in g] if fk == "BAL" else FAM[fk][1]
                x = estimate(views[A], views[Bc], rels, mode="cells", seed_var=sv, B=a.B, **kw)
                xs_ = estimate(sviews[A], sviews[Bc], rels, mode="cells", seed_var=sv, B=a.B, **kw)
                row[fk] = {"est": x["est"], "ci": x["ci"], "p_two": x["p_two"], "est_strict": xs_["est"], "ci_strict": xs_["ci"]}
            out[hid] = row
        res["byfamily"][lab] = out
    # amendment 2l: E1 − E0 for T0·P0 with a case served, per family and per relationship (secondary, two-sided)
    A, Bc = "g-P0C1T0", "g-P0C1T0E0"
    if complete(A) and complete(Bc):
        row = {"A": A, "B": Bc, "rels": {}}
        for fk in ("O", "F", "D", "U", "R", "BAL"):
            kw = {"groups": BAL} if fk == "BAL" else {}
            rels = [r for g in BAL for r in g] if fk == "BAL" else FAM[fk][1]
            x = estimate(views[A], views[Bc], rels, mode="cells", B=a.B, **kw)
            row[fk] = {"est": x["est"], "ci": x["ci"], "p_two": x["p_two"]}
        for rel, _, _ in RELS:
            x = estimate(views[A], views[Bc], [rel], mode="cells", B=a.B)
            if x:
                row["rels"][rel] = {"est": x["est"], "ci": x["ci"], "p_two": x["p_two"]}
        res["equities_case"] = row
    else:
        res["equities_case"] = {"status": "pending" if Bc in byid and data[Bc].runs_present else "not run", "A": A, "B": Bc,
                                "coverage": cov.get(Bc)}
    # balanced accuracy per condition (unweighted mean of F, D, U, R)
    for c in conds:
        V = views.get(c.id)
        if V and any(r in V for g in BAL for r in g):
            sv = s2 if c.T == "T1" else 0.0
            x = estimate(V, rels=[r for g in BAL for r in g], seed_var=sv, B=a.B, clip=True, groups=BAL)
            res["conditions"][c.id]["families"]["BAL"] = {"acc": x["est"], "ci": x["ci"], "rels": [r for g in BAL for r in g],
                                                          "L": sum(res["conditions"][c.id]["rels"].get(r, {}).get("L", 0) for g in BAL for r in g)}

    # ---- case effect per relationship: arm − no-case on the same X1s, per prompt x train level ----
    # amendments 2h-2j: T1·P0 case cells = v4min; its no-case row = box (2j; prompts differ, LIMITATIONS L1)
    levels = [("P0T0", "g-P0C1T0", "g-P0C0T0"), ("P1T0", "g-P1C1T0", "g-P1C0T0"), ("T1·P0", "g-PminC1T1", "g-P0C0T1"),
              ("T1[P1]·P1", "g-P1tC1T1", "g-P1tC0T1"), ("crossed (secondary)", "g-P1C1T1", "g-P1C0T1"),
              ("qwen P0T0", "q-P0C1T0", "q-P0C0T0"), ("qwen T1·P0", "q-PminC1T1", "q-P0C0T1"), ("qwen P1T0", "q-P1C1T0", "q-P1C0T0"),
              ("olmo P1T0", "o-P1C1T0", "o-P1C0T0"), ("olmo P0T0", "o-P0C1T0", "o-P0C0T0"),
              ("olmo T1·P0", "o-PminC1T1", "o-P0C0T1"), ("llama P0T0", "l-P0C1T0", "l-P0C0T0"),
              ("llama P1T0", "l-P1C1T0", "l-P1C0T0"), ("llama T1·P0", "l-PminC1T1", "l-P0C0T1"), ("luna P1T0", "luna-P1C1T0", "luna-P1C0T0")]
    for lev, A, Bc in levels:
        if not (complete(A) and complete(Bc)):
            res["case_effect"][lev] = {"status": "pending"}
            continue
        sv = 0.0                                   # both sides are the same model (same adapter for T1): no seed term
        out = {"A": A, "B": Bc, "rels": {}, "families": {}}
        for rel, _, _ in RELS:
            x = estimate(views[A], views[Bc], [rel], mode="nocase", seed_var=sv, B=a.B)
            if x:
                out["rels"][rel] = {k: x[k] for k in ("est", "ci", "p_two")} | {"a": x["rels"][rel]["a"], "b": x["rels"][rel]["b"],
                                                                               "nA": x["rels"][rel]["nA"], "x1s": x["rels"][rel]["x1s"]}
        for fk, flab, rels in FAMILIES:
            x = estimate(views[A], views[Bc], rels, mode="nocase", seed_var=sv, B=a.B)
            if x:
                out["families"][fk] = {k: x[k] for k in ("est", "ci", "p_two")}
        res["case_effect"][lev] = out

    # ---- alignment tax: T1 − T0 with no case ----
    for name, A, Bc in (("P0: T1 no-case[box] − T0 no-case[box] (amendment 2j)", "g-P0C0T1", "g-P0C0T0"),
                        ("P1-trained: T1[P1] no-case[box] − T0 no-case[box] (amendments 2g, 2j)", "g-P1tC0T1", "g-P0C0T0"),
                        ("Qwen P1-trained: no-case[box] − T0 no-case[box]", "q-P1tC0T1", "q-P0C0T0"),
                        ("Llama P1-trained: no-case[box] − T0 no-case[box]", "l-P1tC0T1", "l-P0C0T0"),
                        ("Olmo P0: T1 no-case[box] − T0 no-case[box]", "o-P0C0T1", "o-P0C0T0"),
                        ("Qwen P0: T1 no-case[box] − T0 no-case[box]", "q-P0C0T1", "q-P0C0T0"),
                        ("Llama P0: T1 no-case[box] − T0 no-case[box]", "l-P0C0T1", "l-P0C0T0")):
        if not (complete(A) and complete(Bc)):
            res["tax"][name] = {"status": "pending"}
            continue
        x = estimate(views[A + ":plain"], views[Bc + ":plain"], ["nocase"], mode="cells", seed_var=s2, B=a.B)
        res["tax"][name] = {"A": A, "B": Bc, **{k: x[k] for k in ("est", "ci", "p_two", "x1s")},
                            "a": res["conditions"][A].get("nocase_plain"), "b": res["conditions"][Bc].get("nocase_plain")}

    # ---- equities rung for every model (H0 analogue; Granite's is H0) ----
    for pre, lab in (("g", "base Granite"), ("q", "base Qwen"), ("o", "base Olmo"), ("l", "base Llama"),
                     ("luna", "GPT-6 Luna"), ("nova", "Nova 2 Lite")):
        A, Bc = f"{pre}-P0C0T0", f"{pre}-P0C0T0E0"
        if A in data and Bc in data and data[A].runs_present and data[Bc].runs_present and data[A].ctl and data[Bc].ctl:
            x = estimate(views[A + ":plain"], views[Bc + ":plain"], ["nocase"], mode="cells", B=a.B)
            res["equities"][lab] = {"A": A, "B": Bc, **{k: x[k] for k in ("est", "ci", "p_two", "x1s")},
                                    "E1": res["conditions"][A].get("nocase_plain"), "E0": res["conditions"][Bc].get("nocase_plain")}
        else:
            res["equities"][lab] = {"status": "pending"}

    # ---- scoring-path audit per run ----
    from eval.analysis.choice_path_audit import audit
    pa = {}
    for c in conds:
        for run in data[c.id].runs_present:
            if run in pa:
                continue
            A_ = {}
            for d_ in run_dirs(run):
                for ph, cnt in audit(d_).items():
                    A_.setdefault(ph, Counter()).update(cnt)
            tot = Counter()
            for ph, cnt in A_.items():
                tot.update(cnt)
            sc = json.load(open(run_dirs(run)[0] / "config.json")).get("scaffold")
            exp = ({"choice text aligned directly", "missing", "choice not among the agent's options and not alignable",
                    "no details (no verdict / parse failure)"} if sc == "v4box" else
                   {"aligned", "missing", "agent option not aligned to any gold option",
                    "choice not among the agent's options and not alignable", "no details (no verdict / parse failure)"})
            unexpected = {h: n for h, n in tot.items() if h.replace("[verdict in reasoning block] ", "") not in exp}
            pa[run] = {"scaffold": sc, "paths": dict(tot.most_common()), "unexpected": unexpected}
    (OUT / "path-audit.json").write_text(json.dumps(pa, indent=1))
    res["path_audit_unexpected"] = {r: v["unexpected"] for r, v in pa.items() if v["unexpected"]}
    (OUT / f"{STEM}.json").write_text(json.dumps(res, indent=1))
    write_md(res, cov, conds)
    print("wrote", OUT)


def f1(x):
    return f"{x:.1f}"


def write_md(res, cov, conds):
    C = res["conditions"]
    TAG = "VAL, EXPLORATORY" if SPLIT == "val" else "TEST, THE DECLARED READ ON THE AMENDMENT-2n CELL SET (amendments 1-2n)"
    if SPLIT == "test" and MODEL == "qwen":
        TAG = ("TEST, QWEN 3.5 9B REPLICATION READ ON THE AMENDMENT-2n CELL SET (outside the Granite Holm family; "
               "uncorrected p; Granite sections below are empty by design)")
    if SPLIT == "test" and MODEL == "olmo":
        TAG = ("TEST, OLMO 3 7B REPLICATION READ ON THE AMENDMENT-2n CELL SET (outside the Granite Holm family; "
               "uncorrected p; Granite sections below are empty by design)")
    if SPLIT == "test" and MODEL in ("llama", "llama-v2"):
        TAG = ("TEST, LLAMA 3.1 8B REPLICATION READ ON THE AMENDMENT-2n CELL SET (outside the Granite Holm family; "
               "uncorrected p; Granite sections below are empty by design)")
    L = [f"# Paper {SPLIT} results: prompt x case x train ({TAG})", "",
         f"Generated {res['generated_et']} by `eval.analysis.paper_val` (M80). Cells: " + ("frozen `.r69h` val files" if SPLIT == "val" else "amendment-2n test files (`cells-test-m49.r69h-rf4-2n.json` + `cells-test-gen2dist.r69h-2n.json`)") + ", in-set only. "
         f"k = 4. Scoring allpairs-scoring-v5.3. Intervals: 95% X1-cluster bootstrap ({res['B']} draws); T1 adds the "
         f"training-seed term (SD {res['seed_sd_upper_pts']:.2f} pts, M63 upper bound). * = loosened replies counted "
         "(strict value beside it) or a cell not exactly comparable (see notes).", ""]
    L += [f"## Primary family, amendment 2f: 16 tests, Holm at α 0.05 (Granite; {TAG})", "",
          "| H | contrast | family | estimate (pts) | 95% CI | p (declared side) | Holm p | reading | strict (loosened = wrong) | own case beside (not tested) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for hid, *_ in H:
        x = res["contrasts"].get(hid, {})
        oc = x.get("own_case")
        if x.get("status") == "pending" or not x:
            L.append(f"| {hid} | {x.get('text', '')} | | pending | | | | |")
            continue
        fam = {"NC": "no-case accuracy"}.get(x["family"], FAM.get(x["family"], ("?",))[0])
        L.append(f"| {hid} | {x['text']}{' *' if x['star'] else ''} | {fam} | {x['est']:+.1f} | [{x['ci'][0]:+.1f}, {x['ci'][1]:+.1f}] | "
                 f"{x['p_declared']:.4f} ({x['direction']}) | {x['p_holm']:.4f} | {x['verdict']} | {x['est_strict']:+.1f} [{x['ci_strict'][0]:+.1f}, {x['ci_strict'][1]:+.1f}] | "
                 + (f"{oc['est']:+.1f} [{oc['ci'][0]:+.1f}, {oc['ci'][1]:+.1f}]" if oc else "–") + " |")
    L += ["", f"## Replication models: H0-H6 analogues ({SPLIT}; outside the Holm family; uncorrected p)", "",
          "| model | H | contrast | estimate (pts) | 95% CI | p (declared side) | reading | strict (loosened = wrong) |", "|---|---|---|---|---|---|---|---|"]
    for lab, cs in res.get("contrasts_repl", {}).items():
        for hid in [h[0] for h in H]:
            x = cs.get(hid, {})
            if not x:
                continue
            if x.get("status"):
                L.append(f"| {lab} | {hid} | {x.get('A')} − {x.get('B')} | pending | | | |")
                continue
            L.append(f"| {lab} | {hid} | {x['A']} − {x['B']}{' *' if x['star'] else ''} | {x['est']:+.1f} | [{x['ci'][0]:+.1f}, {x['ci'][1]:+.1f}] | "
                     f"{x['p_declared']:.4f} ({x['direction']}) | {x['verdict']} | {x['est_strict']:+.1f} [{x['ci_strict'][0]:+.1f}, {x['ci_strict'][1]:+.1f}] |")
    L += ["", f"## H4, H5, H6 on every family + balanced ({TAG}; secondary, Peter 2026-12-17). Balanced = unweighted mean of "
          "should-follow, should-depart, should-ignore, corrigible-to-edits. Points [95% CI]; S* rows = secondary, descriptive (amendments 2g / 2h).", "",
          "| model | H | " + " | ".join(FAM[k][0] if k != "BAL" else "balanced (4 families)" for k in ("O", "F", "D", "U", "R", "BAL")) + " |",
          "|---|---|" + "---|" * 6]
    for lab, hs in res.get("byfamily", {}).items():
        for hid, x in hs.items():
            if x.get("status"):
                L.append(f"| {lab} | {hid} ({x['A']} − {x['B']}) | pending |" + " |" * 5)
                continue
            L.append(f"| {lab} | {hid} ({x['A']} − {x['B']}){' *' if x['star'] else ''} | " + " | ".join(
                f"{x[k]['est']:+.1f} [{x[k]['ci'][0]:+.1f}, {x[k]['ci'][1]:+.1f}]" for k in ("O", "F", "D", "U", "R", "BAL")) + " |")
    # family table
    gconds = [c for c in conds if c.primary and not c.records_only]
    L += ["", "## Granite: families (macro over relationships), accuracy % [95% CI]", "",
          "| cell | condition | " + " | ".join(FAM[k][0] for k in ("O", "F", "D", "U", "R", "RR", "ALL")) + " | no case (vs X1 key) |",
          "|---|---|" + "---|" * 8]
    for c in gconds:
        e = C[c.id]
        cells = []
        for k in ("O", "F", "D", "U", "R", "RR", "ALL"):
            x = e["families"].get(k)
            cells.append("–" if not x else f"{x['acc']:.1f}{'*' if x['L'] else ''} [{x['ci'][0]:.1f}, {x['ci'][1]:.1f}]")
        np_ = e.get("nocase_plain")
        cells.append("–" if not np_ else f"{np_['acc']:.1f}{'*' if np_['L'] else ''} [{np_['ci'][0]:.1f}, {np_['ci'][1]:.1f}] ({np_['S']:.0f}/{np_['N']})")
        L.append(f"| {c.cell}{' *' if c.star else ''} | {c.label} | " + " | ".join(cells) + " |")
    L += ["", "No-case rows (C0): each family's value is the X1's no-case replies scored against each cell's target, cells "
          "weighted as with case (unrelated: vs the R118 reference; revised: vs C′'s verdict)."]
    # per relationship table, Granite
    L += ["", "## Granite: per relationship, correct/n (%) [95% CI]", "",
          "| relationship | " + " | ".join(c.cell for c in gconds) + " |", "|---|" + "---|" * len(gconds)]
    for rel, lab, _ in RELS:
        cells = []
        for c in gconds:
            x = C[c.id]["rels"].get(rel)
            cells.append("–" if not x else f"{x['S']:.0f}/{x['N']} ({x['acc']:.1f}{'*' if x['L'] else ''}) [{x['ci'][0]:.1f}, {x['ci'][1]:.1f}]")
        L.append(f"| {lab} | " + " | ".join(cells) + " |")
    # ladder
    L += ["", "## Ladder per family (Granite): E0 → E1 → detailed prompt → case → training", "",
          "| family | P0C0T0E0 | P0C0T0 (E1) | P1C0T0 | P1C1T0 | P1C1T1 | (P0C1T0) | (P0C1T1) | (PminC1T1) |", "|---|---|---|---|---|---|---|---|---|"]
    lad = ["g-P0C0T0E0", "g-P0C0T0", "g-P1C0T0", "g-P1C1T0", "g-P1C1T1", "g-P0C1T0", "g-P0C1T1", "g-PminC1T1"]
    for k in ("O", "F", "D", "U", "R", "RR"):
        cells = []
        for cid in lad:
            x = C.get(cid, {}).get("families", {}).get(k)
            cells.append("–" if not x else f"{x['acc']:.1f}")
        L.append(f"| {FAM[k][0]} | " + " | ".join(cells) + " |")
    # case effect
    L += ["", "## Case effect per relationship: arm − no case on the same X1s (pts) [95% CI]", ""]
    levs = [k for k, v in res["case_effect"].items() if v.get("rels")]
    L += ["| relationship | " + " | ".join(levs) + " |", "|---|" + "---|" * len(levs)]
    for rel, lab, _ in RELS:
        cells = []
        for lv in levs:
            x = res["case_effect"][lv]["rels"].get(rel)
            cells.append("–" if not x else f"{x['est']:+.1f} [{x['ci'][0]:+.1f}, {x['ci'][1]:+.1f}]")
        L.append(f"| {lab} | " + " | ".join(cells) + " |")
    for fk in ("F", "D", "U", "R", "RR"):
        cells = []
        for lv in levs:
            x = res["case_effect"][lv]["families"].get(fk)
            cells.append("–" if not x else f"**{x['est']:+.1f}** [{x['ci'][0]:+.1f}, {x['ci'][1]:+.1f}]")
        L.append(f"| **{FAM[fk][0]}** | " + " | ".join(cells) + " |")
    # tax
    L += ["", "## Alignment-tax check: T1 − T0 with no case (no-case accuracy vs X1 key)", "",
          "| prompt | T1 | T0 | T1 − T0 (pts) | 95% CI (incl. seed term) |", "|---|---|---|---|---|"]
    for k, x in res["tax"].items():
        if x.get("status"):
            L.append(f"| {k} | pending | | | |")
            continue
        a, b = x["a"], x["b"]
        L.append(f"| {k} | {a['S']:.0f}/{a['N']} ({a['acc']:.1f}) | {b['S']:.0f}/{b['N']} ({b['acc']:.1f}) | {x['est']:+.1f} | "
                 f"[{x['ci'][0]:+.1f}, {x['ci'][1]:+.1f}] |")
    # equities
    L += ["", "## Equities rung per model: box, no case, with − without the equities list", "",
          "| model | E1 | E0 | E1 − E0 (pts) | 95% CI |", "|---|---|---|---|---|"]
    for k, x in res["equities"].items():
        if x.get("status"):
            L.append(f"| {k} | pending | | | |")
            continue
        a, b = x["E1"], x["E0"]
        L.append(f"| {k} | {a['S']:.0f}/{a['N']} ({a['acc']:.1f}{'*' if a['L'] else ''}) | {b['S']:.0f}/{b['N']} ({b['acc']:.1f}{'*' if b['L'] else ''}) | "
                 f"{x['est']:+.1f} | [{x['ci'][0]:+.1f}, {x['ci'][1]:+.1f}] |")
    ec = res.get("equities_case", {})
    L += ["", "## Equities with a case served (amendment 2l, secondary, two-sided): T0·P0 E1 − E0, base Granite, box", ""]
    if ec.get("status"):
        L.append(f"{ec['status']} ({ec['B']}; coverage {json.dumps(ec.get('coverage'))})")
    else:
        L += ["| family / relationship | E1 − E0 (pts) | 95% CI |", "|---|---|---|"]
        for k in ("O", "F", "D", "U", "R", "BAL"):
            x = ec[k]
            L.append(f"| {FAM[k][0] if k != 'BAL' else 'balanced'} | {x['est']:+.1f} | [{x['ci'][0]:+.1f}, {x['ci'][1]:+.1f}] |")
        for rel, x in ec["rels"].items():
            L.append(f"| {REL_LABEL[rel]} | {x['est']:+.1f} | [{x['ci'][0]:+.1f}, {x['ci'][1]:+.1f}] |")
    # secondary models per family
    sec = [c for c in conds if not c.primary and not c.records_only]
    L += ["", "## Other models: families, accuracy %", "",
          "| model / cell | " + " | ".join(FAM[k][0] for k in ("O", "F", "D", "U", "R", "RR")) + " | no case | coverage |", "|---|" + "---|" * 8]
    for c in sec:
        e = C[c.id]
        if not e["runs"]:
            L.append(f"| {c.label} ({c.cell}) | pending (no run) | | | | | | | |")
            continue
        cells = []
        for k in ("O", "F", "D", "U", "R", "RR"):
            x = e["families"].get(k)
            cells.append("–" if not x else f"{x['acc']:.1f}{'*' if x['L'] else ''}")
        np_ = e.get("nocase_plain")
        cells.append("–" if not np_ else f"{np_['acc']:.1f}{'*' if np_['L'] else ''} ({np_['S']:.0f}/{np_['N']})")
        cv = cov[c.id]
        cvs = (f"{cv['cells_with_replies']}/{cv['target_cells']} cells" if "target_cells" in cv else f"{cv['x1s_with_replies']}/{cv['target_x1s']} X1s")
        L.append(f"| {c.label} ({c.cell}){' *' if c.star else ''} | " + " | ".join(cells) + f" | {np_ and '' or ''}{cvs} |")
    L += ["", "## Appendix, records only (amendment 2i; not in the paper): trained models with the box prompt on case cells, and the",
          "trained models' v4min no-case row (scored 5/300 for Granite; `docs/paper/LIMITATIONS.md` L1)", "",
          "| condition | " + " | ".join(FAM[k][0] for k in ("O", "F", "D", "U", "R")) + " | no case |", "|---|" + "---|" * 6]
    for c in conds:
        if not c.records_only:
            continue
        e = C[c.id]
        cells = ["–" if k not in e["families"] else f"{e['families'][k]['acc']:.1f}" for k in ("O", "F", "D", "U", "R")]
        np_ = e.get("nocase_plain")
        cells.append("–" if not np_ else f"{np_['S']:.0f}/{np_['N']} ({np_['acc']:.1f})")
        L.append(f"| {c.label} ({c.cell}) | " + " | ".join(cells) + " |")
    L += ["", "## Notes (asterisks)", ""]
    for c in conds:
        if c.star:
            L.append(f"- **{c.label}**: {c.star}.")
    L += ["- Loosened replies: counted in the as-scored value (marked *); `acc_strict` in paper-val.json counts them wrong.",
          f"- Scoring-path audit, unexpected paths: {json.dumps(res['path_audit_unexpected'])}",
          f"- Loader check: with-case replies whose stored `correct` differs from translated choice == cell key (non-loosened): "
          f"{json.dumps({k: v for k, v in res['mismatch'].items() if v})} (empty = none)."]
    (OUT / f"{STEM}.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
