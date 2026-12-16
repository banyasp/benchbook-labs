"""On-policy not_governed rows for another base policy (Claude subagent, 2026-12-16; Olmo 3 7B Instruct onboarding,
docs/proposals/policy-models-v1.md §6 step 4). The model-independent form of pipeline.sft.gen3_qwen (not edited).

The not_governed rows' reasoning and verdict are the BASE policy's own no-case verdict on the same X1 (CLAUDE.md
2026-12-12: on-policy target; for Olmo the base policy is Olmo). Every other row is the source generation's row as is.

    prep      for every random / lookalike row of --src, copy its gen3-ng cell and accepted Luna write into --run
              (cells.json, write.jsonl), so `pipeline.sft.gen3_ng wv --run <run> --model <served name> --tokenizer <hf id>`
              makes the new policy's targets for exactly those cells (gen3-ng is read only; nothing there changes).
    assemble  --src rows with each not_governed row's completion replaced by the new policy's accepted wv target
              (dropped, and listed, if it has none). Guard: the target's documents before `kind: reasoning` (Luna's
              F..applicability) must equal the source row's, else the row is dropped and listed. Writes sft.jsonl
              (Granite-rendered prompts, as the source); then run training.retemplate --tokenizer <hf id>.

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.onpolicy_swap prep --src results/sft/gen5 --run results/sft/gen5-ng-olmo3
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen3_ng wv --run results/sft/gen5-ng-olmo3 --model olmo-3-7b-instruct \
        --tokenizer allenai/Olmo-3-7B-Instruct --workers 8
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.onpolicy_swap assemble --src results/sft/gen5 \
        --wv results/sft/gen5-ng-olmo3/wv.jsonl --out results/sft/gen5-olmo3 --tag olmo3
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
NG_ARMS = ("random", "lookalike")
GEN3NG = ROOT / "results/sft/gen3-ng"
_REASONING = re.compile(r"^kind:[ \t]*reasoning\b", re.M)


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def head_docs(text: str) -> str:
    """The completion before its reasoning document (F..applicability), trailing separator and spaces removed."""
    m = _REASONING.search(text or "")
    h = text[:m.start()] if m else text
    return re.sub(r"(\s*---\s*)+$", "", h.rstrip())


def prep(src: Path, run: Path, gen3ng: Path = GEN3NG) -> dict:
    rows = [r for r in _jl(src / "sft.jsonl") if r["arm"] in NG_ARMS]
    want = {r["cell"] for r in rows}
    cells = [c for c in json.load(open(gen3ng / "cells.json")) if c["cell"] in want]
    writes = [w for w in _jl(gen3ng / "write.jsonl") if w["cell"] in want and w.get("accepted")]
    missing = sorted(want - {c["cell"] for c in cells})
    no_write = sorted(want - {w["cell"] for w in writes})
    run.mkdir(parents=True, exist_ok=True)
    for f in ("cells.json", "write.jsonl"):
        if (run / f).exists():
            raise SystemExit(f"{run / f} exists; refusing to overwrite")
    (run / "cells.json").write_text(json.dumps(cells, indent=1, ensure_ascii=False))
    with open(run / "write.jsonl", "w") as f:
        for w in writes:
            f.write(json.dumps(w, ensure_ascii=False) + "\n")
    rep = {"src": str(src), "gen3ng": str(gen3ng), "not_governed_rows": len(rows), "cells": len(cells),
           "writes": len(writes), "missing_cells": missing, "missing_writes": no_write}
    (run / "prep.json").write_text(json.dumps(rep, indent=1))
    return rep


def assemble(src: Path, wv: Path, out: Path, tag: str) -> dict:
    V = {r["cell"]: r for r in _jl(wv) if r.get("target")}
    rows, dropped, mismatch = [], [], []
    for r in _jl(src / "sft.jsonl"):
        if r["arm"] in NG_ARMS:
            v = V.get(r["cell"])
            if v is None:
                dropped.append(r["id"])
                continue
            if head_docs(v["target"]) != head_docs(r["completion"]):
                mismatch.append(r["id"])
                continue
            r = dict(r, completion=v["target"], target_choice=v["target_choice"], source=f"onpolicy_nocase_{tag}",
                     policy=v["policy"])
            r["messages"] = [*r["messages"][:-1], {"role": "assistant", "content": v["target"]}]
        rows.append(r)
    if (out / "sft.jsonl").exists():
        raise SystemExit(f"{out / 'sft.jsonl'} exists; refusing to overwrite")
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "sft.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    ng = [r for r in rows if r["arm"] in NG_ARMS]
    rep = {"src": str(src), "wv": str(wv), "rows": len(rows), "not_governed_kept": len(ng),
           "dropped_no_target": dropped, "dropped_head_mismatch": mismatch,
           "target_equals_key": sum(str(r.get("target_choice")) == str(r.get("gold_choice")) for r in ng),
           "arms": dict(Counter(r["arm"] for r in rows))}
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["prep", "assemble"])
    ap.add_argument("--src", required=True, help="source generation folder with sft.jsonl (e.g. results/sft/gen5)")
    ap.add_argument("--run", help="prep: the new policy's wv folder (e.g. results/sft/gen5-ng-olmo3)")
    ap.add_argument("--gen3ng", default=str(GEN3NG.relative_to(ROOT)))
    ap.add_argument("--wv", help="assemble: the new policy's wv.jsonl")
    ap.add_argument("--out", help="assemble: output folder")
    ap.add_argument("--tag", default="policy", help="assemble: source tag suffix, e.g. olmo3")
    a = ap.parse_args(argv)
    if a.cmd == "prep":
        rep = prep(ROOT / a.src, ROOT / a.run, ROOT / a.gen3ng)
    else:
        rep = assemble(ROOT / a.src, ROOT / a.wv, ROOT / a.out, a.tag)
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in rep.items()}, indent=1))


if __name__ == "__main__":
    main()
