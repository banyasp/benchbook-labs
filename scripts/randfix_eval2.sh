#!/usr/bin/env bash
# Random-arm rebuild re-runs, part 2 (M42; Peter 2026-12-12: "sure proceed" on re-running the older checkpoints and the
# API models). The 23 rebuilt val random cells (cells-val-randfix23.json), k = 4, no control, each run with its original
# model, mode, scaffold and max_tokens. Part 1 (scripts/randfix_eval.sh) did base, gen1 and gen2.
#   API (Bedrock), in the background, in parallel with the GPU: luna-v4, haiku55-v4-16k, luna-v4defer-sub100 (4 cells).
#   GPU, one at a time: SFT ckpt-100, ckpt-300, ck100rl1, grpo-pilot1 (Granite LoRAs), then Qwen3.5-9B guided.
# Not re-run: haiku55-v4 (stopped, superseded by -16k), qwen35-v4A (35 replies, abandoned), sft-final-v4bare (stopped;
# writes no YAML), and the eval-val-rlready pilots (30-X1 subset, superseded by M31's full val).
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
D=results/pairs-v1/eval-val
C=$D/cells-val-randfix23.json
R=$PWD/results
PY=.venv/bin/python

api() {  # $1 run, $2 cells, rest: allpairs flags
  local run=$1 cells=$2; shift 2
  say "api start $run"
  $PY -m eval.allpairs run --run $D/$run --cells $cells --no-control -k 4 "$@" >> logs/eval-$run.log 2>&1 \
    && say "api done $run" || say "!! api $run failed"
}
(
  api luna-v4-randfix $C --model luna --mode A --scaffold v4 --max-tokens 8000 --concurrency 8
  api luna-v4defer-sub100-randfix $D/cells-val-sub100-randfix4.json --model luna --mode A --scaffold v4defer --max-tokens 8000 --concurrency 8
  say "api luna done"
) &
(
  api haiku55-v4-16k-randfix $C --model haiku55 --mode A --scaffold v4 --max-tokens 16000 --concurrency 8
  say "api haiku done"
) &

ev() {  # $1 run, $2 lora dir
  bash code/inference/serve.sh --stop >/dev/null 2>&1; bash code/inference/serve_compare.sh --stop >/dev/null 2>&1; sleep 15
  LORA=$2 bash code/inference/serve.sh
  up || { say "!! server did not come up for $1"; return 1; }
  say "eval start $1"
  $PY -m eval.allpairs run --run $D/$1 --cells $C --model sft --mode B --scaffold v4 -k 4 \
      --max-tokens 8000 --concurrency 24 --no-control >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
ev sft-ckpt100-v4B-randfix $R/sft/run-gen1/checkpoint-100
ev sft-ckpt300-v4B-randfix $R/sft/run-gen1/checkpoint-300
ev ck100rl1-v4B-randfix $R/grpo/ck100rl1-20261204/adapter
ev grpo-pilot1-v4B-randfix $R/grpo/pilot1-20261203/adapter

bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
bash code/inference/serve_compare.sh qwen35
if up; then
  say "eval start qwen35-guidedA-randfix"
  $PY -m eval.allpairs run --run $D/qwen35-guidedA-randfix --cells $C --model qwen35 --mode A --scaffold guided -k 4 \
      --concurrency 24 --no-control >> logs/eval-qwen35-guidedA-randfix.log 2>&1 \
      && say "eval done qwen35-guidedA-randfix" || say "!! eval qwen35-guidedA-randfix failed"
else
  say "!! qwen server did not come up"
fi
bash code/inference/serve_compare.sh --stop >/dev/null 2>&1
say "gpu part done; waiting for API runs"
wait
say "randfix2 queue done"
