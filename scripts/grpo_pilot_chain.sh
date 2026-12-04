#!/usr/bin/env bash
# GRPO pilot 1 (2026-12-03, Claude; a dynamics pilot, NOT Peter's RL run: the reward, data split and KL are his
# decisions, docs/RL-RECIPE-2026-12-03.md). Waits for a pid (the GPU must be free), then:
#   1. GRPO from the gen1 final adapter, config grpo.v3-tis-batch8.yaml (Dr. GRPO, G 8, 8 prompts/step, TIS 2, beta 0.04,
#      lr 1e-5), reward preset `outcome`, on gen1 pool rows of the arms that still give signal (M21): neighbor, transfer,
#      same_domain_flip, transfer_flip, random (own case and non-flip edit are saturated). STEPS optimizer steps.
#   2. Serves the pilot adapter and evaluates it on the 30-X1 val subset (cells-val-rlready30.json, k 4), the cells
#      M17 (final adapter) and M21 part B (checkpoints 100/200) also cover: the before/after comparison.
# Stop any time: kill the pid in logs/grpo-pilot1.pid; every checkpoint (every 10 steps) is kept.
# Resume (2026-12-04): RESUME=results/grpo/pilot1-20261203/checkpoint-10 resumes that run in place (same data and flags).
#
#   STEPS=24 nohup bash scripts/grpo_pilot_chain.sh [wait_pid] > logs/grpo-pilot1-chain.log 2>&1 &
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
STEPS="${STEPS:-24}"
OUT=results/grpo/pilot1-20261203
say() { echo "$(date -u +%FT%TZ) $*"; }
wait_up() {
  for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1
}
if [ -n "$1" ]; then say "waiting for pid $1"; while kill -0 "$1" 2>/dev/null; do sleep 30; done; fi
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 5
say "GRPO pilot: $STEPS steps -> $OUT"
.venv/bin/python -m training.grpo --config code/training/configs/grpo.v3-tis-batch8.yaml \
    --sft-adapter results/sft/run-gen1/adapter --reward outcome \
    --arms neighbor,transfer,same_domain_flip,transfer_flip,random --limit $((STEPS * 8)) --max-steps $STEPS \
    --out $OUT ${RESUME:+--resume-from $RESUME} >> logs/grpo-pilot1.log 2>&1 &
echo $! > logs/grpo-pilot1.pid
wait $!
rc=$?
say "GRPO exit $rc"
[ -d $OUT/adapter ] || { say "!! no adapter; stopping"; exit 1; }
chmod -R a-w $OUT/adapter $OUT/checkpoint-* 2>/dev/null   # keep every checkpoint, read-only (Peter, 2026-11-14)
LORA=$OUT/adapter bash code/inference/serve.sh
wait_up || { say "!! server with the pilot adapter did not come up"; exit 1; }
.venv/bin/python -m eval.allpairs run --run results/pairs-v1/eval-val-rlready/grpo-pilot1-v4B \
    --cells results/pairs-v1/eval-val/cells-val-rlready30.json --model sft --mode B --scaffold v4 \
    -k 4 --max-tokens 8000 --concurrency 12 >> logs/rlready-grpo-pilot1.log 2>&1
say "eval: $(wc -l < results/pairs-v1/eval-val-rlready/grpo-pilot1-v4B/samples.jsonl) replies"
bash code/inference/serve.sh --stop
say "chain done"
