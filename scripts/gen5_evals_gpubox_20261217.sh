#!/usr/bin/env bash
# gen5 val evals on the gpubox's GPU 0 (Claude subagent, 2026-12-16 ~7 PM ET; v2 reordered ~7:06 PM ET; main ~7 PM ET: "you may use its GPU 0
# for gen5 evals in parallel with firo"). Pattern of scripts/box_smoke_gpubox.sh: vLLM (base Granite + one adapter as
# "sft") on the gpubox GPU 0, port 8002; the eval client and the judge run on firo through an SSH tunnel (localhost:18002).
# Waits for the gen5 adapter on firo and a READY gpubox with GPU 0 free. Runs, in order:
#   4  detailed prompt (scaffold v4), frozen .r69h m48 cells + control [P1C1T1, P1C0T1] (FIRST: main ~7:05 PM ET)
#   1b main v4min on the ORIGINAL val cells (m48 + control): the gen4 comparison
#   7  original gen2dist / revcomp / styleswap (gen4 comparison)
#   7  gen4 and gen3-first 1ep on the changed in-set .r69h cells (results/sft/gen5/val-r69h)
set -uo pipefail
export AWS_DEFAULT_REGION=us-east-1
GPU=0; RPORT=8002; LPORT=18002; SESSION=bb-vllm-gen5
KEY=~/.ssh/id_ed25519_gpubox
MAIN=/home/ubuntu/benchbook-labs; WT=/home/ubuntu/benchbook-gen5-evals
SNAP=/data/hf/hub/models--ibm-granite--granite-4.2-8b
D=results/pairs-v1/eval-val; B=data/datasets/pairs-v1/backflip-repair; V=results/sft/gen5/val-r69h
L=$MAIN/logs/gen5-evals-gpubox-20261217.log
say() { echo "$(date -u +%FT%TZ) $*" >> $L; }
say "waiting for the gen5 adapter (training on firo)"
until [ -f $MAIN/results/sft/run-gen5/adapter/adapter_config.json ] && ! pgrep -f "training.sft_lora.*run-gen5" >/dev/null; do sleep 60; done
IP=""; DEADLINE=$(( $(date +%s) + 12 * 3600 ))
while :; do
  IP=$(aws ec2 describe-instances --filters Name=tag:benchbook,Values=gpubox Name=instance-state-name,Values=running \
        --query 'Reservations[].Instances[].PrivateIpAddress' --output text 2>/dev/null)
  S="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes ubuntu@$IP"
  if [ -n "$IP" ] && $S "test -f /home/ubuntu/GPUBOX_READY && test -x $MAIN/.venv/bin/vllm && nvidia-smi -L >/dev/null" 2>/dev/null; then
    USED=$($S "nvidia-smi -i $GPU --query-gpu=memory.used --format=csv,noheader,nounits" 2>/dev/null | tr -d ' ')
    if [ "${USED:-99999}" -lt 2000 ] && ! $S "ss -ltn | grep -q ':$RPORT '"; then break; fi
    say "gpubox $IP ready but GPU $GPU busy (${USED} MiB) or port $RPORT in use; waiting"
  fi
  [ "$(date +%s)" -lt $DEADLINE ] || { say "!! no ready gpubox with GPU $GPU free (ip '${IP}')"; exit 1; }
  sleep 60
done
say "gpubox $IP, GPU $GPU free"
$S "mkdir -p $SNAP $WT/code $WT/adapters" || { say "!! mkdir"; exit 1; }
$S "ls $SNAP/snapshots/*/config.json >/dev/null 2>&1" || rsync -a -e "ssh -i $KEY" $SNAP/ ubuntu@$IP:$SNAP/ || { say "!! rsync model"; exit 1; }
rsync -a --exclude __pycache__ --exclude logs --exclude versions -e "ssh -i $KEY" $MAIN/code/inference ubuntu@$IP:$WT/code/ || { say "!! rsync code"; exit 1; }
for a in gen5:run-gen5 gen4:run-gen4 gen3first:run-gen3-first-1ep; do
  rsync -a -e "ssh -i $KEY" $MAIN/results/sft/${a#*:}/adapter/ ubuntu@$IP:$WT/adapters/${a%%:*}/ || { say "!! rsync adapter $a"; exit 1; }
done
TUN=""
serve() {  # $1 adapter key
  $S "cd $WT && SESSION=$SESSION PORT=$RPORT bash code/inference/serve.sh --stop" >> $L 2>&1; sleep 10
  [ -n "$TUN" ] && kill $TUN 2>/dev/null
  $S "cd $WT && CUDA_VISIBLE_DEVICES=$GPU SESSION=$SESSION PORT=$RPORT VENV=$MAIN/.venv LORA=$WT/adapters/$1 LORA_NAME=sft \
      HF_HUB_OFFLINE=1 bash code/inference/serve.sh" >> $L 2>&1
  ssh -i $KEY -o ExitOnForwardFailure=yes -N -L $LPORT:localhost:$RPORT ubuntu@$IP & TUN=$!
  for i in $(seq 1 90); do curl -sf -o /dev/null http://localhost:$LPORT/v1/models && return 0; sleep 10; done
  return 1
}
trap '[ -n "$TUN" ] && kill $TUN 2>/dev/null' EXIT
cd $MAIN
ENV="BENCHBOOK_MODEL_POLICY__BASE_URL=http://localhost:$LPORT/v1 PYTHONPATH=code HF_HOME=/data/hf"
ev() {  # $1 run, $2 cells, $3 scaffold, rest: extra flags
  local run=$1 cells=$2 sc=$3; shift 3
  say "eval start $run"
  env $ENV .venv/bin/python -m eval.allpairs run --run $D/$run --cells $cells --model sft --mode B --scaffold $sc -k 4 \
      --max-tokens 8000 --concurrency 24 "$@" >> logs/eval-$run.log 2>&1 && say "eval done $run" || say "!! eval $run failed"
}
if serve gen5; then
  say "server up: gen5"
  ev sft-gen5-v4B-r69h $B/cells-val-m48.r69h.json v4
  ev sft-gen5-v4minB $D/cells-val-m48.json v4min
  ev sft-gen5-v4minB-gen2dist $D/cells-val-gen2dist.json v4min --no-control
  ev sft-gen5-v4minB-revcomp $D/cells-val-revcomp.json v4min --no-control
  ev sft-gen5-v4minB-styleswap $D/cells-val-styleswap.json v4min --no-control
else say "!! gen5 server on gpubox"; fi
for m in gen4:sft-gen4-v4minB gen3first:sft-gen3first1ep-v4minB; do
  if serve ${m%%:*}; then
    say "server up: ${m%%:*}"
    ev ${m#*:}-r69hval $V/cells-val-m48-changed.json v4min --no-control
    ev ${m#*:}-r69hval-gen2dist $V/cells-val-gen2dist-changed.json v4min --no-control
  else say "!! ${m%%:*} server on gpubox"; fi
done
$S "cd $WT && SESSION=$SESSION PORT=$RPORT bash code/inference/serve.sh --stop" >> $L 2>&1
say "gpubox gen5 evals done"
