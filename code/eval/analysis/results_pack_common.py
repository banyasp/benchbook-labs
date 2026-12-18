"""Shared definitions for the results pack (Claude subagent, 2026-12-18 early morning; Peter: prepare the paper's results
section). Candidate lists per model and split, output folders, and which declared reads may be opened.

Rules baked in here (the task brief, 2026-12-18):
  - Declared test analyses are only READ (paper-test-2n*/...json), never re-run.
  - Olmo: VAL only (its test refills are still queued). API models: never read on test.
  - Llama test replies are read only once its declared analysis JSON exists (paper-test-2n-llama/paper-test-2n-llama.json),
    so the pack never runs ahead of the declared read.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "results/pairs-v1/analysis/results-pack"
SITE = ROOT / "docs/site/xdata/results-pack"
FIGS_OVERLEAF = Path("/home/ubuntu/benchbook-overleaf/counsel/figures")
FIGS_SITE = ROOT / "docs/site/figures/results-pack"

DECLARED = {  # model -> saved declared test analysis (read only)
    "granite": ROOT / "results/pairs-v1/eval-test/paper-test-2n/paper-test-2n.json",
    "qwen": ROOT / "results/pairs-v1/eval-test/paper-test-2n-qwen/paper-test-2n-qwen.json",
    "llama": ROOT / "results/pairs-v1/eval-test/paper-test-2n-llama/paper-test-2n-llama.json",
}
VAL_JSON = ROOT / "results/pairs-v1/eval-val/paper-val/paper-val.json"
MODEL_LABEL = {"granite": "Granite 4.2 8B", "qwen": "Qwen 3.5 9B", "llama": "Llama 3.1 8B", "olmo": "Olmo 3 7B"}
PRE = {"granite": "g", "qwen": "q", "llama": "l", "olmo": "o"}

# key, code, label, case condition, no-case condition, adapter (None = untrained; for the seed term)
_C = {
    "T0P0E0": ("T0·P0·E0", "untrained, short prompt, no equities list", "P0C1T0E0", "P0C0T0E0", None),
    "T0P0": ("T0·P0", "untrained, short prompt", "P0C1T0", "P0C0T0", None),
    "T0P1": ("T0·P1", "untrained, detailed prompt", "P1C1T0", "P1C0T0", None),
    "T1P0": ("T1·P0→P0", "trained on the short prompt, inferred with it", "PminC1T1", "P0C0T1", "p0"),
    "T1P1": ("T1·P1→P1", "trained on the detailed prompt, inferred with it", "P1tC1T1", "P1tC0T1", "p1"),
}
ORDER = ["T0P0E0", "T0P0", "T0P1", "T1P0", "T1P1"]


def cands(model, split):
    """Candidate list for a model and split: only cube positions that have runs (checked against paper_val's conditions
    by the loader). Returns [(key, code, label, case_cond_id, nocase_cond_id, adapter)]."""
    p = PRE[model]
    have = {
        ("granite", "val"): ORDER, ("granite", "test"): ORDER,
        ("qwen", "val"): ["T0P0", "T0P1", "T1P0", "T1P1"], ("qwen", "test"): ["T0P0", "T0P1", "T1P0", "T1P1"],
        ("llama", "val"): ["T0P0", "T0P1", "T1P0", "T1P1"], ("llama", "test"): ["T0P0", "T1P0", "T1P1"],
        ("olmo", "val"): ["T0P1", "T1P0"],
    }[(model, split)]
    if model == "llama" and split == "test" and DECLARED["llama"].exists():
        # amendment 2p: base Llama + detailed prompt test read; picked up once the re-run declared read contains it
        import json
        if "l-P1C1T0" in json.load(open(DECLARED["llama"])).get("conditions", {}):
            have = ["T0P0", "T0P1", "T1P0", "T1P1"]
    out = []
    for k in have:
        code, lab, cc, nc, ad = _C[k]
        out.append((k, code, lab, f"{p}-{cc}", f"{p}-{nc}", ad))
    return out


# Amendment 2r (2026-12-18): base box no-equities no-case test runs for the replication models. They came after the
# declared reads, so they are not in pv.qwen_test_conditions() / pv.llama_test_conditions(); the loader adds them (post-hoc).
TEST_E0_RUNS = {"qwen": "qwenraw-v4boxB-noeq-nocase-r69h", "llama": "llamaraw-v4boxB-noeq-nocase-r69h"}


def baseline(model, split):
    """The grey baseline: the model itself, untrained, no case, short box prompt, no equities list (E0), for every model
    and split (v2, 2026-12-18: Qwen and Llama test E0 runs exist since amendment 2r; v1 used E1 there). Returns
    (cond_id, label)."""
    return f"{PRE[model]}-P0C0T0E0", "untrained, no case, short prompt, no equities list"


def models_for(split):
    if split == "val":
        return ["granite", "qwen", "llama", "olmo"]
    return [m for m in ("granite", "qwen", "llama") if DECLARED[m].exists()]
