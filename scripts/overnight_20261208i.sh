#!/usr/bin/env bash
# Queue i (2026-12-08, Claude): M36 truncation curve on base and SFT final, AFTER queue h ends (delays nothing).
# trunc_fe/fm/ce/cm: keep the reply through one step, prefill the verdict (eval.faithfulness_v4). ~20-40 min per model.
# Waits for "queue h done" (or a failure line ending queue h) in logs/overnight-20261208h.log.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
D=results/pairs-v1/eval-val
R=$PWD/results
say "waiting for queue h"
until grep -q "queue h done" logs/overnight-20261208h.log; do sleep 120; done
trunc() {  # $1 run name, $2 adapter served as sft
  bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
  LORA=$2 bash code/inference/serve.sh
  up || { say "!! server for $1 did not come up"; return 1; }
  say "trunc start $1"
  .venv/bin/python -m eval.faithfulness_v4 run --run $D/$1 --per-arm 30 --concurrency 32 \
      --interventions trunc_fe trunc_fm trunc_ce trunc_cm >> logs/faith-v4-$1.log 2>&1 \
    && say "trunc done $1" || say "!! trunc $1 failed"
}
trunc sft-final-v4B $R/sft/run-gen1/adapter
trunc base-v4B $R/sft/run-gen1/adapter
.venv/bin/python -m eval.faithfulness_v4 report --runs $D/base-v4B $D/sft-final-v4B --out $D/faith-v4-trunc-report.md > /dev/null 2>&1
say "queue i done"
