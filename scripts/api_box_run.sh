#!/usr/bin/env bash
# One eval.allpairs API run on a gpubox (M83 move off firo, Peter 2026-12-17 ~12:04 PM ET: firo CPU saturated).
# Runs in the box work dir /home/ubuntu/benchbook-api (code, config, data/store, data/datasets rsynced from firo;
# .venv linked to the box's benchbook-labs venv); results are rsynced back to the same path on firo by
# scripts/api_box_sync.sh (one way; the firo process for the run is stopped first: one writer at a time).
# Same flags as scripts/api_baselines_r69h.sh; resumed once if non-refusal errors are left unanswered.
#   bash scripts/api_box_run.sh <run dir> <cells> <model> <scaffold> <max_tokens> <concurrency> [extra allpairs flags]
set -uo pipefail
W=${WORKDIR:-/home/ubuntu/benchbook-api}; cd $W
[ -f ~/.config/benchbook/env ] && . ~/.config/benchbook/env
run=$1 cells=$2 model=$3 sc=$4 mt=$5 conc=$6; shift 6
export BENCHBOOK_PROVENANCE=$W/results/provenance-api-$(hostname).jsonl
ts() { TZ=America/New_York date '+%a %Y-%m-%d %I:%M:%S %p ET'; }
grep -qF "$run" measurements/runs.yaml || { echo "!! no runs.yaml entry for $run"; exit 80; }
mkdir -p $run logs
for attempt in 1 2; do
  echo "$(ts) start $run attempt $attempt on $(hostname)"
  PYTHONPATH=code .venv/bin/python -m eval.allpairs run --run $run --cells $cells --model $model --mode B --scaffold $sc \
    -k 4 --max-tokens $mt --concurrency $conc "$@" >> logs/eval-$(basename $(dirname $run))-$(basename $run).log 2>&1
  rc=$?
  other=$(python3 - "$run" <<'EOF'
import json, sys, pathlib
run = pathlib.Path(sys.argv[1]); done = set()
if (run / "samples.jsonl").exists():
    done = {json.loads(l)["sample_id"] for l in open(run / "samples.jsonl")}
bad = set()
if (run / "errors.jsonl").exists():
    for l in open(run / "errors.jsonl"):
        e = json.loads(l)
        if e["sample_id"] not in done and not e["error"].startswith("RefusalError"):
            bad.add(e["sample_id"])
print(len(bad))
EOF
)
  echo "$(ts) end $run attempt $attempt rc=$rc samples=$(wc -l < $run/samples.jsonl 2>/dev/null || echo 0) unanswered_non_refusal_errors=$other"
  [ "$other" = "0" ] && break
done
touch $run/.box-done
