#!/usr/bin/env bash
# Style-swapped probe evals (R136 option (b) instrument; coordinator 2026-12-15 ~3 AM ET). A separate script rather than an
# edit of scripts/revcomp_gpu_20261215.sh, which is a running bash process that reads its file lazily. Waits for that
# script (PID given as $1; default 473354) to exit, then: base Granite (v4) and the gen3 1-epoch adapter (v4min) on
# results/pairs-v1/eval-val/cells-val-styleswap.json, k 4, --no-control. Controls (the original twin cells) are already
# in base-v4B / sft-gen3first1ep-v4minB and the *-revcomp runs. Delete nothing.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf
say() { echo "$(date -u +%FT%TZ) $*" >> logs/styleswap-gpu.log; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
stop() { bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15; }
serve() { stop; env "$@" bash code/inference/serve.sh >> logs/styleswap-gpu-serve.log 2>&1; up; }
D=results/pairs-v1/eval-val
CELLS=$D/cells-val-styleswap.json
ev() {  # $1 run, $2 model, $3 scaffold
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $CELLS --model $2 --mode B --scaffold $3 -k 4 \
      --max-tokens 8000 --concurrency 24 --no-control >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
WAIT="${1:-473354}"
say "waiting for PID $WAIT (scripts/revcomp_gpu_20261215.sh) and $CELLS"
while kill -0 "$WAIT" 2>/dev/null || [ ! -f $CELLS ]; do sleep 120; done
say "start"
if serve LORA=; then ev base-v4B-styleswap base v4; else say "!! base server"; fi
if serve LORA=results/sft/run-gen3-first-1ep/adapter; then ev sft-gen3first1ep-v4minB-styleswap sft v4min; else say "!! gen3-1ep server"; fi
stop
say "STYLESWAP-GPU-DONE"
