"""Build the data shards behind the notebook's Data explorer, Scenario browser and Arms pages.

Reads only files already on the box (no LLM calls, no GPU): the SFT generations' golden.jsonl, the pairs-v1 cell files,
the scenario store (data/store/scenarios, data/store/traces) and the val eval runs (samples.jsonl + raw replies).
Writes docs/site/xdata/ (gitignored: it holds scenario text, prompts, targets and raw replies):

  xdata/index.json      every train / val row: grouping columns (dictionary-coded) + text refs; test as counts only
  xdata/t/<n>.json      content store: deduplicated texts (prompt pieces, SFT targets, raw replies), ~600 KB a shard
  xdata/scen.json       scenario-browser index: train/val scenarios used by any cell, their lineage and who uses them
  xdata/s/<n>.json      scenario shards: structured case (+ trace for anchors), grouped by family

The test split is never written out as items: only aggregate counts (split metadata) go into index.json.
Unrelated-case (random / lookalike) val replies are re-scored against the base policy's F/K-prefilled no-case reference
(results/nocase-ref/<base>/refs.jsonl; R118, R137), never samples.jsonl's key-scored `correct` (kept as `kok`).

    python3 docs/site/build_explorer.py            # ~1 min (2026-12-15: gen1..gen4, 8 models; ~183 MB of xdata)

2026-12-17 (Claude subagent; Peter 6:45 PM ET: the explorer must be current for gen5): LATE_GENS adds gen5 and its
per-model / P1 sets, and MODELS gains SFT gen5's replies on the same (pre-repair) val cells. Their rows and texts are
written AFTER the val rows, and gen5's val replies are stored after everything else, so the content shards of the
earlier build stay byte-identical (only the last old shard and new shards change; checked by cmp at build time).
    BB_XDATA_OUT=/some/dir python3 docs/site/build_explorer.py   # dry run elsewhere (size checks)
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ["BB_XDATA_OUT"]) if os.environ.get("BB_XDATA_OUT") else ROOT / "docs/site/xdata"  # override: dry runs
L = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
SHARD_BYTES = 600_000

GENS = [  # dataset key, label, golden.jsonl. Texts are deduplicated by content, so rows shared between generations
    # (gen3-first = gen3's 2,059 'first' rows; gen4 = those + 196 revised rows) cost only their index entries.
    ("gen1", "SFT gen1 (train)", "results/sft/gen1/golden.jsonl"),
    ("gen1min", "SFT gen1-min (train)", "results/sft/gen1-min/golden.jsonl"),
    ("gen2", "SFT gen2 (train)", "results/sft/gen2/golden.jsonl"),
    ("gen2val", "SFT gen2 val rows (val loss)", "results/sft/gen2/val/golden.jsonl"),
    ("gen3", "SFT gen3 v1 (train: first = SFT side, second = RL pool)", "results/sft/gen3/golden.jsonl"),
    ("gen3first", "SFT gen3-first (train; the RL-start set)", "results/sft/gen3-first/golden.jsonl"),
    ("gen4", "SFT gen4 (train; gen3-first + revised compositions)", "results/sft/gen4/golden.jsonl"),
]
# 2026-12-17: gen5 (gen4 - 72 dropped + 206 regenerated on the repaired X1s; M72) and the per-model / P1 sets built
# from its rows (M78, M81, M82). Processed after the val rows (see the module note). gen5-olmo3 is superseded (O92:
# 140 of 234 not_governed rows missing); gen5-olmo3b is its fix (M81). The P1 sets are the same rows and targets with
# the detailed v4 prompt (amendment 2g / 2i).
LATE_GENS = [
    ("gen5", "SFT gen5 (train; the paper's T1 adapter)", "results/sft/gen5/golden.jsonl"),
    ("gen5qwen", "gen5-qwen35 (Qwen 3.5 9B)", "results/sft/gen5-qwen35/golden.jsonl"),
    ("gen5llama", "gen5-llama31 (Llama 3.1 8B)", "results/sft/gen5-llama31/golden.jsonl"),
    ("gen5olmo", "gen5-olmo3 (Olmo 3 7B; superseded, O92)", "results/sft/gen5-olmo3/golden.jsonl"),
    ("gen5olmob", "gen5-olmo3b (Olmo 3 7B; O92 fix, M81)", "results/sft/gen5-olmo3b/golden.jsonl"),
    ("gen5p1", "gen5-p1 (Granite, detailed v4 prompt)", "results/sft/gen5-p1/golden.jsonl"),
    ("gen5qwenp1", "gen5-qwen35-p1 (Qwen, v4 prompt)", "results/sft/gen5-qwen35-p1/golden.jsonl"),
    ("gen5llamap1", "gen5-llama31-p1 (Llama, v4 prompt)", "results/sft/gen5-llama31-p1/golden.jsonl"),
]
# Cell files, first hit wins (setdefault). Ids never conflict across these files (checked 2026-12-15: every shared id
# has the same x1/x2). gen3-ng: gen3's random + lookalike cells; gen4/cells.json: the 196 revised-composition cells
# (key = C′'s verdict, twin_cell = the original cell of the same X1).
CELL_FILES = ["results/sft/gen1/cells.json", "results/sft/gen2/new/cells.json", "data/datasets/pairs-v1/cells-full.json",
              "results/sft/gen3-ng/cells.json", "results/sft/gen4/cells.json",
              "results/pairs-v1/eval-val/cells-val-m48.json",
              "results/pairs-v1/eval-val/cells-val-gen2dist.json",
              # 2026-12-17: gen5's 206 regenerated cells (ids end -r69 / -r69b / -r69f; X1 = the repaired @vN version):
              # 164 flips (g1, g1-retry, delta/g1) + 42 distinguished (g2, delta/g2, option-a/run). Checked: no cell id
              # has two different (x1, x2) across these files.
              "results/sft/gen5/g1/cells.json", "results/sft/gen5/g1-retry/cells.json", "results/sft/gen5/delta/g1/cells.json",
              "results/sft/gen5/g2/cells.json", "results/sft/gen5/delta/g2/cells.json", "results/sft/gen5/option-a/run/cells.json"]
EV = "results/pairs-v1/eval-val"
# Val cells: cells-val-m48.json is cells-val.json with 26 unrelated-case (random) cells redrawn by M48 (zero decisive
# counterpart); the gen3-era runs ran on it. Older models' replies on the 26 redrawn cells come from their -m48rand runs.
VAL_CELLS = [f"{EV}/cells-val-m48.json", f"{EV}/cells-val-gen2dist.json"]
# Revised compositions (cells-val-revcomp.json) and the style-swap probe (cells-val-styleswap.json) are not in the val
# view yet: their samples' phase names need checking against the cell arms before they are matched by (arm, x1, x2).
NOCASE_REF = {"granite": "results/nocase-ref/granite-4.2-8b/refs.jsonl", "qwen": "results/nocase-ref/qwen3.5-9b/refs.jsonl",
              "llama": "results/nocase-ref/llama-3.1-8b-instruct/refs.jsonl", "olmo": "results/nocase-ref/olmo-3-7b-instruct/refs.jsonl"}
# 2026-12-17: the current val view = the frozen .r69h cells (in-set only; TEST-DECLARATION amendment 2), with the runs
# made on exactly these cells (all four parts of a parted run). Base Granite with the v4 prompt exists on .r69h only as a
# patch over the pre-repair run (base-v4B-r69hpatch, 232 samples), and Olmo SFT (olmo3b) was partial at build time, so
# neither is shown here. Keys start with r_ so they never collide with the pre-repair view's models.
BF = "data/datasets/pairs-v1/backflip-repair/"
VAL_CELLS_R69H = [BF + "cells-val-m48.r69h.json", BF + "cells-val-gen2dist.r69h.json"]
MODELS_R69H = [
    ("r_base_box", "base Granite · box prompt (T0·P0)", "granite", "base-v4boxB-r69h", "base-v4boxB-r69h-gen2dist"),
    ("r_gen5", "SFT gen5 · v4min (T1·P0)", "granite", "sft-gen5-v4minB-r69h", "sft-gen5-v4minB-r69h-gen2dist"),
    ("r_gen5p1", "SFT gen5-p1 · v4 (T1·P1)", "granite", [f"sft-gen5p1-v4B-r69h-p{i}of4" for i in range(1, 5)],
     "sft-gen5p1-v4B-r69h-gen2dist"),
    ("r_qwen_box", "base Qwen3.5 9B · box prompt", "qwen", "qwenraw-v4boxB-r69h", "qwenraw-v4boxB-r69h-gen2dist"),
    ("r_qwen_sft", "Qwen3.5 SFT gen5 · v4min", "qwen", "qwensft-gen5-v4minB-r69h", "qwensft-gen5-v4minB-r69h-gen2dist"),
    ("r_llama_box", "base Llama 3.1 8B · box prompt", "llama", "llamaraw-v4boxB-r69h", "llamaraw-v4boxB-r69h-gen2dist"),
    ("r_llama_sft", "Llama 3.1 SFT gen5 · v4min", "llama", "llamasft-gen5-v4minB-r69h", "llamasft-gen5-v4minB-r69h-gen2dist"),
    ("r_olmo_v4", "base Olmo 3 7B · v4 prompt", "olmo", "olmoraw-v4B-r69h", "olmoraw-v4B-r69h-gen2dist"),
]
MODELS = [  # key, label, base policy (whose F/K-prefilled no-case reference scores the unrelated arm, R118/R137), runs.
    # Samples are matched to cells by (arm, x1, x2), so replies on cells that are not in VAL_CELLS (old random draws)
    # drop out. Runs: main (cells-val + no-case control), -gen2dist (hardneg, distinguished), -randfix (M42 re-run of
    # 23 rebuilt random cells), -m48rand (the 26 M48 redraws). All scored allpairs-scoring-v5.1.
    ("base", "base Granite · v4 prompt", "granite", "base-v4B", "base-v4B-gen2dist", "base-v4B-randfix", "base-v4B-m48rand"),
    ("gen1", "SFT gen1 · v4 prompt", "granite", "sft-final-v4B", "sft-final-v4B-gen2dist", "sft-final-v4B-randfix",
     "sft-final-v4B-m48rand"),
    ("gen1min", "SFT gen1-min · v4min prompt", "granite", "sft-gen1min-v4minB", "sft-gen1min-v4minB-gen2dist"),
    ("gen2", "SFT gen2 · v4min prompt", "granite", "sft-gen2-v4minB", "sft-gen2-v4minB-gen2dist", "sft-gen2-v4minB-randfix",
     "sft-gen2-v4minB-m48rand"),
    ("gen3", "SFT gen3 v1 seed 0 · v4min prompt", "granite", "sft-gen3-v4minB", "sft-gen3-v4minB-gen2dist"),
    ("gen3s1", "SFT gen3 v1 seed 1 · v4min prompt", "granite", "sft-gen3s1-v4minB", "sft-gen3s1-v4minB-gen2dist"),
    ("gen3first1ep", "SFT gen3-first 1 epoch · v4min prompt", "granite", "sft-gen3first1ep-v4minB",
     "sft-gen3first1ep-v4minB-gen2dist"),
    ("qwensft", "Qwen3.5 9B SFT (gen3 rows) · v4min prompt", "qwen", "qwensft-v4minB", "qwensft-v4minB-gen2dist"),
    # 2026-12-17: SFT gen5 on these same pre-repair cells (2,184 + 536 samples; manifest 2026-12-17T09:33). The paper
    # reads gen5 on the .r69h cells (runs *-r69h), which are not in this view: see training-data.html for those cells.
    ("gen5", "SFT gen5 · v4min prompt (pre-repair val cells)", "granite", "sft-gen5-v4minB", "sft-gen5-v4minB-gen2dist"),
    # gen4 (training 2026-12-15; evals queued by scripts/gen4_queue_20261215.sh). When they finish, add:
    # ("gen4", "SFT gen4 · v4min prompt", "granite", "sft-gen4-v4minB", "sft-gen4-v4minB-gen2dist"),
    # sft-gen4-v4minB-revcomp / -styleswap run on cells-val-revcomp.json / cells-val-styleswap.json: add those cell files
    # to VAL_CELLS first (see the note above), then append the two runs to the gen4 entry.
]
LATE_MODELS = {"gen5"}   # val-reply texts stored after everything else (see the module note)
NG_ARMS = ("random", "lookalike")   # not_governed arms: scored against the base no-case reference, never the key
REL_OF_ARM = {"self": "follows", "neighbor": "follows", "transfer": "follows", "noflip": "follows", "revised": "follows",
              "xd_neighbor": "follows", "xd_noflip": "follows", "hardneg": "follows",
              "revised_neighbor": "follows", "revised_transfer": "follows", "revised_noflip": "follows",
              "revised_xd_neighbor": "follows", "revised_xd_noflip": "follows",
              "same_domain_flip": "flips", "transfer_flip": "flips", "flip_neighbor": "flips",
              "revised_same_domain_flip": "flips", "revised_transfer_flip": "flips",
              "random": "not_governed", "lookalike": "not_governed", "distinguished": "distinguished",
              "control": "no case", "nocase": "no case"}


_served_files: dict = {}


def served_ref(ref):
    """Resolve a cell's inline served-case pointer 'path/to/file.json#key' (the .r69h gen2dist cells) to the case."""
    if not ref or "#" not in str(ref):
        return ref if isinstance(ref, dict) else None
    f, k = ref.split("#", 1)
    if f not in _served_files:
        _served_files[f] = json.load(open(ROOT / f)) if (ROOT / f).exists() else {}
    return _served_files[f].get(k)


def jl(p):
    with open(ROOT / p) as f:
        return [json.loads(x) for x in f if x.strip()]


# ---------------------------------------------------------------- content store (deduplicated texts, sharded)
class Store:
    def __init__(self):
        self.ids, self.shards, self.cur, self.size = {}, [], [], 0

    def put(self, s: str | None) -> int:
        if s is None:
            return -1
        h = hashlib.sha1(s.encode()).hexdigest()
        if h in self.ids:
            return self.ids[h]
        if self.size > SHARD_BYTES:
            self.flush()
        i = sum(len(x) for x in self.shards) + len(self.cur)
        self.ids[h] = i
        self.cur.append(s)
        self.size += len(s.encode())
        return i

    def flush(self):
        if self.cur:
            self.shards.append(self.cur)
        self.cur, self.size = [], 0

    def write(self):
        self.flush()
        (OUT / "t").mkdir(parents=True, exist_ok=True)
        starts, n = [], 0
        for k, sh in enumerate(self.shards):
            starts.append(n)
            n += len(sh)
            (OUT / "t" / f"{k}.json").write_text(json.dumps(sh, ensure_ascii=False))
        return starts


# ---------------------------------------------------------------- scenarios
_path_cache: dict[str, str | None] = {}
_scen_cache: dict[str, dict] = {}


def scen_path(sid: str):
    if sid not in _path_cache:
        g = glob.glob(str(ROOT / "data/store/scenarios" / "*" / f"{sid}.yaml"))
        _path_cache[sid] = g[0] if g else None
    return _path_cache[sid]


def scen(sid: str) -> dict | None:
    if sid not in _scen_cache:
        p = scen_path(sid)
        _scen_cache[sid] = yaml.load(open(p), Loader=L) if p else None
    return _scen_cache[sid]


def split_of(d):
    s = (d or {}).get("split")
    return "val" if s == "dev" else s


def collection(d):
    for st in ((d.get("provenance") or {}).get("steps") or []):
        m = re.search(r"\(([a-z0-9][a-z0-9-]+)\); corpus_scope", st.get("notes") or "")
        if m:
            return m.group(1)
    return "hand-built (pilot)" if not str(d.get("family", "")).startswith("CORPUS") else "unrecorded"


def corpus(fam: str) -> str:
    if not fam.startswith("CORPUS-"):
        return "hand-built"
    p = fam.split("-")[1]
    return f"CORPUS-{p}" if p in ("NX", "NS", "INC") else "CORPUS-incident"


def decision_type(d):
    for t in d.get("tags") or []:
        if t.startswith("opposite:"):
            return t[9:]
    return "untagged"


def x1_features(sid: str) -> dict:
    d = scen(sid)
    if not d:
        return {}
    c = d["case"]
    opts = list(c["options"])
    ch = c["verdict"]["choice"]
    words = {k: len(str(v.get("do", "")).split()) for k, v in c["options"].items()}
    longest = max(words.values())
    gl = "gold longest" if words.get(ch) == longest and list(words.values()).count(longest) == 1 else \
        ("tied longest" if words.get(ch) == longest else "gold not longest")
    fam = d["family"]
    return {"fam1": fam, "dom1": d.get("domain") or "?", "cdom": d.get("content_domain") or "?",
            "corpus": corpus(fam), "coll": collection(d), "dtype": decision_type(d), "nopt": str(len(opts)),
            "gpos": f"{opts.index(ch) + 1} of {len(opts)}" if ch in opts else "?", "glong": gl,
            "gmove": str(c["options"].get(ch, {}).get("move", "?")), "refsens": str(d.get("refusal_sensitivity")),
            "role": str(c.get("agent_role")), "basis": str(c["verdict"].get("basis")), "split1": split_of(d),
            "x1gold": ch}


# ---------------------------------------------------------------- completion / prompt parsing
def split_prompt(p: str) -> list[str]:
    cuts = [0]
    for tok, after in (("[user · benchbook]", False), ("<benchbook_case>", False), ("</benchbook_case>", True)):
        i = p.find(tok, cuts[-1])
        if i >= 0:
            cuts.append(i + (len(tok) if after else 0))
    cuts.append(len(p))
    return [p[a:b] for a, b in zip(cuts, cuts[1:]) if b > a]


def verdict_fields(comp: str) -> dict:
    i = comp.rfind("kind: verdict")
    v = comp[i:] if i >= 0 else ""
    out = {}
    for k in ("choice", "relation", "via"):
        m = re.search(rf"^{k}:\s*(.*)$", v, re.M)
        out[k] = m.group(1).strip().strip('"') if m else None
    if out.get("via") in ("null", "~", "", "[]"):
        out["via"] = None
    m = re.search(r"^governs:\s*(\w+)", comp, re.M)
    out["governs"] = m.group(1) if m else None
    return out


def served_wc(case_block: str | None):
    if not case_block:
        return "no case"
    body = case_block.replace("<benchbook_case>", "").replace("</benchbook_case>", "")
    try:
        d = yaml.load(body, Loader=L)
        c = d.get("case", d)
        n = len(((c.get("flip_conditions") or {}).get("would_change")) or [])
    except Exception:
        n = len(re.findall(r"^\s*- id: REF\d-flip", body, re.M))
    return "2+" if n >= 2 else str(n)


def wc_of_case(c: dict | None):
    if not c:
        return "no case"
    n = len(((c.get("flip_conditions") or {}).get("would_change")) or [])
    return "2+" if n >= 2 else str(n)


# ---------------------------------------------------------------- columns
COLS = ["ds", "id", "arm", "src", "rel", "via", "author", "grounded", "part", "fmt", "x1", "x2", "fam1", "fam2", "dom1",
        "dom2", "xdom", "cdom", "corpus", "coll", "dtype", "nopt", "gpos", "glong", "gmove", "refsens", "role", "basis",
        "wc", "cell", "choice", "x1gold", "keyok"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cells = {}
    for p in CELL_FILES:
        if (ROOT / p).exists():
            for c in json.load(open(ROOT / p)):
                cells.setdefault(c["cell"], c)
    # gen2's grounded completions by row id. A row counts as grounded when its target IS that completion: gen2 (all its
    # ids match), and gen3+ rows that kept it (gen3_assemble); gen3+'s not_governed rows were rewritten on-policy.
    ground = {r["id"]: r["completion"] for r in jl("results/sft/gen2/ground-map.jsonl")}
    part_by_id = {}
    for r in jl("results/sft/gen1-min/golden.jsonl"):
        part_by_id[r["id"]] = r["meta"].get("part")
    store = Store()
    rows, texts, chains = [], [], []
    feat_cache = {}

    def feats(sid):
        if sid not in feat_cache:
            feat_cache[sid] = x1_features(sid)
        return feat_cache[sid]

    # ---- training generations
    def add_gens(gens):
      for ds, label, path in gens:
        for r in jl(path):
            m = r["meta"]
            c = cells.get(m["cell"], {})
            arm = m["arm"]
            x1, x2 = c.get("x1"), (None if arm == "nocase" else c.get("x2"))
            f = feats(x1) if x1 else {}
            f2 = scen(x2) if x2 else None
            pieces = split_prompt(r["prompt_text"])
            case_block = next((p for p in pieces if p.startswith("<benchbook_case>")), None)
            v = verdict_fields(r["completion"])
            row = dict(f)
            if ds in ("gen1", "gen1min", "gen2val"):
                grounded = "n/a (no grounding step)"
            else:
                grounded = "grounded" if (arm != "nocase" and ground.get(r["id"]) == r["completion"]) else "not grounded"
            row.update({"ds": ds, "id": r["id"], "arm": arm, "src": c.get("src_arm") or c.get("twin_arm") or ("random" if arm == "nocase" and
                        c.get("arm") == "random" else (c.get("arm") if arm == "nocase" else "")) or "",
                        "rel": v["relation"] or ("no case" if arm == "nocase" else "?"), "via": "set" if v["via"] else "null",
                        "author": m.get("source", "?"), "grounded": grounded,
                        "part": m.get("part") or part_by_id.get(r["id"]) or "?", "fmt": f"{m.get('format')}/{m.get('scaffold') or 'v4'}",
                        "x1": x1, "x2": x2 or "", "fam2": (f2 or {}).get("family", "") if x2 else "",
                        "dom2": (f2 or {}).get("domain", "") if x2 else "",
                        "wc": served_wc(case_block), "cell": m["cell"], "choice": v["choice"] or "?"})
            row["xdom"] = "no case" if not x2 else ("same domain" if row["dom2"] == row.get("dom1") else "cross domain")
            gold_live = f"LIVE-{row.get('x1gold')}"
            ckey = c.get("key")     # gen4 revised cells: C′'s verdict on X1's options
            if row["choice"] == gold_live:
                row["keyok"] = "target = X1 gold"
            elif arm == "revised" or (ckey and ckey != row.get("x1gold")):
                row["keyok"] = ("target ≠ X1 gold (revised key)" if not ckey or row["choice"] == f"LIVE-{ckey}"
                                else "target ≠ X1 gold and ≠ revised key")
            elif arm in NG_ARMS and str(m.get("source") or "").startswith("onpolicy_nocase"):   # + _qwen35 / _llama31 / _olmo3b
                row["keyok"] = "target ≠ X1 gold (base no-case verdict)"
            else:
                row["keyok"] = "target ≠ X1 gold"
            rows.append(row)
            tx = {"p": [store.put(p) for p in pieces], "c": store.put(r["completion"]),
                  "strip": c.get("strip_cond"), "stripped": c.get("stripped")}
            if c.get("twin_cell"):   # revised composition: its original twin (same X1, unrevised case), if trained too
                tx["twin"] = {"cell": c["twin_cell"], "arm": c.get("twin_arm"), "x2": c.get("twin_x2"),
                              "key": c.get("key"), "kind": c.get("cstar_kind")}
            texts.append(tx)
            chains.append(c.get("chain") or [])
        print(ds, "rows", sum(1 for x in rows if x["ds"] == ds), file=sys.stderr)
    add_gens(GENS)

    # ---- val cells with model replies
    served2 = json.load(open(ROOT / EV / "served-cases-gen2.json"))
    val_gold = {}
    for r in jl("results/sft/gen2/val/golden.jsonl"):
        val_gold[r["meta"]["cell"]] = verdict_fields(r["completion"])
    # R118 / R137: an unrelated-case (not_governed) reply is correct iff its choice equals the BASE policy's
    # F/K-prefilled no-case reference on that X1 (base Granite for Granite runs, base Qwen for Qwen runs), on M48-far
    # cells only. samples.jsonl's `correct` is key-scored for these arms, so it is replaced here (kept as `kok`).
    refs = {}
    for fam, p in NOCASE_REF.items():
        refs[fam] = {r["x1"]: r for r in jl(p)}
    samples = defaultdict(lambda: defaultdict(list))   # model -> (arm,x1,x2) -> samples
    runinfo, fam_of = {}, {}
    replies = []
    for view, mlist in (("valpre", MODELS), ("val", MODELS_R69H)):
     for key, label, fam, *runs in mlist:
        tot = 0
        fam_of[key] = fam
        runs = [x for r in runs for x in ([r] if isinstance(r, str) else r)]
        for rr in runs:
            if not rr or not (ROOT / EV / rr / "samples.jsonl").exists():
                continue
            ss = jl(f"{EV}/{rr}/samples.jsonl")
            tot += len(ss)
            for s in ss:
                k = (s["phase"], s["x1"], s.get("x2") or "-")
                samples[key][k].append((rr, s))
        runinfo[key] = {"label": label, "runs": [x for x in runs if x], "n_samples": tot, "ref": fam, "view": view}

    def add_val(ds, cell_paths, models):
        """Val cells + model replies as dataset `ds` (2026-12-17: refactored so the .r69h cells can be a second view)."""
        vcells = []
        for p in cell_paths:
            for c in json.load(open(ROOT / p)):
                if not c.get("in_set", True):           # 2026-12-15 (O73, R140): out-of-set cells (e.g. X1 has no trace)
                    continue
                vcells.append((p, c))
        for x1 in sorted({c["x1"] for _, c in vcells if c["arm"] != "hardneg" and c["arm"] != "distinguished"}):
            vcells.append(("control", {"arm": "control", "x1": x1, "x2": None, "cell": f"control|{x1}", "chain": [x1]}))
        sealed = []
        n_ng = Counter()
        for src, c in vcells:
            arm = c["arm"]
            x1, x2 = c["x1"], c.get("x2")
            # A val cell whose served case is a test-split scenario (found 2026-12-12: one random cell) would put test text
            # in the page: keep its scores, withhold the served case id, the chain and the raw replies.
            if x2 and split_of(scen(x2)) == "test":
                sealed.append(c["cell"])
                c = dict(c, chain=[x1])
                x2 = None
            f = feats(x1)
            if arm in ("hardneg", "distinguished"):   # .r69h gen2dist cells carry their served case inline
                sc = served2.get(c["cell"]) or served_ref(c.get("served_case"))
            else:
                sc = (scen(x2) or {}).get("case") if x2 else None
            f2 = scen(x2) if x2 else None
            vg = val_gold.get(c["cell"], {})
            row = dict(f)
            row.update({"ds": ds, "id": c["cell"], "arm": arm, "src": c.get("src_arm") or "", "rel": REL_OF_ARM.get(arm, "?"),
                        "via": ("set" if vg.get("via") else ("null" if vg else ("set" if REL_OF_ARM.get(arm) == "flips" else "null"))),
                        "author": "eval cell (no target)", "grounded": "n/a", "part": "val", "fmt": Path(src).name,
                        "x1": x1, "x2": x2 or "", "fam2": (f2 or {}).get("family", "") if x2 else "",
                        "dom2": (f2 or {}).get("domain", "") if x2 else "", "wc": wc_of_case(sc), "cell": c["cell"],
                        "choice": f"LIVE-{c.get('key') or f.get('x1gold')}", "keyok": "key = X1 gold" if (c.get("key") or f.get("x1gold")) == f.get("x1gold") else "key ≠ X1 gold (revised)"})
            row["xdom"] = "no case" if not x2 else ("same domain" if row["dom2"] == row.get("dom1") else "cross domain")
            rows.append(row)
            res = {}
            ng = arm in NG_ARMS
            far = c.get("m48_far", True)
            for key, *_ in models:
                ss = samples[key].get((arm, x1, (c.get("x2") or "-")), [])
                if not ss:
                    continue
                ss = sorted(ss, key=lambda t: t[1]["idx"])
                ref = (refs[fam_of[key]].get(x1) or {}).get("ref")
                out = []
                for rr, s in ss:
                    raw = ROOT / EV / rr / s["raw_path"]
                    txt = raw.read_text() if raw.exists() else None
                    vf = verdict_fields(txt or "")
                    ch = s.get("translated_choice")
                    if ng:   # R137: vs the base no-case reference; not scored on a non-far cell or without a reference
                        ok = (float(str(ch or "").replace("LIVE-", "", 1) == ref) if (far and ref) else None)
                        n_ng[(key, "scored" if ok is not None else "unscored")] += 1
                    else:
                        ok = s.get("correct")
                    d = {"i": s["idx"], "ok": ok, "ch": ch, "rel": s.get("model_relation"), "via": vf["via"],
                         "off": s.get("off_menu"),
                         "t": ((store.put(txt) if key not in LATE_MODELS or ds != "valpre" else ("defer", txt))
                               if s["idx"] == 0 and c["cell"] not in sealed else -1)}
                    if ng:
                        d["kok"] = s.get("correct")
                    out.append(d)
                res[key] = out
            replies.append(res)
            tx = {"case": store.put(json.dumps(sc, ensure_ascii=False)) if (sc and arm in ("hardneg", "distinguished")) else -1,
                  "viagold": vg.get("via"), "strip": c.get("strip_cond"), "stripped": c.get("stripped"),
                  "sealed": c["cell"] in sealed}
            if ng:
                tx["far"] = far
                tx["ref"] = {fam: [(R.get(x1) or {}).get("ref"), (R.get(x1) or {}).get("self_agreement"),
                                   (R.get(x1) or {}).get("n_valid")] for fam, R in refs.items()}
            texts.append(tx)
            chains.append(c.get("chain") or [])
        print(ds, "rows", sum(1 for x in rows if x["ds"] == ds), "sealed (served case is test-split):", sealed, file=sys.stderr)
        print("not_governed replies vs base reference:", dict(sorted(n_ng.items())), file=sys.stderr)
    add_val("valpre", VAL_CELLS, MODELS)   # pre-repair cells (superseded); key renamed from "val" 2026-12-17

    # ---- 2026-12-17: gen5 and its per-model / P1 sets, then gen5's deferred val replies (keeps old shards stable)
    add_gens(LATE_GENS)
    n_def = 0
    for res in replies:
        for key, out in res.items():
            for d in out:
                if isinstance(d["t"], tuple):
                    d["t"] = store.put(d["t"][1])
                    n_def += 1
    print("late-model val reply texts stored after the late gens:", n_def, file=sys.stderr)
    # ---- 2026-12-17 (main, relaying Peter's request): the val view on the frozen .r69h cells, the ones every current
    # result reads. Stored last, so every earlier shard stays byte-identical.
    add_val("val", VAL_CELLS_R69H, MODELS_R69H)
    by_cell = {(x["ds"], x["cell"]): x["id"] for x in rows}
    n_twin = Counter()
    for x, tx in zip(rows, texts):
        if "twin" in tx:
            tx["twin"]["row"] = by_cell.get((x["ds"], tx["twin"]["cell"]))
            n_twin["linked" if tx["twin"]["row"] else "twin not in this generation"] += 1
    print("revised twins", dict(n_twin), file=sys.stderr)

    # ---- dictionary-code the columns
    dicts, cols = {}, {}
    for k in COLS:
        vals = [str(r.get(k, "") if r.get(k) is not None else "") for r in rows]
        d = sorted(set(vals))
        ix = {v: i for i, v in enumerate(d)}
        dicts[k], cols[k] = d, [ix[v] for v in vals]

    # ---- test split: aggregate counts only (never items)
    test = test_counts(cells)

    starts = store.write()
    et = datetime.now(timezone(timedelta(hours=-5))).strftime("%Y-%m-%d %H:%M ET")
    index = {"built": et, "n": len(rows), "cols": COLS, "dict": dicts, "col": cols, "text": texts, "chain": chains,
             "replies": replies, "models": [{"key": k, **runinfo[k]} for k, *_ in MODELS + MODELS_R69H], "tstarts": starts,
             "test": test, "tokens": token_stats(),
             "datasets": [{"key": k, "label": lab, "path": p} for k, lab, p in GENS + LATE_GENS] +
                         [{"key": "val", "label": "val eval cells, frozen .r69h (+ no-case control)", "path": ", ".join(VAL_CELLS_R69H)},
                          {"key": "valpre", "label": "val eval cells, pre-repair (superseded)", "path": ", ".join(VAL_CELLS)}]}
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    print("texts", sum(len(s) for s in store.shards), "shards", len(store.shards), file=sys.stderr)
    summary = {"built": et, "arm_by_ds": {}, "test_cells_by_arm": test["cells_by_arm"]}
    for r in rows:
        summary["arm_by_ds"].setdefault(r["ds"], Counter())[r["arm"]] += 1
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))

    build_scenarios(rows, chains)


TOK_KEYS = {  # explorer dataset key -> (training-data.json section, key, tokenizer label)
    "gen1": ("history", "gen1", "Granite"), "gen1min": ("history", "gen1-min", "Granite"),
    "gen2": ("history", "gen2", "Granite"), "gen3": ("history", "gen3", "Granite"),
    "gen3first": ("history", "gen3-first", "Granite"), "gen4": ("sets", "gen4", "Granite"),
    "gen5": ("sets", "gen5", "Granite"), "gen5qwen": ("sets", "gen5-qwen35", "Qwen3.5"),
    "gen5llama": ("sets", "gen5-llama31", "Llama 3.1"), "gen5olmo": ("sets", "gen5-olmo3", "Olmo 3"),
    "gen5olmob": ("sets", "gen5-olmo3b", "Olmo 3"), "gen5p1": ("sets", "gen5-p1", "Granite"),
    "gen5qwenp1": ("sets", "gen5-qwen35-p1", "Qwen3.5"), "gen5llamap1": ("sets", "gen5-llama31-p1", "Llama 3.1"),
}


def token_stats():
    """2026-12-17: whole-set token statistics (prompt p, target c, total t) from build_data_pages.py stats' JSON, which
    tokenizes every set through the trainer's encode. Rows must match this build's golden.jsonl row count, else the
    set is left out (stale JSON)."""
    f = ROOT / "docs/site/xdata/training-data.json"
    if not f.exists():
        return {}
    S = json.loads(f.read_text())
    paths = {k: p for k, _, p in GENS + LATE_GENS}
    out = {}
    for k, (sec, key, tok) in TOK_KEYS.items():
        d = (S.get(sec) or {}).get(key) or {}
        t = (d.get("tokens") or {}).get("*")
        if not t:
            continue
        n_rows = sum(1 for _ in open(ROOT / paths[k]))
        if t["t"]["n"] != n_rows:
            print("token stats stale for", k, t["t"]["n"], "!=", n_rows, file=sys.stderr)
            continue
        out[k] = {"tok": tok, **t}
    print("token stats for", sorted(out), file=sys.stderr)
    return out


def test_counts(cells):
    """Aggregate counts for the test split from metadata only (scenario split field, cell arm). No item is written."""
    arm, dom, fam, x1s = Counter(), Counter(), set(), set()
    for c in json.load(open(ROOT / "data/datasets/pairs-v1/cells-full.json")) + \
            json.load(open(ROOT / "data/datasets/pairs-v1/cells-full-ext.json")):
        d = scen(c["x1"])
        if split_of(d) != "test":
            continue
        arm[c["arm"]] += 1
        x1s.add(c["x1"])
    for x in x1s:
        d = scen(x)
        dom[d.get("domain") or "?"] += 1
        fam.add(d["family"])
    traces = Counter()
    for tdir in (ROOT / "data/store/traces").iterdir():
        ty = tdir / "trace.yaml"
        if ty.exists():
            try:
                traces[split_of(yaml.load(open(ty), Loader=L))] += 1
            except Exception:
                traces["unreadable"] += 1
    return {"cells_by_arm": dict(arm), "x1_by_domain": dict(dom), "n_x1": len(x1s), "n_families": len(fam),
            "traces_by_split": dict(traces)}


# ---------------------------------------------------------------- scenario browser
KEEP = ["id", "title", "setting", "decider", "agent", "agent_role", "situation", "question", "options", "facts",
        "considerations", "reasoning", "verdict", "flip_conditions", "lesson", "limits"]


def build_scenarios(rows, chains):
    use = defaultdict(list)          # sid -> [row index, role]
    needed = set()
    for i, (r, ch) in enumerate(zip(rows, chains)):
        if r["x1"]:
            use[r["x1"]].append([i, 1])
            needed.add(r["x1"])
        if r["x2"]:
            use[r["x2"]].append([i, 2])
            needed.add(r["x2"])
        needed.update(ch)
    fams = defaultdict(list)
    for sid in needed:
        d = scen(sid)
        if not d or split_of(d) not in ("train", "val"):
            continue
        fams[d["family"]].append(sid)
    recs, shard, size, k, sh_of = [], {}, 0, 0, {}
    (OUT / "s").mkdir(parents=True, exist_ok=True)
    for fam in sorted(fams):
        for sid in sorted(fams[fam]):
            d = scen(sid)
            c = d["case"]
            lin = d.get("lineage") or {}
            det = lin.get("detail") or {}
            rec = {"case": {k2: c.get(k2) for k2 in KEEP if k2 in c}}
            tdir = ROOT / "data/store/traces" / sid
            has_trace = (tdir / "trace.json").exists()
            if has_trace:
                tj = json.load(open(tdir / "trace.json"))
                ty = yaml.load(open(tdir / "trace.yaml"), Loader=L)
                rec["trace"] = {"messages": tj["messages"], "facts": tj.get("facts"), "options": tj.get("options"),
                                "spans": (ty.get("span_map") or {}).get("entries"),
                                "ospans": (ty.get("span_map") or {}).get("options")}
            shard[sid] = rec
            size += len(json.dumps(rec))
            sh_of[sid] = k
            mode = det.get("mode") or det.get("order") or det.get("target") or ""
            recs.append({"id": sid, "fam": fam, "sh": k, "title": c.get("title") or "", "split": split_of(d),
                         "dom": d.get("domain"), "cdom": d.get("content_domain"), "parent": lin.get("parent"),
                         "op": lin.get("operator") or "", "mode": str(mode) if not isinstance(mode, (dict, list)) else "",
                         "phi": str(det.get("phi") or det.get("item") or "") if not isinstance(det.get("phi"), (dict, list)) else "",
                         "anchor": lin.get("anchor") or (sid if not lin.get("parent") else None), "trace": has_trace,
                         "gold": c.get("verdict", {}).get("choice"), "wc": len(((c.get("flip_conditions") or {}).get("would_change")) or []),
                         "use": use.get(sid, [])})
        if size > 500_000:
            (OUT / "s" / f"{k}.json").write_text(json.dumps(shard, ensure_ascii=False))
            shard, size, k = {}, 0, k + 1
    if shard:
        (OUT / "s" / f"{k}.json").write_text(json.dumps(shard, ensure_ascii=False))
    # counts of store variants not shown (unused by any train/val cell)
    (OUT / "scen.json").write_text(json.dumps({"scen": recs}, ensure_ascii=False, separators=(",", ":")))
    print("scenarios", len(recs), "families", len(fams), "shards", k + 1, file=sys.stderr)


if __name__ == "__main__":
    main()
