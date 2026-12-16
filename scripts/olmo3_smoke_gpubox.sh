#!/usr/bin/env bash
# Olmo 3 7B Instruct smoke gate on the gpubox (policy-models-v1 §6 step 8; Claude subagent, 2026-12-16).
# Never touches firo's GPU: vLLM runs on the gpubox's GPU ${GPU:-2} (GPU 3 = Qwen-kernel agent, GPUs 0-1 = test reads);
# the eval client runs on firo (Jev keys stay here) through an SSH tunnel, with the olmo-onboarding code and main's data
# (run root /home/ubuntu/benchbook-olmo-run: code/ and config/ copied from the worktree, everything else symlinked).
#   [WAIT=1] bash scripts/olmo3_smoke_gpubox.sh   # find the box, rsync, serve, 20 val cells x k 2, summarize, stop
# Sampling (v3, Peter R148 2026-12-16): shared T 1.0 / top_p 0.95; v2 (card T 0.6) in scripts/versions/.
# Spend: ~40 replies' Jev option alignment on OpenRouter (Peter's money; approved for the smoke only).
set -uo pipefail
export AWS_DEFAULT_REGION=us-east-1
GPU=${GPU:-2}; RPORT=${RPORT:-8002}; LPORT=${LPORT:-18002}; SESSION=bb-vllm-olmo
KEY=~/.ssh/id_ed25519_gpubox
WT=/home/ubuntu/benchbook-olmo; RR=/home/ubuntu/benchbook-olmo-run; MAIN=/home/ubuntu/benchbook-labs
SNAP=/data/hf/hub/models--allenai--Olmo-3-7B-Instruct
RUN=$MAIN/results/pairs-v1/eval-val/olmoraw-v4B-smoke20-r69g
LOG=$MAIN/logs/olmo3-smoke-20261216.log
say() { echo "$(TZ=America/New_York date '+%F %T %Z') $*" | tee -a $LOG; }
# WAIT=1: wait (up to 12 h) for a READY gpubox instead of failing at once. v2 (coordinator, 2026-12-16 ~6:20 PM ET): the
# box launches from firo's base AMI and is filled by rsync (~40 min), so "running" is not "ready": wait for the marker
# file /home/ubuntu/GPUBOX_READY on the box (plus the venv and the GPUs). v1 in scripts/versions/.
IP=""; DEADLINE=$(( $(date +%s) + 12 * 3600 ))
while :; do
  IP=$(aws ec2 describe-instances --filters Name=tag:benchbook,Values=gpubox Name=instance-state-name,Values=running \
        --query 'Reservations[].Instances[].PrivateIpAddress' --output text 2>/dev/null)
  S="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes ubuntu@$IP"
  [ -n "$IP" ] && $S "test -f /home/ubuntu/GPUBOX_READY && test -x $MAIN/.venv/bin/vllm && nvidia-smi -L >/dev/null" 2>/dev/null && break
  [ "${WAIT:-0}" = 1 ] && [ "$(date +%s)" -lt $DEADLINE ] || { say "!! no ready gpubox (ip '${IP}')"; exit 1; }
  sleep 60
done
say "gpubox $IP"
$S "nvidia-smi --query-gpu=index,memory.used --format=csv,noheader; nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader; ss -ltn | grep -c :$RPORT" | tee -a $LOG
USED=$($S "nvidia-smi -i $GPU --query-gpu=memory.used --format=csv,noheader,nounits" | tr -d ' ')
[ "${USED:-99999}" -lt 2000 ] || { say "!! GPU $GPU busy (${USED} MiB used)"; exit 1; }
$S "ss -ltn | grep -q ':$RPORT '" && { say "!! port $RPORT in use"; exit 1; }
say "rsync model and code"
$S "mkdir -p $SNAP $WT" || { say "!! mkdir"; exit 1; }
rsync -a -e "ssh -i $KEY" $SNAP/ ubuntu@$IP:$SNAP/ || { say "!! rsync model"; exit 1; }
rsync -a --exclude __pycache__ -e "ssh -i $KEY" $WT/code $WT/config $WT/scripts ubuntu@$IP:$WT/ || { say "!! rsync code"; exit 1; }
$S "cd $WT && CUDA_VISIBLE_DEVICES=$GPU SESSION=$SESSION PORT=$RPORT VENV=$MAIN/.venv MODEL=allenai/Olmo-3-7B-Instruct \
    NAME=olmo-3-7b-instruct HF_HUB_OFFLINE=1 bash code/inference/serve.sh" | tee -a $LOG
ssh -i $KEY -o ExitOnForwardFailure=yes -N -L $LPORT:localhost:$RPORT ubuntu@$IP & TUN=$!
trap 'kill $TUN 2>/dev/null' EXIT
for i in $(seq 1 90); do curl -sf -o /dev/null http://localhost:$LPORT/v1/models && break; sleep 10; done
curl -sf http://localhost:$LPORT/v1/models >> $LOG || { say "!! server not up"; $S "tail -n 30 $WT/code/inference/logs/\$(ls -t $WT/code/inference/logs | head -1)" | tee -a $LOG; exit 1; }
say "server up; smoke start (sampling: shared T 1.0 / top_p 0.95, role policy; Peter R148 2026-12-16)"
mkdir -p $RUN && echo "Sampling label: the one shared setting for every open model, temperature 1.0, top_p 0.95 (role policy, as Granite and Qwen; Peter's R148 decision 2026-12-16). Olmo's model card says T 0.6 / top_p 0.95; that setting is NOT used." > $RUN/SAMPLING-LABEL.txt
rsync -a --delete --exclude __pycache__ $WT/code/ $RR/code/ && rsync -a --delete $WT/config/ $RR/config/
cd $RR && BENCHBOOK_MODEL_POLICY__BASE_URL=http://localhost:$LPORT/v1 PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 \
  .venv/bin/python -m eval.allpairs run --run $RUN --cells results/olmo3/cells-val-smoke20.r69g.json --model olmoraw \
  --mode B --scaffold v4 -k 2 --max-tokens 8000 --concurrency 8 --no-control >> $MAIN/logs/eval-olmoraw-v4B-smoke20-r69g.log 2>&1 \
  && say "smoke done" || say "!! smoke eval failed"
PYTHONPATH=code .venv/bin/python -m eval.analysis.format_smoke --run $RUN --out $RUN/format-smoke.json >> $LOG 2>&1
$S "cd $WT && SESSION=$SESSION PORT=$RPORT bash code/inference/serve.sh --stop" | tee -a $LOG
say "server stopped"
