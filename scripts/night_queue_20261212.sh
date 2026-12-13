#!/usr/bin/env bash
# Night queue 2026-12-12 (Claude; Peter: "proceed with gen3 training as appropriate, use your best judgment").
# 1 wait for solo gen -> assemble; 2 gen3 v1 train (gen2 recipe) -> val evals; 3 solo train -> no-case val eval;
# 4 random arm on the 26 M48-replaced val cells for base / gen1 / gen2 (so the unrelated bin uses all far cells).
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
stop() { bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15; }
D=results/pairs-v1/eval-val
R=$PWD/results
GP="$1"
ev() {  # $1 run, $2 cells, $3 scaffold, $4 extra
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $2 --model sft --mode B --scaffold $3 -k 4 \
      --max-tokens 8000 --concurrency 24 $4 >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
train() {  # $1 data dir, $2 out dir
  say "train $2"
  .venv/bin/python -m training.sft_lora --config code/training/configs/sft_lora.v5-wsd-branch.yaml \
    --data $1/golden.jsonl --eval-data results/sft/gen2/val/golden.jsonl --out $2 --branch-save > logs/$(basename $2).log 2>&1 \
    || { say "!! train $2 failed"; return 1; }
  chmod -R a-w $2/adapter $2/checkpoint-* 2>/dev/null
  say "train done $2"
}
if [ -n "$GP" ]; then while kill -0 "$GP" 2>/dev/null; do sleep 15; done; fi
say "solo gen finished"
.venv/bin/python -m pipeline.sft.solo assemble > logs/solo-assemble.log 2>&1 || say "!! solo assemble failed"
stop
train results/sft/gen3 results/sft/run-gen3 && {
  LORA=$R/sft/run-gen3/adapter bash code/inference/serve.sh; up || { say "!! server (gen3)"; exit 1; }
  ev sft-gen3-v4minB-gen2dist $D/cells-val-gen2dist.json v4min --no-control
  ev sft-gen3-v4minB $D/cells-val-m48.json v4min ""
  stop; }
train results/sft/solo results/sft/run-solo && {
  LORA=$R/sft/run-solo/adapter bash code/inference/serve.sh; up || { say "!! server (solo)"; exit 1; }
  ev sft-solo-v4minB-nocase $D/cells-val-m48.json v4min --control-only
  stop; }
RC=$D/cells-val-m48-randreplaced.json
LORA=$R/sft/run-gen2/adapter bash code/inference/serve.sh; up && ev sft-gen2-v4minB-m48rand $RC v4min --no-control; stop
LORA=$R/sft/run-gen1/adapter bash code/inference/serve.sh; up && ev sft-final-v4B-m48rand $RC v4 --no-control; stop
bash code/inference/serve.sh; up && {
  say "eval start base-v4B-m48rand"
  .venv/bin/python -m eval.allpairs run --run $D/base-v4B-m48rand --cells $RC --model base --mode B --scaffold v4 -k 4 \
      --max-tokens 8000 --concurrency 24 --no-control >> logs/eval-base-v4B-m48rand.log 2>&1 && say "eval done base-v4B-m48rand"; }
say "night queue done"
