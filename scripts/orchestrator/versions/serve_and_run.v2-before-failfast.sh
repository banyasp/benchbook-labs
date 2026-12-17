#!/usr/bin/env bash
# EDIT ONLY BY ATOMIC REPLACE (write a copy, then mv): running jobs are executing this file.
# Generic GPU job for the orchestrator (scripts/orchestrator/orchestrator.py). Serves ONE model with vLLM on the given
# GPUs of ONE named box (DP = number of GPUs), opens an SSH tunnel to firo, runs the client commands on firo in order
# (Jev keys and outputs stay on firo), then stops the server. Exit code = number of failed commands (0 = all ok).
#   env: BOXNAME (docs/ops/boxes.json name), GPUS (e.g. 2 or 0,1), RPORT (box), LPORT (firo), JOB,
#        MODEL (HF id), NAME (served name), [LORA=<adapter dir on firo> LORA_NAME=sft], [CONC],
#        [REASONING_PARSER=none] (Olmo: serve.sh without the Granite thinking parser)
#   args: client commands, each run with `bash -c` from the repo root with URL, CONC and
#         BENCHBOOK_MODEL_POLICY__BASE_URL exported.
# Before serving it rsyncs code/, scripts/, config/ from firo into its own box dir /home/ubuntu/benchbook-gpuq (main
# 2026-12-16: the boxes hold a 7:13 PM snapshot), plus the model snapshot if missing and the adapter. Nothing is copied
# back to firo. GPU claims are written and removed by the orchestrator.
set -uo pipefail
MAIN=/home/ubuntu/benchbook-labs; cd $MAIN
BOXNAME=${BOXNAME:?}; GPUS=${GPUS:?}; RPORT=${RPORT:?}; LPORT=${LPORT:?}; JOB=${JOB:?}
MODEL=${MODEL:-ibm-granite/granite-4.2-8b}; NAME=${NAME:-granite-4.2-8b}; LORA=${LORA:-}; LORA_NAME=${LORA_NAME:-sft}
NG=$(echo $GPUS | tr ',' '\n' | wc -l); export CONC=${CONC:-$((24 * NG))}
KEY=~/.ssh/id_ed25519_gpubox; WT=/home/ubuntu/benchbook-gpuq; SESSION=bb-gpuq-$RPORT
say() { echo "$(TZ=America/New_York date '+%F %T %Z') [$JOB] $*"; }
BOX=$(bash scripts/box_ip.sh $BOXNAME) || { say "!! box $BOXNAME not running"; exit 90; }
S="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes -o ServerAliveInterval=30 ubuntu@$BOX"
$S "test -f /home/ubuntu/GPUBOX_READY && test -x $MAIN/.venv/bin/vllm" || { say "!! $BOXNAME not READY"; exit 91; }
SNAP=/data/hf/hub/models--${MODEL//\//--}
$S "mkdir -p $SNAP $WT/adapters" || exit 92
$S "ls $SNAP/snapshots/*/config.json >/dev/null 2>&1" || rsync -a -e "ssh -i $KEY" $SNAP/ ubuntu@$BOX:$SNAP/ || { say "!! rsync model"; exit 92; }
for d in code scripts config; do
  rsync -a --exclude __pycache__ --exclude logs --exclude versions --exclude .env -e "ssh -i $KEY" $MAIN/$d ubuntu@$BOX:$WT/ \
    || { say "!! rsync $d"; exit 92; }
done
LF=""
if [ -n "$LORA" ]; then
  case "$LORA" in /*) ;; *) LORA=$MAIN/$LORA ;; esac
  [ -f $LORA/adapter_config.json ] || { say "!! no adapter in $LORA"; exit 93; }
  AD=$WT/adapters/$LORA_NAME-$(basename $(dirname $LORA))
  $S "mkdir -p $AD" && rsync -a -e "ssh -i $KEY" $LORA/ ubuntu@$BOX:$AD/ || { say "!! rsync adapter"; exit 93; }
  LF="LORA=$AD LORA_NAME=$LORA_NAME"
  say "adapter $LORA (adapter_model.safetensors sha256 $(sha256sum $LORA/adapter_model.safetensors | cut -c1-16)) -> $AD"
  export LORA_EXPECT=$AD
fi
TUN=""
cleanup() { [ -n "$TUN" ] && kill $TUN 2>/dev/null; $S "cd $WT && SESSION=$SESSION PORT=$RPORT bash code/inference/serve.sh --stop" >/dev/null 2>&1; say "server stopped"; }
trap cleanup EXIT
$S "cd $WT && SESSION=$SESSION PORT=$RPORT bash code/inference/serve.sh --stop" >/dev/null 2>&1
$S "cd $WT && CUDA_VISIBLE_DEVICES=$GPUS DP=$NG SESSION=$SESSION PORT=$RPORT VENV=$MAIN/.venv MODEL=$MODEL NAME=$NAME \
    $LF ${REASONING_PARSER:+REASONING_PARSER=$REASONING_PARSER} HF_HUB_OFFLINE=1 bash code/inference/serve.sh" || { say "!! serve"; exit 94; }
ssh -i $KEY -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -N -L $LPORT:localhost:$RPORT ubuntu@$BOX & TUN=$!
export URL=http://localhost:$LPORT/v1 BENCHBOOK_MODEL_POLICY__BASE_URL=http://localhost:$LPORT/v1
export PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1
up=0; for i in $(seq 1 120); do curl -sf -o /dev/null $URL/models && { up=1; break; }; kill -0 $TUN 2>/dev/null || break; sleep 10; done
if [ $up != 1 ]; then say "!! server not up"; $S "tail -n 20 \$(ls -t $WT/code/inference/logs/vllm-*.log | head -1)"; exit 95; fi
say "server up: $NAME${LORA:+ + $LORA_NAME} DP=$NG on $BOXNAME:$RPORT GPUs $GPUS -> firo :$LPORT, CONC $CONC"
fails=0
for cmd in "$@"; do
  say "cmd start: $cmd"
  bash -c "$cmd"; rc=$?
  say "cmd end rc=$rc: $cmd"
  [ $rc = 0 ] || fails=$((fails + 1))
  curl -sf -o /dev/null $URL/models || { say "!! server gone"; exit 96; }
done
say "done, $fails failed"
exit $fails
