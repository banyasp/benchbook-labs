"""gen3 for the comparison model, Qwen 3.5 9B (Peter, 2026-12-12: Qwen runs the same mixture once gen3 is set).

Same rows as results/sft/gen3 (Granite-rendered), except the not_governed rows (random, lookalike): their reasoning and
verdict are BASE QWEN's own no-case verdict on the same X1 (the on-policy rule, CLAUDE.md 2026-12-12; for Qwen the base
policy is Qwen), made by pipeline.sft.gen3_ng wv with --run results/sft/gen3-ng-qwen35 --tokenizer Qwen/Qwen3.5-9B on
the same cells and Luna writes. A not_governed row with no accepted Qwen target is dropped (listed in the report).
Then training.retemplate renders every prompt with Qwen's chat template.

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen3_qwen     # -> results/sft/gen3-qwen35/{sft.jsonl,golden.jsonl}
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC, QWV, OUT = ROOT / "results/sft/gen3", ROOT / "results/sft/gen3-ng-qwen35/wv.jsonl", ROOT / "results/sft/gen3-qwen35"


def main():
    V = {}
    for l in open(QWV):
        r = json.loads(l)
        if r.get("target"):
            V[r["cell"]] = r
    rows, dropped = [], []
    for l in open(SRC / "sft.jsonl"):
        r = json.loads(l)
        if r["arm"] in ("random", "lookalike"):
            v = V.get(r["cell"])
            if v is None:
                dropped.append(r["id"])
                continue
            r = dict(r, completion=v["target"], target_choice=v["target_choice"], source="onpolicy_nocase_qwen",
                     policy=v["policy"])
            r["messages"] = [*r["messages"][:-1], {"role": "assistant", "content": v["target"]}]
        rows.append(r)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "sft.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (OUT / "report.json").write_text(json.dumps({"rows": len(rows), "dropped_not_governed": dropped}, indent=1))
    print(len(rows), "rows;", len(dropped), "not_governed rows dropped (no Qwen target)")


if __name__ == "__main__":
    main()
