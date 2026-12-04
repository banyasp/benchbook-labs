#!/usr/bin/env bash
# Overnight GPU queue, 2026-12-04 (Peter: "do RL zero from base and then RL from checkpoint, then come back and finish
# the pilot"). Runs one after another; each step runs even if the previous one failed (logged). Stop everything:
#   pkill -f overnight_20261204; pkill -f grpo_; bash code/inference/serve.sh --stop
#   1. M26 resume + M27 RL-zero from base (scripts/grpo_rlzero_pilot_chain.sh)
#   2. M28 RL from gen1 checkpoint-100 (scripts/grpo_ck100_pilot_chain.sh)
#   3. M24 SFT-start pilot, resumed from its checkpoint-10 (scripts/grpo_pilot_chain.sh, RESUME=...)
cd /home/ubuntu/benchbook-labs
echo $$ > logs/overnight_20261204.pid
say() { echo "$(date -u +%FT%TZ) $*"; }
say "1/3 RL-zero (M26 resume + M27)"; STEPS=24 bash scripts/grpo_rlzero_pilot_chain.sh >> logs/grpo-rlzero1-chain.log 2>&1; say "1/3 exit $?"
say "2/3 RL from checkpoint-100 (M28)"; STEPS=24 bash scripts/grpo_ck100_pilot_chain.sh >> logs/grpo-ck100rl1-chain.log 2>&1; say "2/3 exit $?"
say "3/3 SFT-start pilot resume (M24)"; STEPS=24 RESUME=results/grpo/pilot1-20261203/checkpoint-10 bash scripts/grpo_pilot_chain.sh >> logs/grpo-pilot1-chain.log 2>&1; say "3/3 exit $?"
say "overnight queue done"
