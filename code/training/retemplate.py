"""Re-render SFT rows for another policy's chat template (2026-12-08, Claude; Qwen SFT for the paper's second model).

SFT rows store the Granite-rendered prompt. The harness renders prompts from `messages` + `tools` with the policy's own
chat template (harness.episode.render), so the same row can be re-rendered for Qwen 3.5 9B: identical messages and
tools, identical completion (mode B: thinking off), only the template differs. Reads sft.jsonl-style rows (with
`messages`, `tools`, `completion`, `arm`) and writes the trainer's golden format. A check re-renders with Granite's
tokenizer and requires byte equality with the stored prompt, so a row whose messages do not reproduce its prompt is
rejected instead of silently trained on.

    PYTHONPATH=code .venv/bin/python -m training.retemplate --in results/sft/gen1/sft.jsonl \
        --tokenizer Qwen/Qwen3.5-9B --out results/sft/gen1-qwen35/golden.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", nargs="+", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", default="B")
    a = ap.parse_args(argv)
    os.environ.setdefault("HF_HOME", "/data/hf")
    from harness.episode import render
    from harness.settings import HarnessSettings
    new, ref = HarnessSettings(mode=a.mode, tokenizer=a.tokenizer), HarnessSettings(mode=a.mode)
    rows, rejects = [], []
    for path in a.inp:
        for line in open(path):
            r = json.loads(line)
            msgs = r["messages"][:-1] if r["messages"][-1]["role"] == "assistant" else r["messages"]
            if render(msgs, r.get("tools"), ref)[0] != r["prompt"]:
                rejects.append({"id": r["id"], "why": "messages do not reproduce the stored Granite prompt"})
                continue
            prompt = render(msgs, r.get("tools"), new)[0]
            sha = hashlib.sha256((prompt + "\x00" + r["completion"]).encode()).hexdigest()
            rows.append({"id": r["id"], "prompt_text": prompt, "completion": r["completion"], "prefill": "",
                         "meta": {"mode": a.mode, "format": r.get("format"), "arm": r["arm"], "source": r.get("source"),
                                  "cell": r.get("cell") or r.get("source_cell"), "sha256": sha,
                                  "tokenizer": a.tokenizer, "granite_sha256": r.get("sha256"),
                                  "part": r.get("part")}})                     # kept for --branch-save (2026-12-12)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rep = {"rows": len(rows), "rejects": len(rejects), "inputs": a.inp, "tokenizer": a.tokenizer, "reject_detail": rejects[:50]}
    Path(str(out) + ".report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "reject_detail"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
