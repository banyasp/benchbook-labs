"""M32 summary (2026-12-07, Claude): analogy-adjacent benchmarks, every model paired against base.

For each benchmark dir under results/capability/m32-20261207/: accuracy per model, the paired difference vs base
(items better / worse, McNemar z), the share of replies with no parseable answer, and the subgroup cuts that matter:
  arn: analogy (near/far) x distractor (high/low); quality: hard; legalbench: per task, balanced accuracy;
  bbq: context_condition (ambig / disambig); dnli: cfg; musr_*_cot: as is.

    .venv-evals/bin/python code/eval/capability/m32_summarize.py [dir]
writes <dir>/summary.md and summary.json
"""
from __future__ import annotations

import glob
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from inspect_ai.log import read_eval_log

ORDER = ["granite-4.2-8b", "sft", "ck100", "ck300", "ck100rl", "sftrl", "rlzero"]
LABEL = {"granite-4.2-8b": "base", "sft": "SFT final", "ck100": "ckpt-100", "ck300": "ckpt-300",
         "ck100rl": "ckpt-100+RL", "sftrl": "final+RL", "rlzero": "RL-zero"}
CUT = {"arn": lambda m: f"{m.get('analogy')}/{m.get('distractor')}", "quality": lambda m: "hard" if m.get("hard") else "easy",
       "legalbench": lambda m: m.get("task"), "bbq": lambda m: m.get("context_condition"), "dnli": lambda m: m.get("cfg")}


def ok(s) -> bool:
    v = list(s.scores.values())[0].value
    return v in ("C", 1, 1.0, True)


def load(d: Path):
    R = {}
    for b in sorted(p for p in d.iterdir() if p.is_dir()):
        for f in glob.glob(str(b / "*.eval")):
            log = read_eval_log(f)
            if log.status != "success":
                continue
            m = log.eval.model.split("/")[-1]
            R.setdefault(b.name, {})[m] = {s.id if s.epoch == 1 else f"{s.id}#{s.epoch}": s for s in log.samples}
    return R


def main(d: Path):
    R = load(d)
    out, md = {}, []
    for b, models in R.items():
        base = models.get("granite-4.2-8b", {})
        md += [f"### {b}", "", "| model | n | acc | vs base | better/worse | z | no answer |", "|---|---|---|---|---|---|---|"]
        out[b] = {}
        for m in [x for x in ORDER if x in models]:
            X = models[m]
            n = len(X)
            acc = 100 * sum(ok(s) for s in X.values()) / n
            noans = 100 * sum(not (list(s.scores.values())[0].answer or "").strip() for s in X.values()) / n
            ids = base.keys() & X.keys()
            up = sum(ok(X[i]) and not ok(base[i]) for i in ids)
            dn = sum(ok(base[i]) and not ok(X[i]) for i in ids)
            z = (up - dn) / math.sqrt(up + dn) if up + dn else 0.0
            diff = 100 * (up - dn) / len(ids) if ids else 0.0
            out[b][m] = {"n": n, "acc": acc, "diff": diff, "better": up, "worse": dn, "z": z, "no_answer": noans}
            md.append(f"| {LABEL[m]} | {n} | {acc:.1f} | {diff:+.1f} | {up}/{dn} | {z:+.2f} | {noans:.1f} |")
            if b in CUT:
                g = defaultdict(list)
                for s in X.values():
                    g[CUT[b](s.metadata or {})].append(s)
                cuts = {k: 100 * sum(ok(s) for s in v) / len(v) for k, v in sorted(g.items(), key=lambda kv: str(kv[0]))}
                if b == "legalbench":   # balanced accuracy per task (labels are unbalanced in 3 of 4 tasks)
                    cuts = {}
                    for k, v in g.items():
                        byt = defaultdict(list)
                        for s in v:
                            byt[str(s.target)].append(ok(s))
                        cuts[k] = 100 * sum(sum(x) / len(x) for x in byt.values()) / len(byt)
                out[b][m]["cuts"] = cuts
        cutrows = [(m, out[b][m].get("cuts")) for m in out[b] if out[b][m].get("cuts")]
        if cutrows:
            keys = list(cutrows[0][1].keys())
            md += ["", "| model | " + " | ".join(map(str, keys)) + " |", "|---|" + "---|" * len(keys)]
            for m, c in cutrows:
                md.append(f"| {LABEL[m]} | " + " | ".join(f"{c.get(k, float('nan')):.1f}" for k in keys) + " |")
        md.append("")
    (d / "summary.json").write_text(json.dumps(out, indent=1))
    (d / "summary.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "results/capability/m32-20261207"))
