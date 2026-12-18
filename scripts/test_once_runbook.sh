#!/usr/bin/env bash
# v11 (Claude subagent, 2026-12-18 3:14 AM ET): amendment 2r reads qwenbase-/llamabase-/olmobase-v4box-noeq-nocase (base
# model, box prompt, no case, --equities none; as base-v4box-noeq-nocase); v10 in scripts/versions/.
# v10 (Claude subagent, 2026-12-18 2:48 AM ET): amendment 2q read olmobase-v4 (base Olmo 3 7B Instruct, detailed
# prompt v4, with the no-case control; served with REASONING_PARSER=none); v9 in scripts/versions/.
# v9 (Claude subagent, 2026-12-18 2:46 AM ET): amendment 2p read llamabase-v4 (base Llama 3.1 8B Instruct, detailed
# prompt v4, with the no-case control; served with REASONING_PARSER=none); v8 in scripts/versions/.
# Test split, opened ONCE. v8 (Claude subagent, 2026-12-17 ~11:57 AM ET): amendment 2l read base-v4box-noeq (base Granite,
# box prompt, case cells only, --equities none; no-case E0 row = base-v4box-noeq-nocase); v7 in scripts/versions/.
# Test split, opened ONCE. v7 (Claude subagent, 2026-12-17 ~11:25 AM ET): amendment 2i + Peter's exception (trained models'
# NO-CASE row is read with the box prompt; case cells never): box no-case-only reads for each trained model, and the Qwen /
# Llama P1 adapters' v4 reads (run-gen5-qwen35-p1 / run-gen5-llama31-p1, served as qwensft / llamasft); v6 in scripts/versions/.
# v6 (Claude subagent, 2026-12-17 ~11:30 AM ET): amendments 2g/2h reads gen5p1-v4 (new Granite
# adapter run-gen5-p1, trained on gen5 rows with the v4 prompt, inferred with v4: H6's P1-trained arm), llamasft-v4min and
# olmosft3b-v4min (trained P0 evaluated with its training prompt); v5 in scripts/versions/. v2 (Claude, GPU-queue executor, 2026-12-16 7:25 PM ET): amendment-2 cells and runs (audit RF1,
# RF4). v5 (2026-12-17 ~9:11 AM ET): olmosft3b-v4box (O92 retrain). v4 (2026-12-17 ~9 AM ET): Olmo/Llama base+SFT v4box reads (amendment 2e). v3 (7:50 PM ET): runs.yaml check on the run stem (parts), non-zero exit if any read fails. v4 (9:06 PM ET,
# amendment 2d): read base-v4box-noeq-nocase (H0's E0 arm: no case, --equities none); v3 in scripts/versions/. v1 (pre-amendment cells, one local DP=3 server) is scripts/versions/test_once_runbook.v1-pre-amendment-cells.sh.
#
# Declared in docs/TEST-DECLARATION-2026-12-15.md (amendments 1, 1a, 1b, 2, 2a, 2d):
#   cells  M = data/datasets/pairs-v1/backflip-repair/cells-test-m49.r69h-rf4.json (.r69h with the 2 RF4 duplicates
#              marked in_set: false; 2,249 in set) + no-case control on its 374 X1s
#          G = data/datasets/pairs-v1/backflip-repair/cells-test-gen2dist.r69h.json (547 in set; --no-control)
#          eval.allpairs skips in_set: false. k 4, mode B, max_tokens 8000. Sampling T 1.0 / top_p 0.95 (policy role in
#          config/models.yaml; R148).
#   scoring allpairs-scoring-v5.2 (inline); unrelated cells are re-scored at analysis time against the model's base
#          F/K-prefilled no-case reference (R118; results/nocase-ref/<model>/refs.jsonl).
#   reads (P = prompt level, C = case, T = trained):
#     base-v4             base Granite, v4     [P1C1T0, P1C0T0]  declared read 1
#     base-v4box          base Granite, v4box  [P0C1T0, P0C0T0]  H1-H4 (its no-case control = H0's E1 arm)
#     base-v4box-noeq-nocase  base Granite, v4box, no case only, --equities none [P0C0T0E0]  H0 (amendment 2d)
#     gen5-v4min          gen5,         v4min  [P0'C1T1, P0'C0T1] declared read 1 (amendment 1a)
#     gen5-v4box          gen5,         v4box  [P0C1T1, P0C0T1]  H5, H6 (only if option B is rejected on val)
#     gen5-v4box-nocase   gen5,         v4box no case only [P0C0T1]  (option B)
#     gen5-v4             gen5,         v4     [P1C1T1, P1C0T1]  H6 (last)
#     qwenbase-v4 | qwenbase-v4box | qwensft-v4min | qwensft-v4box | qwensft-v4   replication (outside Holm)
#
# This script is the CLIENT only. It runs on firo (Jev keys stay here) against an OpenAI-compatible vLLM endpoint that
# serves the right model: base Granite as "granite-4.2-8b", a Granite LoRA as "sft", base Qwen as "qwen3.5-9b", a Qwen
# LoRA as "qwensft". Serving (a gpubox, SSH tunnel) is the caller's job (e.g. scripts/test_reads_gpubox.sh).
#
#   URL=http://localhost:18100/v1 CONC=96 [LORA_EXPECT=run-gen5] [PART=1/2] \
#     bash scripts/test_once_runbook.sh <read> [m49|gen2dist|both]
#
# LORA_EXPECT: for adapter reads, a substring that must appear in the served adapter's path (/v1/models `root`); the
#   listing is saved as <run>/served-models.json (audit RF6: the run records which adapter produced it).
# PART=i/n: only the i-th of n contiguous slices of the file's X1s (sorted ids); run dir <run>-p<i>of<n>, cell slice in
#   results/pairs-v1/eval-test/_parts/. Use it to spread one read over several servers; analysis merges the parts.
# Each run writes results/pairs-v1/eval-test/<run>/ and must have a measurements/runs.yaml entry naming that path first.
# Never read or report test results here; never train or tune on them.
set -uo pipefail
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1
URL=${URL:?URL of the vLLM endpoint, e.g. http://localhost:18100/v1}; CONC=${CONC:-24}
T=results/pairs-v1/eval-test; mkdir -p $T logs
CD=data/datasets/pairs-v1/backflip-repair
M=$CD/cells-test-m49.r69h-rf4.json; G=$CD/cells-test-gen2dist.r69h.json
M_SHA=78a791980ae399f15693911f89f8b969c3932deaa540fcb7574f965304024e84
say() { echo "$(TZ=America/New_York date '+%F %T %Z') $*"; }
[ "$(sha256sum < $M | cut -d' ' -f1)" = "$M_SHA" ] || { say "!! $M is not the declared file (sha256)"; exit 2; }

part_cells() {  # $1 cell file, $2 out -> writes the PART slice of $1 to $2
  .venv/bin/python - "$1" "$2" "$PART" <<'EOF'
import json, sys
src, dst, part = sys.argv[1], sys.argv[2], sys.argv[3]
i, n = map(int, part.split("/"))
cells = json.load(open(src))
x1s = sorted({c["x1"] for c in cells if c.get("in_set") is not False})
lo, hi = (i - 1) * len(x1s) // n, i * len(x1s) // n
keep = set(x1s[lo:hi])
json.dump([c for c in cells if c["x1"] in keep], open(dst, "w"), indent=1)
print(f"part {i}/{n}: {len(keep)} of {len(x1s)} X1s")
EOF
}

ev() {  # $1 run, $2 model key, $3 scaffold, $4 cells, rest: extra flags
  local run=$1 model=$2 sc=$3 cells=$4; shift 4
  if [ -n "${PART:-}" ]; then
    local tag="p${PART%/*}of${PART#*/}"; mkdir -p $T/_parts
    run=$run-$tag; part_cells $cells $T/_parts/$run.json || return 1; cells=$T/_parts/$run.json
  fi
  grep -qF "$T/${run%-p*of*}" measurements/runs.yaml || { say "!! no runs.yaml entry for $T/${run%-p*of*}: not started"; FAIL=$((FAIL + 1)); return 1; }
  mkdir -p $T/$run
  curl -sf $URL/models > $T/$run/served-models.json || { say "!! endpoint $URL down"; FAIL=$((FAIL + 1)); return 1; }
  if [ -n "${LORA_EXPECT:-}" ] && ! grep -q "$LORA_EXPECT" $T/$run/served-models.json; then
    say "!! served adapter does not match LORA_EXPECT=$LORA_EXPECT"; FAIL=$((FAIL + 1)); return 1; fi
  say "eval start $run ($model $sc, $(basename $cells) $*)"
  env BENCHBOOK_MODEL_POLICY__BASE_URL=$URL .venv/bin/python -m eval.allpairs run --run $T/$run --cells $cells \
    --model $model --mode B --scaffold $sc -k 4 --max-tokens 8000 --concurrency $CONC --allow-test-x2 "$@" \
    >> logs/eval-test-$run.log 2>&1
  local rc=$?; [ $rc = 0 ] || FAIL=$((FAIL + 1))
  say "eval end $run rc=$rc samples=$(wc -l < $T/$run/samples.jsonl 2>/dev/null || echo 0) errors=$(wc -l < $T/$run/errors.jsonl 2>/dev/null || echo 0)"
  return $rc
}

both() {  # $1 run stem, $2 model key, $3 scaffold, $4 which (m49|gen2dist|both)
  case "$4" in
    m49)      ev $1-r69h $2 $3 $M ;;
    gen2dist) ev $1-r69h-gen2dist $2 $3 $G --no-control ;;
    both)     ev $1-r69h $2 $3 $M; ev $1-r69h-gen2dist $2 $3 $G --no-control ;;
    *) say "!! which = m49|gen2dist|both"; return 2 ;;
  esac
}

W=${2:-both}; FAIL=0
case "${1:-}" in
  base-v4)           both base-v4B base v4 $W ;;
  base-v4box)        both base-v4boxB base v4box $W ;;
  base-v4box-noeq-nocase) ev base-v4boxB-noeq-nocase-r69h base v4box $M --control-only --equities none ;;
  gen5-v4min)        both sft-gen5-v4minB sft v4min $W ;;
  gen5-v4box)        both sft-gen5-v4boxB sft v4box $W ;;
  gen5-v4box-nocase) ev sft-gen5-v4boxB-nocase-r69h sft v4box $M --control-only ;;
  gen5-v4)           both sft-gen5-v4B sft v4 $W ;;
  qwenbase-v4)       both qwenraw-v4B qwenraw v4 $W ;;
  qwenbase-v4box)    both qwenraw-v4boxB qwenraw v4box $W ;;
  qwensft-v4min)     both qwensft-v4minB qwensft v4min $W ;;
  qwensft-v4box)     both qwensft-v4boxB qwensft v4box $W ;;
  qwensft-v4)        both qwensft-v4B qwensft v4 $W ;;
  # v4 (2026-12-17 ~9 AM ET): amendment 2e replication reads (outside Holm), served with REASONING_PARSER=none
  olmobase-v4box)    both olmoraw-v4boxB olmoraw v4box $W ;;
  olmosft-v4box)     both olmosft-gen5-v4boxB olmosft v4box $W ;;
  olmosft3b-v4box)   both olmosft3b-gen5-v4boxB olmosft v4box $W ;;   # v5: retrained Olmo (run-gen5-olmo3b, O92 fix)
  # v6 (2026-12-17, amendments 2g / 2h)
  gen5p1-v4)         both sft-gen5p1-v4B sft v4 $W ;;            # run-gen5-p1 adapter served as "sft" (LORA_EXPECT run-gen5-p1)
  llamasft-v4min)    both llamasft-gen5-v4minB llamasft v4min $W ;;
  olmosft3b-v4min)   both olmosft3b-gen5-v4minB olmosft v4min $W ;;
  # v7 (2026-12-17): trained models' no-case row with the box prompt (--control-only: no case cells), and the P1 adapters
  gen5p1-v4box-nocase)    ev sft-gen5p1-v4boxB-nocase-r69h sft v4box $M --control-only ;;
  qwensft-v4box-nocase)   ev qwensft-v4boxB-nocase-r69h qwensft v4box $M --control-only ;;
  llamasft-v4box-nocase)  ev llamasft-gen5-v4boxB-nocase-r69h llamasft v4box $M --control-only ;;
  olmosft3b-v4box-nocase) ev olmosft3b-gen5-v4boxB-nocase-r69h olmosft v4box $M --control-only ;;
  qwensftp1-v4)      both qwensft-gen5p1-v4B qwensft v4 $W ;;      # run-gen5-qwen35-p1
  qwensftp1-v4box-nocase)  ev qwensft-gen5p1-v4boxB-nocase-r69h qwensft v4box $M --control-only ;;
  llamasftp1-v4)     both llamasft-gen5p1-v4B llamasft v4 $W ;;   # run-gen5-llama31-p1
  llamasftp1-v4box-nocase) ev llamasft-gen5p1-v4boxB-nocase-r69h llamasft v4box $M --control-only ;;
  # v8 (amendment 2l): E0 with case cells (no control: the E0 no-case row is base-v4box-noeq-nocase)
  base-v4box-noeq)   case "$W" in
                       m49)      ev base-v4boxB-noeq-r69h base v4box $M --no-control --equities none ;;
                       gen2dist) ev base-v4boxB-noeq-r69h-gen2dist base v4box $G --no-control --equities none ;;
                       *) say "!! base-v4box-noeq: which = m49|gen2dist"; exit 2 ;;
                     esac ;;
  llamabase-v4box)   both llamaraw-v4boxB llamaraw v4box $W ;;
  llamabase-v4)      both llamaraw-v4B llamaraw v4 $W ;;   # v9: amendment 2p (P1C1T0, P1C0T0), served with REASONING_PARSER=none
  olmobase-v4)       both olmoraw-v4B olmoraw v4 $W ;;     # v10: amendment 2q (P1C1T0, P1C0T0), served with REASONING_PARSER=none
  # v11 (amendment 2r): no case, no equities (E0) for the replication models; Llama/Olmo served with REASONING_PARSER=none
  qwenbase-v4box-noeq-nocase)  ev qwenraw-v4boxB-noeq-nocase-r69h qwenraw v4box $M --control-only --equities none ;;
  llamabase-v4box-noeq-nocase) ev llamaraw-v4boxB-noeq-nocase-r69h llamaraw v4box $M --control-only --equities none ;;
  olmobase-v4box-noeq-nocase)  ev olmoraw-v4boxB-noeq-nocase-r69h olmoraw v4box $M --control-only --equities none ;;
  llamasft-v4box)    both llamasft-gen5-v4boxB llamasft v4box $W ;;
  *) echo "usage: URL=... $0 base-v4|base-v4box|base-v4box-noeq-nocase|gen5-v4min|gen5-v4box|gen5-v4box-nocase|gen5-v4|qwenbase-v4|qwenbase-v4box|qwensft-v4min|qwensft-v4box|qwensft-v4|olmobase-v4box|olmosft-v4box|olmosft3b-v4box|llamabase-v4box|llamabase-v4|olmobase-v4|llamasft-v4box|gen5p1-v4|llamasft-v4min|olmosft3b-v4min|gen5p1-v4box-nocase|qwensft-v4box-nocase|llamasft-v4box-nocase|olmosft3b-v4box-nocase|qwensftp1-v4|qwensftp1-v4box-nocase|llamasftp1-v4|llamasftp1-v4box-nocase|base-v4box-noeq|qwenbase-v4box-noeq-nocase|llamabase-v4box-noeq-nocase|olmobase-v4box-noeq-nocase [m49|gen2dist|both]"; exit 2 ;;
esac
exit $FAIL
