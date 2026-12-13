#!/usr/bin/env bash
# Epoch comparison queue 2026-12-13 (Claude; Peter raised the two-epoch run: "Yes, raise it").
# Waits for the per-reply no-case reference run (M52) to finish, then on the one GPU:
#   1 train run-gen3-first-1ep (gen3 SFT-side rows, 1 epoch, decayed)   ~3 h
#   2 train run-gen3-first-2ep (same rows, 2 epochs, decayed)           ~6 h
#   3 val evals of both adapters (same cells and settings as gen3's)    ~3.7 h each
# Kill it any time; checkpoints are kept every 50 steps. On the 4-GPU box, run steps 2 and 3 in parallel instead.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
stop() { bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15; }
D=results/pairs-v1/eval-val
R=$PWD/results
WAIT="$1"
ev() {  # $1 run, $2 cells, $3 scaffold, $4 extra
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $2 --model sft --mode B --scaffold $3 -k 4 \
      --max-tokens 8000 --concurrency 24 $4 >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
train() {  # $1 config, $2 out dir
  say "train $2"
  .venv/bin/python -m training.sft_lora --config $1 --data results/sft/gen3-first/golden.jsonl \
    --eval-data results/sft/gen2/val/golden.jsonl --out $2 > logs/$(basename $2).log 2>&1 \
    || { say "!! train $2 failed"; return 1; }
  chmod -R a-w $2/adapter $2/checkpoint-* 2>/dev/null
  say "train done $2"
}
if [ -n "$WAIT" ]; then while kill -0 "$WAIT" 2>/dev/null; do sleep 30; done; fi
say "M52 run finished"
.venv/bin/python -m eval.nocase_ref_reply score > results/nocase-ref/per-reply/score.md 2>&1 || say "!! M52 score failed"
stop
train code/training/configs/sft_lora.v8-first-1ep.yaml results/sft/run-gen3-first-1ep
train code/training/configs/sft_lora.v8-first-2ep.yaml results/sft/run-gen3-first-2ep
for t in 1ep 2ep; do
  [ -d $R/sft/run-gen3-first-$t/adapter ] || { say "!! no adapter $t"; continue; }
  stop; LORA=$R/sft/run-gen3-first-$t/adapter bash code/inference/serve.sh; up || { say "!! server $t"; continue; }
  ev sft-gen3first$t-v4minB-gen2dist $D/cells-val-gen2dist.json v4min --no-control
  ev sft-gen3first$t-v4minB $D/cells-val-m48.json v4min ""
done
stop
say "epochs queue done"
