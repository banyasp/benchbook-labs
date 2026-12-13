#!/usr/bin/env bash
# Sunday 2026-12-13, 4-GPU box (g6e.24xlarge) runbook (Claude, written the night before; nothing here decides the
# mixture or RL). One vLLM server on :8000 (the clients' fixed port), data-parallel on GPUs 1-3; training on GPU 0.
#   phase A  GPU0: gen3 v1 second seed (Granite, sft_lora.v5-wsd-branch-seed1)        [~3.5 h]
#            GPU1: the "trained alone" (solo) SFT, if the night queue did not finish it (skipped if
#                  results/sft/run-solo/adapter exists)                                      [~3 h]
#            GPU2-3: base Qwen 3.5 9B (DP=2): on-policy not_governed targets for Qwen's gen3 copy
#                    (gen3_ng wv --run results/sft/gen3-ng-qwen35 --tokenizer Qwen/Qwen3.5-9B), then Qwen no-case
#                    references for val + test (eval.nocase_ref --model qwen3.5-9b)        [~1 h]
#   phase B  GPU2: Qwen SFT on the gen3 mixture (gen3_qwen -> retemplate -> sft_lora.v7-qwen35-wsd-branch) [~4-5 h]
#            GPU3: base Granite free for the ladder / test evals (GPU0 gen3 seed 1 and GPU1 solo may still train).
# Usage: bash scripts/sunday_4gpu_runbook.sh A   then   bash scripts/sunday_4gpu_runbook.sh B
# First check: nvidia-smi shows 4 GPUs; the night queue (scripts/night_queue_20261212.sh) has finished or been stopped
# (if it was stopped during solo training, delete nothing: solo restarts from scratch into results/sft/run-solo-b).
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
mkdir -p logs
case "${1:-}" in
A)
  [ "$(nvidia-smi -L | wc -l)" -ge 4 ] || { echo "need 4 GPUs"; exit 1; }
  say "A: gen3 seed 1 on GPU0"
  CUDA_VISIBLE_DEVICES=0 nohup .venv/bin/python -m training.sft_lora --config code/training/configs/sft_lora.v5-wsd-branch-seed1.yaml \
    --data results/sft/gen3/golden.jsonl --eval-data results/sft/gen2/val/golden.jsonl --out results/sft/run-gen3-seed1 \
    --branch-save > logs/run-gen3-seed1.log 2>&1 &
  if [ ! -f results/sft/run-solo/adapter/adapter_config.json ]; then
    SOLO=results/sft/run-solo; [ -e $SOLO ] && SOLO=results/sft/run-solo-b     # an interrupted run's folder is kept
    say "A: solo SFT on GPU1 -> $SOLO"
    CUDA_VISIBLE_DEVICES=1 nohup .venv/bin/python -m training.sft_lora --config code/training/configs/sft_lora.v5-wsd-branch.yaml \
      --data results/sft/solo/golden.jsonl --eval-data results/sft/gen2/val/golden.jsonl --out $SOLO \
      --branch-save > logs/$(basename $SOLO).log 2>&1 &
  fi
  say "A: base Qwen on GPU2-3"
  bash code/inference/serve.sh --stop >/dev/null 2>&1; bash code/inference/serve_compare.sh --stop >/dev/null 2>&1; sleep 10
  # serve.sh, not serve_compare.sh: only serve.sh passes DP and CUDA_VISIBLE_DEVICES through. The Granite reasoning
  # parser it loads only affects /chat replies; the targets and references use /completions with a rendered prompt.
  CUDA_VISIBLE_DEVICES=2,3 DP=2 MODEL=Qwen/Qwen3.5-9B NAME=qwen3.5-9b bash code/inference/serve.sh
  up || { say "!! qwen server"; exit 1; }
  mkdir -p results/sft/gen3-ng-qwen35
  cp -n results/sft/gen3-ng/cells.json results/sft/gen3-ng/write.jsonl results/sft/gen3-ng-qwen35/
  .venv/bin/python -m pipeline.sft.gen3_ng wv --run results/sft/gen3-ng-qwen35 --model qwen3.5-9b \
    --tokenizer Qwen/Qwen3.5-9B --workers 24 > logs/gen3-ng-qwen35-wv.log 2>&1 && say "qwen targets done" || say "!! qwen targets"
  .venv/bin/python -m eval.nocase_ref run --model qwen3.5-9b --tokenizer Qwen/Qwen3.5-9B --k 5 --workers 24 \
    --cells results/pairs-v1/eval-val/cells-val-m48.json --cells data/datasets/pairs-v1/cells-test-random-m48.json \
    > logs/nocase-ref-qwen.log 2>&1 && say "qwen refs done" || say "!! qwen refs"
  say "A done (gen3 seed 1 still training: logs/run-gen3-seed1.log)" ;;
B)
  .venv/bin/python -m pipeline.sft.gen3_qwen > logs/gen3-qwen35-assemble.log 2>&1 || { say "!! gen3_qwen"; exit 1; }
  .venv/bin/python -m training.retemplate --in results/sft/gen3-qwen35/sft.jsonl --tokenizer Qwen/Qwen3.5-9B \
    --out results/sft/gen3-qwen35/golden.jsonl > logs/gen3-qwen35-retemplate.log 2>&1 || { say "!! retemplate"; exit 1; }
  bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 10
  say "B: Qwen SFT on GPU2"
  CUDA_VISIBLE_DEVICES=2 nohup .venv/bin/python -m training.sft_lora --config code/training/configs/sft_lora.v7-qwen35-wsd-branch.yaml \
    --data results/sft/gen3-qwen35/golden.jsonl --out results/sft/run-gen3-qwen35 --branch-save > logs/run-gen3-qwen35.log 2>&1 &
  CUDA_VISIBLE_DEVICES=3 bash code/inference/serve.sh
  up && say "B: base Granite up on GPU3 for the ladder / evals" ;;
*) echo "usage: $0 A|B"; exit 2 ;;
esac
