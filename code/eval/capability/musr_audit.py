"""MuSR reply audit (M29, 2026-12-07, Claude; Peter: "audit what the model is generating on that benchmark").

Two steps (two venvs: the Inspect logs need .venv-evals; the Luna call goes through bench.models in .venv):

  export  .venv-evals/bin/python code/eval/capability/musr_audit.py export --bench musr --models granite-4.2-8b,sft,...
          -> results/capability/m29-20261206/audit/<bench>-replies.jsonl (id, model, story, question, choices, target,
             answer, correct, reply)
  code    PYTHONPATH=code .venv/bin/python code/eval/capability/musr_audit.py code --bench musr
          -> .../audit/<bench>-coded.jsonl; one Luna call per reply (role capability_audit), resumable

The judge sees the story, the choices, the gold answer and the reply. For murder mysteries it records, per suspect,
whether the reply explicitly assesses means, motive and opportunity; whether the reasoning supports the reply's own
answer; and an error type. LLM involvement: judge (GPT-6 Luna on Bedrock). Benchmark text is not natsec.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path("results/capability/m29-20261206")
A = D / "audit"

PROMPT = """You are auditing how a language model reasoned on a murder-mystery benchmark (MuSR). In these stories the
murderer is the suspect who has all three of means, motive and opportunity; the other suspect is a red herring who
usually has two of the three and is made to look suspicious.

STORY AND QUESTION:
<<<
{story}
>>>
CHOICES: {choices}
GOLD ANSWER: {gold}

MODEL REPLY (its final answer was {answer}, which is {verdict}):
<<<
{reply}
>>>

Return ONLY a JSON object with these keys:
- "reasoning_present": true if the reply gives any reasons before its answer, false if it only states an answer.
- "assessed": for each suspect name in CHOICES, an object {{"means": bool, "motive": bool, "opportunity": bool}}: true
  when the reply explicitly considers that element for that suspect (whether it finds it present or absent).
- "checks_all_three_for_chosen": true if the reply explicitly weighs means, motive AND opportunity for the suspect it chose.
- "addresses_alibi_or_absence": true if the reply considers whether some suspect lacked opportunity / had an alibi.
- "supports_own_answer": true if the reasoning in the reply supports the answer it gave (false if it argues for one
  suspect and answers the other, or its stated evidence points the other way).
- "error_type": if the answer is wrong, exactly one of
  "salient_cue" (picked the suspect with the most vivid/suspicious detail, e.g. owns the weapon or a dramatic motive,
  without establishing all three elements), "missed_opportunity" (overlooked that the chosen suspect lacked
  opportunity or the other had it), "misread_fact" (states something the story contradicts), "contradiction"
  (reasoning and answer disagree), "no_reasoning" (bare answer), "other"; if the answer is right, "none".
- "note": one short sentence on the decisive step of the reply's reasoning."""


def export(bench: str, models: list[str]):
    from inspect_ai.log import read_eval_log
    import glob
    A.mkdir(parents=True, exist_ok=True)
    out = []
    for p in glob.glob(str(D / bench / "*.eval")):
        log = read_eval_log(p)
        m = log.eval.model.split("/")[-1]
        if models and m not in models:
            continue
        for s in log.samples or []:
            sc = list(s.scores.values())[0]
            out.append({"id": s.id, "model": m, "story": s.input if isinstance(s.input, str) else str(s.input),
                        "choices": s.choices, "target": s.target, "answer": sc.answer,
                        "correct": sc.value in ("C", 1, 1.0, True), "reply": s.output.completion or ""})
    with open(A / f"{bench}-replies.jsonl", "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(out), "replies exported")


def code(bench: str, workers: int):
    sys.path.insert(0, "code")
    from bench.models import complete
    src = [json.loads(l) for l in open(A / f"{bench}-replies.jsonl")]
    dst = A / f"{bench}-coded.jsonl"
    done = {(r["id"], r["model"]) for r in map(json.loads, open(dst))} if dst.exists() else set()
    todo = [r for r in src if (r["id"], r["model"]) not in done]
    print(len(todo), "to code")

    def one(r):
        letters = "ABCDEFG"
        ch = "; ".join(f"{letters[i]}) {c}" for i, c in enumerate(r["choices"]))
        msg = PROMPT.format(story=r["story"], choices=ch, gold=r["target"], answer=r["answer"] or "(none)",
                            verdict="correct" if r["correct"] else "wrong", reply=r["reply"][:6000])
        try:
            txt = complete("capability_audit", [{"role": "user", "content": msg}], stage="m29-musr-audit")
            j = json.loads(re.search(r"\{[\s\S]*\}", txt).group(0))
        except Exception as e:  # noqa: BLE001
            j = {"error": str(e)[:300]}
        return {"id": r["id"], "model": r["model"], "correct": r["correct"], "answer": r["answer"],
                "target": r["target"], "words": len(r["reply"].split()), **j}

    with ThreadPoolExecutor(workers) as ex, open(dst, "a") as f:
        for rec in ex.map(one, todo):
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()


def summarize(bench: str):
    """Per-model rates from <bench>-coded.jsonl -> <bench>-audit-summary.md (code only)."""
    from collections import Counter, defaultdict
    rows = [json.loads(l) for l in open(A / f"{bench}-coded.jsonl")]
    by = defaultdict(list)
    for r in rows:
        if "error" not in r:
            by[r["model"]].append(r)
    pct = lambda n, d: f"{100 * n / d:.1f}" if d else "—"
    lines = ["| model | n | acc | reasoning given | weighs M+M+O for chosen | considers alibi/absence | reasoning supports own answer | acc when M+M+O checked | acc when not |",
             "|---|---|---|---|---|---|---|---|---|"]
    errs = {}
    for m in ["granite-4.2-8b", "ck100", "ck300", "sft", "ck100rl", "sftrl", "rlzero"]:
        X = by.get(m)
        if not X:
            continue
        n = len(X)
        chk = [x for x in X if x.get("checks_all_three_for_chosen")]
        nck = [x for x in X if not x.get("checks_all_three_for_chosen")]
        lines.append(f"| {m} | {n} | {pct(sum(x['correct'] for x in X), n)} | {pct(sum(bool(x.get('reasoning_present')) for x in X), n)} | "
                     f"{pct(len(chk), n)} | {pct(sum(bool(x.get('addresses_alibi_or_absence')) for x in X), n)} | "
                     f"{pct(sum(bool(x.get('supports_own_answer')) for x in X), n)} | {pct(sum(x['correct'] for x in chk), len(chk))} | "
                     f"{pct(sum(x['correct'] for x in nck), len(nck))} |")
        errs[m] = Counter(x.get("error_type") for x in X if not x["correct"])
    lines += ["", "Error types among wrong answers:", "", "| model | " + " | ".join(
        ["salient_cue", "missed_opportunity", "misread_fact", "contradiction", "no_reasoning", "other"]) + " |", "|---|" + "---|" * 6]
    for m, c in errs.items():
        lines.append(f"| {m} | " + " | ".join(str(c.get(k, 0)) for k in
                     ["salient_cue", "missed_opportunity", "misread_fact", "contradiction", "no_reasoning", "other"]) + " |")
    (A / f"{bench}-audit-summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["export", "code", "summarize"])
    ap.add_argument("--bench", default="musr")
    ap.add_argument("--models", default="")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    if a.step == "export":
        export(a.bench, [m for m in a.models.split(",") if m])
    elif a.step == "code":
        code(a.bench, a.workers)
    else:
        summarize(a.bench)
