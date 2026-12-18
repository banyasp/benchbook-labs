"""Quarantine (never delete) eval samples whose prompt was built on a trace reverted at 10:39 PM ET 2026-12-17, so the
run's normal resume (eval.allpairs run_items: every sample_id missing from samples.jsonl is generated, same seed)
regenerates exactly them. docs/ops/revert-recovery-20261218.md; criterion in eval.analysis.revert20261218_affected.

  PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 .venv/bin/python -m eval.analysis.revert20261218_quarantine \
      --run RUN_DIR [--apply | --finish]

  (default)  classify and print the counts; change nothing.
  --apply    refuse if an eval.allpairs process on firo is writing RUN_DIR; classify; then
             - append the affected lines to RUN_DIR/samples.quarantine-revert-20261218.jsonl,
             - write the remaining lines to a temp file and os.replace() it over samples.jsonl (refused if samples.jsonl
               changed while we read it),
             - move each affected sample's raw/ and details/ files to RUN_DIR/quarantine-revert-20261218/{raw,details}/,
             - write RUN_DIR/REFILL-PENDING-revert-20261218.json (ids, counts). Test analyses (paper_val, test_read_inputs)
               refuse a run with this marker. Nothing to quarantine: no marker, exit 0.
  --finish   after the refill: exit 0 and rename the marker to REFILL-DONE-revert-20261218.json iff every quarantined
             sample_id is back in samples.jsonl; else exit 1 (marker kept).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

TAG = "revert-20261218"
MARKER = f"REFILL-PENDING-{TAG}.json"
DONE = f"REFILL-DONE-{TAG}.json"


def _ids(path: Path) -> list[str]:
    out = []
    for line in open(path):
        try:
            out.append(json.loads(line)["sample_id"])
        except Exception:                                                  # noqa: BLE001
            pass
    return out


def finish(run: Path) -> int:
    m = run / MARKER
    if not m.exists():
        print(f"{run}: no {MARKER} (nothing pending)")
        return 0
    want = set(json.loads(m.read_text())["sample_ids"])
    have = set(_ids(run / "samples.jsonl"))
    missing = want - have
    if missing:
        print(f"{run}: {len(missing)} of {len(want)} quarantined samples not regenerated yet; marker kept")
        return 1
    os.replace(m, run / DONE)
    print(f"{run}: all {len(want)} quarantined samples regenerated; {MARKER} -> {DONE}")
    return 0


def apply(run: Path, dry: bool) -> int:
    from eval.analysis.revert20261218_affected import classify
    if not dry:
        r = subprocess.run(["pgrep", "-f", f"eval.allpairs run --run .*{run.name}( |$)"], capture_output=True, text=True)
        if r.stdout.strip():
            print(f"{run}: an eval.allpairs process is writing this run (pids {r.stdout.split()}); refused")
            return 2
    sp = run / "samples.jsonl"
    st0 = sp.stat()
    rep = classify([str(run)], check=False, verbose=False)[str(run)]
    bad = set(rep["affected_sample_ids"])
    print(json.dumps({"run": str(run), "counts": rep["counts"], "n_affected": len(bad)}))
    if not dry and not bad and (run / MARKER).exists() and not json.loads((run / MARKER).read_text())["sample_ids"]:
        os.replace(run / MARKER, run / DONE)     # a placeholder (job was still running) with nothing to quarantine
        print(f"{run}: nothing to quarantine; placeholder {MARKER} -> {DONE}")
    if dry or not bad:
        return 0
    keep, quar = [], []
    with open(sp, "rb") as f:
        data = f.read()
    for line in data.splitlines(keepends=True):
        try:
            sid = json.loads(line)["sample_id"]
        except Exception:                                                  # noqa: BLE001
            keep.append(line)
            continue
        (quar if sid in bad else keep).append(line)
    st1 = sp.stat()
    if (st1.st_size, st1.st_mtime_ns) != (st0.st_size, st0.st_mtime_ns) or len(data) != st1.st_size:
        print(f"{run}: samples.jsonl changed while it was read; refused")
        return 3
    qdir = run / f"quarantine-{TAG}"
    (qdir / "raw").mkdir(parents=True, exist_ok=True)
    (qdir / "details").mkdir(parents=True, exist_ok=True)
    with open(run / f"samples.quarantine-{TAG}.jsonl", "ab") as f:
        f.write(b"".join(quar))
    tmp = run / f".samples.jsonl.tmp-{TAG}"
    with open(tmp, "wb") as f:
        f.write(b"".join(keep))
    os.replace(tmp, sp)
    moved = 0
    for line in quar:
        rec = json.loads(line)
        for key in ("raw_path", "details_path"):
            rel = rec.get(key)
            if not rel:
                continue
            for cand in (run / rel, run / (rel + ".json")):
                if cand.is_file():
                    os.replace(cand, qdir / cand.relative_to(run))
                    moved += 1
                    break
    prev = json.loads((run / MARKER).read_text())["sample_ids"] if (run / MARKER).exists() else []
    (run / MARKER).write_text(json.dumps({
        "why": "samples built on traces reverted 2026-12-17 10:39 PM ET (restored 2026-12-18 00:23 AM ET); "
               "docs/ops/revert-recovery-20261218.md",
        "quarantined_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "lines_before": len(keep) + len(quar), "lines_after": len(keep), "files_moved": moved,
        "counts": rep["counts"], "sample_ids": sorted(set(prev) | bad)}, indent=1))
    print(f"{run}: quarantined {len(quar)} lines, moved {moved} raw/details files; marker {MARKER}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--finish", action="store_true")
    a = ap.parse_args(argv)
    run = Path(a.run)
    if a.finish:
        return finish(run)
    return apply(run, dry=not a.apply)


if __name__ == "__main__":
    sys.exit(main())
