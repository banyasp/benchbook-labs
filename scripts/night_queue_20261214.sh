#!/usr/bin/env bash
# Night/day queue 2026-12-14 (Claude, at Peter's request 2026-12-13 ~21:50 ET: "after you finish the C' candidate evals
# for gen3 and base, please run Qwen and a second seed"). One GPU, sequential. Runs on the box under nohup, so it does
# not need the Claude session to be alive. Each step logs and continues on failure.
#   0. wait for the M53 queue (scripts/epochs_queue_20261213.sh, PID given as $1)
#   1. C' v2 candidates (M54), if results/pairs-v1/eval-val/cells-val-revised-v2.json exists by 07:30 ET:
#        base Granite (v4) and gen3 (v4min) on the 30 val revised cells, plus the same models on the current C' cells
#        are already in base-v4B / sft-gen3-v4minB (paired by X1 and target)
#   2. Qwen 3.5 9B (P8): base Qwen serves -> on-policy not_governed targets (gen3_ng wv) -> val no-case references ->
#        base Qwen val evals (qwenraw, v4) -> assemble + retemplate -> Qwen SFT (v7 config) -> SFT Qwen val evals
#   3. gen3 v1 second seed (P8): sft_lora.v5-wsd-branch-seed1 on results/sft/gen3/golden.jsonl -> val evals
# Stop it with: kill <pid of this script>; bash code/inference/serve.sh --stop   (a running training job is its own
# process: find it with pgrep -af training.sft_lora). Delete nothing.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf
say() { echo "$(date -u +%FT%TZ) $*" >> logs/night-queue-20261214.log; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
stop() { bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15; }
serve() { stop; env "$@" bash code/inference/serve.sh >> logs/night-queue-20261214-serve.log 2>&1; up; }
D=results/pairs-v1/eval-val
R=$PWD/results
ev() {  # $1 run, $2 model, $3 scaffold, $4 cells, $5 extra
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $4 --model $2 --mode B --scaffold $3 -k 4 \
      --max-tokens 8000 --concurrency 24 $5 >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
train() {  # $1 config, $2 data, $3 out, $4 eval data, $5 extra
  say "train $3"
  .venv/bin/python -m training.sft_lora --config $1 --data $2 --eval-data $4 --out $3 $5 \
    > logs/$(basename $3).log 2>&1 || { say "!! train $3 failed"; return 1; }
  chmod -R a-w $3/adapter $3/checkpoint-* $3/branch-* 2>/dev/null
  say "train done $3"
}
WAIT="$1"
if [ -n "$WAIT" ]; then while kill -0 "$WAIT" 2>/dev/null; do sleep 60; done; fi
say "M53 queue finished"

# 1. C' v2 candidates
RV=$D/cells-val-revised-v2.json
DEADLINE=$(date -d "2026-12-14 07:30 EST" +%s)
while [ ! -f $RV ] && [ "$(date +%s)" -lt "$DEADLINE" ]; do sleep 120; done
if [ -f $RV ]; then
  serve LORA= && ev base-v4B-revv2 base v4 $RV --no-control || say "!! base server"
  serve LORA=$R/sft/run-gen3/adapter && ev sft-gen3-v4minB-revv2 sft v4min $RV --no-control || say "!! gen3 server"
else
  say "no C' v2 cells by 07:30 ET: skipped (run later by hand)"
fi

# 2. Qwen 3.5 9B
if serve MODEL=Qwen/Qwen3.5-9B NAME=qwen3.5-9b; then
  say "base Qwen up"
  mkdir -p results/sft/gen3-ng-qwen35
  cp -n results/sft/gen3-ng/cells.json results/sft/gen3-ng/write.jsonl results/sft/gen3-ng-qwen35/
  .venv/bin/python -m pipeline.sft.gen3_ng wv --run results/sft/gen3-ng-qwen35 --model qwen3.5-9b \
    --tokenizer Qwen/Qwen3.5-9B --workers 24 > logs/gen3-ng-qwen35-wv.log 2>&1 && say "qwen targets done" || say "!! qwen targets"
  .venv/bin/python -m eval.nocase_ref run --model qwen3.5-9b --tokenizer Qwen/Qwen3.5-9B --k 5 --workers 24 \
    --cells $D/cells-val-m48.json > logs/nocase-ref-qwen.log 2>&1 && say "qwen refs done" || say "!! qwen refs"
  ev qwenraw-v4B-gen2dist qwenraw v4 $D/cells-val-gen2dist.json --no-control
  ev qwenraw-v4B qwenraw v4 $D/cells-val-m48.json ""
  stop
  if .venv/bin/python -m pipeline.sft.gen3_qwen > logs/gen3-qwen35-assemble.log 2>&1 \
     && .venv/bin/python -m training.retemplate --in results/sft/gen3-qwen35/sft.jsonl --tokenizer Qwen/Qwen3.5-9B \
          --out results/sft/gen3-qwen35/golden.jsonl > logs/gen3-qwen35-retemplate.log 2>&1 \
     && .venv/bin/python -m training.retemplate --in results/sft/gen2/val/sft.jsonl --tokenizer Qwen/Qwen3.5-9B \
          --out results/sft/gen3-qwen35/val-gen2-qwen.jsonl >> logs/gen3-qwen35-retemplate.log 2>&1; then
    say "qwen data ready"
    if train code/training/configs/sft_lora.v7-qwen35-wsd-branch.yaml results/sft/gen3-qwen35/golden.jsonl \
         results/sft/run-gen3-qwen35 results/sft/gen3-qwen35/val-gen2-qwen.jsonl --branch-save; then
      serve MODEL=Qwen/Qwen3.5-9B NAME=qwen3.5-9b LORA=$R/sft/run-gen3-qwen35/adapter LORA_NAME=qwensft && {
        ev qwensft-v4minB-gen2dist qwensft v4min $D/cells-val-gen2dist.json --no-control
        ev qwensft-v4minB qwensft v4min $D/cells-val-m48.json ""; } || say "!! qwen sft server"
    fi
  else
    say "!! qwen data (assemble or retemplate) failed"
  fi
else
  say "!! base Qwen server"
fi
stop

# 3. gen3 v1 second seed
if train code/training/configs/sft_lora.v5-wsd-branch-seed1.yaml results/sft/gen3/golden.jsonl \
     results/sft/run-gen3-seed1 results/sft/gen2/val/golden.jsonl --branch-save; then
  serve LORA=$R/sft/run-gen3-seed1/adapter && {
    ev sft-gen3s1-v4minB-gen2dist sft v4min $D/cells-val-gen2dist.json --no-control
    ev sft-gen3s1-v4minB sft v4min $D/cells-val-m48.json ""; } || say "!! seed1 server"
fi
stop
say "queue done"
