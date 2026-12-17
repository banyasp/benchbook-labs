#!/usr/bin/env bash
# M74 perturbation control as an orchestrator job (Claude kernel subagent, 2026-12-16). On ONE GPU of a named gpubox:
# training.bench_qwen_kernels grads on the same 3 gen3-qwen35 rows (gen3 Qwen adapter, no dropout) three ways:
#   torch  = transformers' torch fallback (--block fla,causal_conv1d)
#   pert   = torch fallback with every gated-delta-rule output multiplied by (1 + 2.5e-3 * N(0,1))   (the control)
#   kern   = fla + causal-conv1d kernels
# then compare + per-layer gradient differences (layers) of pert vs torch and kern vs torch. If pert moves layers 0-4 by
# tens of percent like kern does, the kernel gap is bf16-level noise amplified by backprop; if not, it is a real
# kernel difference. Results are pulled back to firo: results/bench/qwen-kernels-20261216/perturb/ (refuses to overwrite).
#   env (set by the orchestrator): BOXNAME, GPUS (one id), JOB
set -uo pipefail
MAIN=/home/ubuntu/benchbook-labs; cd $MAIN
BOXNAME=${BOXNAME:?}; GPUS=${GPUS:?}; JOB=${JOB:?}
OUT=results/bench/qwen-kernels-20261216/perturb
KEY=~/.ssh/id_ed25519_gpubox; WT=/home/ubuntu/benchbook-gpuq; VENV=.venv-qwen
say() { echo "$(TZ=America/New_York date '+%F %T %Z') [$JOB] $*"; }
[ -e $OUT ] && { say "!! $OUT exists on firo; refusing to overwrite"; exit 70; }
BOX=$(bash scripts/box_ip.sh $BOXNAME) || { say "!! box $BOXNAME not running"; exit 90; }
S="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes -o ServerAliveInterval=30 ubuntu@$BOX"
$S "test -f /home/ubuntu/GPUBOX_READY" || { say "!! $BOXNAME not READY"; exit 91; }
if ! $S "test -x $MAIN/$VENV/bin/python && test -e $MAIN/$VENV/lib/python3.12/site-packages/causal_conv1d"; then
  say "$VENV missing on $BOXNAME -> rsync"
  $S "test -x /home/ubuntu/.local/share/uv/python/cpython-3.12.14-linux-x86_64-gnu/bin/python3.12" || {
    $S "mkdir -p /home/ubuntu/.local/share/uv/python" && rsync -a -e "ssh -i $KEY" \
      /home/ubuntu/.local/share/uv/python/cpython-3.12.14-linux-x86_64-gnu /home/ubuntu/.local/share/uv/python/cpython-3.12-linux-x86_64-gnu \
      ubuntu@$BOX:/home/ubuntu/.local/share/uv/python/ || { say "!! rsync uv python"; exit 92; }; }
  rsync -a -e "ssh -i $KEY" $MAIN/$VENV/ ubuntu@$BOX:$MAIN/$VENV/ || { say "!! rsync venv"; exit 92; }
fi
for d in code config; do
  rsync -a --exclude __pycache__ -e "ssh -i $KEY" $MAIN/$d ubuntu@$BOX:$WT/ || { say "!! rsync $d"; exit 92; }
done
for f in results/sft/gen3-qwen35/golden.jsonl results/sft/run-gen3-qwen35/adapter; do
  $S "mkdir -p $WT/$(dirname $f)" && rsync -a -e "ssh -i $KEY" $MAIN/$f ubuntu@$BOX:$WT/$(dirname $f)/ || { say "!! rsync $f"; exit 92; }
done
SNAP=/data/hf/hub/models--Qwen--Qwen3.5-9B
$S "ls $SNAP/snapshots/*/config.json >/dev/null 2>&1" || { $S "mkdir -p $SNAP" && rsync -a -e "ssh -i $KEY" $SNAP/ ubuntu@$BOX:$SNAP/; } \
  || { say "!! rsync model"; exit 92; }
RO=$WT/$OUT
$S "mkdir -p $RO" || exit 92
PY="cd $WT || exit 1; export CUDA_VISIBLE_DEVICES=$GPUS PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false; $MAIN/$VENV/bin/python -m training.bench_qwen_kernels"
say "start on $BOXNAME GPU $GPUS"
$S "$PY grads --block fla,causal_conv1d --out $RO/torch.pt > $RO/torch.log 2>&1" || { say "!! grads torch"; exit 97; }
$S "$PY grads --block fla,causal_conv1d --perturb 2.5e-3 --out $RO/pert.pt > $RO/pert.log 2>&1" || { say "!! grads pert"; exit 97; }
$S "$PY grads --out $RO/kern.pt > $RO/kern.log 2>&1" || { say "!! grads kern"; exit 97; }
for x in pert kern; do
  $S "$PY compare $RO/$x.pt $RO/torch.pt --out $RO/compare-$x-vs-torch.json > /dev/null 2>> $RO/compare.err" || { say "!! compare $x"; exit 98; }
  $S "$PY layers $RO/$x.pt $RO/torch.pt --out $RO/layers-$x-vs-torch.json > /dev/null 2>> $RO/compare.err" || { say "!! layers $x"; exit 98; }
done
mkdir -p $OUT
rsync -a --exclude '*.pt' -e "ssh -i $KEY" ubuntu@$BOX:$RO/ $MAIN/$OUT/ || { say "!! rsync back"; exit 96; }
for x in pert kern; do
  python3 -c "import json,sys;d=json.load(open(sys.argv[1]));c=json.load(open(sys.argv[2]));print(sys.argv[3],'early layers 0-4 diff_rel',[round(v,4) for v in d['early_layers_0_4_diff_rel_range']],'| overall',round(c['grad_diff_rel'],4),'cos',round(c['grad_cos'],4),'| max loss rel',c['max_loss_rel'])" \
    $OUT/layers-$x-vs-torch.json $OUT/compare-$x-vs-torch.json $x
done
say "done; results in $OUT"
