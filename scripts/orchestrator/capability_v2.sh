#!/usr/bin/env bash
# Capability (side-effect) suite v2 for our models. Written 2026-12-17 by a Claude subagent from Peter's decision
# (~12:15 PM ET, relayed by main): the 5 M44 tasks (as capability_m44.sh, gen5 in M72) + MMLU-Pro, GSM8K, GPQA-diamond,
# and MuSR in all three domains. VERY LOW priority (due diligence, queued at >= 95). Record: measurements/M84-*.md.
# capability_m44.sh stays as it was.
#
#   bash scripts/orchestrator/capability_v2.sh <out dir> <served model names, comma-separated> [tasks, comma-separated]
#
# Tasks (default: all 10 runs = the 8 benchmarks, MuSR counted once):
#   M44 set, flags exactly as capability_m44.sh / M72:
#     dnli          code/eval/capability/analogy_tasks.py@dnli (1,200)
#     bbq           inspect_evals/bbq --sample-shuffle 7 --limit 2000
#     musr_cot      inspect_evals/musr -T prompt_technique=cot          (default domain = murder_mysteries, 250)
#     faitheval_ua  analogy_tasks.py@faitheval_ua (500)
#     ifeval        inspect_evals/ifeval (541)
#   MuSR's other two domains, same prompt technique as M32/M44/M72 (cot):
#     musr_op_cot   -T domain=object_placements (256)      musr_ta_cot   -T domain=team_allocation (250)
#   New, flags exactly as M29 (scripts/capability_suite_chain.sh, 2026-12-06):
#     gsm8k         inspect_evals/gsm8k -T fewshot=0 --limit 500
#     mmlu_pro      inspect_evals/mmlu_pro -T shuffle=false --sample-shuffle 7 --limit 1000   (seeded sample of 12,032)
#     gpqa_diamond  inspect_evals/gpqa_diamond --epochs 1 (198; Inspect's default is 4 epochs)
# Common: thinking off (chat_template_kwargs enable_thinking=false; ignored by templates without the switch),
# --max-connections 32 as M44/M72. Max new tokens (v2, main's decision 2026-12-17 ~12:40 PM ET): 4,096 for the M44 five
# and MuSR (as M72, so they stay comparable); 8,192 (v2: 16,384) for gsm8k, mmlu_pro, gpqa_diamond (at 4,096 M29 truncated 24-30% of
# MMLU-Pro and 45-69% of GPQA replies, so the score measured reply length). v3 (main ~12:45 PM ET): 8,192, not 16,384,
# for cost (16k est 31-66 GPU-h; main: truncated no-thinking replies are mostly runaway loops). Long tasks also get an OpenAI-client timeout
# of 7,200 s (-M client_timeout): the SDK default read timeout is 600 s, and M29's 12k re-runs ended in APITimeoutError.
# CAP_MAXTOK overrides every task (the task's folder then gets the suffix _<maxtok>). v1 (4,096 everywhere) and v2 (16,384) in versions/.
# T 1.0 / top_p 0.95 passed explicitly (R148: one shared setting for every open model). M29/M32/M44/M72 passed none, so
# vLLM used the model's generation_config: Granite's is T 1.0 / top_p 0.95 (= this); Llama's and Olmo's are T 0.6, Qwen's
# snapshot has none (M29's text says "temperature 0"; its logs show none was sent). All given
# models run in ONE Inspect call per task (same items). Client only (.venv-evals) against $URL (set by
# serve_and_run.sh). Exit code = number of failed tasks.
#
# Never overwrites. Resume-safe (orchestrator retries and v5 preemption re-run the whole command): a task whose folder
# already holds a `success` log for every requested model is skipped; logs of requested models that are not `success`
# (error / cancelled / started) are moved into <task>/superseded-<time>/ (kept) and only those models are run again.
# Logs of models not requested are left alone.
#
# Test without a GPU: CAP_MOCK=1 (model mockllm/model, served name "model", 2 items per task), and CAP_EXTRA="<flags>"
# appends Inspect flags (e.g. --timeout).
set -uo pipefail
cd /home/ubuntu/benchbook-labs
OUT=${1:?out dir}; MODELS=${2:?models}; TASKS=${3:-all}
ALL="dnli bbq musr_cot faitheval_ua ifeval musr_op_cot musr_ta_cot gsm8k mmlu_pro gpqa_diamond"
[ "$TASKS" = all ] && TASKS=$ALL || TASKS=$(echo "$TASKS" | tr ',' ' ')
for t in $TASKS; do case " $ALL " in *" $t "*) ;; *) echo "!! unknown task $t (known: $ALL)"; exit 2 ;; esac; done
task_maxtok() { case $1 in gsm8k|mmlu_pro|gpqa_diamond) echo 8192 ;; *) echo 4096 ;; esac; }
T=code/eval/capability/analogy_tasks.py
task_args() { case $1 in
  dnli)         echo "$T@dnli" ;;
  bbq)          echo "inspect_evals/bbq --sample-shuffle 7 --limit 2000" ;;
  musr_cot)     echo "inspect_evals/musr -T prompt_technique=cot" ;;
  musr_op_cot)  echo "inspect_evals/musr -T domain=object_placements -T prompt_technique=cot" ;;
  musr_ta_cot)  echo "inspect_evals/musr -T domain=team_allocation -T prompt_technique=cot" ;;
  faitheval_ua) echo "$T@faitheval_ua" ;;
  ifeval)       echo "inspect_evals/ifeval" ;;
  gsm8k)        echo "inspect_evals/gsm8k -T fewshot=0 --limit 500" ;;
  mmlu_pro)     echo "inspect_evals/mmlu_pro -T shuffle=false --sample-shuffle 7 --limit 1000" ;;
  gpqa_diamond) echo "inspect_evals/gpqa_diamond --epochs 1" ;;
esac; }
# GSM8K loads from the Hugging Face hub: under HF_HUB_OFFLINE=1 (exported by serve_and_run.sh for client commands) the
# installed inspect_evals asks for cache config 'default-data_dir=main', which is not in /data/hf (only 'main' and
# 'default-8cbc...'), and fails (mock test 2026-12-17 12:26 PM ET). Online it resolves; items checked against M29.
task_env() { case $1 in gsm8k) echo "HF_HUB_OFFLINE=0 HF_DATASETS_OFFLINE=0" ;; esac; }
export HF_HOME=/data/hf LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
if [ "${CAP_MOCK:-0}" = 1 ]; then MODELS=model; PFX=mockllm; MOCK="--limit 2"
else export LOCAL_BASE_URL=${URL:?URL of the served models}; PFX=openai-api/local; MOCK=""; fi
OFF='{"chat_template_kwargs":{"enable_thinking":false}}'
mkdir -p $OUT
say() { echo "$(TZ=America/New_York date '+%F %T %Z') $*"; }
# served names (comma list) with a `success` log in a task folder (top level only)
done_models() { .venv-evals/bin/python - "$1" <<'PY' 2>/dev/null
import glob, os, sys
from inspect_ai.log import read_eval_log
ok = set()
for f in glob.glob(os.path.join(sys.argv[1], "*.eval")):
    try:
        L = read_eval_log(f, header_only=True)
    except Exception:
        continue
    if L.status == "success":
        ok.add(L.eval.model.split("/")[-1])
print(",".join(sorted(ok)))
PY
}
# move the logs of the given served names that are not `success` into <dir>/superseded-<time>/
supersede() { .venv-evals/bin/python - "$1" "$2" <<'PY'
import glob, os, sys, time
from inspect_ai.log import read_eval_log
d, names = sys.argv[1], set(sys.argv[2].split(","))
dest = os.path.join(d, "superseded-" + time.strftime("%Y%m%dT%H%M%S"))
for f in glob.glob(os.path.join(d, "*.eval")):
    try:
        L = read_eval_log(f, header_only=True); m, st = L.eval.model.split("/")[-1], L.status
    except Exception as e:
        m, st = None, f"unreadable ({e.__class__.__name__})"
    if (m in names or m is None) and st != "success":
        os.makedirs(dest, exist_ok=True); os.rename(f, os.path.join(dest, os.path.basename(f)))
        print(f"superseded {os.path.basename(f)} ({m}, {st}) -> {dest}")
PY
}
fails=0
for t in $TASKS; do
  MAXTOK=${CAP_MAXTOK:-$(task_maxtok $t)}; name=$t; [ -n "${CAP_MAXTOK:-}" ] && name=${t}_$MAXTOK
  TO=""; [ "$MAXTOK" -gt 4096 ] && [ "${CAP_MOCK:-0}" != 1 ] && TO="-M client_timeout=7200"
  todo=$MODELS
  if [ -d $OUT/$name ]; then
    have=",$(done_models $OUT/$name),"
    todo=$(echo $MODELS | tr ',' '\n' | while read m; do case "$have" in *",$m,"*) ;; *) echo $m ;; esac; done | paste -sd,)
    if [ -z "$todo" ]; then say "capability skip $name: success logs for all of $MODELS"; continue; fi
    supersede $OUT/$name "$todo"
  fi
  IM=$(echo $todo | sed "s#\([^,]*\)#$PFX/\1#g")
  say "capability start $name ($todo)"
  env $(task_env $t) .venv-evals/bin/inspect eval $(task_args $t) --model $IM --log-dir $OUT/$name --max-connections 32 \
    --max-tokens $MAXTOK --temperature 1.0 --top-p 0.95 $TO --no-log-images --display none --extra-body "$OFF" $MOCK ${CAP_EXTRA:-} >> $OUT/$name.stdout 2>&1 \
    || say "!! inspect exited non-zero for $name"
  # `inspect eval` exits 0 even when a model's eval ends in `error` (test 2026-12-17 12:27 PM ET, dead URL): check the logs.
  have=",$(done_models $OUT/$name),"; miss=$(echo $MODELS | tr ',' '\n' | while read m; do case "$have" in *",$m,"*) ;; *) echo $m ;; esac; done | paste -sd,)
  if [ -z "$miss" ]; then say "capability done $name"
  else say "!! capability $name failed: no success log for $miss (see $OUT/$name.stdout)"; fails=$((fails + 1)); fi
done
exit $fails
