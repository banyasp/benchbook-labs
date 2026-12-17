#!/usr/bin/env bash
# M76 (Claude subagent, 2026-12-16 ~8:05 PM ET): GPU 0 of gpubox-1 free again (Qwen gen2dist done 8:03 PM), so run
# qwenraw-v4boxB-r69h (2,176 replies, cells + control) there now. Stops at 9:15 PM ET (gen5 needs GPU 0) or as soon as
# Granite main ends on GPU 1 (box_r69h_gpubox.sh then resumes the same run dir on GPU 1, skipping done samples).
set -uo pipefail
MAIN=/home/ubuntu/benchbook-labs; WT=/home/ubuntu/benchbook-box-smoke; KEY=~/.ssh/id_ed25519_gpubox; IP=172.31.28.232
S="ssh -i $KEY -o BatchMode=yes -o ConnectTimeout=20 ubuntu@$IP"
LOG=$MAIN/logs/box-r69h-20261216.log; R=$MAIN/results/pairs-v1/eval-val/qwenraw-v4boxB-r69h
DEADLINE=$(TZ=America/New_York date -d 'today 21:15' +%s)
say() { echo "$(TZ=America/New_York date '+%F %T %Z') $*" | tee -a $LOG; }
USED=$($S "nvidia-smi -i 0 --query-gpu=memory.used --format=csv,noheader,nounits" | tr -d ' ')
[ "${USED:-99999}" -lt 2000 ] || { say "!! GPU 0 busy (${USED} MiB)"; exit 1; }
$S "echo 'job: box-r69h-gpu0 (M76 subagent; Qwen qwenraw-v4boxB-r69h, vLLM :8010); expected release: 2026-12-16 ~8:55 PM ET, hard stop 9:15 PM ET' > /home/ubuntu/GPU_CLAIMS/gpu0"
$S "cd $WT && CUDA_VISIBLE_DEVICES=0 SESSION=bb-vllm-box0 PORT=8010 VENV=$MAIN/.venv MODEL=Qwen/Qwen3.5-9B NAME=qwen3.5-9b HF_HUB_OFFLINE=1 bash code/inference/serve.sh" | tee -a $LOG
ssh -i $KEY -o ExitOnForwardFailure=yes -N -L 18010:localhost:8010 ubuntu@$IP & TUN=$!
cleanup() { $S "cd $WT && SESSION=bb-vllm-box0 PORT=8010 bash code/inference/serve.sh --stop; rm -f /home/ubuntu/GPU_CLAIMS/gpu0" | tee -a $LOG; kill $TUN 2>/dev/null; say "GPU 0 released (Qwen main); claim gpu0 removed"; }
trap cleanup EXIT
for i in $(seq 1 90); do curl -sf -o /dev/null http://localhost:18010/v1/models && break; sleep 10; done
curl -sf -o /dev/null http://localhost:18010/v1/models || { say "!! Qwen server on GPU 0 not up"; exit 1; }
cd $MAIN; say "start qwenraw-v4boxB-r69h (qwenraw, :18010, GPU 0)"
env BENCHBOOK_MODEL_POLICY__BASE_URL=http://localhost:18010/v1 PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 \
  .venv/bin/python -m eval.allpairs run --run $R --cells $MAIN/data/datasets/pairs-v1/backflip-repair/cells-val-m48.r69h.json \
  --model qwenraw --mode B --scaffold v4box -k 4 --max-tokens 8000 --concurrency 24 \
  >> $MAIN/logs/eval-qwenraw-v4boxB-r69h.log 2>&1 & P=$!
while kill -0 $P 2>/dev/null; do
  [ "$(date +%s)" -ge "$DEADLINE" ] && { say "GPU 0 deadline: stopping Qwen main (resumes on GPU 1)"; kill $P; break; }
  grep -q "end base-v4boxB-r69h rc" $LOG && { say "Granite main ended on GPU 1: stopping Qwen main on GPU 0 (GPU 1 resumes it)"; kill $P; break; }
  sleep 20
done
wait $P; rc=$?
say "end qwenraw-v4boxB-r69h rc=$rc samples=$(wc -l < $R/samples.jsonl 2>/dev/null) errors=$(wc -l < $R/errors.jsonl 2>/dev/null || echo 0)"
env PYTHONPATH=code .venv/bin/python -m eval.analysis.choice_path_audit $R > $R/choice-path-audit.txt 2>&1
