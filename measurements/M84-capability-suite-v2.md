# M84 · 2026-12-17 · Capability (side-effect) suite v2: 8 benchmarks on every trained model

**Status: PARTIAL**: queued, nothing has run yet (2026-12-17 12:35 PM ET; amended ~12:40 and ~12:45 PM ET; split into 33 parts 2026-12-18 ~12:10 AM ET, amendment 3). The jobs are last in the GPU queue
(priority 95.2-95.8). Update this file when they finish.

Written by a Claude subagent (capability-v2 executor), from Peter's decision of ~12:15 PM ET relayed by main.
Labels: VERIFIED (command and saved output), RECORD (read in a named record), INFERRED.

## Amendment 3 · 2026-12-18 ~12:10 AM ET: the 7 jobs split into 33 parts (queue cost, no change to what is measured)

- **Why (Peter's cost goal, via main).** One 3.6-7.2 h monolith on a 4-GPU box keeps a ~$10.5/h box up for hours.
- **What.** The 7 `cap2-*` jobs are `cancel: true` (never started; VERIFIED in state.json: pending). They are replaced by
  33 `cap2p-<served model>-<task group>` jobs: one served model × {mmlu_pro} / {gpqa_diamond} / {the other 8 tasks}
  (gen5: the other 3, as the monolith asked). Same OUT dirs, flags, env, adapters and deps; the coverage check in the
  split script matched the monoliths' 105 (dir, model, task) cells exactly. Priorities 95.21-95.31 (mmlu_pro), 95.41-95.51
  (gpqa), 95.61-95.71 (rest): longest first.
- **What differs.** The base model and its adapter now run in separate Inspect calls (each on its own server), not one
  call per task. The items are the same if Inspect's seeded shuffle/limit is deterministic (INFERRED; check the sample
  ids when analysing).
- **Concurrent parts in one dir (VERIFIED, mock test 2026-12-18 12:10 AM ET).** A second `capability_v2.sh` for another
  model, started while the first model's log in the same task folder was `started`, left it alone; both ended `success`;
  nothing was superseded. Inspect writes `.eval` files atomically (temp file `.inspect_tmp_*`, not matched by `*.eval`).
  Two parts share only `<task>.stdout` (appends interleave; diagnostics only).
- **Estimate (INFERRED; `scripts/orchestrator/endgame_projection.py`).** Parts 21.3-41.7 GPU-h in total (0.25-1.81 h each,
  including 0.1 h serve start), vs 18.1-38.4 for the monoliths: about 3 GPU-h more serve starts. mmlu_pro (0.9-1.8 h a
  model) is left whole: `capability_v2.sh` has no shard option.

## Amendment 2 · 2026-12-17 ~12:45 PM ET: 8,192 tokens, not 16,384 (main's decision)

This supersedes amendment 1's token limit and estimate.

- **Why.** Main: 31-66 GPU-h is too much for the lowest-priority item, and would push "everything done" back by hours.
  Main also said that replies truncated at 4,096 tokens without thinking are mostly runaway loops, which 16k only makes
  longer. That claim is main's and is UNVERIFIED here: the M29 truncated replies were not read for loops.
- **Settings.**
  - gsm8k, mmlu_pro and gpqa_diamond: max_tokens 8,192.
  - `-M client_timeout=7200` is kept.
  - Sample sizes are unchanged: 500, 1,000 seed 7, and 198.
  - The M44 five and MuSR stay at 4,096.
  - Script: `capability_v2.sh` v3. v2 is kept as `versions/capability_v2.v2-16k-long-tasks.sh`.
  - Mock test (VERIFIED, 12:45 PM ET): mmlu_pro log max_tokens 8192, bbq 4096.
- **Reporting.** The truncation rate per model × task is reported beside every score. Because 8,192 may still cut
  replies, MMLU-Pro and GPQA also get paired accuracy on the items both models answered (M29 method).
- **Estimate (INFERRED; `python3 code/eval/capability/m84_checks/estimate_v3_8k.py`).** Same token upper bound and
  throughput bracket as amendment 1 (bound known-answer ratio 0.90). est_hours is set to the upper value.

| job | est GPU-h at 8k |
|---|---|
| cap2-granite-gen5 | 3.1-6.6 |
| cap2-granite-gen5p1 | 1.7-3.5 |
| cap2-qwen35 | 3.3-7.1 |
| cap2-qwen35-p1 | 1.7-3.5 |
| cap2-llama31 | 3.3-7.1 |
| cap2-llama31-p1 | 1.7-3.5 |
| cap2-olmo3b | 3.3-7.1 |

Total: 18.0-38.4 GPU-h, which replaces amendment 1's 30.9-65.9 (and the 11.8-24.8 at 4,096).

## Amendment 1 · 2026-12-17 ~12:40 PM ET (superseded by amendment 2 on tokens and estimate): 16,384 tokens for GSM8K, MMLU-Pro and GPQA (main's decision)

Main (Peter was writing): at 4,096 tokens, 24-69% of MMLU-Pro and GPQA replies are truncated, so the score measures
reply length. That could bias base vs trained if training changes reply length.

- **Max tokens.**
  - gsm8k, mmlu_pro and gpqa_diamond: 16,384 tokens.
  - The M44 five and MuSR op/ta: 4,096 as in M72, so they stay comparable.
  - Script: `capability_v2.sh` v2. v1 is kept as `scripts/orchestrator/versions/capability_v2.v1-4096-all-tasks.sh`.
  - Item 2 under "What differs" is superseded; its M29 facts still hold.
- **Client timeout for the long tasks: `-M client_timeout=7200`.**
  - The OpenAI SDK's default read timeout is 600 s (VERIFIED: `openai.DEFAULT_TIMEOUT`).
  - M29's 12k re-runs ended in `APITimeoutError` (VERIFIED, log headers). That this timeout caused them is INFERRED,
    not reproduced.
- **Tests (VERIFIED, 12:34-12:35 PM ET).**
  - Mock-run logs show max_tokens 16384 for gsm8k and gpqa_diamond, and 4096 for bbq.
  - A dead-URL gpqa run records `model_args {'client_timeout': 7200}`. It errors with `APIConnectionError`, not an
    argument error.
- **Reporting.** The truncation rate (replies that hit max_tokens or have no parseable answer) is reported beside every
  score, for each model × task. MMLU-Pro and GPQA also get paired accuracy on the items both models answered, as in
  M29's addendum.
- **New estimate (INFERRED; `python3 code/eval/capability/m84_checks/estimate_v2_16k.py`).**
  - Token upper bound: every reply truncated at 4,096 runs on to 16,384. The truncated shares are base Granite's in
    M29: MMLU-Pro 30.1%, GPQA 69%, GSM8K ≤ 4%.
  - Known-answer check of that bound: M29's GPQA ck100 at 12,000 tokens wrote 1,111,977 tokens, 0.90 of the bound
    (1,240,338).
  - Throughput bracket as before.
  - est_hours is set to the upper value.

| job | est GPU-h at 16k |
|---|---|
| cap2-granite-gen5 | 5.4-11.6 |
| cap2-granite-gen5p1 | 2.8-6.0 |
| cap2-qwen35 | 5.7-12.1 |
| cap2-qwen35-p1 | 2.8-6.0 |
| cap2-llama31 | 5.7-12.1 |
| cap2-llama31-p1 | 2.8-6.0 |
| cap2-olmo3b | 5.7-12.1 |

Total: 30.9-65.9 GPU-h, which replaces the 11.8-24.8 below. The tail may run longer: the last 16k replies of a task
decode with little batching.

- **Llama jobs vs the Llama test jobs (VERIFIED, jobs.yaml and `code/harness/episode.py`).**
  - Both use `REASONING_PARSER: none`.
  - Both use the same no-date file, `code/inference/templates/llama31-8b-instruct-nodate.jinja`:
    - the `t-llamasft-*` jobs render it on the client (`LLAMA31_INSTRUCT.chat_template`; the prompt goes to
      `/v1/completions`);
    - the cap2 Llama jobs serve it as vLLM's `--chat-template`, because Inspect uses `/v1/chat/completions`.
  - No `t-llamasft-*` job is running (state at 12:35 PM ET: pending or cancelled).

## Question

Does SFT (gen5, and the P1 adapters) cost general capability? Peter called this "one of the last things we do": due
diligence, not the contribution.

## Task set (Peter's decision)

The 5 M44 tasks, as `scripts/orchestrator/capability_m44.sh` ran them for gen5 in M72, plus MMLU-Pro, GSM8K and
GPQA-diamond. MuSR runs in all three domains.

| run | Inspect task and flags | items | flags as |
|---|---|---|---|
| dnli | `code/eval/capability/analogy_tasks.py@dnli` | 1,200 | M44 / M72 |
| bbq | `inspect_evals/bbq --sample-shuffle 7 --limit 2000` | 2,000 | M44 / M72 |
| musr_cot | `inspect_evals/musr -T prompt_technique=cot` (default domain murder_mysteries) | 250 | M44 / M72 |
| musr_op_cot | `... -T domain=object_placements -T prompt_technique=cot` | 256 | M32 |
| musr_ta_cot | `... -T domain=team_allocation -T prompt_technique=cot` | 250 | M32 |
| faitheval_ua | `analogy_tasks.py@faitheval_ua` | 500 | M44 / M72 |
| ifeval | `inspect_evals/ifeval` | 541 | M44 / M72 |
| gsm8k | `inspect_evals/gsm8k -T fewshot=0 --limit 500` | 500 | M29 |
| mmlu_pro | `inspect_evals/mmlu_pro -T shuffle=false --sample-shuffle 7 --limit 1000` (a seeded sample of 12,032) | 1,000 | M29 |
| gpqa_diamond | `inspect_evals/gpqa_diamond --epochs 1` (Inspect's default is 4 epochs) | 198 | M29 |

Common settings:
- thinking off (`chat_template_kwargs.enable_thinking=false`);
- max 4,096 new tokens;
- `--max-connections 32`;
- T 1.0 / top_p 0.95 (see below);
- all models of a job run in one Inspect call per task, so they see the same items.

**MuSR coverage before this (VERIFIED, Inspect log headers via `loghdr.py`, see Code).**
- `inspect_evals/musr` defaults to `murder_mysteries` (`DEFAULT_DOMAIN` in `inspect_evals/musr/musr.py`).
- M44's and M72's `musr_cot` logs show `domain: murder_mysteries`, n 250. So they covered only murder mysteries.
- The other two domains ran only for the gen1-era checkpoints (M29 regular prompt: `musr_op`, `musr_ta`; M32 cot prompt:
  `musr_op_cot`, `musr_ta_cot`).

**Items match the earlier runs (VERIFIED).**
- Test: a mock run of all 10 tasks (`CAP_MOCK=1`, 2 items each, `HF_HUB_OFFLINE=1` as the orchestrator client runs it).
- For every task, both item ids are present in the reference run, with identical input text.
- Task args equal the reference's.
- References: M72 gen5 (the M44 five), M32 (`musr_op_cot`, `musr_ta_cot`), M29 (gsm8k, mmlu_pro, gpqa_diamond).
- MMLU-Pro's first two ids (4694, 11323) come out of the same seeded shuffle as M29's.
- Script: `.venv-evals/bin/python code/eval/capability/m84_checks/itemcheck.py <dir holding captest/>` (the mock
  output was in the session scratchpad). Output copied here.

## What differs from M29 / M72 (read before comparing numbers)

1. **Sampling is now set explicitly: T 1.0 / top_p 0.95** (R148's shared setting).
   - M29/M32/M44/M72 sent no temperature (log `GenerateConfig.temperature: None`, VERIFIED). vLLM 0.27.1 then applies
     the model's `generation_config.json` (`generation_config: str = "auto"` in `vllm/config/model.py`).
   - Granite's generation_config is T 1.0 / top_p 0.95 (VERIFIED, file in /data/hf). So for Granite this equals what
     M44/M72 ran (INFERRED: vLLM applying the defaults was not tested by a request).
   - The other families would otherwise have run at their own defaults:
     - Llama T 0.6 / top_p 0.9;
     - Olmo T 0.6 / top_p 0.95;
     - Qwen: its snapshot has no generation_config.
   - M29's text says "temperature 0"; its logs show that none was sent. INFERRED: M29 ran sampled, at Granite's T 1.0.
2. **max_tokens 4,096 for MMLU-Pro and GPQA, as M29, although M29 found that limit too short** (RECORD, M29 addendum
   2026-12-07):
   - truncated / no answer: MMLU-Pro 24-30%, GPQA 45-69%;
   - M29 called GPQA at 4,096 "invalid".
   - M29's 12,000-token re-runs did not finish (VERIFIED, log headers in
     `results/capability/m29-20261206/{mmlu_pro_12k,gpqa_diamond_12k}`):
     - all 4 MMLU-Pro models ended in `error` after ~60 min;
     - 3 of 4 GPQA models ended in `error` after ~60 min;
     - every error is a `RetryError` of `APITimeoutError` (cause not investigated).
   - Read these two benchmarks as M29's addendum did: truncation rate per model, plus paired accuracy on the items where
     both models answered.
   - The script can run a 12k pass (`CAP_MAXTOK=12000`, folder suffix `_12000`). It probably needs a longer `--timeout`
     through `CAP_EXTRA`. That is Peter's call.
3. **Base Granite runs the M44 five again** (dnli, bbq, musr_cot, faitheval_ua, ifeval).
   - The brief assumed they exist in M72. M72 ran only the gen5 adapter ("sft"; VERIFIED, one log per task).
   - Base had these tasks only in older runs:
     - M32 (dnli, bbq, musr_cot, faitheval_ua; same task args and 4,096 tokens, but max-connections 24, another server
       session, Dec 7);
     - M29 (ifeval).
   - gen5 is not re-run on the M44 five. M72's client settings equal this script's (VERIFIED: task args, max_tokens 4096,
     extra_body, max-connections 32, inspect_ai 0.3.295, inspect_evals 0.30.0).
   - Cost: ~0.25-0.55 GPU-h. Drop the job's second command to skip it.
4. **GSM8K is loaded with HF online.**
   - Under `HF_HUB_OFFLINE=1`, which serve_and_run.sh exports for client commands, the installed inspect_evals asks for
     the cache config `default-data_dir=main`, which /data/hf lacks, and fails. VERIFIED: mock run, 12:26 PM ET,
     `ValueError: Couldn't find cache for openai/gsm8k`.
   - The script sets `HF_HUB_OFFLINE=0` for gsm8k only. Its items still match M29 (check above).
5. **`inspect eval` exits 0 when a model's eval ends in `error`** (VERIFIED: dead URL, mock test 12:27 PM ET; rc 0 with
   an `error` log).
   - capability_v2.sh therefore decides success from the logs (a `success` log per requested model).
   - capability_m44.sh has the same gap: it prints "capability done" on rc 0. M72's logs are all `success`, so M72 is
     unaffected (VERIFIED, log headers).

## Script

`scripts/orchestrator/capability_v2.sh <out dir> <served names, comma-separated> [tasks]`. capability_m44.sh is
unchanged.

It is resume-safe, because orchestrator retries and v5 preemption re-run the whole command, and capability_m44.sh would
exit 70 on a re-run ("exists"):
- a task whose folder holds a `success` log for every requested model is skipped;
- non-success logs of the requested models are moved into `<task>/superseded-<UTC time>/` (kept, never deleted), and
  only those models run again.

Tests (VERIFIED, mock model, 2026-12-17 12:22-12:30 PM ET):
- a fresh run of all 10 tasks: rc 0 after the gsm8k fix;
- a re-run: every task skipped;
- an `error` log made with a dead URL: counted as a failure (rc 1). The next run moved it to `superseded-*`, re-ran the
  task and got rc 0;
- the log's GenerateConfig shows T 1.0, top_p 0.95, max_tokens 4096, max_connections 32 and the `enable_thinking` false
  body.

## Jobs (docs/ops/orchestrator/jobs.yaml; versions copy `versions/jobs.yaml.before-capability-v2-202612171230`)

One server per (model, adapter): serve_and_run.sh serves one LoRA. A job with a P1 adapter waits for its training job
and for the adapter file.

| job | prio | served | runs | deps | est GPU-h |
|---|---|---|---|---|---|
| cap2-granite-gen5 | 95.2 | granite-4.2-8b + gen5 (`run-gen5`) | base + gen5: musr_op/ta, gsm8k, mmlu_pro, gpqa; base: the M44 five | none | 1.9-4.1 |
| cap2-granite-gen5p1 | 95.3 | + gen5p1 (`run-gen5-p1`) | gen5p1: all 10 | g5p1-train | 1.1-2.3 |
| cap2-qwen35 | 95.4 | qwen3.5-9b + qwensft (`run-gen5-qwen35`) | both: all 10 | none | 2.2-4.6 |
| cap2-qwen35-p1 | 95.5 | + qwenp1 (`run-gen5-qwen35-p1`) | qwenp1: all 10 | qp1-train | 1.1-2.3 |
| cap2-llama31 | 95.6 | llama-3.1-8b-instruct + llamasft (`run-gen5-llama31`) | both: all 10 | none | 2.2-4.6 |
| cap2-llama31-p1 | 95.7 | + llamap1 (`run-gen5-llama31-p1`) | llamap1: all 10 | lp1-train | 1.1-2.3 |
| cap2-olmo3b | 95.8 | olmo-3-7b-instruct + olmosft (`run-gen5-olmo3b`, O92 retrain) | both: all 10 | olmo3b-train | 2.2-4.6 |

Total: 11.8-24.8 GPU-h, plus ~0.1 h of server start per job. est_hours is set to the upper bound.

Serving settings:
- Llama and Olmo: `REASONING_PARSER=none`, as in their eval jobs.
- Llama: the server chat template is the no-date template (M78),
  `SERVE_ENV=EXTRA=--chat-template=/home/ubuntu/benchbook-gpuq/code/inference/templates/llama31-8b-instruct-nodate.jinja`.
  vLLM's `--chat-template` flag exists in 0.27.1 (VERIFIED, `cli_args.py`). The flag has not yet been started on a
  server (UNVERIFIED). If vLLM refuses it, serve_and_run exits 95 at once.

Replaced jobs:
- `cap-qwen35` (pending) and `cap-olmo3` (blocked) have `cancel: true`; neither was deleted.
- A dry run on a copy of the state (12:31 PM ET) shows them `cancelled`, and the 7 new jobs as `pending` (3) or
  `blocked` on their training job (4).

**Estimate (INFERRED; `python3 code/eval/capability/m84_checks/estimate.py`).**
- Granite output tokens per model per task are taken from the log headers of M72 (M44 five), M32 (MuSR op/ta cot) and
  M29 (gsm8k, mmlu_pro, gpqa).
- Lower bound: those tokens divided by the saturated throughput of those runs (≥ 128 concurrent requests).
- Upper bound: the same tokens divided by the single-model throughput (M72, 32 concurrent), which is the saturated rate
  × 0.42-0.70 per task (median 0.47 for the new tasks).
- Known-answer check: the saturated rates of M32/M29 predict M44's 4-model wall time at 54.1 min against the observed
  56.0 min (ratio 1.04).
- MMLU-Pro and GPQA are 68% of the time.
- Token counts for Qwen, Llama and Olmo are unknown; Granite's are assumed. Qwen with thinking off could write more.

## Code

- Script: `scripts/orchestrator/capability_v2.sh`.
- Log-header reads: `.venv-evals/bin/python code/eval/capability/m84_checks/{loghdr,tput}.py <task dirs>`
  (`inspect_ai.log.read_eval_log(header_only=True)`).
- Summaries afterwards: `code/eval/capability/m44_summarize.py` (strict accuracy, McNemar vs base) and the M29 truncation
  method.

## LLMs in the loop

Policy only, once it runs: the served models. No judge. No numbers yet.
