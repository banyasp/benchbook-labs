#!/usr/bin/env bash
# v4 (2026-12-18 ~12:40 AM ET, Claude revert-recovery subagent; docs/ops/revert-recovery-20261218.md): pull_back no
# longer copies the box's results/costs/ (judge-calls.jsonl), results/costs.json, results/COSTS.md,
# results/provenance.jsonl or any *.sqlite* over firo's. v3's pull_back rsynced the box's own judge-calls.jsonl over
# firo's every 60 s (reproduced: a 5-line firo ledger became the box's 3 lines), so firo's Jev ledger was whichever box
# synced last. The box's log is now mirrored to results/costs/boxes/<box>.judge-calls.jsonl and its new lines are
# appended to firo's ledger by scripts/orchestrator/judge_log_merge.py pull-box (flock; per-box byte offset). v3 in versions/.
# v3 (2026-12-17 12:26 PM ET): remote start `cd X || exit 1; setsid ... &` (v2's `cd X && setsid ... &` backgrounded the
# and-list: ssh was held until the client ended, so no periodic sync, and $! was not the client's process group;
# reproduced: 20.35 s vs 0.20 s for a 20 s job, pid = pgid only after). v2 in versions/.
# v2 (2026-12-17 12:23 PM ET): narrow presync (main: v1 copied all of results/pairs-v1, 266 s at 0% GPU); v1 in versions/.
# serve_and_run_local.sh v1 (2026-12-17, Claude eval-box subagent; Peter via main ~12:05 PM ET: firo's CPU is saturated,
# so run each GPU job's eval CLIENT on the box that serves the model). New variant; serve_and_run.sh (v4) is unchanged.
# EDIT ONLY BY ATOMIC REPLACE (write a copy, then mv): running jobs are executing this file.
#
# Same env and args as serve_and_run.sh (BOXNAME GPUS RPORT LPORT JOB MODEL NAME [LORA LORA_NAME CONC REASONING_PARSER
# SERVE_ENV HEALTH_MAX]; args = client commands). Differences:
#  - Client commands that run an eval (contain scripts/orchestrator/ev.sh or scripts/test_once_runbook.sh) run ON THE BOX,
#    in the box's /home/ubuntu/benchbook-labs mirror (same paths as firo, so ev.sh / the runbook run unchanged), against
#    the box-local server (URL=http://localhost:$RPORT/v1). The Jev key comes from the box's ~/.config/benchbook/env
#    (mode 600, copied by main / the eval-box subagent; never printed, never in a synced code dir).
#  - Before each box command, firo -> box: code/ scripts/ config/ (no .env, no versions/), data/ (minus raw/, corpus/,
#    docs/), measurements/, and from results/ only: loose files of results/pairs-v1/eval-{val,test}, results/nocase-ref,
#    argument tokens under results/ (cells files; an ev.sh run dir's own files = its resume state), and a PART=i/n runbook
#    read's *-p<i>of<n> run-dir files. Then a stamp file is written on the box.
#  - Every SYNC_S seconds (default 60) and at the end, box -> firo: every file under results/ and logs/ newer than the stamp
#    (so only what this command wrote; never the box's judge cache, results/costs/, costs.json, COSTS.md or
#    provenance.jsonl), so the daemon's progress files grow on firo. The box's Jev log is append-merged (v4 note above).
#    The box's provenance log goes to results/provenance-box/<job>.jsonl (BENCHBOOK_PROVENANCE), synced back like the rest.
#    The box's judge cache is box-local (results/judge_cache.sqlite on the box; never copied back).
#  - Other commands (audits, analyses, cp ...) run on firo as in serve_and_run.sh, after a sync-back.
#  - SIGTERM (cancel / preemption): the remote client's process group is killed, a last sync-back is done, the server
#    stops (EXIT trap). Exit code = number of failed commands; 9x codes as serve_and_run.sh, plus 98 = remote start failed.
set -uo pipefail
MAIN=/home/ubuntu/benchbook-labs; cd $MAIN
BOXNAME=${BOXNAME:?}; GPUS=${GPUS:?}; RPORT=${RPORT:?}; LPORT=${LPORT:?}; JOB=${JOB:?}
MODEL=${MODEL:-ibm-granite/granite-4.2-8b}; NAME=${NAME:-granite-4.2-8b}; LORA=${LORA:-}; LORA_NAME=${LORA_NAME:-sft}
NG=$(echo $GPUS | tr ',' '\n' | wc -l); export CONC=${CONC:-$((24 * NG))}
SYNC_S=${SYNC_S:-60}
KEY=~/.ssh/id_ed25519_gpubox; WT=/home/ubuntu/benchbook-gpuq; SESSION=bb-gpuq-$RPORT
say() { echo "$(TZ=America/New_York date '+%F %T %Z') [$JOB] $*"; }
BOX=$(bash scripts/box_ip.sh $BOXNAME) || { say "!! box $BOXNAME not running"; exit 90; }
[ "$BOXNAME" = firo ] && { say "!! serve_and_run_local.sh is for gpuboxes (use serve_and_run.sh on firo)"; exit 90; }
SO="-i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes -o ServerAliveInterval=30"
S="ssh $SO ubuntu@$BOX"
$S "test -f /home/ubuntu/GPUBOX_READY && test -x $MAIN/.venv/bin/vllm" || { say "!! $BOXNAME not READY"; exit 91; }
$S "test -s /home/ubuntu/.config/benchbook/env" || { say "!! no judge env file on $BOXNAME (~/.config/benchbook/env)"; exit 91; }
$S "mkdir -p $WT/adapters $MAIN/logs/orch-local $MAIN/results/provenance-box" || exit 92
bash scripts/orchestrator/ensure_model.sh $BOX $MODEL || { say "!! weights of $MODEL not usable on $BOXNAME"; exit 97; }
for d in code scripts config; do
  rsync -a --exclude __pycache__ --exclude logs --exclude versions --exclude .env -e "ssh -i $KEY" $MAIN/$d ubuntu@$BOX:$WT/ \
    || { say "!! rsync $d"; exit 92; }
done
LF=""; AD=""
if [ -n "$LORA" ]; then
  case "$LORA" in /*) ;; *) LORA=$MAIN/$LORA ;; esac
  [ -f $LORA/adapter_config.json ] || { say "!! no adapter in $LORA"; exit 93; }
  AD=$WT/adapters/$LORA_NAME-$(basename $(dirname $LORA))
  $S "mkdir -p $AD" && rsync -a -e "ssh -i $KEY" $LORA/ ubuntu@$BOX:$AD/ || { say "!! rsync adapter"; exit 93; }
  LF="LORA=$AD LORA_NAME=$LORA_NAME"
  say "adapter $LORA (adapter_model.safetensors sha256 $(sha256sum $LORA/adapter_model.safetensors | cut -c1-16)) -> $AD"
  export LORA_EXPECT=$AD
fi
TUN=""; RPID=""; STAMP=""
pull_back() {   # box -> firo: files under results/ and logs/ newer than this command's stamp, minus firo's ledgers/caches
  [ -n "$STAMP" ] || return 0
  local L rc rc2; L=$(mktemp)
  # v4: never copy over firo's ledgers or caches (results/costs/, costs.json, COSTS.md, provenance.jsonl, *.sqlite*)
  $S "cd $MAIN && find results logs -type f -newer $STAMP ! -name '*.sqlite*' ! -path 'results/costs/*' \
      ! -path results/costs.json ! -path results/COSTS.md ! -path results/provenance.jsonl ! -path 'logs/orch-local/*.pid' 2>/dev/null" > $L \
    && { [ ! -s $L ] || rsync -a --files-from=$L -e "ssh $SO" ubuntu@$BOX:$MAIN/ $MAIN/; }
  rc=$?; rm -f $L
  # the box's Jev call log: mirrored, and its new lines appended to firo's ledger (append-merge, never overwrite)
  python3 $MAIN/scripts/orchestrator/judge_log_merge.py pull-box --root $MAIN --box $BOXNAME --host $BOX --ssh "ssh $SO" \
    --remote $MAIN/results/costs/judge-calls.jsonl; rc2=$?
  [ $rc = 0 ] && rc=$rc2; return $rc
}
cleanup() {
  if [ -n "$RPID" ]; then $S "kill -TERM -- -$RPID 2>/dev/null; sleep 3; kill -KILL -- -$RPID 2>/dev/null" >/dev/null 2>&1
    say "remote client (pgid $RPID) stopped"; pull_back; fi
  [ -n "$TUN" ] && kill $TUN 2>/dev/null
  $S "cd $WT && SESSION=$SESSION PORT=$RPORT bash code/inference/serve.sh --stop" >/dev/null 2>&1; say "server stopped"
}
trap cleanup EXIT
trap 'say "!! signal: stopping"; exit 143' TERM INT
$S "cd $WT && SESSION=$SESSION PORT=$RPORT bash code/inference/serve.sh --stop" >/dev/null 2>&1
out=$($S "cd $WT && CUDA_VISIBLE_DEVICES=$GPUS DP=$NG SESSION=$SESSION PORT=$RPORT VENV=$MAIN/.venv MODEL=$MODEL NAME=$NAME \
    $LF ${REASONING_PARSER:+REASONING_PARSER=$REASONING_PARSER} ${SERVE_ENV:-} HF_HUB_OFFLINE=1 bash code/inference/serve.sh") \
  || { say "!! serve: $out"; exit 94; }
echo "$out"
VLOG=$WT/code/inference/$(echo "$out" | grep -o 'logs/vllm-[0-9-]*\.log' | tail -1)
TLOG=logs/orch/$JOB.tunnel.log
tunnel() { ssh -i $KEY -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -N -L $LPORT:localhost:$RPORT ubuntu@$BOX 2>>$TLOG & TUN=$!; }
tunnel
export URL=http://localhost:$LPORT/v1 BENCHBOOK_MODEL_POLICY__BASE_URL=http://localhost:$LPORT/v1
export PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1
FATAL='Engine core initialization failed|Traceback \(most recent call last\)'
up=0; t0=$(date +%s)
while [ $(( $(date +%s) - t0 )) -lt ${HEALTH_MAX:-1200} ]; do
  $S "curl -sf -o /dev/null http://localhost:$RPORT/v1/models" && { up=1; break; }
  why=""
  $S "tmux has-session -t $SESSION" 2>/dev/null || why="tmux session $SESSION gone"
  hit=$($S "grep -E '$FATAL' $VLOG | grep -v -m 3 ' WARNING '" 2>/dev/null) && why="${why:+$why; }fatal line in $VLOG: $(echo "$hit" | head -1 | cut -c1-200)"
  if [ -n "$why" ]; then say "!! server died during startup after $(( $(date +%s) - t0 )) s: $why"; $S "tail -n 15 $VLOG"; exit 95; fi
  sleep 15
done
if [ $up != 1 ]; then say "!! server not up after ${HEALTH_MAX:-1200} s"; $S "tail -n 20 $VLOG"; exit 95; fi
say "server up: $NAME${LORA:+ + $LORA_NAME} DP=$NG on $BOXNAME:$RPORT GPUs $GPUS (client on the box; tunnel firo :$LPORT), CONC $CONC"

presync() {     # v2: firo -> box, only what the client reads, then the stamp
  local c=$1 ex="--exclude __pycache__ --exclude versions --exclude .env" L tok
  rsync -a $ex -e "ssh $SO" $MAIN/code $MAIN/scripts $MAIN/config $MAIN/measurements ubuntu@$BOX:$MAIN/ || return 1
  rsync -a $ex --exclude /data/raw --exclude /data/corpus --exclude /data/docs -e "ssh $SO" $MAIN/data ubuntu@$BOX:$MAIN/ || return 1
  L=$(mktemp)
  # results: the loose files of results/pairs-v1/{eval-val,eval-test} (served-cases-gen2.json, cells; 3 MB), the
  # nocase references, every argument token that is a path under results/ (cells files; an ev.sh run dir), and for a
  # PART=i/n runbook command the files (not subfolders) of eval-test run dirs named *-p<i>of<n> (that read's resume state).
  (cd $MAIN && find results/pairs-v1/eval-val results/pairs-v1/eval-test -maxdepth 1 -type f; find results/nocase-ref -type f) >> $L
  for tok in $c; do tok=${tok#*=}; case "$tok" in results/*)
    if [ -d "$MAIN/$tok" ]; then (cd $MAIN && find "$tok" -maxdepth 1 -type f) >> $L; elif [ -f "$MAIN/$tok" ]; then echo "$tok" >> $L; fi ;; esac; done
  local part; part=$(echo "$c" | grep -oE 'PART=[0-9]+/[0-9]+' | head -1 | cut -d= -f2)
  if [ -n "$part" ] && echo "$c" | grep -q test_once_runbook.sh; then
    (cd $MAIN && find results/pairs-v1/eval-test -mindepth 2 -maxdepth 2 -type f -path "*-p${part%/*}of${part#*/}/*") >> $L
  fi
  rsync -a --files-from=$L -e "ssh $SO" $MAIN/ ubuntu@$BOX:$MAIN/; local rc=$?
  say "presync: $(wc -l < $L) results files (+ code, scripts, config, measurements, data minus raw/corpus/docs), rsync rc $rc"
  rm -f $L; [ $rc = 0 ] || return 1
  sleep 2; STAMP=$MAIN/logs/orch-local/$JOB.$(date +%s).stamp
  $S "touch $STAMP"
}
fails=0; i=0
for cmd in "$@"; do
  i=$((i + 1))
  case "$cmd" in
    *scripts/orchestrator/ev.sh*|*scripts/test_once_runbook.sh*)
      say "cmd start (box): $cmd"
      t1=$(date +%s); presync "$cmd" || { say "!! presync failed"; fails=$((fails + 1)); continue; }
      say "presync $(( $(date +%s) - t1 )) s"
      RL=$MAIN/logs/orch-local/$JOB.c$i.log; RC=$MAIN/logs/orch-local/$JOB.c$i.rc
      ENVS="export URL=http://localhost:$RPORT/v1 BENCHBOOK_MODEL_POLICY__BASE_URL=http://localhost:$RPORT/v1 CONC=$CONC \
PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 BENCHBOOK_PROVENANCE=$MAIN/results/provenance-box/$JOB.jsonl ${AD:+LORA_EXPECT=$AD}"
      printf '%s\n' "set -a; . /home/ubuntu/.config/benchbook/env; set +a" "$ENVS" "cd $MAIN" "$cmd" > /tmp/$JOB.c$i.sh
      rsync -a -e "ssh $SO" /tmp/$JOB.c$i.sh ubuntu@$BOX:$MAIN/logs/orch-local/$JOB.c$i.sh; rm -f /tmp/$JOB.c$i.sh
      RPID=$($S "rm -f $RC; cd $MAIN || exit 1; setsid nohup bash -c 'bash $MAIN/logs/orch-local/$JOB.c$i.sh; echo \$? > $RC' > $RL 2>&1 < /dev/null & echo \$!")
      [[ "$RPID" =~ ^[0-9]+$ ]] || { say "!! remote start failed: $RPID"; RPID=""; exit 98; }
      say "remote client pgid $RPID, log $BOXNAME:$RL"
      while :; do
        sleep $SYNC_S
        pull_back || say "(sync-back rc $?)"
        rc=$($S "cat $RC 2>/dev/null"); [ -n "$rc" ] && break
        $S "kill -0 $RPID 2>/dev/null" || { sleep 5; rc=$($S "cat $RC 2>/dev/null"); rc=${rc:-99}; break; }
        $S "curl -sf -o /dev/null http://localhost:$RPORT/v1/models" || say "(box-local server not answering)"
      done
      RPID=""; pull_back; rsync -a -e "ssh $SO" ubuntu@$BOX:$RL $MAIN/logs/orch/$JOB.c$i.box.log 2>/dev/null
      tail -n 5 $MAIN/logs/orch/$JOB.c$i.box.log 2>/dev/null | sed 's/^/  box| /'
      say "cmd end rc=$rc (box): $cmd" ;;
    *)
      say "cmd start (firo): $cmd"
      kill -0 $TUN 2>/dev/null || tunnel
      bash -c "$cmd"; rc=$?
      say "cmd end rc=$rc (firo): $cmd" ;;
  esac
  [ "$rc" = 0 ] || fails=$((fails + 1))
  $S "curl -sf -o /dev/null http://localhost:$RPORT/v1/models" || { say "!! server gone"; exit 96; }
done
say "done, $fails failed"
exit $fails
