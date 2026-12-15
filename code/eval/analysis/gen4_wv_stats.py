"""gen4 W+V stage outcome (M60; Claude subagent 2026-12-15): per relationship, how many targets Luna wrote, how many
Granite W+V samples were drawn, passed the structure check (`accepted`), passed the Jev `supports` gate, passed both
Jev gates (supports AND same_argument), and how many cells fell back to Luna's text. Read-only over
results/sft/gen4/new/{cells,write,wv}.jsonl; writes results/sft/gen4/wv-stats.{md,json} (nothing the assembler or
training reads). No LLM call.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.gen4_wv_stats [--digest N]

--digest N also writes results/sft/gen4/wv-digest.jsonl: N targets (seeded, spread over relationships and sources) with
Luna's notes (the write-stage text), for reading.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "results/sft/gen4/new"
OUT = ROOT / "results/sft/gen4"


def _jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def _docs(text):
    out = {}
    for d in re.split(r"\n---\s*\n", text or ""):
        m = re.search(r"^\s*kind:\s*(\w+)", d, re.M)
        if m:
            out[m.group(1)] = d
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--digest", type=int, default=0)
    a = ap.parse_args()
    cells = json.load(open(RUN / "cells.json"))
    W = {r["cell"]: r for r in _jl(RUN / "write.jsonl")}
    V = {r["cell"]: r for r in _jl(RUN / "wv.jsonl")}
    by = defaultdict(Counter)
    ca = defaultdict(list)
    for c in cells:
        b = by[c["arm"]]
        w, v = W.get(c["cell"]), V.get(c["cell"])
        b["cells"] += 1
        b["luna_written"] += bool(w)
        b["luna_accepted"] += bool(w and w.get("accepted"))
        if not v:
            b["wv_missing"] += 1
            continue
        b["wv_records"] += 1
        b["wv_error"] += bool(v.get("error"))
        b[f"source_{v.get('source')}"] += 1
        b["rounds_used_2"] += len(v.get("rounds") or []) == 2
        for rnd in v.get("rounds") or []:
            for s in rnd:
                b["samples"] += 1
                b["samples_structure_ok"] += bool(s.get("accepted"))
                g = s.get("gate") or {}
                b["samples_supports"] += bool(g.get("supports"))
                b["samples_both_gates"] += bool(g.get("supports") and g.get("same_argument"))
        b["cells_with_structure_ok_sample"] += any(s.get("accepted") for rnd in v.get("rounds") or [] for s in rnd)
        b["target_choice_is_key"] += str(v.get("target_choice")) == str(v.get("choice"))
        if (v.get("ca") or {}).get("p_case_account") is not None:
            ca[c["arm"]].append(v["ca"]["p_case_account"])
            b["ca_directive"] += bool(v["ca"].get("directive"))
    cols = ["cells", "luna_written", "luna_accepted", "wv_records", "wv_error", "samples", "samples_structure_ok",
            "samples_supports", "samples_both_gates", "cells_with_structure_ok_sample", "source_granite_guided",
            "source_luna", "rounds_used_2", "target_choice_is_key", "ca_directive"]
    L = ["# gen4 W+V stage (results/sft/gen4/new), per relationship", "",
         "Code: `eval.analysis.gen4_wv_stats`. A cell's target is the first Granite sample that passes the structure check "
         "and both Jev gates (supports the key; same argument as Luna's), k = 2 per round, up to 2 rounds; else Luna's "
         "own text (`source_luna`). `ca_*`: Jev case-approach quality on the kept target.", "",
         "| relationship | " + " | ".join(cols) + " | mean p_case_account |", "|---" * (len(cols) + 2) + "|"]
    tot = Counter()
    for arm in sorted(by):
        m = statistics.mean(ca[arm]) if ca[arm] else float("nan")
        L.append(f"| {arm} | " + " | ".join(str(by[arm][k]) for k in cols) + f" | {m:.3f} |")
        tot.update(by[arm])
    allca = [x for v in ca.values() for x in v]
    L.append("| **all** | " + " | ".join(str(tot[k]) for k in cols) + f" | {statistics.mean(allca):.3f} |")
    (OUT / "wv-stats.md").write_text("\n".join(L) + "\n")
    (OUT / "wv-stats.json").write_text(json.dumps({k: dict(v) for k, v in by.items()}, indent=1))
    print("\n".join(L))
    if a.digest:
        rng = random.Random(20261215)
        groups = defaultdict(list)
        for c in cells:
            v = V.get(c["cell"])
            if v:
                groups[(c["arm"], v.get("source"))].append(c["cell"])
        pick = []
        keys = sorted(groups)
        while len(pick) < a.digest and any(groups[k] for k in keys):
            for k in keys:
                if groups[k] and len(pick) < a.digest:
                    pick.append(groups[k].pop(rng.randrange(len(groups[k]))))
        with open(OUT / "wv-digest.jsonl", "w") as f:
            for cid in pick:
                v, w = V[cid], W.get(cid) or {}
                dv, dw = _docs(v.get("target")), _docs(w.get("text"))
                f.write(json.dumps({"cell": cid, "arm": v["arm"], "x1": v["x1"], "x2": v["x2"], "relation": v["relation"],
                                    "key": v["choice"], "source": v.get("source"), "gate": v.get("gate"), "ca": v.get("ca"),
                                    "target_applicability": dv.get("applicability"), "target_reasoning": dv.get("reasoning"),
                                    "target_verdict": dv.get("verdict"), "luna_applicability": dw.get("applicability"),
                                    "luna_reasoning": dw.get("reasoning"), "luna_verdict": dw.get("verdict")},
                                   ensure_ascii=False) + "\n")
        print(f"digest: {len(pick)} -> {OUT / 'wv-digest.jsonl'}")


if __name__ == "__main__":
    main()
