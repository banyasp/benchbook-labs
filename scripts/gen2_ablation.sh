#!/usr/bin/env bash
# Prompt-vs-data ablation (2026-12-11, Claude): gen2 adapter + v4 prompt; gen1 adapter + v4min; follows-type arms only.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
D=results/pairs-v1/eval-val
R=$PWD/results
ev() {
  bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
  LORA=$2 bash code/inference/serve.sh
  up || { say "!! server for $1 did not come up"; return 1; }
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $D/cells-val-followsarms.json --model sft --mode B --scaffold $3 -k 4 \
      --max-tokens 8000 --concurrency 24 --no-control >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
ev sft-gen2-v4B-followsarms $R/sft/run-gen2/adapter v4
ev sft-final-v4minB-followsarms $R/sft/run-gen1/adapter v4min
say "ablation done"
