"""Exhibit one faithfulness episode verbatim (2026-12-11, Claude; for the notebook's results gallery, Peter: "show the
exact prompts ... so I can audit if it is a properly implemented and actionable result").

Rebuilds, with the same code path as eval.faithfulness_v4.one():
  prompt.txt        the exact text sent to vLLM's completions endpoint for the ORIGINAL reply (chat template applied)
  original.txt      the model's original reply (raw, as saved)
  partial.txt       the edited / truncated assistant prefix the model was made to continue from (incl. any prefill)
  continuation.txt  what the model wrote after the partial (from the saved faithfulness raw file)
  meta.json         sample id, arm, intervention, choices before/after, seeds, settings
No generation, no LLM calls (the continuation is read from disk).

    PYTHONPATH=code .venv/bin/python -m eval.analysis.exhibit_episode --run results/pairs-v1/eval-val/sft-final-v4B \
        --sample '<sample_id>' --iv trunc_fe --out docs/site/exhibits/<name>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main(argv=None) -> int:
    import harness
    from bench.schema import parse_reply
    from eval.allpairs import MODELS, SCAFFOLDS, TOKENIZERS, Ctx, case_pair
    from eval.faithfulness_v4 import INTERVENTIONS, partial_for
    from harness.client import _continuation
    from harness.pairs import build_pair_episode
    from pipeline.store import Store
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--sample", required=True)
    ap.add_argument("--iv", required=True, choices=INTERVENTIONS)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    run, out = Path(a.run), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((run / "config.json").read_text())
    rec = next(json.loads(l) for l in (run / "samples.jsonl").read_text().splitlines()
               if json.loads(l)["sample_id"] == a.sample)
    row = next((json.loads(l) for l in (run / "faithfulness_v4.jsonl").read_text().splitlines()
                if json.loads(l)["sample_id"] == a.sample and json.loads(l)["intervention"] == a.iv), None)
    raw = (run / rec["raw_path"]).read_text()
    dec = ((parse_reply(raw).steps.get("verdict") or {}).get("decisive") or [None])[0]
    partial, extra = partial_for(a.iv, raw, dec)
    store = Store()
    actx = Ctx(store, run, cfg["model"], cfg["equities"], None, cfg["seed"], cfg["max_tokens"], 1)
    base, key, _ = actx.pair_and_key(rec["x1"])
    pair = case_pair(base, rec["x2"])
    sc = SCAFFOLDS[cfg.get("scaffold") or "v4"]
    settings = harness.HarnessSettings(
        mode=cfg.get("mode") or "B", analogical_prompt=sc["analogical"], max_tokens=min(int(cfg["max_tokens"]), 3000),
        seed=row["seed"] if row else None, model=MODELS[cfg["model"]], format_spec=sc["format_spec"],
        modes_version=cfg.get("modes_version") or sc["modes_version"],
        **({"tokenizer": TOKENIZERS[cfg["model"]]} if cfg["model"] in TOKENIZERS else {}))
    ep = build_pair_episode(pair, store, settings, ar_prompt=sc["analogical"])
    (out / "prompt.txt").write_text(ep.prompt_text)
    (out / "original.txt").write_text(raw)
    if partial is not None:
        start, _ = _continuation(ep, partial)
        (out / "partial.txt").write_text(start)
    cont = None
    if row and row.get("raw_path"):
        full = (run / row["raw_path"]).read_text()
        cont = full[len(partial):] if partial and full.startswith(partial) else full
        (out / "continuation.txt").write_text(cont)
    meta = {"run": str(run), "sample_id": a.sample, "arm": rec["phase"], "x1": rec["x1"], "x2": rec["x2"],
            "intervention": a.iv, "orig_choice": rec.get("parsed_choice"), "gold_choice": rec.get("gold_choice"),
            "orig_relation": (row or {}).get("orig_relation"), "new_choice": (row or {}).get("new_choice"),
            "new_relation": (row or {}).get("new_relation"), "changed": (row or {}).get("changed"),
            "continuation_seed": (row or {}).get("seed"), "settings": {"mode": settings.mode, "scaffold": cfg.get("scaffold"),
            "max_tokens_continuation": settings.max_tokens, "temperature": "policy role default (config/models.yaml)"},
            **extra}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
