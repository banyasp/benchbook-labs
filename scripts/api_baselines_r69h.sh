#!/usr/bin/env bash
# API baselines on .r69h cells (test declaration amendment 2k): GPT-6 Luna, Amazon Nova 2 Lite, Claude Haiku 5.5, all on
# Bedrock, each with P0 = scaffold v4box and P1 = scaffold v4, case cells + no-case row, val then test.
# Written 2026-12-17 by a Claude subagent (for main). Runs on firo, no GPU; Jev judge inline (OpenRouter).
#
#   nohup bash scripts/api_baselines_r69h.sh <model> <P0|P1> >> logs/api-baselines-<model>-<P>.log 2>&1 &
#
# v2 (2026-12-17 ~11:5x AM ET): PHASES=test runs only the test half (started in parallel with the val chains after
# Peter's OK); v1 val chains then stop after val because logs/STOP-api-test exists (v1: scripts/versions/).
# One chain per model x condition: val main cells, val gen2dist, then (only after logs/GO-api-test exists) test m49 with
# the no-case control, test gen2dist. eval.allpairs resumes, so re-running the script only generates missing replies.
# Refuses a run without a measurements/runs.yaml entry. Settings: mode B, k 4, cells as the open-model -r69h runs;
# max_tokens 8000 (Luna, Nova 2 Lite; as their existing r69h runs) and 16000 for Haiku (M34: at 8k Haiku's thinking used
# the budget and 17% of replies had no verdict). Sampling: provider default where Bedrock rejects sampling params (GPT-6,
# Claude 5.x: llm.NO_TEMPERATURE); temperature 1.0 for Nova 2 Lite (config/models.yaml role).
# Val P0 for Luna and Nova runs --no-control: their val P0 no-case row already exists (luna/nova2lite-v4boxB-nocase-r69h,
# same cells file, scaffold, mode, k, max_tokens, equities; 300 samples each, scoring v5.3).
# Provider blocks (RefusalError: content filter) stay in <run>/errors.jsonl and are counted, never dropped silently.
# A run with non-refusal errors (throttle exhaustion, timeouts) is resumed once; blocked items are then re-asked too.
set -uo pipefail
cd /home/ubuntu/benchbook-labs
model=$1 cond=$2
CONC=${CONC:-16}
case $model in haiku55) MT=16000 ;; luna|nova2lite) MT=8000 ;; *) echo "unknown model $model"; exit 2 ;; esac
case $cond in P0) SC=v4box; TAG=v4boxB ;; P1) SC=v4; TAG=v4B ;; *) echo "cond P0|P1"; exit 2 ;; esac
CD=data/datasets/pairs-v1/backflip-repair
VM=$CD/cells-val-m48.r69h.json; VG=$CD/cells-val-gen2dist.r69h.json
TM=$CD/cells-test-m49.r69h-rf4.json; TG=$CD/cells-test-gen2dist.r69h.json
V=results/pairs-v1/eval-val; T=results/pairs-v1/eval-test
ts() { TZ=America/New_York date '+%a %Y-%m-%d %I:%M:%S %p ET'; }

ev() {   # ev <run dir> <cells> [extra allpairs flags]
  local run=$1 cells=$2; shift 2
  grep -qF "$run" measurements/runs.yaml || { echo "!! no runs.yaml entry for $run"; return 80; }
  mkdir -p $run
  for attempt in 1 2; do
    echo "$(ts) start $run attempt $attempt"
    env PYTHONPATH=code .venv/bin/python -m eval.allpairs run --run $run --cells $cells --model $model --mode B \
      --scaffold $SC -k 4 --max-tokens $MT --concurrency $CONC "$@" >> logs/eval-$(basename $(dirname $run))-$(basename $run).log 2>&1
    local rc=$?
    local n=$(wc -l < $run/samples.jsonl 2>/dev/null || echo 0)
    local other=$(python3 - "$run" <<'EOF'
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
    echo "$(ts) end $run attempt $attempt rc=$rc samples=$n unanswered_non_refusal_errors=$other"
    [ "$other" = "0" ] && break
  done
}

if [ "${PHASES:-val+test}" != test ]; then
  if [ $cond = P0 ] && [ $model != haiku55 ]; then VNC=--no-control; else VNC=; fi
  ev $V/$model-$TAG-r69h $VM $VNC
  ev $V/$model-$TAG-r69h-gen2dist $VG --no-control
  echo "$(ts) val done for $model $cond; waiting for logs/GO-api-test before test"
  [ "${PHASES:-val+test}" = val ] && exit 0
fi
until [ -f logs/GO-api-test ]; do sleep 60; done
[ "${PHASES:-val+test}" != test ] && [ -f logs/STOP-api-test ] && { echo "$(ts) STOP-api-test present: test runs by a PHASES=test chain"; exit 0; }
ev $T/$model-$TAG-r69h $TM --allow-test-x2
ev $T/$model-$TAG-r69h-gen2dist $TG --no-control --allow-test-x2
echo "$(ts) all done for $model $cond"
