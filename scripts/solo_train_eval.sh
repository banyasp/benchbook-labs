#!/usr/bin/env bash
# solo = the "trained alone" model (Peter, 2026-12-13): no case, no mapping steps; answer-key targets; gen2's recipe.
# gen (base Granite server must be up) -> assemble -> train one epoch (v5-wsd-branch, as gen2) -> serve -> no-case val eval.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
D=results/pairs-v1/eval-val
R=$PWD/results
mkdir -p logs
say "gen"
.venv/bin/python -m pipeline.sft.solo gen --workers 24 > logs/solo-gen.log 2>&1 || { say "!! gen failed"; exit 1; }
say "assemble"
.venv/bin/python -m pipeline.sft.solo assemble > logs/solo-assemble.log 2>&1 || { say "!! assemble failed"; exit 1; }
cat results/sft/solo/report.md
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
say "train"
.venv/bin/python -m training.sft_lora --config code/training/configs/sft_lora.v5-wsd-branch.yaml \
  --data results/sft/solo/golden.jsonl --eval-data results/sft/gen2/val/golden.jsonl --out results/sft/run-solo \
  --branch-save > logs/sft-solo.log 2>&1 || { say "!! train failed"; exit 1; }
chmod -R a-w results/sft/run-solo/adapter results/sft/run-solo/checkpoint-* 2>/dev/null
say "train done"
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
LORA=$R/sft/run-solo/adapter bash code/inference/serve.sh
up || { say "!! server did not come up"; exit 1; }
say "eval start sft-solo-v4minB-nocase"
.venv/bin/python -m eval.allpairs run --run $D/sft-solo-v4minB-nocase --cells $D/cells-val-m48.json --control-only \
    --model sft --mode B --scaffold v4min -k 4 --max-tokens 8000 --concurrency 24 >> logs/eval-sft-solo-v4minB-nocase.log 2>&1 \
  && say "eval done" || say "!! eval failed"
say "solo queue done"
