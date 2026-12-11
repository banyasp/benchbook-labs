#!/usr/bin/env bash
# gen1-min (2026-12-11, Peter's request): gen1's rows with the one-line prompt, gen2's recipe -> evals (M41).
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
D=results/pairs-v1/eval-val
R=$PWD/results
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
say "assemble"
.venv/bin/python -m pipeline.sft.gen2_assemble --gen1-only --out results/sft/gen1-min > logs/gen1min-assemble.log 2>&1 \
  || { say "!! assemble failed"; exit 1; }
say "train"
.venv/bin/python -m training.sft_lora --config code/training/configs/sft_lora.v5-wsd-branch.yaml \
  --data results/sft/gen1-min/golden.jsonl --eval-data results/sft/gen2/val/golden.jsonl --out results/sft/run-gen1-min \
  --branch-save > logs/sft-gen1-min.log 2>&1 || { say "!! train failed"; exit 1; }
chmod -R a-w results/sft/run-gen1-min/adapter results/sft/run-gen1-min/checkpoint-* 2>/dev/null
say "train done"
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
LORA=$R/sft/run-gen1-min/adapter bash code/inference/serve.sh
up || { say "!! server did not come up"; exit 1; }
ev() {  # $1 run, $2 cells, $3 extra
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $2 --model sft --mode B --scaffold v4min -k 4 \
      --max-tokens 8000 --concurrency 24 $3 >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
ev sft-gen1min-v4minB-followsarms $D/cells-val-followsarms.json --no-control
ev sft-gen1min-v4minB-gen2dist $D/cells-val-gen2dist.json --no-control
ev sft-gen1min-v4minB $D/cells-val.json ""
say "gen1-min queue done"
