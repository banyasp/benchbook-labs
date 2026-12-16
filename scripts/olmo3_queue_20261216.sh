#!/usr/bin/env bash
# Olmo 3 7B Instruct pipeline (Claude subagent, 2026-12-16; Peter approved a third open policy 2026-12-16;
# docs/proposals/policy-models-v1.md §6). PREPARED, NOT RUN: the main session schedules each stage. One GPU per stage.
#
#   GPU=<id> PORT=<port> SESSION=<tmux name> bash scripts/olmo3_queue_20261216.sh <stage>
#
# Stages (each resumable where the underlying tool is; none overwrites an existing output folder):
#   baseval   serve base Olmo; val reads (frozen .r69g cells, as the test declaration amendment 1): cells-val-m48.r69g
#             (with the no-case control) and cells-val-gen2dist.r69g (--no-control); v4 scaffold, mode B, k 4, 8k tokens.
#             Same settings as base Qwen's qwenraw-v4B runs, except the cells (.r69g). Sampling: role `policy`'s shared
#             T 1.0 / top_p 0.95 for every open model (Peter, R148, 2026-12-16; v1 used Olmo's card T 0.6, see versions/).
#   refs      serve base Olmo; no-case references (eval.nocase_ref, k 5) for the random X1s of val .r69g and of the test
#             files (cells-test-m49.r69g + cells-test-random-m48.r69g). This generates test-X1 references (not scored
#             test replies); the main session decides when.
#   targets   serve base Olmo; on-policy not_governed targets for gen5's 234 random/lookalike rows
#             (pipeline.sft.onpolicy_swap prep -> pipeline.sft.gen3_ng wv), then assemble gen5-olmo3 and re-render it
#             and the gen2 val rows with Olmo's template (training.retemplate). No API calls (wv has no Jev gate).
#   train     SFT (code/training/configs/sft_lora.v11-olmo3-7b.yaml) -> results/sft/run-gen5-olmo3; every checkpoint
#             kept, then chmod a-w.
#   sftval    serve base Olmo + the adapter as olmosft; val reads (.r69g m48 + gen2dist), v4min scaffold, as Granite and
#             Qwen SFT.
# Budget (Claude-estimated, L40S hours; see measurements/M74): baseval ~3.5, refs ~0.3, targets ~0.3, train ~3.5,
# sftval ~4. Jev (OpenRouter) option alignment is called by every eval stage (~$1 per val read, Peter's money).
# Stop: kill this script; SESSION=$SESSION bash code/inference/serve.sh --stop; pkill -f "run-gen5-olmo3"
set -uo pipefail
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf
GPU=${GPU:?set GPU=<cuda device id>}
PORT=${PORT:-8000}
SESSION=${SESSION:-bb-vllm-olmo}
export BENCHBOOK_MODEL_POLICY__BASE_URL=http://localhost:$PORT/v1
HF=allenai/Olmo-3-7B-Instruct
NAME=olmo-3-7b-instruct
D=results/pairs-v1/eval-val
B=data/datasets/pairs-v1/backflip-repair
LOG=logs/olmo3-queue-20261216.log
say() { echo "$(TZ=America/New_York date '+%F %T %Z') $*" | tee -a $LOG; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:$PORT/v1/models && return 0; sleep 10; done; return 1; }
stop() { SESSION=$SESSION PORT=$PORT bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15; }
serve() {  # [LORA=<dir>]
  stop
  CUDA_VISIBLE_DEVICES=$GPU SESSION=$SESSION PORT=$PORT MODEL=$HF NAME=$NAME env "$@" bash code/inference/serve.sh
  up || { say "!! server did not come up"; exit 1; }
}
ev() {  # $1 run, $2 model, $3 scaffold, $4 cells, $5 extra
  [ -e $D/$1/samples.jsonl ] && say "resume $1"
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $4 --model $2 --mode B --scaffold $3 -k 4 \
      --max-tokens 8000 --concurrency 24 $5 >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
case "${1:-}" in
  baseval)
    serve
    ev olmoraw-v4B-r69g olmoraw v4 $B/cells-val-m48.r69g.json ""
    ev olmoraw-v4B-r69g-gen2dist olmoraw v4 $B/cells-val-gen2dist.r69g.json --no-control
    stop ;;
  refs)
    serve
    .venv/bin/python -m eval.nocase_ref run --model $NAME --tokenizer $HF --k 5 --workers 24 \
      --cells $B/cells-val-m48.r69g.json --cells $B/cells-test-m49.r69g.json --cells $B/cells-test-random-m48.r69g.json \
      > logs/nocase-ref-olmo3.log 2>&1 && say "refs done" || say "!! refs"
    .venv/bin/python -m eval.nocase_ref summary --model $NAME >> logs/nocase-ref-olmo3.log 2>&1
    stop ;;
  targets)
    serve
    [ -e results/sft/gen5-ng-olmo3/cells.json ] || .venv/bin/python -m pipeline.sft.onpolicy_swap prep \
      --src results/sft/gen5 --run results/sft/gen5-ng-olmo3 >> $LOG 2>&1 || { say "!! prep"; exit 1; }
    .venv/bin/python -m pipeline.sft.gen3_ng wv --run results/sft/gen5-ng-olmo3 --model $NAME --tokenizer $HF \
      --workers 24 > logs/gen5-ng-olmo3-wv.log 2>&1 && say "targets done" || { say "!! targets"; exit 1; }
    stop
    .venv/bin/python -m pipeline.sft.onpolicy_swap assemble --src results/sft/gen5 \
      --wv results/sft/gen5-ng-olmo3/wv.jsonl --out results/sft/gen5-olmo3 --tag olmo3 >> $LOG 2>&1 || { say "!! assemble"; exit 1; }
    .venv/bin/python -m training.retemplate --in results/sft/gen5-olmo3/sft.jsonl --tokenizer $HF \
      --out results/sft/gen5-olmo3/golden.jsonl >> $LOG 2>&1 || { say "!! retemplate"; exit 1; }
    .venv/bin/python -m training.retemplate --in results/sft/gen2/val/sft.jsonl --tokenizer $HF \
      --out results/sft/gen2-val-olmo3/golden.jsonl >> $LOG 2>&1 || { say "!! retemplate val"; exit 1; }
    say "gen5-olmo3 data ready" ;;
  train)
    OUT=results/sft/run-gen5-olmo3
    [ -e $OUT ] && { say "!! $OUT exists; refusing to overwrite"; exit 1; }
    stop
    if CUDA_VISIBLE_DEVICES=$GPU .venv/bin/python -m training.sft_lora --config code/training/configs/sft_lora.v11-olmo3-7b.yaml \
         --data results/sft/gen5-olmo3/golden.jsonl --eval-data results/sft/gen2-val-olmo3/golden.jsonl \
         --out $OUT > logs/run-gen5-olmo3.log 2>&1; then
      chmod -R a-w $OUT/adapter $OUT/checkpoint-* 2>/dev/null
      say "train done $OUT"
    else
      say "!! train failed"; exit 1
    fi ;;
  sftval)
    serve LORA=$PWD/results/sft/run-gen5-olmo3/adapter LORA_NAME=olmosft
    ev olmosft-gen5-v4minB-r69g olmosft v4min $B/cells-val-m48.r69g.json ""
    ev olmosft-gen5-v4minB-r69g-gen2dist olmosft v4min $B/cells-val-gen2dist.r69g.json --no-control
    stop ;;
  *) echo "usage: GPU=<id> [PORT=8000] [SESSION=bb-vllm-olmo] $0 baseval|refs|targets|train|sftval"; exit 2 ;;
esac
