"""Exact affected-sample criterion for the 2026-12-18 revert (docs/ops/revert-recovery-20261218.md).

A sample is AFFECTED iff its X1 trace is one of the reverted live traces AND its prompt differs from the prompt
harness.pairs.build_pair_episode builds from the RESTORED store. Raw files hold only the completion, so the prompt is
compared through tokens.prompt (vLLM's prompt token count): the prompt is rebuilt from the restored store and from a
HEAD-trace store view (same code path as eval.allpairs.run_one), both tokenized with the run's tokenizer.
  tokens.prompt == n(restored)                  -> clean (also when both prompts are identical)
  tokens.prompt == n(HEAD) != n(restored)       -> affected
  anything else (no count, neither matches)     -> affected (conservative), reported as 'undecided'
Known-answer check (--check): samples written BEFORE the revert must all match n(restored).

  PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 .venv/bin/python -m eval.analysis.revert20261218_affected \
      --runs RUN_DIR ... --out OUT.json [--check]
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

REC = Path("/home/ubuntu/revert-recovery-20261218")
T_REVERT = 1797565174.0          # 2026-12-18 03:39:34Z


def make_ctx(store, run_dir: Path, cfg: dict):
    from eval.allpairs import Ctx
    ctx = Ctx(store, run_dir, cfg["model"], cfg["equities"], None, cfg["seed"], cfg["max_tokens"], 1)
    ctx.mode = cfg.get("mode") or ctx.mode
    ctx.scaffold = cfg.get("scaffold") or "schema"
    ctx.modes_version = cfg.get("modes_version")
    return ctx


def build_prompt(ctx, it: dict) -> str:
    """Mirror of eval.allpairs.run_one's episode build (no generation)."""
    from eval.allpairs import (SCAFFOLDS, MODELS, TOKENIZERS, case_pair, cell_key, sample_seed, served_case, sid_of)
    sid = sid_of(it, ctx.model)
    base, key, meta = ctx.pair_and_key(it["x1"])
    pair = base if it["x2"] is None else case_pair(base, it["x2"])
    sc = SCAFFOLDS[ctx.scaffold]
    settings = ctx.Settings(mode=ctx.mode, analogical_prompt=sc["analogical"], max_tokens=ctx.max_tokens,
                            seed=sample_seed(ctx.run_seed, sid), model=MODELS[ctx.model], format_spec=sc["format_spec"],
                            modes_version=ctx.modes_version or sc["modes_version"],
                            **({"tokenizer": TOKENIZERS[ctx.model]} if ctx.model in TOKENIZERS else {}))
    ep = ctx.build(pair, ctx.store, settings, ar_prompt=sc["analogical"],
                   **({"case": served_case(it["served_case"])} if it.get("served_case") else {}),
                   **({} if ctx.equities_on else {"equities": False}))
    return ep.prompt_text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--check", action="store_true", help="also classify pre-revert samples (known answer: clean)")
    a = ap.parse_args(argv)
    report = classify(a.runs, a.check)
    Path(a.out).write_text(json.dumps(report, indent=1))


def classify(runs, check=False, verbose=True) -> dict:
    """{run_dir: {"counts", "affected_sample_ids", "n_affected", "tokenizer"}} (see the module docstring)."""
    from pipeline.store import Store
    from transformers import AutoTokenizer
    from eval.allpairs import TOKENIZERS
    changed = set((REC / "changed-live-trace-ids.txt").read_text().split())
    st_rest, st_head = Store(), Store(REC / "headdata")
    toks = {}
    report = {}
    for rd in runs:
        run_dir = Path(rd)
        cfg = json.loads((run_dir / "config.json").read_text())
        tk_name = cfg.get("tokenizer") or TOKENIZERS.get(cfg["model"])
        if tk_name not in toks:
            toks[tk_name] = AutoTokenizer.from_pretrained(tk_name)
        tk = toks[tk_name]
        c_rest, c_head = make_ctx(st_rest, run_dir, cfg), make_ctx(st_head, run_dir, cfg)
        cache = {}
        cnt, affected = Counter(), []
        for line in open(run_dir / "samples.jsonl"):
            try:
                s = json.loads(line)
            except Exception:                                              # noqa: BLE001
                continue
            post = float(s.get("ts") or 0) >= T_REVERT
            if s.get("x1") not in changed:
                cnt["x1_not_reverted" + ("" if post else "_pre")] += 1
                continue
            if not post and not check:
                cnt["pre_revert_not_checked"] += 1
                continue
            it = {k: s.get(k) for k in ("x1", "x2", "phase", "idx", "cell_key", "served_case", "cell")}
            ck = (it["x1"], it["x2"], it["phase"], it.get("cell_key"), json.dumps(it.get("served_case"), sort_keys=True))
            if ck not in cache:
                pr, ph = build_prompt(c_rest, it), build_prompt(c_head, it)
                cache[ck] = (len(tk(pr, add_special_tokens=False)["input_ids"]),
                             len(tk(ph, add_special_tokens=False)["input_ids"]), pr == ph)
            nr, nh, same = cache[ck]
            tp = s.get("tokens") or {}
            if isinstance(tp, str):
                import ast
                tp = ast.literal_eval(tp)
            pt = tp.get("prompt")
            # vLLM may add a BOS: accept an offset equal for both builds (learned from --check)
            off = a_off.get(tk_name, 0)
            if same or (pt is not None and pt == nr + off and nr != nh):
                v = "clean"
            elif pt is not None and pt == nh + off:
                v = "affected"
            else:
                v = "undecided"
            cnt[v + ("" if post else "_PRE")] += 1
            if post and v != "clean":
                affected.append(s["sample_id"])
            if v == "undecided" and cnt["undecided_examples"] < 3:
                cnt["undecided_examples"] += 1
                report.setdefault("_undecided_examples", []).append([rd, s["sample_id"], pt, nr, nh])
        report[rd] = {"counts": dict(cnt), "affected_sample_ids": affected, "n_affected": len(affected),
                      "tokenizer": tk_name}
        if verbose:
            print(rd, dict(cnt), flush=True)
    return report


a_off: dict = {}

if __name__ == "__main__":
    import sys
    if "--bos-offset" in sys.argv:                     # TOKENIZER=OFFSET pairs, e.g. allenai/Olmo-3-7B-Instruct=0
        i = sys.argv.index("--bos-offset")
        for spec in sys.argv[i + 1].split(","):
            k, v = spec.rsplit("=", 1)
            a_off[k] = int(v)
        del sys.argv[i:i + 2]
    sys.exit(main())
