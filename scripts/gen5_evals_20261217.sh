#!/usr/bin/env bash
# gen5 val evals on firo (Claude subagent, 2026-12-16 ~7 PM ET; Peter's priority order relayed by main ~7 PM ET).
# Replaces the eval half of scripts/gen5_queue_20261216.sh (that queue's bash was stopped after training started; the
# training process itself was left running). Waits for the training process to exit and the adapter to exist, makes the
# run read-only, then on firo's GPU (gen5 adapter served as "sft"), in Peter's order:
#   1  main v4min, frozen .r69h val cells (m48 + no-case control; eval.allpairs skips in_set:false)
#   2  gen2dist .r69h
#   3  no-case, short box prompt (scaffold v4box, --control-only)            [P0C0T1]
#   5  revcomp .r69h
#   6  capability suite (as M44: dnli, bbq 2000, musr cot, faitheval_ua, ifeval) on the gen5 adapter
#   7  styleswap .r69h
# The gpubox's GPU 0 runs the rest in parallel (scripts/gen5_evals_gpubox_20261217.sh): original-cell runs for the gen4
# comparison, the detailed prompt (v4), and gen4 / gen3-first on the changed .r69h cells.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf
L=logs/gen5-evals-20261217.log
say() { echo "$(date -u +%FT%TZ) $*" >> $L; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
D=results/pairs-v1/eval-val
B=data/datasets/pairs-v1/backflip-repair
OUT=results/sft/run-gen5
ev() {  # $1 run, $2 cells, $3 scaffold, rest: extra flags
  local run=$1 cells=$2 sc=$3; shift 3
  say "eval start $run"
  .venv/bin/python -m eval.allpairs run --run $D/$run --cells $cells --model sft --mode B --scaffold $sc -k 4 \
      --max-tokens 8000 --concurrency 24 "$@" >> logs/eval-$run.log 2>&1 && say "eval done $run" || say "!! eval $run failed"
}
say "waiting for the gen5 training process"
while pgrep -f "training.sft_lora.*run-gen5" >/dev/null; do sleep 60; done
[ -f $OUT/adapter/adapter_config.json ] || { say "!! no adapter in $OUT"; exit 1; }
chmod -R a-w $OUT/adapter $OUT/checkpoint-* 2>/dev/null
say "train done $OUT (read-only)"
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
LORA=$PWD/$OUT/adapter bash code/inference/serve.sh >> logs/gen5-evals-serve.log 2>&1
up || { say "!! gen5 server"; exit 1; }
ev sft-gen5-v4minB-r69h $B/cells-val-m48.r69h.json v4min
ev sft-gen5-v4minB-r69h-gen2dist $B/cells-val-gen2dist.r69h.json v4min --no-control
ev sft-gen5-v4boxB-nocase-r69h $B/cells-val-m48.r69h.json v4box --control-only
ev sft-gen5-v4minB-r69h-revcomp $B/cells-val-revcomp.r69h.json v4min --no-control
# 6. capability suite, as M44 (same tasks, items and flags; one model: the gen5 adapter "sft")
export LOCAL_BASE_URL=http://localhost:8000/v1 LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
C=results/capability/m72-gen5-20261217; mkdir -p $C
OFF='{"chat_template_kwargs":{"enable_thinking":false}}'
T=code/eval/capability/analogy_tasks.py
run() { local name=$1 task=$2; shift 2; say "capability start $name"
  .venv-evals/bin/inspect eval $task --model openai-api/local/sft --log-dir $C/$name --max-connections 32 --max-tokens 4096 \
    --no-log-images --display none --extra-body "$OFF" "$@" >> $C/$name.stdout 2>&1 && say "capability done $name" || say "!! capability $name failed"; }
run dnli $T@dnli
run bbq inspect_evals/bbq --sample-shuffle 7 --limit 2000
run musr_cot inspect_evals/musr -T prompt_technique=cot
run faitheval_ua $T@faitheval_ua
run ifeval inspect_evals/ifeval
ev sft-gen5-v4minB-r69h-styleswap $B/cells-val-styleswap.r69h.json v4min --no-control
bash code/inference/serve.sh --stop >/dev/null 2>&1
say "firo gen5 evals done"
