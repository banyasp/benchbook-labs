#!/usr/bin/env bash
# SUPERSEDED 2026-12-16 7:35 PM ET by the orchestrator (scripts/orchestrator/); never ran a read (stopped while waiting).
# Test reads on a gpubox (Claude, GPU-queue executor, 2026-12-16 ~7:30 PM ET; docs/ops/gpu-queue-20261216.md tiers C-E).
# One vLLM server with data parallelism over the given GPUs of ONE pinned box (never looked up by tag: two boxes carry
# benchbook=gpubox), an SSH tunnel to firo, then scripts/test_once_runbook.sh reads in order (client + Jev on firo).
#   BOX=172.31.22.111 GPUS=0,1,2,3 RPORT=8100 LPORT=18100 JOB=test-base-granite \
#     [MODEL=ibm-granite/granite-4.2-8b NAME=granite-4.2-8b] [LORA=<firo adapter dir> LORA_NAME=sft] \
#     nohup bash scripts/test_reads_gpubox.sh "base-v4 both" "GO:base-v4box base-v4box both" >> logs/<job>.log 2>&1 &
# Each argument = one runbook call "<read> [which]"; prefix "GO:<name> " to wait for logs/GO-test-<name> first (a
# decision gate, e.g. the box smoke or option B; created by hand after the check). Claims /home/ubuntu/GPU_CLAIMS/gpu<N>
# on the box (refuses a GPU that is claimed, holds >= 1 GB or runs a process) and removes the claims at the end.
# Before serving it rsyncs code/, scripts/, config/ from firo into its own box dir (main 2026-12-16: boxes hold a 7:13 PM
# snapshot); outputs stay on firo (the client writes them), nothing is copied back.
set -uo pipefail
export AWS_DEFAULT_REGION=us-east-1
BOX=${BOX:?pinned private IP}; GPUS=${GPUS:?e.g. 0,1,2,3}; RPORT=${RPORT:?}; LPORT=${LPORT:?}; JOB=${JOB:?}
MODEL=${MODEL:-ibm-granite/granite-4.2-8b}; NAME=${NAME:-granite-4.2-8b}; LORA=${LORA:-}; LORA_NAME=${LORA_NAME:-sft}
KEY=~/.ssh/id_ed25519_gpubox
MAIN=/home/ubuntu/benchbook-labs; WT=/home/ubuntu/benchbook-gpuq; SESSION=bb-gpuq-$RPORT
NG=$(echo $GPUS | tr ',' '\n' | wc -l); CONC=${CONC:-$((24 * NG))}
S="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes -o ServerAliveInterval=30 ubuntu@$BOX"
say() { echo "$(TZ=America/New_York date '+%F %T %Z') [$JOB] $*"; }
cd $MAIN

say "waiting for $BOX READY and GPUs $GPUS free"
until $S "test -f /home/ubuntu/GPUBOX_READY && test -x $MAIN/.venv/bin/vllm" 2>/dev/null; do sleep 60; done
while :; do
  bad=""
  for g in ${GPUS//,/ }; do
    used=$($S "nvidia-smi -i $g --query-gpu=memory.used --format=csv,noheader,nounits" 2>/dev/null | tr -d ' ')
    procs=$($S "nvidia-smi -i $g --query-compute-apps=pid --format=csv,noheader" 2>/dev/null | wc -l)
    claim=$($S "cat /home/ubuntu/GPU_CLAIMS/gpu$g 2>/dev/null")
    if [ "${used:-99999}" -ge 1000 ] || [ "$procs" -gt 0 ] || { [ -n "$claim" ] && [ "${claim%% *}" != "$JOB" ]; }; then
      bad="$bad gpu$g(${used}MiB,${procs}p,'${claim}')"; fi
  done
  $S "ss -ltn | grep -q ':$RPORT '" && bad="$bad port$RPORT"
  [ -z "$bad" ] && break
  say "busy:$bad; waiting"; sleep 300
done
$S "mkdir -p /home/ubuntu/GPU_CLAIMS && for g in ${GPUS//,/ }; do echo '$JOB $(TZ=America/New_York date "+%F %T %Z") executor' > /home/ubuntu/GPU_CLAIMS/gpu\$g; done" \
  || { say "!! claim"; exit 1; }
release() { $S "for g in ${GPUS//,/ }; do grep -q '^$JOB ' /home/ubuntu/GPU_CLAIMS/gpu\$g 2>/dev/null && rm -f /home/ubuntu/GPU_CLAIMS/gpu\$g; done"; }
say "claimed GPUs $GPUS on $BOX"

SNAP=/data/hf/hub/models--${MODEL//\//--}
$S "mkdir -p $SNAP $WT/adapters" || { say "!! mkdir"; release; exit 1; }
$S "ls $SNAP/snapshots/*/config.json >/dev/null 2>&1" || rsync -a -e "ssh -i $KEY" $SNAP/ ubuntu@$BOX:$SNAP/ \
  || { say "!! rsync model"; release; exit 1; }
for d in code scripts config; do
  rsync -a --exclude __pycache__ --exclude logs --exclude versions --exclude .env -e "ssh -i $KEY" $MAIN/$d ubuntu@$BOX:$WT/ \
    || { say "!! rsync $d"; release; exit 1; }
done
LF=""
if [ -n "$LORA" ]; then
  [ -f $LORA/adapter_config.json ] || { say "!! no adapter in $LORA"; release; exit 1; }
  rsync -a -e "ssh -i $KEY" $LORA/ ubuntu@$BOX:$WT/adapters/$LORA_NAME-$(basename $(dirname $LORA))/ || { say "!! rsync adapter"; release; exit 1; }
  LF="LORA=$WT/adapters/$LORA_NAME-$(basename $(dirname $LORA)) LORA_NAME=$LORA_NAME"
  say "adapter $LORA sha256 $(sha256sum $LORA/adapter_model.safetensors | cut -c1-16)"
fi
TUN=""
cleanup() { [ -n "$TUN" ] && kill $TUN 2>/dev/null; $S "cd $WT && SESSION=$SESSION PORT=$RPORT bash code/inference/serve.sh --stop" ; release; say "server stopped, claims released"; }
trap cleanup EXIT
$S "cd $WT && CUDA_VISIBLE_DEVICES=$GPUS DP=$NG SESSION=$SESSION PORT=$RPORT VENV=$MAIN/.venv MODEL=$MODEL NAME=$NAME \
    $LF HF_HUB_OFFLINE=1 bash code/inference/serve.sh" || { say "!! serve"; exit 1; }
ssh -i $KEY -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -N -L $LPORT:localhost:$RPORT ubuntu@$BOX & TUN=$!
up=0; for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:$LPORT/v1/models && { up=1; break; }; sleep 10; done
[ $up = 1 ] || { say "!! server not up"; $S "tail -n 30 \$(ls -t $WT/code/inference/logs/vllm-*.log | head -1)"; exit 1; }
say "server up: $NAME ${LORA:+ + $LORA_NAME} DP=$NG on $BOX:$RPORT -> firo :$LPORT, client concurrency $CONC"

for spec in "$@"; do
  if [[ "$spec" == GO:* ]]; then
    gate=${spec%% *}; gate=${gate#GO:}; spec=${spec#* }
    say "waiting for gate logs/GO-test-$gate"
    until [ -f logs/GO-test-$gate ]; do
      curl -sf -o /dev/null http://localhost:$LPORT/v1/models || { say "!! server gone while waiting"; exit 1; }
      sleep 120
    done
  fi
  say "read: $spec"
  URL=http://localhost:$LPORT/v1 CONC=$CONC LORA_EXPECT=${LORA:+$WT/adapters/$LORA_NAME} bash scripts/test_once_runbook.sh $spec
  say "read end: $spec rc=$?"
done
say "all reads done"
