#!/usr/bin/env bash
# v4box smoke (M76; Claude subagent, 2026-12-16): the short "box" prompt (format.box*.md) on 20 val cells x k 2.
# Never touches firo's GPU: vLLM (base Granite + the gen4 LoRA as "sft") runs on the gpubox's GPU ${GPU:-1}, port 8001;
# the eval client runs on firo (Jev keys stay here) through an SSH tunnel to localhost:18001.
#   [WAIT=1] nohup bash scripts/box_smoke_gpubox.sh &
# Runs: base Granite v4box, case (the 20 cells) + no-case (control, the 20 X1s) = 80 replies; gen4 v4box no-case = 40.
# Spend: Jev option alignment for ~120 replies on OpenRouter (Peter's money; approved for this smoke only).
set -uo pipefail
export AWS_DEFAULT_REGION=us-east-1
GPU=${GPU:-1}; RPORT=${RPORT:-8001}; LPORT=${LPORT:-18001}; SESSION=bb-vllm-box
KEY=~/.ssh/id_ed25519_gpubox
MAIN=/home/ubuntu/benchbook-labs; WT=/home/ubuntu/benchbook-box-smoke      # WT: on the gpubox (serve.sh + adapter)
SNAP=/data/hf/hub/models--ibm-granite--granite-4.2-8b
CELLS=$MAIN/results/olmo3/cells-val-smoke20.r69g.json      # M75's 20 in-set val cells (seeded), reused
RUNB=$MAIN/results/pairs-v1/eval-val/base-v4boxB-smoke20-r69g
RUNS=$MAIN/results/pairs-v1/eval-val/sft-gen4-v4boxB-nocase-smoke20-r69g
LOG=$MAIN/logs/box-smoke-20261216.log
say() { echo "$(TZ=America/New_York date '+%F %T %Z') $*" | tee -a $LOG; }
# Wait (up to 12 h) for a READY gpubox (marker /home/ubuntu/GPUBOX_READY, venv, GPUs) whose GPU $GPU is free.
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
  [ "${WAIT:-0}" = 1 ] && [ "$(date +%s)" -lt $DEADLINE ] || { say "!! no ready gpubox with GPU $GPU free (ip '${IP}')"; exit 1; }
  sleep 60
done
say "gpubox $IP, GPU $GPU free"
$S "nvidia-smi --query-gpu=index,memory.used --format=csv,noheader" | tee -a $LOG
say "rsync model (if missing), serve.sh, gen4 adapter"
$S "mkdir -p $SNAP $WT/code $WT/adapter" || { say "!! mkdir"; exit 1; }
$S "ls $SNAP/snapshots/*/config.json >/dev/null 2>&1" || rsync -a -e "ssh -i $KEY" $SNAP/ ubuntu@$IP:$SNAP/ || { say "!! rsync model"; exit 1; }
rsync -a --exclude __pycache__ --exclude logs --exclude versions -e "ssh -i $KEY" $MAIN/code/inference ubuntu@$IP:$WT/code/ || { say "!! rsync code"; exit 1; }
rsync -a -e "ssh -i $KEY" $MAIN/results/sft/run-gen4/adapter/ ubuntu@$IP:$WT/adapter/ || { say "!! rsync adapter"; exit 1; }
$S "cd $WT && CUDA_VISIBLE_DEVICES=$GPU SESSION=$SESSION PORT=$RPORT VENV=$MAIN/.venv LORA=$WT/adapter LORA_NAME=sft \
    HF_HUB_OFFLINE=1 bash code/inference/serve.sh" | tee -a $LOG
ssh -i $KEY -o ExitOnForwardFailure=yes -N -L $LPORT:localhost:$RPORT ubuntu@$IP & TUN=$!
trap 'kill $TUN 2>/dev/null' EXIT
for i in $(seq 1 90); do curl -sf -o /dev/null http://localhost:$LPORT/v1/models && break; sleep 10; done
curl -sf http://localhost:$LPORT/v1/models >> $LOG || { say "!! server not up"; $S "tail -n 30 $WT/code/inference/logs/\$(ls -t $WT/code/inference/logs | head -1)" | tee -a $LOG; exit 1; }
echo >> $LOG
say "server up (granite-4.2-8b + sft = gen4 adapter); smoke start"
cd $MAIN
ENV="BENCHBOOK_MODEL_POLICY__BASE_URL=http://localhost:$LPORT/v1 PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1"
env $ENV .venv/bin/python -m eval.allpairs run --run $RUNB --cells $CELLS --model base --mode B --scaffold v4box \
  -k 2 --max-tokens 8000 --concurrency 8 >> $MAIN/logs/eval-base-v4boxB-smoke20-r69g.log 2>&1 \
  && say "base smoke done" || say "!! base smoke failed"
env $ENV .venv/bin/python -m eval.allpairs run --run $RUNS --cells $CELLS --model sft --mode B --scaffold v4box \
  -k 2 --max-tokens 8000 --concurrency 8 --control-only >> $MAIN/logs/eval-sft-gen4-v4boxB-nocase-smoke20-r69g.log 2>&1 \
  && say "gen4 smoke done" || say "!! gen4 smoke failed"
env PYTHONPATH=code .venv/bin/python -m eval.analysis.box_smoke $RUNB $RUNS \
  --out results/pairs-v1/eval-val/box-smoke-20261216.json >> $LOG 2>&1
$S "cd $WT && SESSION=$SESSION PORT=$RPORT bash code/inference/serve.sh --stop" | tee -a $LOG
say "server stopped"
