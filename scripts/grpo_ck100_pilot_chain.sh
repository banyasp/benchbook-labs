#!/usr/bin/env bash
# GRPO from SFT gen1 checkpoint-100 (2026-12-04, Claude; Peter: "RL from checkpoint" after RL-zero; M28). A pilot, not
# Peter's RL run. Checkpoint-100 (800 of 2,210 gen1 rows seen) already gets most flips right but leaves the most RL
# signal of the gen1 checkpoints (M21 part B: P(mixed group of 8) 35.6% vs 18.7% for the final adapter).
#   1. GRPO from checkpoint-100 (trainable; KL reference = checkpoint-100 frozen), grpo.v3-tis-batch8.yaml, reward
#      `outcome`, STEPS x 8 prompts from all 7 gen1 arms of the v4 pool (the same arms as the RL-zero pilot, M27).
#   2. Eval on the 30-X1 subset with the SFT prompt (v4), k 4, WITH no-case rows: the same cells and settings as
#      M21 part B's checkpoint-100 run, so before/after compare directly.
# Stop: kill $(cat logs/grpo-ck100rl1.pid) or pkill -f grpo_ck100_pilot_chain; serve.sh --stop.
#
#   STEPS=24 nohup bash scripts/grpo_ck100_pilot_chain.sh > logs/grpo-ck100rl1-chain.log 2>&1 &
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
STEPS="${STEPS:-24}"
OUT=results/grpo/ck100rl1-20261204
say() { echo "$(date -u +%FT%TZ) $*"; }
wait_up() {
  for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1
}
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 5
say "GRPO from checkpoint-100: $STEPS steps -> $OUT"
.venv/bin/python -m training.grpo --config code/training/configs/grpo.v3-tis-batch8.yaml \
    --sft-adapter results/sft/run-gen1/checkpoint-100 --reward outcome --limit $((STEPS * 8)) --max-steps $STEPS \
    --out $OUT >> logs/grpo-ck100rl1.log 2>&1 &
echo $! > logs/grpo-ck100rl1.pid
wait $!
say "GRPO exit $?"
[ -d $OUT/adapter ] || { say "!! no adapter; stopping"; exit 1; }
chmod -R a-w $OUT/adapter $OUT/checkpoint-* 2>/dev/null   # keep every checkpoint, read-only (Peter, 2026-11-14)
LORA=$OUT/adapter bash code/inference/serve.sh
wait_up || { say "!! server with the adapter did not come up"; exit 1; }
.venv/bin/python -m eval.allpairs run --run results/pairs-v1/eval-val-rlready/ck100rl1-v4B \
    --cells results/pairs-v1/eval-val/cells-val-rlready30.json --model sft --mode B --scaffold v4 \
    -k 4 --max-tokens 8000 --concurrency 12 >> logs/rlready-ck100rl1.log 2>&1
say "eval: $(wc -l < results/pairs-v1/eval-val-rlready/ck100rl1-v4B/samples.jsonl) replies"
bash code/inference/serve.sh --stop
say "chain done"
