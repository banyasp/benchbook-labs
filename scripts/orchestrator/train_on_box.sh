#!/usr/bin/env bash
# v4 (2026-12-17 ~5:55 AM ET): BOXNAME=firo allowed (SSH to its own private IP, work dir /home/ubuntu/benchbook-gpuq). v3 in versions/.
# v3 (2026-12-16 ~9 PM ET): weights via ensure_model.sh (snapshot + blobs). v2 in versions/.
# Box-side SFT for the orchestrator (Claude, GPU-queue executor, 2026-12-16). Trains training.sft_lora on ONE named gpubox
# and brings the run folder back to firo as a NEW folder (refuses to overwrite). Keep-every-checkpoint rule: the
# trainer keeps all checkpoints (save_total_limit None); afterwards adapter and checkpoints are made read-only on firo.
#   env: BOXNAME, GPUS (one id), JOB, CONFIG, DATA, OUT (repo-relative, e.g. results/sft/run-gen5-qwen35),
#        [EVAL_DATA] [VENV=.venv | .venv-qwen] [EXTRA="--branch-save"]
# Idempotent: a retry (or a restarted daemon) re-attaches to a training still running on the box (pidfile), or only
# syncs back when the box run already finished (rc file), so it never starts a second training of the same OUT.
# The remote log is mirrored to logs/orch/$JOB.remote.log every minute (the orchestrator's progress file).
set -uo pipefail
MAIN=/home/ubuntu/benchbook-labs; cd $MAIN
BOXNAME=${BOXNAME:?}; GPUS=${GPUS:?}; JOB=${JOB:?}; CONFIG=${CONFIG:?}; DATA=${DATA:?}; OUT=${OUT:?}
EVAL_DATA=${EVAL_DATA:-}; VENV=${VENV:-.venv}; EXTRA=${EXTRA:-}
KEY=~/.ssh/id_ed25519_gpubox; WT=/home/ubuntu/benchbook-gpuq
say() { echo "$(TZ=America/New_York date '+%F %T %Z') [$JOB] $*"; }
[ -e $OUT ] && { say "!! $OUT exists on firo; refusing to overwrite"; exit 70; }
BOX=$(bash scripts/box_ip.sh $BOXNAME) || { say "!! box $BOXNAME not running"; exit 90; }
S="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes -o ServerAliveInterval=30 ubuntu@$BOX"
MARK="test -f /home/ubuntu/GPUBOX_READY && "; [ "$BOXNAME" = firo ] && MARK=""   # v4: firo has no READY marker
$S "${MARK}test -x $MAIN/$VENV/bin/python" || { say "!! $BOXNAME not READY or no $VENV"; exit 91; }
RT=$WT/train/$JOB; PIDF=$RT/pid; RCF=$RT/rc; RLOG=$RT/train.log
if $S "test -f $RCF"; then
  say "box run already finished (rc $($S cat $RCF)); syncing only"
elif $S "test -f $PIDF && kill -0 \$(cat $PIDF) 2>/dev/null"; then
  say "re-attaching to the running box training (pid $($S cat $PIDF))"
else
  for d in code scripts config; do
    rsync -a --exclude __pycache__ --exclude logs --exclude versions --exclude .env -e "ssh -i $KEY" $MAIN/$d ubuntu@$BOX:$WT/ \
      || { say "!! rsync $d"; exit 92; }
  done
  for f in $DATA $EVAL_DATA $CONFIG; do
    $S "mkdir -p $WT/$(dirname $f)" && rsync -a -e "ssh -i $KEY" $MAIN/$f ubuntu@$BOX:$WT/$f || { say "!! rsync $f"; exit 92; }
  done
  for m in $(python3 -c "import yaml,sys;print(' '.join((yaml.safe_load(open(sys.argv[1])).get('hf_ids') or {'g':'ibm-granite/granite-4.2-8b'}).values()))" $CONFIG); do
    bash scripts/orchestrator/ensure_model.sh $BOX $m || { say "!! weights of $m not usable on $BOXNAME"; exit 97; }   # v3
  done
  $S "test -e $WT/$OUT" && { say "!! $WT/$OUT exists on the box without a pid/rc: inspect by hand"; exit 71; }
  $S "mkdir -p $RT" || exit 92
  ED=""; [ -n "$EVAL_DATA" ] && ED="--eval-data $EVAL_DATA"
  # `cd X && nohup ... &` would background the whole list and hold the ssh session until training ends (reproduced
  # 2026-12-16: 20.19 s for a 20 s job vs 0.20 s with `cd X || exit 1; nohup ... &`).
  $S "cd $WT || exit 1; nohup bash -c 'CUDA_VISIBLE_DEVICES=$GPUS PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false \
      $MAIN/$VENV/bin/python -m training.sft_lora --config $CONFIG --data $DATA $ED --out $OUT $EXTRA > $RLOG 2>&1; echo \$? > $RCF' \
      > /dev/null 2>&1 < /dev/null & echo \$! > $PIDF" || { say "!! launch"; exit 93; }
  say "training started on $BOXNAME GPU $GPUS (box pid $($S cat $PIDF)), out $WT/$OUT, venv $VENV"
fi
until $S "test -f $RCF" 2>/dev/null; do
  $S "cat $RLOG" > logs/orch/$JOB.remote.log 2>/dev/null
  if ! $S "kill -0 \$(cat $PIDF) 2>/dev/null" && ! $S "test -f $RCF"; then
    sleep 5; $S "test -f $RCF" || { say "!! box training process gone without rc"; exit 94; }
  fi
  sleep 60
done
$S "cat $RLOG" > logs/orch/$JOB.remote.log 2>/dev/null
rc=$($S "cat $RCF"); say "box training rc=$rc"
[ "$rc" = 0 ] || exit 95
[ -e $OUT ] && { say "!! $OUT appeared on firo meanwhile; not overwriting"; exit 70; }
mkdir -p $(dirname $OUT)
rsync -a -e "ssh -i $KEY" ubuntu@$BOX:$WT/$OUT/ $MAIN/$OUT/ || { say "!! rsync back"; exit 96; }
chmod -R a-w $OUT/adapter $OUT/checkpoint-* $OUT/branch-* 2>/dev/null
$S "chmod -R a-w $WT/$OUT/adapter $WT/$OUT/checkpoint-* $WT/$OUT/branch-* 2>/dev/null"
say "synced $OUT to firo ($(ls -d $OUT/checkpoint-* 2>/dev/null | wc -l) checkpoints), read-only"
