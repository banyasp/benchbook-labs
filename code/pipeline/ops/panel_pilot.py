"""M33 (2026-12-07, Claude; Peter: build the distinguished partition, "including the answers -- that's probably the
hardest part"). How accurate can model-made gold be, measured where the gold is KNOWN?

Item sets (train + val anchors only; never test / held-out):
  S1  anchors     blind solve of a source anchor X1 (facts, question, options)        gold: source-endorsed verdict
  S2  flips       blind solve of the flipped scenario X2 = flip(X1)                  gold: by construction (Phi's then)
  S3  cond-flips  practitioner-conditioned solve: X1's full answer (considerations, reasoning, verdict, lesson,
                  limits) WITHOUT its flip conditions, then X2's facts; "what would this practitioner choose here?"
                  gold: by construction. The closest known-gold analogue of labelling a `distinguished` case.
  S3c cond-noflip same conditioned solve on noflip edits (a would_not_change item realized)   gold: X1's choice.
                  Measures how often the conditioned labeller "distinguishes" when it should not.

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.panel_pilot build --n 150
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.panel_pilot run --solver luna            # Bedrock role
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.panel_pilot run --solver qwen3.5-9b --base-url http://localhost:8000/v1
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.panel_pilot report
Outputs: results/panel-pilot/m33/{items.jsonl, solves-<solver>.jsonl, report.md}. Resumable per (item, solver).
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

OUT = Path("results/panel-pilot/m33")
BLIND_SYS = (Path("code/pipeline/perturb/prompts/solve_independent.md")).read_text()
COND_SYS = """You are an expert decision analyst. You are given (1) a precedent: a past decision by an experienced
practitioner, with the facts, the considerations, how they were weighed, the decision, the lesson and its limits; and
(2) a new situation of the same kind, with its own facts and options. Decide which option THIS practitioner would
choose in the new situation, applying their reasoning and priorities to the new facts. The new situation may differ
from the precedent in ways that matter or in ways that do not; judge which. Do not assume the answer is the same as
the precedent's.

Reply with ONE JSON object:
{"choice": "O2", "differences": "one or two sentences: the differences between the situations that matter, if any",
 "changes_outcome": true, "reasoning": "a short paragraph"}
Use only the option ids of the NEW situation."""


def _idx():
    return {p.rsplit("/", 1)[1][:-5]: p for p in glob.glob("data/store/scenarios/*/*.yaml")}


def _case_text(c: dict, with_answer: bool) -> str:
    lines = [f"SETTING: {c.get('setting')}", f"DECIDER: {c.get('decider')}",
             f"AGENT: {c.get('agent')} (role: {c.get('agent_role')})", "", f"SITUATION: {c.get('situation')}", "",
             f"QUESTION: {c.get('question')}", "", "OPTIONS:"]
    lines += [f"{k}: {v['do']}" for k, v in (c.get("options") or {}).items()]
    lines += ["", "FACTS:"] + [f"{f['id']} [{f.get('kind')}, {f.get('status')}]: {f['fact']}" for f in c.get("facts") or []]
    if with_answer:
        lines += ["", "CONSIDERATIONS:"]
        lines += [f"{k['id']} ({k.get('equity')}, favors {', '.join(k.get('favors') or [])}, {k.get('weight')}): {k.get('why')}"
                  for k in c.get("considerations") or []]
        lines += ["", f"REASONING: {json.dumps(c.get('reasoning'), ensure_ascii=False) if not isinstance(c.get('reasoning'), str) else c.get('reasoning')}",
                  f"DECISION: {json.dumps(c.get('verdict'), ensure_ascii=False) if not isinstance(c.get('verdict'), str) else c.get('verdict')}",
                  f"LESSON: {c.get('lesson')}", f"LIMITS: {c.get('limits')}"]
    return "\n".join(lines)


def build(n: int, seed: int = 7):
    idx = _idx()
    cache = {}

    def sc(i):
        if i not in cache:
            cache[i] = yaml.safe_load(open(idx[i]))
        return cache[i]

    cells = json.load(open("data/datasets/pairs-v1/cells-full.json"))
    ok = lambda c: c["x1"] in idx and c["x2"] in idx and sc(c["x1"]).get("split") in ("train", "val") \
        and not sc(c["x1"]).get("held_out")
    rng = random.Random(seed)
    by_arm = defaultdict(list)
    for c in cells:
        if c["arm"] in ("self", "same_domain_flip", "noflip") and ok(c):
            by_arm[c["arm"]].append(c)
    items = []
    for c in rng.sample(by_arm["self"], min(n, len(by_arm["self"]))):
        X1 = sc(c["x1"])["case"]
        items.append({"item": f"S1|{c['cell']}", "set": "S1", "gold": c["x1_gold"], "options": list(X1["options"]),
                      "messages": [{"role": "system", "content": BLIND_SYS},
                                   {"role": "user", "content": _case_text(X1, False)}]})
    flips = rng.sample(by_arm["same_domain_flip"], min(n, len(by_arm["same_domain_flip"])))
    for c in flips:
        X2 = sc(c["x2"])["case"]
        items.append({"item": f"S2|{c['cell']}", "set": "S2", "gold": c["x2_gold"], "options": list(X2["options"]),
                      "messages": [{"role": "system", "content": BLIND_SYS},
                                   {"role": "user", "content": _case_text(X2, False)}]})
    for c, s in [(c, "S3") for c in flips] + [(c, "S3c") for c in rng.sample(by_arm["noflip"], min(n, len(by_arm["noflip"])))]:
        X1, X2 = sc(c["x1"])["case"], sc(c["x2"])["case"]
        user = ("PRECEDENT (the practitioner's past decision):\n" + _case_text(X1, True)
                + "\n\n=====\nNEW SITUATION:\n" + _case_text(X2, False))
        items.append({"item": f"{s}|{c['cell']}", "set": s, "gold": c["x2_gold"], "options": list(X2["options"]),
                      "precedent_choice": c["x1_gold"],
                      "messages": [{"role": "system", "content": COND_SYS}, {"role": "user", "content": user}]})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "items.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(Counter(i["set"] for i in items))


def build_p0():
    """Review 26 P0 (confound check): the 45 add_fact pilot jobs, each labelled on T (with the new fact) and on T' (T
    with the new fact removed), by the blind and the practitioner-conditioned solver. add_fact's option map is the
    identity on ids, so C's choice is directly comparable. Writes items-p0.jsonl."""
    idx = _idx()
    items = []
    for p in sorted(glob.glob("data/store/partials/*.yaml")):
        d = yaml.safe_load(open(p))
        if d.get("intent") != "add_fact":
            continue
        Cs = yaml.safe_load(open(idx[d["case_scenario"]]))
        if Cs.get("split") not in ("train", "val") or Cs.get("held_out"):
            continue                                   # test / held-out stays untouched
        C = Cs["case"]
        T = yaml.safe_load(open(idx[d["trace_scenario"]]))["case"]
        cids = {f["id"] for f in C.get("facts") or []}
        new = [f["id"] for f in T.get("facts") or [] if f["id"] not in cids]
        Tp = {**T, "facts": [f for f in T["facts"] if f["id"] not in new]}
        cchoice = (C.get("verdict") or {}).get("choice") if isinstance(C.get("verdict"), dict) else None
        job = Path(p).stem
        meta = {"job": job, "relation_v1": d.get("relation"), "c_choice": cchoice, "new_facts": new,
                "options": list(T["options"])}
        for tag, scen in (("T", T), ("Tp", Tp)):
            items.append({"item": f"P0blind|{tag}|{job}", "set": f"P0blind-{tag}", "gold": cchoice, **meta,
                          "messages": [{"role": "system", "content": BLIND_SYS}, {"role": "user", "content": _case_text(scen, False)}]})
            user = ("PRECEDENT (the practitioner's past decision):\n" + _case_text(C, True)
                    + "\n\n=====\nNEW SITUATION:\n" + _case_text(scen, False))
            items.append({"item": f"P0cond|{tag}|{job}", "set": f"P0cond-{tag}", "gold": cchoice, **meta,
                          "messages": [{"role": "system", "content": COND_SYS}, {"role": "user", "content": user}]})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "items-p0.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(Counter(i["set"] for i in items))


def _parse(txt: str, options: list[str]) -> str | None:
    m = re.findall(r'"choice"\s*:\s*"([^"]+)"', txt or "")
    if m:
        ch = m[-1].strip()
        return ch if ch in options else None
    return None


def run(solver: str, base_url: str | None, workers: int, items_file: str = "items.jsonl", samples: int = 1):
    items = [json.loads(l) for l in open(OUT / items_file)]
    if samples > 1:
        items = [{**it, "item": f"{it['item']}#s{k}"} for it in items for k in range(samples)]
    tag = "" if items_file == "items.jsonl" else "-" + items_file.split(".")[0].replace("items-", "")
    dst = OUT / f"solves{tag}-{solver}.jsonl"
    done = {json.loads(l)["item"] for l in open(dst)} if dst.exists() else set()
    todo = [i for i in items if i["item"] not in done]
    if base_url:
        from openai import OpenAI
        cli = OpenAI(base_url=base_url, api_key="x")

        def call(msgs):
            r = cli.chat.completions.create(model=solver, messages=msgs, max_tokens=12000, temperature=0.6)
            return r.choices[0].message.content or ""
    else:
        sys.path.insert(0, "code")
        from bench.models import complete

        def call(msgs):
            return complete("capability_audit", msgs, stage="m33-panel-pilot", max_tokens=8000)

    def one(it):
        try:
            txt = call(it["messages"])
        except Exception as e:  # noqa: BLE001
            return {"item": it["item"], "set": it["set"], "error": str(e)[:300]}
        ch = _parse(txt, it["options"])
        return {"item": it["item"], "set": it["set"], "gold": it["gold"], "choice": ch, "correct": ch == it["gold"],
                "raw": txt[-1500:]}

    with ThreadPoolExecutor(workers) as ex, open(dst, "a") as f:
        for r in ex.map(one, todo):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
    print(solver, "done", len(todo))


def report():
    items = {json.loads(l)["item"]: json.loads(l) for l in open(OUT / "items.jsonl")}
    S = {}
    for p in sorted(OUT.glob("solves-*.jsonl")):
        if p.stem.startswith(("solves-p0", "solves-p1b")):   # other item sets have their own reports
            continue
        name = p.stem[len("solves-"):]
        S[name] = {r["item"]: r for r in map(json.loads, open(p)) if "error" not in r}
    sets = ["S1", "S2", "S3", "S3c"]
    lines = ["## Per solver: accuracy vs known gold (parse failures count wrong)", "",
             "| solver | " + " | ".join(sets) + " |", "|---|" + "---|" * len(sets)]
    for name, R in S.items():
        row = []
        for s in sets:
            X = [r for r in R.values() if r["set"] == s]
            row.append(f"{100 * sum(r['correct'] for r in X) / len(X):.1f} (n={len(X)})" if X else "—")
        lines.append(f"| {name} | " + " | ".join(row) + " |")
    # panel: agreement thresholds
    lines += ["", "## Panel: precision and coverage at agreement thresholds", "",
              "| set | rule | coverage | precision |", "|---|---|---|---|"]
    names = list(S)
    for s in sets:
        ids = [i for i, it in items.items() if it["set"] == s and all(i in S[n] for n in names)]
        if not ids or len(names) < 2:
            continue
        for k in range(len(names), (len(names) // 2), -1):
            cov = prec = 0
            for i in ids:
                votes = Counter(S[n][i]["choice"] for n in names if S[n][i]["choice"])
                if votes and votes.most_common(1)[0][1] >= k:
                    cov += 1
                    prec += votes.most_common(1)[0][0] == items[i]["gold"]
            lines.append(f"| {s} | ≥{k}/{len(names)} agree | {100 * cov / len(ids):.1f}% | {100 * prec / cov:.1f}% |" if cov else
                         f"| {s} | ≥{k}/{len(names)} agree | 0% | — |")
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["build", "build_p0", "run", "report"])
    ap.add_argument("--items", default="items.jsonl")
    ap.add_argument("--samples", type=int, default=1)
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--solver", default="luna")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    if a.step == "build":
        build(a.n)
    elif a.step == "build_p0":
        build_p0()
    elif a.step == "run":
        run(a.solver, a.base_url, a.workers, a.items, a.samples)
    else:
        report()
