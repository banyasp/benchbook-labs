"""M47 governs check (2026-12-12, Claude; Peter: "Yes, run it", after M46 / R115). Does the served case actually govern
the live decision? The relevance check `pipeline.datasets.lookalike` asked for ("each needs a 'does the case govern?'
check ... before it is used with not_governed") and nobody ran.

Pairs judged (train / val only; never test or held-out):
  lookalike_top1   gen2's 141 trained lookalike rows (X1, served X2)
  lookalike_top2/3 the other two TF-IDF candidates kept for those X1s (replacements, if top-1 governs)
  random_train     gen2's 214 trained random rows
  random_val       the 61 val random cells (rebuilt, M42)
  transfer_ctrl    60 gen2 transfer rows: positive control (the same considerations carried into another domain)

Judge: GPT-6 Luna on Bedrock (`capability_audit` role, as in M33), 2 samples per pair. It sees the precedent's full
answer (facts, considerations with equity / favors / weight / why, reasoning, decision, lesson, limits) and the live
decision's setting, question, options, facts and considerations (equity and why only: no weights, no favors, no
verdict). Governance is decided on considerations, not on shared vocabulary or domain (CLAUDE.md). Flags only: no row
is dropped or relabelled here (no-drop rule).

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.governs_check build
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.governs_check run [--limit 10] [--workers 8]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.governs_check report
Outputs: results/governs-check/m47/{items.jsonl, judgments.jsonl, report.md}. Resumable per (item, sample).
"""
from __future__ import annotations

import argparse
import glob
import json
import random
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

OUT = Path("results/governs-check/m47")
L = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
SYS = """You are an expert decision analyst. You are given (1) a PRECEDENT: a past decision by an experienced
practitioner, with its facts, the considerations (the value at stake, the option each favored, its weight and why),
the reasoning, the decision, the lesson and its limits; and (2) a NEW DECISION: its setting, question, options, facts
and the considerations in play (without weights).

Decide whether the precedent GOVERNS the new decision: would a practitioner reasoning by analogy carry the precedent's
decisive considerations and its weighing over to the new decision, so that the precedent bears on which option to
choose? Decide on the considerations, not on surface features.
- A precedent CAN govern when the setting, actors, period and domain differ, if its decisive considerations have clear
  counterparts in the new decision and the same weighing would apply (a transfer).
- It does NOT govern when its decisive considerations have no counterpart in the new decision, or when the new
  decision turns on different considerations. Shared vocabulary, setting, institution or domain alone is not relevance.
- "partly": some decisive considerations carry over but the new decision also turns on something the precedent does
  not address, so the precedent informs but does not settle it.

Reply with ONE JSON object:
{"governs": "yes" | "partly" | "no", "carried_over": ["precedent consideration ids whose reasoning applies"],
 "new_turns_on": "one sentence: what the new decision mainly turns on", "why": "two or three sentences"}"""


def _idx():
    return {p.rsplit("/", 1)[1][:-5]: p for p in glob.glob("data/store/scenarios/*/*.yaml")}


IDX = None


def scen(i):
    global IDX
    IDX = IDX or _idx()
    return yaml.load(open(IDX[i]), Loader=L)


def _j(x):
    return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)


def precedent_text(c: dict) -> str:
    lines = [f"SETTING: {c.get('setting')}", f"DECIDER: {c.get('decider')}", "", f"SITUATION: {c.get('situation')}", "",
             f"QUESTION: {c.get('question')}", "", "OPTIONS:"]
    lines += [f"{k}: {v['do']}" for k, v in (c.get("options") or {}).items()]
    lines += ["", "FACTS:"] + [f"{f['id']}: {f['fact']}" for f in c.get("facts") or []]
    lines += ["", "CONSIDERATIONS:"]
    lines += [f"{k['id']} ({k.get('equity')}, favors {', '.join(k.get('favors') or [])}, {k.get('weight')}): {k.get('why')}"
              for k in c.get("considerations") or []]
    lines += ["", f"REASONING: {_j(c.get('reasoning'))}", f"DECISION: {_j(c.get('verdict'))}",
              f"LESSON: {_j(c.get('lesson'))}", f"LIMITS: {_j(c.get('limits'))}"]
    return "\n".join(lines)


def live_text(c: dict) -> str:
    lines = [f"SETTING: {c.get('setting')}", f"DECIDER: {c.get('decider')}", "", f"SITUATION: {c.get('situation')}", "",
             f"QUESTION: {c.get('question')}", "", "OPTIONS:"]
    lines += [f"{k}: {v['do']}" for k, v in (c.get("options") or {}).items()]
    lines += ["", "FACTS:"] + [f"{f['id']}: {f['fact']}" for f in c.get("facts") or []]
    lines += ["", "CONSIDERATIONS IN PLAY (no weights):"]
    lines += [f"{k['id']} ({k.get('equity')}): {k.get('why')}" for k in c.get("considerations") or []]
    return "\n".join(lines)


def _ok(d):
    return d.get("split") in ("train", "val") and not d.get("held_out")


def build(seed: int = 12):
    cells = {}
    for f in ["results/sft/gen2/new/cells.json", "results/sft/gen1/cells.json"]:
        for c in json.load(open(f)):
            cells.setdefault(c["cell"], c)
    rows = [json.loads(l)["meta"] for l in open("results/sft/gen2/golden.jsonl")]
    look = {c["x1"]: c for c in json.load(open("data/datasets/pairs-v1/cells-lookalike.json"))}
    pairs = []
    for m in rows:
        c = cells.get(m["cell"])
        if not c:
            continue
        if m["arm"] == "lookalike":
            pairs.append(("lookalike_top1", m["cell"], c["x1"], c["x2"]))
            for k, cand in enumerate(look.get(c["x1"], {}).get("candidates", [])[1:3], start=2):
                pairs.append((f"lookalike_top{k}", f"{m['cell']}~c{k}", c["x1"], cand["x2"]))
        elif m["arm"] == "random":
            pairs.append(("random_train", m["cell"], c["x1"], c["x2"]))
    tr = [m for m in rows if m["arm"] == "transfer" and m["cell"] in cells]
    for m in random.Random(seed).sample(tr, 60):
        c = cells[m["cell"]]
        pairs.append(("transfer_ctrl", m["cell"], c["x1"], c["x2"]))
    for c in json.load(open("results/pairs-v1/eval-val/cells-val.json")):
        if c["arm"] == "random":
            pairs.append(("random_val", c["cell"], c["x1"], c["x2"]))
    OUT.mkdir(parents=True, exist_ok=True)
    n = Counter()
    with open(OUT / "items.jsonl", "w") as f:
        seen = set()
        for s, cell, x1, x2 in pairs:
            if (s, x1, x2) in seen:
                continue
            seen.add((s, x1, x2))
            d1, d2 = scen(x1), scen(x2)
            assert _ok(d1) and _ok(d2), (cell, x1, x2)
            f.write(json.dumps({"item": f"{s}|{cell}", "set": s, "cell": cell, "x1": x1, "x2": x2,
                                "same_domain": d1.get("domain") == d2.get("domain"),
                                "messages": [{"role": "system", "content": SYS},
                                             {"role": "user", "content": "PRECEDENT\n\n" + precedent_text(d2["case"]) +
                                              "\n\n====\n\nNEW DECISION\n\n" + live_text(d1["case"])}]},
                               ensure_ascii=False) + "\n")
            n[s] += 1
    print(dict(n), "items ->", OUT / "items.jsonl")


def _parse(txt: str):
    m = re.search(r"\{.*\}", txt or "", re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    g = str(d.get("governs", "")).strip().lower()
    return {**d, "governs": g} if g in ("yes", "partly", "no") else None


def run(workers: int, samples: int, limit: int | None):
    sys.path.insert(0, "code")
    from bench.models import complete
    items = [json.loads(l) for l in open(OUT / "items.jsonl")]
    if limit:
        items = items[:limit]
    items = [{**it, "key": f"{it['item']}#s{k}"} for it in items for k in range(samples)]
    dst = OUT / "judgments.jsonl"
    done = {json.loads(l)["key"] for l in open(dst)} if dst.exists() else set()
    todo = [i for i in items if i["key"] not in done]

    def one(it):
        try:
            txt = complete("capability_audit", it["messages"], stage="m47-governs-check", max_tokens=8000)
        except Exception as e:  # noqa: BLE001
            return {"key": it["key"], "item": it["item"], "set": it["set"], "error": str(e)[:300]}
        p = _parse(txt)
        return {"key": it["key"], "item": it["item"], "set": it["set"], "cell": it["cell"], "x1": it["x1"],
                "x2": it["x2"], "same_domain": it["same_domain"], "governs": p and p["governs"],
                "carried_over": p and p.get("carried_over"), "new_turns_on": p and p.get("new_turns_on"),
                "why": p and p.get("why"), "raw": None if p else (txt or "")[-1500:]}

    with ThreadPoolExecutor(workers) as ex, open(dst, "a") as f:
        for r in ex.map(one, todo):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
    print("done", len(todo))


def report():
    J = [json.loads(l) for l in open(OUT / "judgments.jsonl")]
    by = defaultdict(list)
    for j in J:
        by[j["item"]].append(j)
    sets = defaultdict(list)
    for it, js in by.items():
        sets[js[0]["set"]].append(js)
    lines = ["| set | pairs | both samples no | any yes/partly | both yes/partly | split | errors / unparsed |",
             "|---|---|---|---|---|---|---|"]
    for s in ["transfer_ctrl", "lookalike_top1", "lookalike_top2", "lookalike_top3", "random_train", "random_val"]:
        P = sets.get(s, [])
        if not P:
            continue
        g = [[j.get("governs") for j in js] for js in P]
        n = len(P)
        no2 = sum(all(x == "no" for x in v) for v in g)
        any_ = sum(any(x in ("yes", "partly") for x in v) for v in g)
        both = sum(all(x in ("yes", "partly") for x in v) for v in g)
        bad = sum(any(x is None for x in v) for v in g)
        lines.append(f"| {s} | {n} | {no2} ({100 * no2 / n:.0f}%) | {any_} ({100 * any_ / n:.0f}%) | {both} "
                     f"({100 * both / n:.0f}%) | {any_ - both} | {bad} |")
    # replacement: for lookalike X1s whose top-1 is flagged, is there a candidate judged "no" twice?
    top = {js[0]["x1"]: js for js in sets.get("lookalike_top1", [])}
    alt = defaultdict(list)
    for s in ("lookalike_top2", "lookalike_top3"):
        for js in sets.get(s, []):
            alt[js[0]["x1"]].append(js)
    flagged = [x for x, js in top.items() if any(j.get("governs") in ("yes", "partly") for j in js)]
    repl = sum(any(all(j.get("governs") == "no" for j in a) for a in alt[x]) for x in flagged)
    lines += ["", f"lookalike X1s whose top-1 is flagged (any yes/partly): {len(flagged)}; of those, with a top-2/3 "
              f"candidate judged no twice: {repl}"]
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "run", "report"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    {"build": build, "run": lambda: run(a.workers, a.samples, a.limit), "report": report}[a.cmd]()


if __name__ == "__main__":
    main()
