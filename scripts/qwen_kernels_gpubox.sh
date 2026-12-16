#!/usr/bin/env bash
# R130 / M74 GPU checks on the gpubox's GPU 3 only (GPUs 0-2 belong to the main session). Claude subagent, 2026-12-16.
# Run from firo once the gpubox (tag benchbook=gpubox) is running and smoke-tested:
#   nohup bash scripts/qwen_kernels_gpubox.sh <private-ip> >> logs/qwen-kernels-gpubox-20261216.log 2>&1 &
# 1. rsync .venv-qwen and the bench code to the same paths on the gpubox;
# 2. there, with CUDA_VISIBLE_DEVICES=3: parity (torch fallback x2, kernels x2, 3 real rows each), then 10-step SFT
#    timings (Qwen without kernels, Qwen with kernels, Granite), then the SDPA backend probe (Granite, Olmo 3, Gemma 4);
# 3. rsync the results back to firo (results/bench/qwen-kernels-20261216/).
# Never stops or modifies either instance; refuses to start a GPU job while GPU 3 holds > 2 GB.
# The gpubox is launched from firo's base AMI and filled by the main session's rsync; nothing runs here until
# /home/ubuntu/GPUBOX_READY exists on it (coordinator, 2026-12-16 6:15 PM ET).
set -uo pipefail
IP=${1:?private ip}
KEY=~/.ssh/id_ed25519_gpubox
R=/home/ubuntu/benchbook-labs
OUT=results/bench/qwen-kernels-20261216
SSH="ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new -i $KEY ubuntu@$IP"
log() { echo "[$(TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z')] $*"; }
cd "$R"
until $SSH "test -e /home/ubuntu/GPUBOX_READY" 2>/dev/null; do sleep 60; done
log "GPUBOX_READY present"
log "smoke: $($SSH 'nvidia-smi --query-gpu=index,name,memory.used --format=csv,noheader' | tr '\n' ';')"
log "rsync .venv-qwen + code"
# the venv's interpreter is uv's managed CPython (symlinked); the base AMI may not have it
$SSH "test -x /home/ubuntu/.local/share/uv/python/cpython-3.12.14-linux-x86_64-gnu/bin/python3.12" || {
  log "uv CPython 3.12.14 missing on gpubox -> rsync"; $SSH "mkdir -p /home/ubuntu/.local/share/uv/python";
  rsync -a -e "ssh -i $KEY" /home/ubuntu/.local/share/uv/python/cpython-3.12.14-linux-x86_64-gnu /home/ubuntu/.local/share/uv/python/cpython-3.12-linux-x86_64-gnu "ubuntu@$IP:/home/ubuntu/.local/share/uv/python/"; }
# model weights (Qwen, Granite) if the main session's fill did not bring them; configs only for the attn probe
for m in models--Qwen--Qwen3.5-9B models--ibm-granite--granite-4.2-8b; do
  $SSH "test -d /data/hf/hub/$m/snapshots" || { log "$m missing -> rsync"; $SSH "sudo mkdir -p /data/hf/hub && sudo chown ubuntu /data /data/hf /data/hf/hub";
    rsync -a -e "ssh -i $KEY" "/data/hf/hub/$m" "ubuntu@$IP:/data/hf/hub/"; }
done
for m in models--allenai--Olmo-3-7B-Instruct models--google--gemma-4-12B-it; do
  $SSH "test -d /data/hf/hub/$m/snapshots" || { log "$m missing -> rsync config files only";
    (cd /data/hf/hub && rsync -aRL -e "ssh -i $KEY" $m/refs $m/snapshots/*/config.json "ubuntu@$IP:/data/hf/hub/"); }
done
rsync -a --delete -e "ssh -i $KEY" "$R/.venv-qwen/" "ubuntu@$IP:$R/.venv-qwen/" || { log "rsync venv failed"; exit 2; }
rsync -a -e "ssh -i $KEY" "$R/code/training/" "ubuntu@$IP:$R/code/training/"
rsync -a -e "ssh -i $KEY" "$R/scripts/qwen_kernels_gpubox.sh" "$R/scripts/build_venv_qwen.sh" "ubuntu@$IP:$R/scripts/"
for f in results/sft/gen3/golden.jsonl results/sft/gen3-qwen35/golden.jsonl results/sft/run-gen3-qwen35/adapter config/models.yaml; do
  $SSH "test -e $R/$f" || { log "missing on gpubox: $f -> rsync"; rsync -a -e "ssh -i $KEY" "$R/$f" "ubuntu@$IP:$R/$(dirname $f)/"; }
done
log "rsync done"
$SSH "mkdir -p $R/$OUT"
remote() {  # remote <name> <command...>: runs on GPU 3 in the repo, output to $OUT/<name>.log
  local name=$1; shift
  local used
  used=$($SSH "nvidia-smi -i 3 --query-gpu=memory.used --format=csv,noheader,nounits" | tr -d ' ')
  if [ "${used:-99999}" -gt 2048 ]; then log "GPU 3 busy (${used} MiB): skip $name"; return 1; fi
  log "start $name"
  $SSH "cd $R && export HF_HOME=/data/hf HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES=3 PYTHONPATH=code TOKENIZERS_PARALLELISM=false && $*" \
    > "/dev/null" 2>&1 < /dev/null
  local rc=$?
  log "end $name rc=$rc"
}
PY=.venv-qwen/bin/python
remote resolve-kernels "$PY -m training.bench_qwen_kernels resolve > $OUT/resolve-kernels.json 2> $OUT/resolve-kernels.err"
remote resolve-torch "$PY -m training.bench_qwen_kernels resolve --block fla,causal_conv1d > $OUT/resolve-torch.json 2> $OUT/resolve-torch.err"
remote grads-torch-a "$PY -m training.bench_qwen_kernels grads --block fla,causal_conv1d --out $OUT/grads-torch-a.pt > $OUT/grads-torch-a.log 2>&1"
remote grads-kernels-a "$PY -m training.bench_qwen_kernels grads --out $OUT/grads-kernels-a.pt > $OUT/grads-kernels-a.log 2>&1"
remote grads-torch-b "$PY -m training.bench_qwen_kernels grads --block fla,causal_conv1d --out $OUT/grads-torch-b.pt > $OUT/grads-torch-b.log 2>&1"
remote grads-kernels-b "$PY -m training.bench_qwen_kernels grads --out $OUT/grads-kernels-b.pt > $OUT/grads-kernels-b.log 2>&1"
remote compare "for p in 'torch-b torch-a' 'kernels-b kernels-a' 'kernels-a torch-a' 'kernels-b torch-b'; do set -- \$p; \
  $PY -m training.bench_qwen_kernels compare $OUT/grads-\$1.pt $OUT/grads-\$2.pt --out $OUT/compare-\$1-vs-\$2.json > /dev/null 2>> $OUT/compare.err; done"
QC=code/training/configs/sft_lora.v7b-qwen35-bench10.yaml
GC=code/training/configs/sft_lora.v5b-granite-bench10.yaml
remote sft-qwen-torch "$PY -m training.bench_qwen_kernels sft --block fla,causal_conv1d -- --config $QC --data results/sft/gen3-qwen35/golden.jsonl --out $OUT/sft-qwen-torch --no-wandb > $OUT/sft-qwen-torch.log 2>&1"
remote sft-qwen-kernels "$PY -m training.bench_qwen_kernels sft -- --config $QC --data results/sft/gen3-qwen35/golden.jsonl --out $OUT/sft-qwen-kernels --no-wandb > $OUT/sft-qwen-kernels.log 2>&1"
remote sft-granite "$PY -m training.bench_qwen_kernels sft -- --config $GC --data results/sft/gen3/golden.jsonl --out $OUT/sft-granite --no-wandb > $OUT/sft-granite.log 2>&1"
remote attn-probe "$PY -m training.bench_attn_backends --model ibm-granite/granite-4.2-8b allenai/Olmo-3-7B-Instruct google/gemma-4-12B-it --seq 8192 --out $OUT/attn-backends.json > $OUT/attn-backends.log 2>&1"
for n in sft-qwen-torch sft-qwen-kernels sft-granite; do
  $SSH "cd $R && PYTHONPATH=code $PY -m training.bench_qwen_kernels steptime $OUT/$n.log --from 1 --to 10 > $OUT/steptime-$n.json 2>&1"
done
mkdir -p "$R/$OUT"
rsync -a --exclude '*.pt' --exclude 'sft-*/' -e "ssh -i $KEY" "ubuntu@$IP:$R/$OUT/" "$R/$OUT/"
log "DONE; results in $OUT"
