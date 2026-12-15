#!/usr/bin/env bash
# Revised compositions: GPU work after the night queue: val evals of the composed cells and their twins first, then the
# gen4 SFT targets for the revised training rows. Peter (2026-12-15 ~1 AM ET) asked for the gen4 targets; running the
# evals first was Claude's ordering, not Peter's. [Attribution corrected 2026-12-15 4:11 PM ET (AAR 1.6); this header
# used to read "(Peter, 2026-12-15 ~1 AM ET: val evals ... first, then the gen4 SFT targets ...)"; the script had
# finished (logs/revcomp-gpu.log GPU-DONE 11:42 AM ET) and was not running when edited.] Waits for the night queue's "queue done"
# (scripts/night_queue_20261214.sh, PID 3870298; never touched) and for the val eval cells file. Delete nothing.
#   1. base Granite server: base-v4B-revcomp (val composed cells + twins not covered by base-v4B), k 4, --no-control;
#      then the gen4 SFT W+V stage (pipeline.sft.generate wv --run results/sft/gen4/new) if its write stage exists
#   2. gen3 1-epoch adapter (results/sft/run-gen3-first-1ep/adapter): sft-gen3first1ep-v4minB-revcomp, v4min, k 4
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf
say() { echo "$(date -u +%FT%TZ) $*" >> logs/revcomp-gpu.log; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
stop() { bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15; }
serve() { stop; env "$@" bash code/inference/serve.sh >> logs/revcomp-gpu-serve.log 2>&1; up; }
D=results/pairs-v1/eval-val
CELLS=$D/cells-val-revcomp.json
ev() {  # $1 run, $2 model, $3 scaffold
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $CELLS --model $2 --mode B --scaffold $3 -k 4 \
      --max-tokens 8000 --concurrency 24 --no-control >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
say "waiting for the night queue and $CELLS"
until grep -q "queue done" logs/night-queue-20261214.log && [ -f $CELLS ]; do sleep 120; done
say "start"
if serve LORA=; then
  ev base-v4B-revcomp base v4
  if [ -f results/sft/gen4/new/write.done ]; then
    say "sft wv start"
    .venv/bin/python -m pipeline.sft.generate wv --run results/sft/gen4/new --workers 16 > logs/gen4-new-wv.log 2>&1 \
      && say "sft wv done" || say "!! sft wv failed"
  else
    say "sft write stage not done; wv skipped (run by hand)"
  fi
else
  say "!! base server"
fi
if serve LORA=results/sft/run-gen3-first-1ep/adapter; then
  ev sft-gen3first1ep-v4minB-revcomp sft v4min
else
  say "!! gen3-1ep server"
fi
stop
say "GPU-DONE"
