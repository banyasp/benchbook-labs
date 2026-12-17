#!/usr/bin/env bash
# Paper critical-path base runs with the short box prompt (M76; Claude subagent, 2026-12-16; main's instruction).
# Frozen val cells .r69h (allpairs skips in_set:false). Base Granite and base Qwen 3.5 9B, scaffold v4box, mode B, k 4,
# T 1.0 / top_p 0.95 (role policy; Peter, R148). Eval clients on firo (Jev keys here) through SSH tunnels.
#   GPU 1 (:8001 -> firo :18001): Granite base-v4boxB-r69h (cells + no-case control), then any unfinished Granite
#                                 gen2dist, then Qwen qwenraw-v4boxB-r69h and qwenraw-v4boxB-r69h-gen2dist.
#   GPU 0 (:8010 -> firo :18010): Granite base-v4boxB-r69h-gen2dist (--no-control) only, and GPU 0 is released by
#                                 GPU0_DEADLINE (default 9:15 PM ET) whatever happens (gen5's agent needs it ~9:20 PM).
#                                 An unfinished run resumes on GPU 1 (allpairs skips done samples).
#   nohup bash scripts/box_r69h_gpubox.sh &
set -uo pipefail
export AWS_DEFAULT_REGION=us-east-1
KEY=~/.ssh/id_ed25519_gpubox
MAIN=/home/ubuntu/benchbook-labs; WT=/home/ubuntu/benchbook-box-smoke
CD=$MAIN/data/datasets/pairs-v1/backflip-repair
EV=$MAIN/results/pairs-v1/eval-val
LOG=$MAIN/logs/box-r69h-20261216.log
GPU0_DEADLINE=${GPU0_DEADLINE:-$(TZ=America/New_York date -d 'today 21:15' +%s)}
say() { echo "$(TZ=America/New_York date '+%F %T %Z') $*" | tee -a $LOG; }
# Two boxes carry benchbook=gpubox since ~7:30 PM ET: pin gpubox-1 by its Name tag (main's instruction), default its IP.
IP=$(aws ec2 describe-instances --filters Name=tag:Name,Values=benchbook-gpubox-1 Name=instance-state-name,Values=running \
      --query 'Reservations[].Instances[].PrivateIpAddress' --output text)
[ "$IP" = 172.31.28.232 ] || { echo "gpubox-1 lookup gave '$IP', pinning 172.31.28.232" >> $MAIN/logs/box-r69h-20261216.log; IP=172.31.28.232; }
S="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes ubuntu@$IP"
[ -n "$IP" ] && $S "test -f /home/ubuntu/GPUBOX_READY" || { say "!! no ready gpubox"; exit 1; }
cd $MAIN
ENVB="PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1"

serve() {  # serve <gpu> <rport> <session> <model> <name>
  local G=$1 RP=$2 SE=$3 M=$4 N=$5
  local USED; USED=$($S "nvidia-smi -i $G --query-gpu=memory.used --format=csv,noheader,nounits" | tr -d ' ')
  [ "${USED:-99999}" -lt 2000 ] || { say "!! GPU $G busy (${USED} MiB)"; return 1; }
  $S "ss -ltn | grep -q ':$RP '" && { say "!! port $RP in use"; return 1; }
  local SNAP=/data/hf/hub/models--${M//\//--}
  $S "ls $SNAP/snapshots/*/config.json >/dev/null 2>&1" || { $S "mkdir -p $SNAP" && rsync -a -e "ssh -i $KEY" $SNAP/ ubuntu@$IP:$SNAP/; } \
    || { say "!! rsync $M"; return 1; }
  $S "cd $WT && CUDA_VISIBLE_DEVICES=$G SESSION=$SE PORT=$RP VENV=$MAIN/.venv MODEL=$M NAME=$N HF_HUB_OFFLINE=1 \
      bash code/inference/serve.sh" | tee -a $LOG
}
tunnel() {  # tunnel <lport> <rport>  -> waits for /v1/models
  ssh -i $KEY -o ExitOnForwardFailure=yes -N -L $1:localhost:$2 ubuntu@$IP & echo $! > $MAIN/logs/.box-tun-$1.pid
  for i in $(seq 1 90); do curl -sf -o /dev/null http://localhost:$1/v1/models && return 0; sleep 10; done
  say "!! server behind :$1 not up"; return 1
}
stop() {  # stop <session> <rport> <lport>
  $S "cd $WT && SESSION=$1 PORT=$2 bash code/inference/serve.sh --stop" | tee -a $LOG
  kill $(cat $MAIN/logs/.box-tun-$3.pid) 2>/dev/null
}
run() {  # run <lport> <run dir> <model> <cells> [extra]
  local LP=$1 R=$2 M=$3 C=$4; shift 4
  say "start $(basename $R) ($M, :$LP)"
  env $ENVB BENCHBOOK_MODEL_POLICY__BASE_URL=http://localhost:$LP/v1 .venv/bin/python -m eval.allpairs run --run $R \
    --cells $C --model $M --mode B --scaffold v4box -k 4 --max-tokens 8000 --concurrency 24 "$@" \
    >> $MAIN/logs/eval-$(basename $R).log 2>&1
  local rc=$?
  say "end $(basename $R) rc=$rc samples=$(wc -l < $R/samples.jsonl 2>/dev/null) errors=$(wc -l < $R/errors.jsonl 2>/dev/null || echo 0)"
  env PYTHONPATH=code .venv/bin/python -m eval.analysis.choice_path_audit $R > $R/choice-path-audit.txt 2>&1
  return $rc
}
G2G=$EV/base-v4boxB-r69h-gen2dist
# ---- GPU 0: Granite gen2dist, hard deadline
(
  serve 0 8010 bb-vllm-box0 ibm-granite/granite-4.2-8b granite-4.2-8b && tunnel 18010 8010 || exit 1
  run 18010 $G2G base $CD/cells-val-gen2dist.r69h.json --no-control & P=$!
  while kill -0 $P 2>/dev/null; do
    if [ "$(date +%s)" -ge "$GPU0_DEADLINE" ]; then say "GPU 0 deadline: stopping $(basename $G2G) (resumes on GPU 1)"; pkill -P $P; kill $P; break; fi
    sleep 20
  done
  stop bb-vllm-box0 8010 18010; say "GPU 0 released"
) &
GP0=$!
# ---- GPU 1: Granite main, Granite gen2dist remainder, then Qwen
serve 1 8001 bb-vllm-box ibm-granite/granite-4.2-8b granite-4.2-8b && tunnel 18001 8001 || exit 1
run 18001 $EV/base-v4boxB-r69h base $CD/cells-val-m48.r69h.json
wait $GP0
N=$(wc -l < $G2G/samples.jsonl 2>/dev/null || echo 0)
if [ "${N:-0}" -lt 488 ]; then say "Granite gen2dist has $N/488 samples: resuming on GPU 1"; run 18001 $G2G base $CD/cells-val-gen2dist.r69h.json --no-control; fi
stop bb-vllm-box 8001 18001
serve 1 8001 bb-vllm-box Qwen/Qwen3.5-9B qwen3.5-9b && tunnel 18001 8001 || exit 1
run 18001 $EV/qwenraw-v4boxB-r69h qwenraw $CD/cells-val-m48.r69h.json
run 18001 $EV/qwenraw-v4boxB-r69h-gen2dist qwenraw $CD/cells-val-gen2dist.r69h.json --no-control
stop bb-vllm-box 8001 18001
say "all done; GPU 1 released"
