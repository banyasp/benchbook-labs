#!/usr/bin/env bash
# Test split, opened ONCE (Claude, written 2026-12-13 ~5 AM ET; run only after Peter freezes the recipe, planned Tue 15).
# Cells: data/datasets/pairs-v1/cells-test-m49.json (2,322: every test / eval-only cell with a trace; random arm
# M48-far) + data/datasets/pairs-v1/cells-test-gen2dist.json (601 distinguished / hardneg). k = 4, as val.
# Scoring: allpairs-scoring-v4; unrelated cells against the base policy's no-case reference
# (results/nocase-ref/<model>/refs.jsonl: Granite done for test; Qwen from scripts/sunday_4gpu_runbook.sh A).
# Usage (4-GPU box, one server on :8000 with DP over GPUs 1-3):
#   bash scripts/test_once_runbook.sh base | gen3 <adapter dir> | solo <adapter dir> | qwenbase | qwensft <adapter dir>
# Each writes results/pairs-v1/eval-test/<run>/ and must have a runs.yaml entry first. Never train on these results.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
T=results/pairs-v1/eval-test; mkdir -p $T logs
C1=data/datasets/pairs-v1/cells-test-m49.json; C2=data/datasets/pairs-v1/cells-test-gen2dist.json
serve() { bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 10; CUDA_VISIBLE_DEVICES=1,2,3 DP=3 "$@" bash code/inference/serve.sh; up; }
ev() {  # $1 run, $2 model, $3 scaffold, $4 mode, $5 cells, $6 extra
  say "eval $1"; .venv/bin/python -m eval.allpairs run --run $T/$1 --cells $5 --model $2 --mode $4 --scaffold $3 -k 4 \
    --max-tokens 8000 --concurrency 64 --allow-test-x2 $6 >> logs/eval-test-$1.log 2>&1 && say "done $1" || say "!! $1"; }
case "${1:-}" in
  base) serve env; ev base-v4B base v4 B $C1 ""; ev base-v4B-gen2dist base v4 B $C2 --no-control ;;
  gen3) serve env LORA="${2:?adapter}"; ev sft-gen3-v4minB sft v4min B $C1 ""; ev sft-gen3-v4minB-gen2dist sft v4min B $C2 --no-control ;;
  solo) serve env LORA="${2:?adapter}"; ev sft-solo-v4minB-nocase sft v4min B $C1 --control-only ;;
  qwenbase) serve env MODEL=Qwen/Qwen3.5-9B NAME=qwen3.5-9b; ev qwenraw-v4B qwenraw v4 B $C1 ""; ev qwenraw-v4B-gen2dist qwenraw v4 B $C2 --no-control ;;
  qwensft) serve env MODEL=Qwen/Qwen3.5-9B NAME=qwen3.5-9b LORA="${2:?adapter}" LORA_NAME=qwensft; ev qwensft-v4minB qwensft v4min B $C1 ""; ev qwensft-v4minB-gen2dist qwensft v4min B $C2 --no-control ;;
  *) echo "usage: $0 base|gen3 <adapter>|solo <adapter>|qwenbase|qwensft <adapter>"; exit 2 ;;
esac
