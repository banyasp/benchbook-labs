#!/usr/bin/env bash
# Random-arm rebuild re-runs (O46/R111, Peter 2026-12-11: "rebuild them"; measurement M42).
# The 23 val random cells whose served case was test-split now serve a train case (pipeline.datasets.random_split_fix).
# Re-run only those 23 cells (k = 4, no control) for base, gen1 and gen2, with each run's original scaffold. The other
# 38 random cells and the no-case control replies are reused from the original runs. gen1-min gets the fixed cells
# through its own full val run (sft-gen1min-v4minB started after the rewrite).
# Waits for scripts/gen1min_train_eval.sh to finish (it holds the GPU).
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
D=results/pairs-v1/eval-val
C=$D/cells-val-randfix23.json
R=$PWD/results
while pgrep -f "scripts/gen1min_train_eval.sh" >/dev/null; do sleep 60; done
say "gen1-min queue finished; starting random-arm re-runs"
ev() {  # $1 run, $2 lora dir ('' = base), $3 model, $4 scaffold
  bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
  if [ -n "$2" ]; then LORA=$2 bash code/inference/serve.sh; else bash code/inference/serve.sh; fi
  up || { say "!! server did not come up for $1"; return 1; }
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $C --model $3 --mode B --scaffold $4 -k 4 \
      --max-tokens 8000 --concurrency 24 --no-control >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
ev base-v4B-randfix "" base v4
ev sft-final-v4B-randfix $R/sft/run-gen1/adapter sft v4
ev sft-gen2-v4minB-randfix $R/sft/run-gen2/adapter sft v4min
say "randfix queue done"
