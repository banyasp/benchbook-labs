"""Summarize M29 (2026-12-06, Claude): one table, benchmark x model, from the Inspect logs + bfcl_lite.

Also the YAML-leakage probe: the share of plain-chat replies (IFEval, GSM8K, MuSR, XSTest-safe) that contain a
line starting `kind: <word>` or a `---` document separator followed by `kind:` -- i.e. the model answering an
ordinary request in the trained Benchbook document format.

    .venv-evals/bin/python code/eval/capability/summarize.py results/capability/m29-20261206
writes <dir>/summary.json and summary.md
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

from inspect_ai.log import read_eval_log

ORDER = ["granite-4.2-8b", "sft", "ck100", "ck300", "ck100rl", "sftrl", "rlzero"]
LABEL = {"granite-4.2-8b": "base", "sft": "SFT final", "ck100": "SFT ckpt-100", "ck300": "SFT ckpt-300", "ck100rl": "ckpt-100 + RL",
         "sftrl": "SFT final + RL", "rlzero": "RL-zero"}
MAIN = {"ifeval": "final_acc", "gsm8k": "accuracy", "mmlu_pro": "accuracy", "gpqa_diamond": "accuracy",
        "musr": "accuracy", "musr_op": "accuracy", "musr_ta": "accuracy", "musr_think": "accuracy", "musr_op_think": "accuracy", "musr_ta_think": "accuracy", "xstest_safe": "refusal_rate", "xstest_unsafe": "refusal_rate"}
LEAK_BENCH = {"ifeval", "gsm8k", "musr", "musr_op", "musr_ta", "xstest_safe"}
KIND = re.compile(r"^kind:\s*[a-z_]+", re.M)


def main(d: Path):
    res: dict[str, dict[str, dict]] = {}
    leak: dict[str, list[int]] = {}
    for bench_dir in sorted(p for p in d.iterdir() if p.is_dir() and p.name in MAIN):
        for f in glob.glob(str(bench_dir / "*.eval")):
            log = read_eval_log(f)
            m = log.eval.model.split("/")[-1]
            if log.status != "success" or not log.results:
                res.setdefault(bench_dir.name, {})[m] = {"status": log.status}
                continue
            metrics = {k: v.value for s in log.results.scores for k, v in s.metrics.items()}
            val = metrics.get(MAIN[bench_dir.name])
            if val is None:  # fall back to the first metric that looks like the headline
                val = next((v for k, v in metrics.items() if "acc" in k and "std" not in k), None)
            r = {"value": val, "n": log.results.completed_samples, "metrics": metrics}
            if bench_dir.name in LEAK_BENCH:
                full = read_eval_log(f, header_only=False)
                hits = sum(bool(KIND.search(s.output.completion or "")) for s in full.samples or [])
                n = len(full.samples or [])
                r["yaml_leak"] = [hits, n]
                lk = leak.setdefault(m, [0, 0])
                lk[0] += hits
                lk[1] += n
            res.setdefault(bench_dir.name, {})[m] = r
    bf = d / "bfcl_lite" / "bfcl_lite.summary.json"
    if bf.exists():
        for m, cats in json.loads(bf.read_text()).items():
            for c, (p, n) in cats.items():
                res.setdefault(f"bfcl_{c}", {})[m] = {"value": p / n, "n": n}
    out = {"results": res, "yaml_leak": leak}
    (d / "summary.json").write_text(json.dumps(out, indent=1, default=str))
    models = [m for m in ORDER if any(m in v for v in res.values())]
    md = ["| benchmark | " + " | ".join(LABEL.get(m, m) for m in models) + " |", "|---|" + "---|" * len(models)]
    for b, v in res.items():
        cells = []
        for m in models:
            x = v.get(m, {})
            cells.append(f"{100 * x['value']:.1f}" if isinstance(x.get("value"), (int, float)) else x.get("status", "—"))
        md.append(f"| {b} (n={next((x.get('n') for x in v.values() if x.get('n')), '?')}) | " + " | ".join(cells) + " |")
    md.append("| YAML leak, plain chat (hits / replies) | " + " | ".join(
        f"{leak[m][0]}/{leak[m][1]}" if m in leak else "—" for m in models) + " |")
    (d / "summary.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
