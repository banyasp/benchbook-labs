#!/usr/bin/env bash
# gen2 queue (2026-12-11, Claude; gen2 approved by Peter): after grounding + the base gen2dist eval finish,
# map grounded completions -> assemble gen2 -> train one epoch (70/30 branch) -> evals:
#   gen2 adapter, v4min, main val grid (k=4, with the no-case control); gen2 adapter on the gen2 distinguished/hardneg
#   cells; gen1 SFT final (v4) on the same cells. runs.yaml entries: run-gen2, sft-gen2-v4minB(-gen2dist),
#   sft-final-v4B-gen2dist.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
D=results/pairs-v1/eval-val
R=$PWD/results
say "waiting for grounding and the base gen2dist eval"
while ps -eo args | grep -q "[p]ipeline.sft.ground run" || ps -eo args | grep -q "[b]ase-v4B-gen2dist"; do sleep 60; done
say "map grounded completions"
.venv/bin/python -m pipeline.sft.ground_map --run results/sft/gen2/ground-full --out results/sft/gen2/ground-map.jsonl \
  > logs/gen2-ground-map.log 2>&1 || { say "!! ground_map failed"; exit 1; }
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
say "assemble"
.venv/bin/python -m pipeline.sft.gen2_assemble --out results/sft/gen2 --ground results/sft/gen2/ground-map.jsonl \
  > logs/gen2-assemble.log 2>&1 || { say "!! assemble failed"; exit 1; }
say "train"
.venv/bin/python -m training.sft_lora --config code/training/configs/sft_lora.v5-wsd-branch.yaml \
  --data results/sft/gen2/golden.jsonl --eval-data results/sft/gen2/val/golden.jsonl --out results/sft/run-gen2 \
  --branch-save > logs/sft-gen2.log 2>&1 || { say "!! train failed"; exit 1; }
chmod -R a-w results/sft/run-gen2/adapter results/sft/run-gen2/checkpoint-* 2>/dev/null
say "train done"
ev() {  # $1 run, $2 adapter, $3 cells, $4 scaffold, $5 extra
  bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
  LORA=$2 bash code/inference/serve.sh
  up || { say "!! server for $1 did not come up"; return 1; }
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $3 --model sft --mode B --scaffold $4 -k 4 \
      --max-tokens 8000 --concurrency 24 $5 >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
ev sft-gen2-v4minB-gen2dist $R/sft/run-gen2/adapter $D/cells-val-gen2dist.json v4min --no-control
ev sft-gen2-v4minB $R/sft/run-gen2/adapter $D/cells-val.json v4min ""
ev sft-final-v4B-gen2dist $R/sft/run-gen1/adapter $D/cells-val-gen2dist.json v4 --no-control
say "gen2 queue done"
