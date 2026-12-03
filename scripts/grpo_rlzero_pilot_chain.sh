#!/usr/bin/env bash
# GRPO RL-zero pilot (2026-12-03, Claude; Peter asked whether RLVR could run without SFT; M27). A dynamics pilot, not
# Peter's RL run. Waits for the given pids (the M21 sweep chain and the two M26 base runs), then:
#   1. picks the prompt format with the most outcome-reward signal for BASE Granite on the 30-X1 val subset (M26:
#      mean P(mixed group of 8) over follows / in-domain flip / flip-transfer / unrelated) among v4, v4chk, v4chkex;
#   2. builds the gen1 RL pool with that prompt (training.rl_data --format; same cells and keys as pool-gen1);
#   3. GRPO from base Granite with a FRESH LoRA (r 16, all linear; KL to base), grpo.v3-tis-batch8.yaml, reward `outcome`,
#      STEPS steps x 8 prompts from all 7 gen1 arms;
#   4. serves the adapter and evaluates it on the 30-X1 subset with the same prompt (k 4, no no-case rows), the cells M26
#      ran base on: before/after.
# Stop: kill $(cat logs/grpo-rlzero1.pid) (training) or pkill -f grpo_rlzero_pilot_chain; serve.sh --stop.
#
#   STEPS=24 nohup bash scripts/grpo_rlzero_pilot_chain.sh <pid> [<pid> ...] > logs/grpo-rlzero1-chain.log 2>&1 &
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
STEPS="${STEPS:-24}"
OUT=results/grpo/rlzero1-20261203
say() { echo "$(date -u +%FT%TZ) $*"; }
wait_up() {
  for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1
}
for p in "$@"; do say "waiting for pid $p"; while kill -0 "$p" 2>/dev/null; do sleep 30; done; done
# M26 runs may have lost samples while the sweep restarted the server: resume them on a plain base server
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 5
bash code/inference/serve.sh; wait_up || { say "!! base server did not come up"; exit 1; }
for v in v4chk v4chkex; do
  .venv/bin/python -m eval.allpairs run --run results/pairs-v1/eval-val-rlready/base-$v-B \
      --cells results/pairs-v1/eval-val/cells-val-rlready30.json --no-control --model base --mode B --scaffold $v \
      -k 4 --max-tokens 8000 --concurrency 12 >> logs/m26-base-$v.log 2>&1
done
.venv/bin/python -m eval.analysis.m26_rlzero_prompts > logs/m26-report.log 2>&1
FMT=$(.venv/bin/python - <<'E'
import json
S = json.load(open("results/pairs-v1/eval-val-rlready/m26-report.json"))
groups = ["follows arms", "in-domain flip", "flip-transfer", "unrelated"]
score = {}
for run, fmt in (("base-v4", "v4"), ("base-v4chk", "v4chk"), ("base-v4chkex", "v4chkex")):
    v = [S[f"{run}|{g}"]["mix8"] for g in groups if f"{run}|{g}" in S]
    if len(v) == len(groups):
        score[fmt] = sum(v) / len(v)
print(max(score, key=score.get) if score else "v4")
E
)
say "prompt format chosen for RL-zero: $FMT"
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 5
POOL=results/rl/pool-gen1-$FMT
if [ "$FMT" = "v4" ]; then POOL=results/rl/pool-gen1; else
  .venv/bin/python -m training.rl_data --out $POOL --format $FMT > logs/rl-pool-$FMT.log 2>&1 || true
fi
say "GRPO RL-zero: $STEPS steps, pool $POOL -> $OUT"
.venv/bin/python -m training.grpo --config code/training/configs/grpo.v3-tis-batch8.yaml --pool $POOL/pool.jsonl \
    --reward outcome --limit $((STEPS * 8)) --max-steps $STEPS --out $OUT > logs/grpo-rlzero1.log 2>&1 &
echo $! > logs/grpo-rlzero1.pid
wait $!
say "GRPO exit $?"
if [ ! -d $OUT/adapter ]; then
  say "!! RL-zero produced no adapter (see logs/grpo-rlzero1.log); falling back to the SFT-start pilot (M24)"
  STEPS=$STEPS exec bash scripts/grpo_pilot_chain.sh
fi
echo "$FMT" > $OUT/prompt_format.txt
chmod -R a-w $OUT/adapter $OUT/checkpoint-* 2>/dev/null   # keep every checkpoint, read-only (Peter, 2026-11-14)
LORA=$OUT/adapter bash code/inference/serve.sh
wait_up || { say "!! server with the RL-zero adapter did not come up"; exit 1; }
.venv/bin/python -m eval.allpairs run --run results/pairs-v1/eval-val-rlready/rlzero1-$FMT-B \
    --cells results/pairs-v1/eval-val/cells-val-rlready30.json --no-control --model sft --mode B --scaffold $FMT \
    -k 4 --max-tokens 8000 --concurrency 12 >> logs/rlready-rlzero1.log 2>&1
say "eval: $(wc -l < results/pairs-v1/eval-val-rlready/rlzero1-$FMT-B/samples.jsonl) replies"
bash code/inference/serve.sh --stop
say "chain done"
