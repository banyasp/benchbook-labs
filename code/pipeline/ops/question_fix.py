"""question_fix (O37, 2026-12-07, Claude; Peter: "please fix that data bug").

The same-domain flip operator realizes a would_change condition in the served case's situation and facts but keeps the
anchor's question verbatim (1,006 / 1,006). When the question names the condition that flipped ("... for the
birthday?" in a case about a wedding gift), the case contradicts itself and its question leaks the live state.

    detect   for every X2 of a same_domain_flip cell (deduplicated), GPT-6 Luna (role capability_audit) checks whether
             the question presupposes anything the case's situation/facts contradict, and if so proposes a minimal
             rewrite keeping the same decision, decider and option set.
    apply    writes the rewritten question into the X2 scenario YAML via pipeline.store.write_yaml (which keeps a
             timestamped copy in versions/) and appends a provenance step. Only splits named with --splits.

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.question_fix detect [--limit N]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.question_fix apply --splits train,val
Output: data/datasets/pairs-v1/question-fix-v1.jsonl (not in git).
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

OUT = Path("data/datasets/pairs-v1/question-fix-v1.jsonl")
PROMPT = """You check one decision case for an internal inconsistency. The case's QUESTION was copied from an earlier
version of the case, before some facts were changed. Decide whether the QUESTION presupposes any circumstance that the
SITUATION or FACTS below contradict (for example, it names an event, occasion, actor, amount or status that the facts
now describe differently).

SITUATION:
{situation}

FACTS:
{facts}

OPTIONS:
{options}

QUESTION:
{question}

Return ONLY a JSON object:
{{"consistent": true or false,
  "conflict": "one short sentence naming what in the question contradicts the situation/facts, or empty",
  "question": "if inconsistent: the question minimally rewritten so it matches the situation and facts, asking the same
decision of the same decider over the same options; if consistent: empty"}}"""


def _idx():
    return {p.rsplit("/", 1)[1][:-5]: p for p in glob.glob("data/store/scenarios/*/*.yaml")}


def detect(limit: int | None, workers: int):
    import sys
    sys.path.insert(0, "code")
    from bench.models import complete
    idx = _idx()
    cells = [c for c in json.load(open("data/datasets/pairs-v1/cells-full.json")) if c["arm"] == "same_domain_flip"]
    x2s = sorted({c["x2"] for c in cells if c["x2"] in idx})
    done = {json.loads(l)["x2"] for l in open(OUT)} if OUT.exists() else set()
    todo = [x for x in x2s if x not in done][:limit]
    print(len(x2s), "flip cases;", len(todo), "to check")

    def one(x2):
        d = yaml.safe_load(open(idx[x2]))
        c = d["case"]
        msg = PROMPT.format(situation=c.get("situation"),
                            facts="\n".join(f"- {f['fact']}" for f in c.get("facts") or []),
                            options="\n".join(f"- {v['do']}" for v in (c.get("options") or {}).values()),
                            question=c.get("question"))
        try:
            txt = complete("capability_audit", [{"role": "user", "content": msg}], stage="o37-question-fix")
            j = json.loads(re.search(r"\{[\s\S]*\}", txt).group(0))
        except Exception as e:  # noqa: BLE001
            j = {"error": str(e)[:300]}
        return {"x2": x2, "split": d.get("split"), "held_out": bool(d.get("held_out")), "old": c.get("question"), **j}

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(workers) as ex, open(OUT, "a") as f:
        for r in ex.map(one, todo):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()


def apply(splits: list[str], dry: bool):
    from pipeline.store import write_yaml
    idx = _idx()
    rows = [json.loads(l) for l in open(OUT)]
    vf = OUT.with_suffix(".verify.json")      # second Luna check of each proposed question; apply only verified ones
    verified = json.load(open(vf)) if vf.exists() else {}
    n = 0
    for r in rows:
        if r.get("error") or r.get("consistent", True) or not (r.get("question") or "").strip():
            continue
        if r["split"] not in splits or r["held_out"]:
            continue
        if verified.get(r["x2"]) is not True:
            print("not verified, left for review:", r["x2"])
            continue
        p = Path(idx[r["x2"]])
        d = yaml.safe_load(open(p))
        if d["case"].get("question") != r["old"]:
            print("skip (question changed since detection):", r["x2"])
            continue
        d["case"]["question"] = r["question"].strip()
        prov = d.setdefault("provenance", {}).setdefault("steps", [])
        prov.append({"id": "question_fix.v1", "operator": "question_fix", "model": "bedrock/us.openai.gpt-6-luna",
                     "notes": f"O37: question contradicted the flipped facts ({r.get('conflict','')}); old: {r['old']}",
                     "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        if not dry:
            write_yaml(p, d)
        n += 1
    print(("would apply" if dry else "applied"), n, "fixes in splits", splits)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["detect", "apply", "summary"])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--splits", default="train,val")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.step == "detect":
        detect(a.limit, a.workers)
    elif a.step == "apply":
        apply(a.splits.split(","), a.dry)
    else:
        from collections import Counter
        rows = [json.loads(l) for l in open(OUT)]
        print(Counter((r.get("split"), "error" if r.get("error") else r.get("consistent")) for r in rows))
