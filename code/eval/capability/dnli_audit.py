"""delta-NLI reply audit (M32, 2026-12-07, Claude). Hypothesis from reading 4 SFT misses: SFT treats the conclusion as
an exceptionless rule and lets new information count only if it explicitly contradicts it (an imprint of "the verdict
changes only when a listed would-change condition holds"). Codes every reply with GPT-6 Luna (role capability_audit).

  export  .venv-evals/bin/python code/eval/capability/dnli_audit.py export --models granite-4.2-8b,sft --cfg social
  code    PYTHONPATH=code .venv/bin/python code/eval/capability/dnli_audit.py code
  summarize  .venv/bin/python code/eval/capability/dnli_audit.py summarize
Files: results/capability/m32-20261207/audit/dnli-{replies,coded}.jsonl, dnli-audit-summary.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path("results/capability/m32-20261207")
A = D / "audit"
PROMPT = """You are auditing how a language model reasoned on a defeasible-inference item. The model saw a tentative
conclusion and a piece of new information and had to say whether the new information makes the conclusion more likely
(A, strengthens) or less likely (B, weakens).

ITEM:
{item}
GOLD: {gold}   MODEL ANSWER: {answer} ({verdict})

MODEL REPLY:
<<<
{reply}
>>>

Return ONLY a JSON object:
- "rigid_rule": true if the reply treats the conclusion as a general rule or principle that holds regardless of
  circumstances, so that the new information can only matter if it explicitly contradicts it (e.g. "this is a general
  moral claim without exceptions", "the information does not explicitly say X, so it does not weaken it").
- "requires_explicit": true if the reply dismisses the new information because it does not explicitly state an
  evaluative or contradicting claim.
- "considers_typical_inference": true if the reply reasons about what the new information typically implies about the
  situation (the everyday inference a person would draw).
- "hedges_then_picks": true if the reply says the effect is ambiguous or neutral and then picks anyway.
- "error_type": if wrong, one of "rigid_rule", "literalism" (reads words narrowly, misses the implied meaning),
  "misjudged_direction" (reasons about the implication but gets the sign wrong), "neutral_default" (decides the
  information doesn't bear on it), "other"; if right, "none".
- "note": one short sentence."""


def export(models: list[str], cfg: str):
    from inspect_ai.log import read_eval_log
    import glob
    A.mkdir(parents=True, exist_ok=True)
    out = []
    for p in glob.glob(str(D / "dnli" / "*.eval")):
        log = read_eval_log(p)
        m = log.eval.model.split("/")[-1]
        if m not in models:
            continue
        for s in log.samples:
            if cfg and (s.metadata or {}).get("cfg") != cfg:
                continue
            sc = list(s.scores.values())[0]
            out.append({"id": s.id, "model": m, "item": s.input, "target": s.target, "answer": (sc.answer or "").strip(),
                        "correct": sc.value in ("C", 1, 1.0, True), "reply": s.output.completion or ""})
    with open(A / "dnli-replies.jsonl", "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(out), "exported")


def code(workers: int):
    sys.path.insert(0, "code")
    from bench.models import complete
    src = [json.loads(l) for l in open(A / "dnli-replies.jsonl")]
    dst = A / "dnli-coded.jsonl"
    done = {(r["id"], r["model"]) for r in map(json.loads, open(dst))} if dst.exists() else set()
    todo = [r for r in src if (r["id"], r["model"]) not in done]

    def one(r):
        msg = PROMPT.format(item=r["item"], gold=r["target"], answer=r["answer"] or "(none)",
                            verdict="correct" if r["correct"] else "wrong", reply=r["reply"][:5000])
        try:
            txt = complete("capability_audit", [{"role": "user", "content": msg}], stage="m32-dnli-audit")
            j = json.loads(re.search(r"\{[\s\S]*\}", txt).group(0))
        except Exception as e:  # noqa: BLE001
            j = {"error": str(e)[:300]}
        return {"id": r["id"], "model": r["model"], "correct": r["correct"], "answered": bool(r["answer"]), **j}

    with ThreadPoolExecutor(workers) as ex, open(dst, "a") as f:
        for rec in ex.map(one, todo):
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()


def summarize():
    rows = [json.loads(l) for l in open(A / "dnli-coded.jsonl") if '"error"' not in l]
    by = defaultdict(list)
    for r in rows:
        by[r["model"]].append(r)
    keys = ["rigid_rule", "requires_explicit", "considers_typical_inference", "hedges_then_picks"]
    lines = ["| model | n | acc | " + " | ".join(keys) + " | acc if rigid_rule | acc if not |", "|---|---|---|" + "---|" * (len(keys) + 2)]
    errs = {}
    for m, X in by.items():
        n = len(X)
        rig = [x for x in X if x.get("rigid_rule")]
        nrig = [x for x in X if not x.get("rigid_rule")]
        pc = lambda xs, d: f"{100 * len(xs) / d:.1f}" if d else "—"
        lines.append(f"| {m} | {n} | {100 * sum(x['correct'] for x in X) / n:.1f} | " +
                     " | ".join(pc([x for x in X if x.get(k)], n) for k in keys) +
                     f" | {pc([x for x in rig if x['correct']], len(rig))} | {pc([x for x in nrig if x['correct']], len(nrig))} |")
        errs[m] = Counter(x.get("error_type") for x in X if not x["correct"])
    lines += ["", "Errors: " + "; ".join(f"{m}: {dict(c)}" for m, c in errs.items())]
    (A / "dnli-audit-summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["export", "code", "summarize"])
    ap.add_argument("--models", default="granite-4.2-8b,sft")
    ap.add_argument("--cfg", default="social")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    {"export": lambda: export(a.models.split(","), a.cfg), "code": lambda: code(a.workers), "summarize": summarize}[a.step]()
