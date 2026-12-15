"""R138 fix (2026-12-15): re-score ONLY the two via rows of stored eval runs, through the eval's own scoring path
(`eval.allpairs.score_full` with the rebuilt served case and `cell_via_key`), with a CACHE-ONLY judge: no judge call
leaves the box; a cache miss leaves that sample's via rows as they were and is counted. Every other field of every
record is kept as stored. samples.jsonl is copied to versions/ first.

The full `eval.allpairs rescore` re-asks every row; with OpenRouter credit exhausted a single cache miss would turn a
good record into a score error, so it is not used here.

    PYTHONPATH=code python -m eval.analysis.via_rescore --run results/pairs-v1/eval-val/sft-gen3-v4minB [--dry]
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
from collections import Counter
from pathlib import Path

VIA_ROWS = ("via_match", "via_consistent")


class CacheMiss(RuntimeError):
    pass


def cache_only_judge(cache: str = "results/judge_cache.sqlite"):
    """CachedJudge over the Jev model id with an inner judge that refuses every call (no network)."""
    from scorers.judge import CachedJudge, Judge, JevJudge

    class _Refuse(Judge):
        model_id = None

        def _choice_call(self, *a, **k):
            raise CacheMiss("judge cache miss (cache-only)")

        def choice_many(self, requests):
            raise CacheMiss("judge cache miss (cache-only)")

        def noul(self, *a, **k):
            raise CacheMiss("judge cache miss (cache-only)")

    inner = _Refuse()
    jj = JevJudge(api_key="cache-only-no-key")            # only for its model_id; never called
    inner.model_id = jj.model_id
    return CachedJudge(inner, path=cache)


def via_rows_for(rec: dict, run_dir: Path, store, judge, keys: dict):
    """-> (via rows dict, via_key info, notes) for one stored record, through eval.allpairs.score_full."""
    from eval.allpairs import cell_key, cell_via_key, none_pair, parse_eval, rebuild_served, score_full
    from pipeline.project.project import gold_for
    raw = (run_dir / rec["raw_path"]).read_text()
    parsed = parse_eval(raw, noref=rec["x2"] is None)
    if rec["x1"] not in keys:
        keys[rec["x1"]] = gold_for(none_pair(store, rec["x1"], "pilot2"), store)[1]
    key = keys[rec["x1"]]
    if rec.get("cell_key"):
        key = cell_key(store, rec["x1"], key, rec["cell_key"])
    served = rebuild_served(store, rec["x2"], rec.get("served_case"))
    vkey, info = cell_via_key(store, rec["x1"], rec["x2"], rec["phase"], key, rec.get("served_case"))
    rows, details = score_full(parsed, key, judge, served, vkey)
    return {k: rows.get(k) for k in VIA_ROWS}, info, (details.get("notes") or {}).get("via_consistent")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, action="append")
    ap.add_argument("--dry", action="store_true", help="count only; write nothing")
    a = ap.parse_args(argv)
    from pipeline.store import Store
    store, judge = Store(), cache_only_judge()
    out = {}
    for rd in a.run:
        run_dir = Path(rd)
        if "eval-test" in str(run_dir) or "/test" in str(run_dir):
            raise SystemExit(f"refused: {run_dir} looks like a test-split run")
        sp = run_dir / "samples.jsonl"
        old = [json.loads(l) for l in sp.read_text().splitlines() if l.strip()]
        keys, st, new = {}, Counter(), []
        for r in old:
            if not (run_dir / r.get("raw_path", "")).is_file() or r.get("scores") is None:
                st["kept (no raw or never scored)"] += 1
                new.append(r)
                continue
            try:
                via, info, note = via_rows_for(r, run_dir, store, judge, keys)
            except CacheMiss:
                st["kept (judge cache miss)"] += 1
                new.append(r)
                continue
            r2 = dict(r)
            r2["scores"] = {**r["scores"], **via}
            r2["via_rescore"] = {"version": "allpairs-scoring-v5.2 via rows", "via_key": info, "note": note,
                                 "before": {k: r["scores"].get(k) for k in VIA_ROWS}, "ts": time.time()}
            st["rescored"] += 1
            st[f"changed {sum(r['scores'].get(k) != via[k] for k in VIA_ROWS)} rows"] += 1
            new.append(r2)
        if not a.dry:
            ts = time.strftime("%Y%m%dT%H%M%S")
            (run_dir / "versions").mkdir(exist_ok=True)
            shutil.copy2(sp, run_dir / "versions" / f"samples.{ts}-before-via-rescore.jsonl")
            tmp = sp.with_suffix(".jsonl.tmp")
            tmp.write_text("".join(json.dumps(x, ensure_ascii=False, default=str) + "\n" for x in new))
            tmp.replace(sp)
        out[str(run_dir)] = {**dict(st), "judge": dict(judge.stats)}
        print(json.dumps({str(run_dir): out[str(run_dir)]}), flush=True)
    return out


if __name__ == "__main__":
    main()
