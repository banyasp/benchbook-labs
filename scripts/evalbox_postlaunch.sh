#!/usr/bin/env bash
# Post-launch fill + smoke for ONE eval-only box (gpubox-3 .. gpubox-8, g6e.xlarge, 1 L40S, 32 GiB RAM).
# Written by Claude (eval-box subagent) 2026-12-17, adapted from scripts/gpubox2_postlaunch.sh (left unchanged).
#   scripts/evalbox_postlaunch.sh gpubox-N <source box name: gpubox-1|gpubox-2>
# 1) waits for scripts/launch_evalboxes.sh to log "LAUNCHED gpubox-N" (instance found by its own tag benchbook-box=gpubox-N),
#    then running; registers it in docs/ops/boxes.json (flock; eval_only true, gpus 1); waits for SSH.
# 2) syncs FROM the source gpubox (ssh -A push; firo fallback): ~/.local/share/uv/, the repo's .venv and .venv-qwen,
#    and /data/hf/hub/{Granite 4.2 8B, Qwen 3.5 9B, Llama 3.1 8B Instruct, Olmo 3 7B Instruct, blobs/} (rsync -aH keeps
#    links; blobs/ holds Llama's real files); then scripts/orchestrator/ensure_model.sh on each model (gate, firo fallback).
#    Pre-syncs the 8 adapters the queue serves into /home/ubuntu/benchbook-gpuq/adapters/<LORA_NAME>-<run> (the name
#    serve_and_run.sh uses). No secrets copied (no .netrc, no config/.env, no HF token: weights are served offline).
# 3) checks: nvidia-smi 1 GPU, torch+vllm import; claims GPU 0 (GPU_CLAIMS/gpu0, so the daemon never takes it),
#    writes GPUBOX_READY, and runs the smoke: serve_and_run.sh Granite + gen5 LoRA, 2 val cells, k 1, --no-control,
#    into results/orchestrator-smoke/run-evalbox-gpubox-N, while sampling the box's RAM every 5 s.
#    Pass -> claim removed (box schedulable once the daemon knows it). Fail -> GPUBOX_READY removed, claim kept.
# Never stops/terminates anything; reads only from the source box.
# v2 (2026-12-17 12:42 PM ET, for the Spot / other-type launcher scripts/launch_spot_evalboxes.sh): env LAUNCH_LOG (the
# launcher's log to wait on), BOX_EXTRA (JSON merged into the boxes.json entry, e.g. {"spot": true, "models": [...]}),
# BOX_ENV (lines appended to the box's /etc/environment, e.g. MAX_LEN=16384 for 24 GB GPUs: serve.sh reads MAX_LEN),
# SMOKE_CONC (CONC for the smoke). v1 (g6e.xlarge only) in scripts/versions/.
set -u
export AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=""
NAME=${1:?box name}; SRC=${2:?source box}
MAIN=/home/ubuntu/benchbook-labs; cd $MAIN
L=${LAUNCH_LOG:-$MAIN/logs/launch-evalboxes-20261217.log}
SYNCLOG=$MAIN/logs/evalbox-sync-$NAME-20261217.log
RAMLOG=$MAIN/logs/evalbox-ram-$NAME-20261217.log
KEY=/home/ubuntu/.ssh/id_ed25519_gpubox
SSHO=(-i "$KEY" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes -o ServerAliveInterval=30)
MODELS=(ibm-granite/granite-4.2-8b Qwen/Qwen3.5-9B meta-llama/Llama-3.1-8B-Instruct allenai/Olmo-3-7B-Instruct)
ADAPTERS="results/sft/run-gen5/adapter:sft results/sft/run-gen5-p1/adapter:sft results/sft/run-gen5-qwen35/adapter:qwensft
results/sft/run-gen5-qwen35-p1/adapter:qwensft results/sft/run-gen5-llama31/adapter:llamasft
results/sft/run-gen5-llama31-p1/adapter:llamasft results/sft/run-gen5-olmo3/adapter:olmosft results/sft/run-gen5-olmo3b/adapter:olmosft"
WT=/home/ubuntu/benchbook-gpuq
ts() { TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { echo "[$(ts)] POST $NAME $*"; }

until grep -q "LAUNCHED $NAME " "$L"; do
  grep -qE '\] (DEADLINE|CAP|QUOTA|QUOTA_ERROR) ' "$L" && { log "launcher ended without launching $NAME"; exit 1; }
  sleep 20
done
id=$(aws ec2 describe-instances --filters "Name=tag:benchbook-box,Values=$NAME" Name=instance-state-name,Values=pending,running \
     --query 'Reservations[].Instances[].InstanceId' --output text | awk '{print $1}')
[[ -z "$id" || "$id" == None ]] && { log "no pending/running instance tagged benchbook-box=$NAME"; exit 1; }
aws ec2 wait instance-running --instance-ids "$id"
read -r ip az typ < <(aws ec2 describe-instances --instance-ids "$id" --query \
  'Reservations[0].Instances[0].[PrivateIpAddress,Placement.AvailabilityZone,InstanceType]' --output text)
log "instance $id $typ $az $ip running"
EXTRA_JSON=${BOX_EXTRA:-}; [ -n "$EXTRA_JSON" ] || EXTRA_JSON='{}'
( flock 9
  python3 - "$NAME" "$id" "$ip" "$typ" "$az" "$EXTRA_JSON" <<'EOF'
import json, sys
p = "/home/ubuntu/benchbook-labs/docs/ops/boxes.json"
name, iid, ip, typ, az, extra = sys.argv[1:]
b = json.load(open(p))
b[name] = {"instance": iid, "ip": ip, "type": typ, "gpus": 1, "az": az, "name_tag": f"benchbook-{name}", "eval_only": True,
           **json.loads(extra)}
s = "{\n" + ",\n".join(f"  {json.dumps(k)}:{' ' * max(1, 10 - len(k))}{json.dumps(v)}" for k, v in b.items()) + "\n}\n"
json.loads(s); open(p, "w").write(s)
EOF
) 9>/tmp/evalbox-boxes-json.lock
log "registered in docs/ops/boxes.json"
R() { ssh "${SSHO[@]}" ubuntu@"$ip" "$@"; }
for i in $(seq 1 60); do R 'hostname; nproc; free -g | head -2; df -h / | tail -1' && break; log "ssh attempt $i failed"; sleep 15; done
R true || { log "SSH_FAILED"; exit 1; }
R "mkdir -p /home/ubuntu/.local/share/uv $MAIN $WT/adapters /home/ubuntu/GPU_CLAIMS && sudo mkdir -p /data/hf/hub && sudo chown -R ubuntu:ubuntu /data"

SIP=$(python3 -c "import json;print(json.load(open('docs/ops/boxes.json'))['$SRC']['ip'])")
G() { ssh -A "${SSHO[@]}" ubuntu@"$SIP" "$@"; }
eval "$(ssh-agent -s)" > /dev/null
trap 'ssh-agent -k > /dev/null 2>&1' EXIT
ssh-add "$KEY" 2>/dev/null
if G "ssh -o StrictHostKeyChecking=accept-new -o BatchMode=yes -o ConnectTimeout=20 ubuntu@$ip hostname" >/dev/null; then FWD=1; else FWD=0; fi
log "source $SRC ($SIP), agent forwarding ok=$FWD"
sync_one() {  # src... dest  (paths identical on both sides)
  local dest=${@: -1} srcs=("${@:1:$#-1}") t0=$SECONDS rc=1
  if (( FWD )); then
    G "rsync -aH ${srcs[*]} -e 'ssh -o StrictHostKeyChecking=accept-new -o BatchMode=yes -o ServerAliveInterval=30' ubuntu@$ip:$dest" >> "$SYNCLOG" 2>&1; rc=$?
    log "SYNC from $SRC ${srcs[*]} rc=$rc secs=$((SECONDS - t0))"
  fi
  if (( rc != 0 )); then
    t0=$SECONDS; rsync -aH "${srcs[@]}" -e "ssh ${SSHO[*]}" "ubuntu@$ip:$dest" >> "$SYNCLOG" 2>&1; rc=$?
    log "SYNC from firo ${srcs[*]} rc=$rc secs=$((SECONDS - t0))"
  fi
  return $rc
}
fail=0
sync_one /home/ubuntu/.local/share/uv/ /home/ubuntu/.local/share/uv/ || fail=1
sync_one $MAIN/.venv $MAIN/.venv-qwen $MAIN/ || fail=1
H=/data/hf/hub
sync_one $H/models--ibm-granite--granite-4.2-8b $H/models--Qwen--Qwen3.5-9B $H/models--meta-llama--Llama-3.1-8B-Instruct \
         $H/models--allenai--Olmo-3-7B-Instruct $H/blobs $H/ || fail=1
for m in "${MODELS[@]}"; do bash scripts/orchestrator/ensure_model.sh "$ip" "$m" || fail=1; done
for a in $ADAPTERS; do
  d=${a%%:*}; n=${a##*:}; AD=$WT/adapters/$n-$(basename $(dirname $d))
  [ -f $d/adapter_config.json ] || { log "adapter $d missing on firo (skipped)"; continue; }
  R "mkdir -p $AD" && rsync -a -e "ssh ${SSHO[*]}" $MAIN/$d/ ubuntu@$ip:$AD/ || { log "adapter sync $d failed"; fail=1; }
done
log "SYNC_DONE fail=$fail"
R "nvidia-smi -L; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader; df -h / | tail -1; free -m | head -2;
   cd $MAIN && timeout 900 .venv/bin/python -c 'import torch, vllm; print(\"torch\", torch.__version__, \"cuda\", torch.cuda.device_count(), \"vllm\", vllm.__version__)'" 2>&1 | sed "s/^/[$(ts)] POST $NAME check: /"
ngpu=$(R 'nvidia-smi -L | grep -c "^GPU"'); okpy=$(R "cd $MAIN && timeout 600 .venv/bin/python -c 'import torch;print(torch.cuda.device_count())'" 2>/dev/null)
log "CHECK gpus=$ngpu torch_cuda=$okpy fail=$fail"
if (( fail != 0 )) || [[ "$ngpu" != 1 || "$okpy" != 1 ]]; then log "NOT_READY"; exit 1; fi

if [ -n "${BOX_ENV:-}" ]; then   # v2: box-level serve defaults (ssh sessions read /etc/environment through PAM)
  printf '%s\n' $BOX_ENV | R "sudo tee -a /etc/environment > /dev/null" && log "BOX_ENV appended to /etc/environment: $BOX_ENV"
fi
# smoke (GPU 0 claimed first, so the daemon never takes it while the smoke runs)
R "echo 'evalbox-smoke-$NAME $(ts) evalbox_postlaunch' > /home/ubuntu/GPU_CLAIMS/gpu0 && echo '$(ts)' > /home/ubuntu/GPUBOX_READY"
( while true; do echo "$(TZ=America/New_York date '+%T') $(R "free -m | awk '/^Mem:/ {print \"used\",\$3,\"avail\",\$7,\"total\",\$2}'; ps -eo rss,comm --sort=-rss | head -4 | tr '\n' ' '" 2>/dev/null)"; sleep 5; done ) > "$RAMLOG" 2>&1 &
RAMPID=$!
RUN=results/orchestrator-smoke/run-evalbox-$NAME
t0=$SECONDS
[ -n "${SMOKE_CONC:-}" ] && export CONC=$SMOKE_CONC
JOB=evalbox-smoke-$NAME BOXNAME=$NAME GPUS=0 RPORT=8100 LPORT=$((18190 + ${NAME#gpubox-})) \
  MODEL=ibm-granite/granite-4.2-8b NAME=granite-4.2-8b LORA=results/sft/run-gen5/adapter LORA_NAME=sft \
  bash scripts/orchestrator/serve_and_run.sh \
  "K=1 bash scripts/orchestrator/ev.sh $RUN sft v4 results/orchestrator-smoke/cells-2.json --no-control" \
  > logs/orch/evalbox-smoke-$NAME.log 2>&1
src=$?
kill $RAMPID 2>/dev/null
n=$(wc -l < $RUN/samples.jsonl 2>/dev/null || echo 0); e=$(wc -l < $RUN/errors.jsonl 2>/dev/null || echo 0)
minavail=$(awk '$2=="used" {print $5}' "$RAMLOG" | sort -n | head -1); maxused=$(awk '$2=="used" {print $3}' "$RAMLOG" | sort -n | tail -1)
log "SMOKE rc=$src samples=$n errors=$e secs=$((SECONDS - t0)) ram_used_max_MiB=$maxused ram_avail_min_MiB=$minavail (log $RAMLOG)"
oom=$(R "sudo dmesg 2>/dev/null | grep -ciE 'out of memory|oom-kill'" 2>/dev/null)
log "dmesg OOM lines: ${oom:-?}"
if (( src == 0 )) && [[ "$n" -ge 2 && "$e" == 0 ]]; then
  R "rm -f /home/ubuntu/GPU_CLAIMS/gpu0"; log "SMOKE_PASS; GPU 0 claim removed"
else
  R "rm -f /home/ubuntu/GPUBOX_READY"; log "SMOKE_FAIL; GPUBOX_READY removed, GPU 0 claim kept"; exit 1
fi
