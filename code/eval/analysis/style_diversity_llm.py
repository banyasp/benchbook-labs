"""LLM discriminator for the style-diversity study (docs/proposals/revised-style-diversity-v1.md; Claude, 2026-12-15).

A second discriminator family beside TF-IDF + logistic regression: GPT-6 Luna (role data_audit) sees the judgment text of
two cases from different families, one generated (C′) and one corpus X1, in random order, and says which one was edited
to reach a different verdict. Accuracy 0.5 = indistinguishable. Train/val items only.

    BENCHBOOK_AWS_REGION=us-east-1 BENCHBOOK_AWS_ALLOW_INSTANCE_ROLE=1 PYTHONPATH=code:code/datagen .venv/bin/python -m \
        eval.analysis.style_diversity_llm --source v2cells|v1cells|pilot --out results/analysis/style-diversity/llm-<name>.jsonl
"""
from __future__ import annotations

import argparse
import json
import random
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from eval.analysis import style_diversity as sd

ROOT = Path(__file__).resolve().parents[3]
SYSTEM = """You compare two decision-case write-ups from a research library of hard calls (decision ethics, law and policy). Each shows only the judgment part of a case: the considerations' reasons, the reasoning, the conditions that would or would not change the call, the lesson and the limits. Most cases in the library were written once from a source document. Some were made by taking such a case and editing its judgment so that a different option became the verdict; the facts stayed the same.

Exactly one of the two write-ups below was made by such an edit. Judge from wording, voice, structure and length. Reply with ONE JSON object: {"edited": "A" or "B", "p": your probability (0.5-1.0) that your answer is right, "cues": "the cues you used, one sentence"}"""


def view(case: dict) -> str:
    f = sd.jfields(case)
    return "\n".join(f"{k}: {v}" for k, v in f.items())


def ask(gen_case: dict, x1_case: dict, rng: random.Random) -> dict:
    from bench.models import complete
    gen_first = rng.random() < 0.5
    a, b = (gen_case, x1_case) if gen_first else (x1_case, gen_case)
    user = f"WRITE-UP A:\n{view(a)}\n\nWRITE-UP B:\n{view(b)}"
    txt = complete("data_audit", [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
                   stage="analysis.style_diversity_llm")
    m = re.search(r"\{.*\}", txt, re.S)
    obj = json.loads(m.group(0)) if m else {}
    truth = "A" if gen_first else "B"
    ans = str(obj.get("edited", "")).strip().upper()[:1]
    return {"truth": truth, "answer": ans, "correct": ans == truth, "p": obj.get("p"), "cues": obj.get("cues")}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, choices=["v2cells", "v1cells", "pilot"])
    ap.add_argument("--pilot", default="docs/proposals/revised-style-diversity-v1-pilot/drafts.jsonl")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args(argv)
    items = []
    if args.source in ("v2cells", "v1cells"):
        cells = json.load(open(ROOT / "results/pairs-v1/eval-val/cells-val-revised-v2.json"))
        key = "x2" if args.source == "v2cells" else "v1_x2"
        items = [{"group": args.source, "x1": c["x1"], "case": sd.load(c[key])["case"], "id": c[key]} for c in cells]
        pool = sd.corpus_x1_ids(("train", "val"))
    else:
        for line in open(ROOT / args.pilot):
            r = json.loads(line)
            if r.get("case"):
                items.append({"group": r["condition"], "x1": r["x1"], "case": r["case"], "id": f"{r['cell']}#{r.get('rep', 0)}"})
        pool = sd.corpus_x1_ids(("train",))
    fams = {sd.fam(i["x1"]) for i in items}
    pool = [s for s in pool if sd.fam(s) not in fams]

    def job(it):
        rng = random.Random(f"llmdisc|{it['id']}|{it['group']}")
        partner = rng.choice(pool)
        try:
            r = ask(it["case"], sd.load(partner)["case"], rng)
        except Exception as e:                          # noqa: BLE001
            r = {"error": f"{type(e).__name__}: {e}"[:300]}
        return {"group": it["group"], "id": it["id"], "partner": partner, **r}

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(args.workers) as ex, open(args.out, "w") as fh:
        rows = list(ex.map(job, items))
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    by = {}
    for r in rows:
        by.setdefault(r["group"], []).append(r)
    for g, rs in by.items():
        ok = [r for r in rs if "correct" in r]
        print(g, f"accuracy {sum(r['correct'] for r in ok)}/{len(ok)}", "errors", len(rs) - len(ok))


if __name__ == "__main__":
    main()
