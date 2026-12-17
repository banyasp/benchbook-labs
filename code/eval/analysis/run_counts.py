"""Counts only, never results (Claude subagent 2026-12-17, M82): per run dir, samples, control (no-case) samples,
samples with a score_error, errors.jsonl lines, config no_control / control_only / scaffold, and whether an
eval.allpairs run process is alive on it.   python3 code/eval/analysis/run_counts.py <run dir glob> ..."""
# Counts only (never results): samples, control samples, score_error, errors.jsonl, config flags, live process.
import json, sys, glob, os, subprocess
def count(run):
    sp = f"{run}/samples.jsonl"
    n = nc = se = 0
    if os.path.exists(sp):
        for l in open(sp):
            if not l.strip(): continue
            r = json.loads(l); n += 1
            nc += r.get("phase") == "control"
            se += bool(r.get("score_error"))
    ep = f"{run}/errors.jsonl"
    ne = sum(1 for _ in open(ep)) if os.path.exists(ep) else 0
    cfg = json.load(open(f"{run}/config.json")) if os.path.exists(f"{run}/config.json") else {}
    live = subprocess.run(["pgrep", "-f", f"eval.allpairs run --run {run}( |$)"], capture_output=True).stdout.strip() != b""
    return dict(run=run, n=n, control=nc, score_error=se, errors_jsonl=ne, no_control=cfg.get("no_control"),
                control_only=cfg.get("control_only"), scaffold=cfg.get("scaffold"), live=live)
for pat in sys.argv[1:]:
    for run in sorted(glob.glob(pat)):
        if os.path.isdir(run): print(json.dumps(count(run)))
