"""No-case SFT rows from existing random-arm targets (2026-12-08, Claude; gen2 proposal, docs/GEN2-MIX-PROPOSAL-2026-12-08.md).

The random arm's reasoning and verdict were written by base Granite on the NO-CASE prompt (T(X1) + E, the -noref
format), guided by the writer's notes and prefilled with X1's fixed F and K documents (targets.guided_nocase; gold
choice; Jev-gated). So a no-case row needs no new generation:

    prompt      = the no-case student prompt for X1 (exactly the one guided_nocase continued; no notes)
    completion  = fixed F + K documents, then Granite's reasoning (no `case` key) and verdict (no relation / via)

Rows are written in both record formats (sft.jsonl-style and the trainer's golden format), arm "nocase". Nothing is
generated and nothing in the source run changes. A check confirms the F and K documents equal those in the source
row's own completion and that the completion parses as a valid no-case reply with the gold choice.

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.nocase_rows --run results/sft/gen1 [--out results/sft/gen1/nocase]
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import yaml


def _no_llm(*_a, **_k):
    raise RuntimeError("nocase_rows makes no LLM calls: the source row's stored aligner output is missing")


def build(run: Path, out: Path) -> dict:
    from bench.schema import parse_reply
    from eval.allpairs import none_pair
    from pipeline.sft import targets as T
    from pipeline.store import Store
    store = Store()
    cells = {c["cell"]: c for c in json.load(open(run / "cells.json"))}
    W = {r["cell"]: r for r in map(json.loads, open(run / "write.jsonl"))}
    rows, rejects, seen = [], [], set()
    for line in open(run / "sft.jsonl"):
        r = json.loads(line)
        if r["arm"] != "random" or r["x1"] in seen:
            continue
        cid = r["cell"]
        try:
            p = T.prepare(store, cells[cid], call=_no_llm, aligned=(W.get(cid) or {}).get("aligner"))
            ep = T.student_episode(none_pair(store, r["x1"], p.built.pair.equities), store, settings=p.settings)
            docs = list(yaml.safe_load_all(r["completion"]))
            byk = {d["kind"]: d for d in docs if isinstance(d, dict)}
            fixed = T.fixed_docs(p.g)
            same_fk = all(byk.get(k) == v for k, v in fixed.items())
            rs = {k: v for k, v in byk["reasoning"].items() if k not in ("case", "case_approach")}
            vd = {k: v for k, v in byk["verdict"].items() if k not in ("relation", "via", "flip_conditions")}
            completion = T.emit([fixed["fact_enumeration"], fixed["consideration_enumeration"], rs, vd])
            parsed = parse_reply(completion, noref=True)
            choice = (parsed.steps.get("verdict") or {}).get("choice")
            ok = same_fk and choice == r["gold_choice"] and not {"fact_enumeration", "consideration_enumeration",
                                                                    "reasoning", "verdict"} & set(parsed.errors or {})
            if not ok:
                rejects.append({"cell": cid, "x1": r["x1"], "same_fk": same_fk, "choice": choice, "gold": r["gold_choice"],
                                "errors": {k: str(v)[:200] for k, v in (parsed.errors or {}).items()}})
                continue
        except Exception as e:                                             # noqa: BLE001
            rejects.append({"cell": cid, "x1": r["x1"], "error": f"{type(e).__name__}: {e}"[:300]})
            continue
        seen.add(r["x1"])
        prompt = ep.generation_prompt
        row = {"id": f"sft-nocase-{r['x1']}", "cell": None, "source_cell": cid, "arm": "nocase", "x1": r["x1"], "x2": None,
               "chain": None, "relation": None, "gold_choice": r["gold_choice"], "target_choice": r.get("target_choice"),
               "source": f"from_random:{r['source']}", "gate": r.get("gate"), "format": "v4-noref", "mode": "B",
               "policy": r["policy"], "prompt": prompt, "completion": completion,
               "messages": [*ep.messages, {"role": "assistant", "content": ep.opener + completion}], "tools": ep.tools}
        row["sha256"] = hashlib.sha256((prompt + "\x00" + completion).encode()).hexdigest()
        rows.append(row)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "sft.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(out / "golden.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "prompt_text": r["prompt"], "completion": r["completion"], "prefill": "",
                                "meta": {"mode": "B", "format": r["format"], "arm": "nocase", "source": r["source"],
                                         "cell": r["source_cell"], "sha256": r["sha256"]}}, ensure_ascii=False) + "\n")
    rep = {"rows": len(rows), "rejects": len(rejects), "source": str(run)}
    (out / "report.json").write_text(json.dumps({**rep, "reject_detail": rejects}, indent=1))
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", default="results/sft/gen1")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    run = Path(a.run)
    print(json.dumps(build(run, Path(a.out) if a.out else run / "nocase"), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
