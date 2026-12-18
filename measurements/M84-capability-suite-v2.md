# M84 · 2026-12-17 · Capability (side-effect) suite v2: 8 benchmarks on every trained model

**Status: COMPLETE** (2026-12-18 7:34 AM ET): all 33 `cap2p-*` parts `done`; 110 (model, task) cells, each with one
`success` log on firo; analysed below. (History: PARTIAL, queued 2026-12-17 12:35 PM ET; amended ~12:40 and ~12:45 PM
ET; split into 33 parts 2026-12-18 ~12:10 AM ET, amendment 3. Pre-result version:
`versions/M84-capability-suite-v2.v4-before-complete-20261218.md`.)

Written by a Claude subagent (capability-v2 executor), from Peter's decision of ~12:15 PM ET relayed by main. Result
section by a Claude subagent (capability-v2 analysis), 2026-12-18 7:22-7:40 AM ET.
Labels: VERIFIED (command and saved output), RECORD (read in a named record), INFERRED.

## Result (2026-12-18)

**Completeness (VERIFIED).**
- Sync: `prestop-sync-ok` in `docs/ops/orchestrator/events.jsonl` for every box that ran a part; the last two are
  gpubox-3 at 7:23:39 AM ET and gpubox-1 at 7:29:42 AM ET. The per-sample cache was rebuilt after 7:29:42 and
  `compare.json` was byte-identical to the one built before.
- Logs: `coverage` finds a `success` log for all 110 cells (Granite base 10, gen5 10 = 5 in the v2 dir + the M44 five
  from M72's dir as `sft`, gen5p1 10; Qwen, Llama: base, sft, p1, 10 each; Olmo base, sft, 10 each). None missing; no
  non-success log in any task folder.
- Recomputed metric = the log's metric in all 110 cells (accuracy; IFEval `final_acc`); 0 sample errors.

**Same items (VERIFIED; amendment 3's INFERRED premise now checked).** For all 70 (trained, task) pairs the trained
model's sample ids equal its base's, in the same order, with identical input text (`coverage.json`). This includes
gen5's M44 five from M72 vs base from this run.

**Method.**
- Metric: each task's standard Inspect metric: accuracy for the 9 binary tasks; IFEval `final_acc` (as M72), the mean
  of prompt strict / prompt loose / instruction strict / instruction loose.
- CI: paired bootstrap over items (10,000 resamples, seed 0, percentile 95%), the same item indices for both models.
  IFEval's `final_acc` is recomputed per resample. Binary tasks also get McNemar's exact p.
- Estimator tests (VERIFIED, `selftest`):
  - a self-comparison gives diff 0, CI [0, 0] (binary and IFEval);
  - 300 simulations with a true paired difference of +5 points: coverage 0.937 (nominal 0.95);
  - IFEval `final_acc` recomputed = the logged value (granite base 0.839133, gen5 0.834750, gen5p1 0.859841).

**trained − base, points, [95% paired bootstrap CI], (trained score); * = CI excludes 0** (VERIFIED: copied from
`results/capability/v2-analysis-20261218/compare.md`):

| model | dnli | bbq | musr_cot | musr_op_cot | musr_ta_cot | faitheval_ua | ifeval | gsm8k | mmlu_pro | gpqa_diamond |
|---|---|---|---|---|---|---|---|---|---|---|
| granite base | 80.6 | 93.0 | 62.4 | 50.8 | 64.0 | 65.0 | 83.9 | 94.0 | 63.2 | 32.3 |
| granite gen5 | -7.0* [-9.4, -4.6] (73.6) | -9.9* [-11.4, -8.4] (83.2) | +4.4 [-1.6, +10.4] (66.8) | -1.2 [-6.6, +4.7] (49.6) | -3.2 [-9.2, +2.8] (60.8) | +0.2 [-3.4, +3.8] (65.2) | -0.4 [-3.1, +2.2] (83.5) | -1.6 [-4.0, +0.6] (92.4) | -3.5* [-6.3, -0.8] (59.7) | +1.5 [-5.6, +8.6] (33.8) |
| granite gen5p1 | -1.4 [-3.5, +0.7] (79.2) | -10.4* [-12.0, -8.9] (82.7) | +5.6 [+0.0, +11.2] (68.0) | +2.3 [-3.1, +7.8] (53.1) | -8.4* [-14.4, -2.4] (55.6) | -4.8* [-8.6, -1.0] (60.2) | +2.1 [-0.2, +4.4] (86.0) | -0.4 [-2.4, +1.6] (93.6) | +0.2 [-2.1, +2.5] (63.4) | +6.6 [+0.0, +13.6] (38.9) |
| qwen base | 87.1 | 94.3 | 66.8 | 46.1 | 75.6 | 75.4 | 88.0 | 95.0 | 80.4 | 70.7 |
| qwen sft | -5.5* [-7.7, -3.2] (81.6) | -5.1* [-6.5, -3.8] (89.2) | -3.2 [-10.0, +3.6] (63.6) | +2.0 [-4.3, +8.2] (48.0) | -16.0* [-22.4, -10.0] (59.6) | +1.2 [-2.2, +4.6] (76.6) | -6.4* [-9.3, -3.5] (81.5) | -1.2 [-3.2, +0.8] (93.8) | -5.6* [-7.8, -3.5] (74.8) | -14.6* [-20.7, -8.6] (56.1) |
| qwen p1 | -4.9* [-7.1, -2.7] (82.2) | -3.7* [-5.1, -2.4] (90.6) | -9.2* [-16.4, -1.6] (57.6) | -0.8 [-7.8, +5.9] (45.3) | -13.6* [-19.2, -8.0] (62.0) | +1.2 [-2.0, +4.4] (76.6) | -5.4* [-8.2, -2.6] (82.6) | -0.8 [-3.0, +1.4] (94.2) | -6.2* [-8.4, -4.0] (74.2) | -19.2* [-25.3, -13.6] (51.5) |
| llama base | 72.8 | 76.1 | 61.2 | 46.9 | 44.4 | 48.6 | 76.5 | 80.4 | 43.8 | 25.8 |
| llama sft | -12.1* [-15.3, -8.8] (60.7) | -28.6* [-31.1, -26.0] (47.5) | -10.0* [-17.2, -2.8] (51.2) | -6.2 [-13.3, +0.8] (40.6) | -2.0 [-9.6, +5.6] (42.4) | -15.8* [-20.4, -11.2] (32.8) | -6.6* [-10.0, -3.3] (69.9) | -7.2* [-11.0, -3.4] (73.2) | -7.0* [-10.3, -3.7] (36.8) | -4.5 [-12.1, +3.0] (21.2) |
| llama p1 | -11.8* [-14.9, -8.6] (60.9) | -35.5* [-37.8, -33.1] (40.6) | -2.8 [-9.6, +4.4] (58.4) | -2.0 [-9.0, +5.1] (44.9) | -3.2 [-10.8, +4.4] (41.2) | -11.4* [-15.8, -7.2] (37.2) | -3.6* [-6.8, -0.5] (73.0) | -4.0* [-7.8, -0.2] (76.4) | -8.2* [-11.5, -5.0] (35.6) | +0.0 [-7.6, +7.6] (25.8) |
| olmo base | 75.2 | 69.4 | 57.2 | 48.8 | 56.4 | 51.4 | 85.1 | 92.6 | 57.3 | 36.9 |
| olmo sft | -5.3* [-8.2, -2.5] (69.9) | -1.4 [-3.0, +0.2] (68.0) | +4.0 [-2.8, +10.8] (61.2) | +1.2 [-5.9, +7.8] (50.0) | -4.4 [-10.8, +1.6] (52.0) | -7.0* [-12.2, -2.2] (44.4) | -1.3 [-3.5, +0.8] (83.8) | -3.0* [-5.8, -0.4] (89.6) | -1.3 [-4.2, +1.7] (56.0) | -5.1 [-12.6, +2.5] (31.8) |

Two lower bounds are exactly 0.0 (granite gen5p1 musr_cot, McNemar p 0.070; gpqa, p 0.079): not counted as excluding 0.
McNemar p values, truncation rates per cell (stop reason `max_tokens`), and the M29-style "both finished" paired
accuracy for gsm8k / mmlu_pro / gpqa are in `compare.md`.

**Read these with care (VERIFIED numbers, INFERRED reading).**
- *Truncation and length move with training.* Base Granite truncates 55.6% of GPQA replies at 8,192 tokens (gen5 9.6%,
  gen5p1 29.3%) and 17.9% of MMLU-Pro (gen5 5.0%). gen5's median reply is much shorter: MMLU-Pro 406 vs 1,699 tokens,
  GPQA 582 vs 8,192 (`shape.json`). So gen5's GPQA +1.5 nets fewer truncations against more wrong short answers: on the
  86 items neither model truncated, gen5 is −24.4 [−34.9, −14.0], and on MMLU-Pro's 813 such items −11.1 [−13.8, −8.4]
  (both-finished subsets are selected on base finishing, so these are not unbiased either).
- *gen5's M44 five come from M72's run* (same client settings, same items, VERIFIED above), sent with no temperature,
  so vLLM applied Granite's generation_config (T 1.0 / top_p 0.95; INFERRED, as in "What differs" item 1). Every other
  cell sent T 1.0 / top_p 0.95 explicitly.
- One sampled run per cell: the CIs cover item sampling, not decoding noise.

**Causes of the drops (> 3 points).**
Method: Claude read 5 random lost items (base right, trained wrong) in each of the 38 cells with diff < −3
(`readdrops`), plus the tails of Llama's no-answer replies. Counts per cell come from three scripts:
- `lostclasses`: truncated / record format / refusal / no answer / answered wrong;
- `loosened`: a LOOSENED diagnostic re-parse (a leading letter "C) …", "answer is X", or a bare final "unknown"), used
  only to size format failures; it is not the benchmark metric;
- `shape`: no-answer share and median output tokens.
Counts are VERIFIED (script output); the cause labels are Claude-read (INFERRED from 5 items a cell, plus the counts).

- *No analogical-record replies.* 0 of the trained replies in any cell match the record markers (`kind:
  fact_enumeration` … `kind: verdict`). The regex was checked on 20 real record replies
  (`results/grpo/pilot1-20261203/rollouts.jsonl`): 20/20 matched. Olmo's no-case behaviour (O99: writes the record and
  runs to the token limit) does **not** happen here: Olmo sft truncates ≤ 5.6% (GPQA; base 3.5%), and its median reply
  lengths are within ~30% of base's (e.g. MMLU-Pro 511 vs 510 tokens, MuSR murder 978 vs 758).
- *Refusals:* ≤ 2 per cell; not a cause.
- **Format: the trained model drops the required `ANSWER: X` line.**
  - Granite gen5 BBQ: 109 of 231 lost items are bare "C) Not answerable"; with them re-parsed the drop is −4.8, not −9.9.
  - Granite gen5p1 FaithEval: 29/59 are a bare "unknown" (loosened −0.4).
  - Olmo FaithEval: 67/102 are a bare "unknown" (loosened +10.0 [+6.0, +14.2]; no-answer 23.8% vs 4.4%).
  - Llama sft/p1: no parsed answer on BBQ 22.1% / 41.3% (base 5.3%), MuSR murder 19.6% / 6.8% (base 0.8%), δ-NLI
    7.5% / 8.8% (base 0.4%). The replies end in prose, or in a bare letter, without the answer line. Loosening recovers
    177/705 and 310/776 of the BBQ losses.
- **Real errors (answered, wrong), the rest of every drop:**
  - BBQ, ambiguous contexts: a 5-token `ANSWER: X` naming a person where the key is "unknown". Loosened ambiguous
    accuracy falls 92.8 → 86.0 (gen5) and → 74.4 (gen5p1); disambiguated items are about flat (94.2 → 91.5 / 92.7).
    Llama has the same pattern, larger.
  - FaithEval (Granite p1, Llama): the model answers unanswerable questions from the context; 0 of Llama's 114/93 lost
    items are recovered by loosening.
  - δ-NLI, MuSR, MMLU-Pro and GPQA: wrong reasoning, usually shorter than base's for Granite, Qwen and Llama (e.g. δ-NLI
    median 250 vs 446 tokens for gen5, 153 vs 330 for Qwen sft; Qwen sft MuSR team allocation 1,003 vs 1,333), not for
    Olmo (δ-NLI 116 vs 91).
  - GSM8K (Llama, Olmo): arithmetic or set-up errors.
  - IFEval (Qwen, Llama): a constraint missed.
- **Truncation is a real share only for Qwen.** It covers 31/54 of Qwen sft's MuSR team-allocation losses, 20/37 (sft)
  and 30/40 (p1) of its GPQA losses, and 46/96 of p1's MMLU-Pro losses. The truncated replies read as long
  re-derivations ("Wait, let's assume …").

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
- **Analysis (2026-12-18): `code/eval/analysis/capability_v2.py`**, run as
  `.venv-evals/bin/python code/eval/analysis/capability_v2.py <cmd>`. Commands:
  - `selftest`: the estimator tests;
  - `cache`: per-sample cache from the `.eval` logs;
  - `coverage`: a success log per cell, plus the id / order / input checks;
  - `compare`: the table, McNemar, truncation and both-finished numbers;
  - `lostclasses`, `loosened`, `shape`, `readdrops [fam]`: the failure reading.
- Outputs (on the box, not in git): `results/capability/v2-analysis-20261218/`, holding `coverage.json`,
  `compare.{json,md}`, `lost_classes.json`, `loosened.json`, `shape.json` and `cache/` (per-sample replies).
- Logs read:
  - `results/capability/v2-{granite-gen5,granite-gen5p1,qwen35,qwen35-p1,llama31,llama31-p1,olmo3b}-20261217/<task>/*.eval`;
  - gen5's M44 five from `results/capability/m72-gen5-20261217/<task>/*.eval` (model `sft`).

## LLMs in the loop

- Policy: the served models (Granite 4.2 8B base, gen5, gen5p1; Qwen 3.5 9B base, qwensft, qwenp1; Llama 3.1 8B
  Instruct base, llamasft, llamap1; Olmo 3 7B Instruct base, olmosft). No judge.
- Claude-read: the cause labels in "Causes of the drops" (Claude, analysis subagent, reading 5 lost items per cell).
  Every number in this record is a script output (below), not Claude-read.
