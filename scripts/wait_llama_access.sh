#!/usr/bin/env bash
# Poll Hugging Face every 10 min (up to 24 h) for access to meta-llama/Llama-3.1-8B-Instruct (Peter requested it
# 2026-12-16 evening); when granted, download it to /data/hf (safetensors + tokenizer, no original/ .pth copy).
cd /home/ubuntu/benchbook-labs
log=logs/llama-access-20261216.log
for i in $(seq 1 144); do
  if HF_HOME=/data/hf .venv-evals/bin/python -c "
from huggingface_hub import hf_hub_download
hf_hub_download('meta-llama/Llama-3.1-8B-Instruct','config.json')" >/dev/null 2>&1; then
    echo "$(TZ=America/New_York date) access granted; downloading" >> $log
    HF_HOME=/data/hf .venv-evals/bin/python -c "
from huggingface_hub import snapshot_download
p=snapshot_download('meta-llama/Llama-3.1-8B-Instruct', ignore_patterns=['original/*'])
print(p)" >> $log 2>&1 && echo "$(TZ=America/New_York date) LLAMA DOWNLOADED" >> $log || echo "$(TZ=America/New_York date) !! download failed" >> $log
    exit 0
  fi
  echo "$(TZ=America/New_York date) no access yet (check $i)" >> $log
  sleep 600
done
echo "$(TZ=America/New_York date) gave up after 24 h" >> $log
