"""Re-score ONLY the samples whose scoring failed on a judge error (OpenRouter credits ran out 2026-12-17 ~8:49 AM ET:
`score_error` "JevJudgeError: HTTP 402 ... Insufficient credits"). Generation is never redone: the saved raw reply is
re-parsed and re-scored exactly as eval.allpairs.rescore_run does it, cache-first (CachedJudge), and every other sample
line is kept byte-identical. Written by the GPU-queue executor on main's instruction; no test RESULT is read (only the
error fields and counts are looked at).

    PYTHONPATH=code .venv/bin/python -m eval.rescore_judge_errors probe            # one tiny uncached Jev call; rc 0 = ok
    PYTHONPATH=code .venv/bin/python -m eval.rescore_judge_errors count <run> ...  # n, expected, judge errors, live?
    PYTHONPATH=code .venv/bin/python -m eval.rescore_judge_errors run <run>        # rescore the judge-error samples
    PYTHONPATH=code .venv/bin/python -m eval.rescore_judge_errors sweep [--dry]    # every complete run with judge errors

`run` refuses (rc 3) while an `eval.allpairs run --run <run>` process is alive or the run has fewer samples than its
schedule (config.json via pairs_schedule); aborts (rc 4) if samples.jsonl changes while it works; exits rc 5 if judge
errors remain afterwards (e.g. credits still out), so the orchestrator retries it. Before writing it copies
samples.jsonl to versions/samples.<ts>-before-judge-error-rescore.jsonl. Prints a JSON report with before/after
counts and the judge's network calls (CachedJudge.stats["fresh"]).
"""
from __future__ import annotations

import fcntl
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JUDGE_ERR = re.compile(r"JevJudgeError|OpenRouter decisions failed|HTTP 40[0-9]|HTTP 429|HTTP 5\d\d")
RUN_ROOTS = ["results/pairs-v1/eval-val", "results/pairs-v1/eval-test"]
WORKERS = 16                                   # as eval.allpairs.rescore_run


def is_judge_error(r: dict) -> bool:
    return bool(r.get("score_error")) and bool(JUDGE_ERR.search(str(r["score_error"])))


def live(run: Path) -> bool:
    try:
        rel = str(run.relative_to(ROOT)) if run.is_absolute() else str(run)
    except ValueError:                                   # a copy outside the repo (tests): its own path
        rel = str(run)
    return subprocess.run(["pgrep", "-f", f"eval.allpairs run --run .*{re.escape(rel)} "], capture_output=True).returncode == 0


def expected(run: Path) -> int | None:
    from eval.allpairs import pairs_schedule
    cp = run / "config.json"
    if not cp.exists():
        return None
    c = json.loads(cp.read_text())
    if not c.get("cells"):
        return None
    return len(pairs_schedule(c["cells"], c["k"], c.get("control_only", False), c.get("no_control", False)))


def count(run: Path) -> dict:
    sp = run / "samples.jsonl"
    S = [json.loads(l) for l in sp.read_text().splitlines() if l.strip()] if sp.exists() else []
    return {"run": str(run), "n": len(S), "expected": expected(run), "judge_errors": sum(map(is_judge_error, S)),
            "other_score_errors": sum(1 for r in S if r.get("score_error") and not is_judge_error(r)),
            "live": live(run)}


def probe() -> int:
    import bench.models  # noqa: F401  (loads the keys as every eval client does)
    from scorers.judge import JevJudge
    try:
        p = JevJudge(max_retries=1).choice("The sky is blue.", ["The sky is blue.", "Grass is purple."])
        print(json.dumps({"probe": "ok", "p": [round(x, 3) for x in p]}))
        return 0
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"probe": "fail", "error": f"{type(e).__name__}: {e}"[:300]}))
        return 1


def rescore(run: Path) -> int:
    from eval.allpairs import (cell_key, cell_via_key, none_pair, parse_eval, rebuild_served, score_fields, score_full,
                               write_details)
    from eval.core import default_judge
    from pipeline.project.project import gold_for
    from pipeline.store import Store
    run = run if run.is_absolute() else ROOT / run
    lock = open(run / ".judge-rescore.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(json.dumps({"run": str(run), "status": "another rescore holds the lock"}))
        return 3
    before = count(run)
    if before["live"]:
        print(json.dumps({**before, "status": "refused: eval process still writing"}))
        return 3
    if before["expected"] is not None and before["n"] < before["expected"]:
        print(json.dumps({**before, "status": "refused: run incomplete"}))
        return 3
    if before["judge_errors"] == 0:
        print(json.dumps({**before, "status": "nothing to do"}))
        return 0
    sp = run / "samples.jsonl"
    text0 = sp.read_text()
    lines = [l for l in text0.splitlines() if l.strip()]
    store, judge, keys = Store(), default_judge("jev"), {}

    def key_of(x1):
        if x1 not in keys:
            keys[x1] = gold_for(none_pair(store, x1, "pilot2"), store)[1]
        return keys[x1]

    def one(line):
        r = json.loads(line)
        raw = (run / r["raw_path"]).read_text()
        parsed = parse_eval(raw, noref=r["x2"] is None)
        key = key_of(r["x1"])
        if r.get("cell_key"):
            key = cell_key(store, r["x1"], key, r["cell_key"])
        rows, details, err = None, None, None
        try:
            served = rebuild_served(store, r["x2"], r.get("served_case"))
            vkey, vinfo = cell_via_key(store, r["x1"], r["x2"], r["phase"], key, r.get("served_case"))
            rows, details = score_full(parsed, key, judge, served, vkey)
            details.setdefault("notes", {})["via_key"] = vinfo
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {e}"
        new = {**r, **score_fields(parsed, key, rows, err), "details_path": write_details(run, r["sample_id"], details),
               "rescored": time.time(), "rescored_reason": "judge error (OpenRouter 402, 2026-12-17)"}
        with plock:
            prog[0] += 1
            if prog[0] % 50 == 0:
                print(f"{time.strftime('%H:%M:%S')} rescored {prog[0]}", file=sys.stderr, flush=True)
        return json.dumps(new, ensure_ascii=False, default=str)

    import threading
    from concurrent.futures import ThreadPoolExecutor
    plock, prog = threading.Lock(), [0]
    todo = [i for i, l in enumerate(lines) if is_judge_error(json.loads(l))]
    for i in todo:                               # gold keys first (not thread-safe to build lazily)
        key_of(json.loads(lines[i])["x1"])
    with ThreadPoolExecutor(WORKERS) as ex:
        done = dict(zip(todo, ex.map(lambda i: one(lines[i]), todo)))
    out = [done.get(i, l) for i, l in enumerate(lines)]   # every other line untouched, byte-identical, same order
    n_done = len(done)
    if sp.read_text() != text0:
        print(json.dumps({**before, "status": "aborted: samples.jsonl changed while rescoring"}))
        return 4
    ts = time.strftime("%Y%m%dT%H%M%S")
    (run / "versions").mkdir(exist_ok=True)
    shutil.copy2(sp, run / "versions" / f"samples.{ts}-before-judge-error-rescore.jsonl")
    sp.write_text("".join(l + "\n" for l in out))
    after = count(run)
    rep = {"run": str(run), "before": before, "after": after, "rescored": n_done,
           "jev_network_calls": (getattr(judge, "stats", {}) or {}).get("fresh"), "judge_stats": getattr(judge, "stats", {}),
           "counts_unchanged": after["n"] == before["n"], "ts": ts}
    (run / f"judge-error-rescore.{ts}.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))
    if after["n"] != before["n"]:
        return 6
    return 0 if after["judge_errors"] == 0 else 5


def sweep(dry: bool) -> int:
    worst = 0
    for root in RUN_ROOTS:
        for cp in sorted((ROOT / root).glob("*/config.json")):
            run = cp.parent
            c = count(run)
            if c["judge_errors"] == 0 or c["live"] or (c["expected"] is not None and c["n"] < c["expected"]):
                continue
            if dry:
                print(json.dumps({**c, "status": "would rescore"}))
                continue
            rc = rescore(run)
            worst = max(worst, 0 if rc == 3 else rc)   # 3 = locked by a per-run job or refused: skip, not a failure
    return worst


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "probe":
        sys.exit(probe())
    if cmd == "count":
        for a in sys.argv[2:]:
            print(json.dumps(count(Path(a) if Path(a).is_absolute() else ROOT / a)))
        sys.exit(0)
    if cmd == "run":
        sys.exit(rescore(Path(sys.argv[2])))
    if cmd == "sweep":
        sys.exit(sweep("--dry" in sys.argv))
    sys.exit(f"unknown command {cmd}")
