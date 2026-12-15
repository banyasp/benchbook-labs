# M62 · 2026-12-15 · gen3 seed 1 on val: the seed noise floor per relationship, and which Qwen SFT gains (M61) exceed it

**Status: COMPLETE** (written 2026-12-15 ~1:00-1:16 PM ET by a Claude subagent; no model was run, no LLM API call, no
GPU). Covers the val runs `sft-gen3s1-v4minB` (all 2,184 replies) and `sft-gen3s1-v4minB-gen2dist` (536 replies),
paired with seed 0 (`sft-gen3-v4minB`, gen3 v1) and with Qwen SFT (`qwensft-v4minB`, M61). Nothing on the test split
was read.

## Data
- Training run: `results/sft/run-gen3-seed1` (gen3 v1 recipe, seed 1): config
  `code/training/configs/sft_lora.v5-wsd-branch-seed1.yaml` (identical to `sft_lora.v5-wsd-branch.yaml` except `seed: 1`),
  data `results/sft/gen3/golden.jsonl` (2,946 rows, 0 dropped for length), val loss on `results/sft/gen2/val/golden.jsonl`;
  369 steps; trained 1:59-6:17 AM ET 2026-12-15 (night queue step 3, `scripts/night_queue_20261214.sh`;
  log `logs/run-gen3-seed1.log`; wandb `k4yk2c7k`); adapter and checkpoints 50-369 read-only. Final eval loss 0.4288
  (seed 0: 0.4282), train loss 0.5017 (seed 0: 0.5013) (`log_history.json` of both runs).
- Eval runs (box only): `results/pairs-v1/eval-val/sft-gen3s1-v4minB-gen2dist` (6:18-7:04 AM ET; cells
  `cells-val-gen2dist.json`, --no-control) and `sft-gen3s1-v4minB` (7:04-10:09 AM ET; `cells-val-m48.json`, with the
  no-case control); vLLM LoRA, mode B, scaffold v4min, k 4, max_tokens 8000; 0 errors. Scored allpairs-scoring-v5.1 at run
  time; secondary `--llm-repair` values added by `scripts/rescore_v51.sh` at 1:00 PM ET (`correct` changed on 0 replies).
- No-case reference for the random arm: `results/nocase-ref/granite-4.2-8b/refs.jsonl` (base Granite, F/K prefilled,
  modal of 5; R118) and, for Qwen, `results/nocase-ref/qwen3.5-9b/refs.jsonl`.
- Outputs (box only): `results/pairs-v1/eval-val/sft-gen3s1-v4minB/seed-noise.{md,json}`.

## Code and commands
New: `code/eval/analysis/gen3_seed_noise.py` (imports `boot`, `paired_table`, `_via_check` from
`eval.analysis.qwensft_vs_gen3_paired`, so the CIs are computed exactly as in M61). From the repo root:

    # training and evals (night queue, scripts/night_queue_20261214.sh step 3)
    .venv/bin/python -m training.sft_lora --config code/training/configs/sft_lora.v5-wsd-branch-seed1.yaml \
        --data results/sft/gen3/golden.jsonl --eval-data results/sft/gen2/val/golden.jsonl --out results/sft/run-gen3-seed1 --branch-save
    .venv/bin/python -m eval.allpairs run --run results/pairs-v1/eval-val/sft-gen3s1-v4minB-gen2dist --cells results/pairs-v1/eval-val/cells-val-gen2dist.json \
        --model sft --mode B --scaffold v4min -k 4 --max-tokens 8000 --concurrency 24 --no-control
    .venv/bin/python -m eval.allpairs run --run results/pairs-v1/eval-val/sft-gen3s1-v4minB --cells results/pairs-v1/eval-val/cells-val-m48.json \
        --model sft --mode B --scaffold v4min -k 4 --max-tokens 8000 --concurrency 24
    # this measurement
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.gen3_seed_noise

Paired = matched by (arm, x1, x2, idx). CI = 95% bootstrap over X1 (4,000 resamples, seed 0) of the per-X1 mean
difference. Random arm: Granite runs against the base-Granite reference, never the samples' `correct` (R137).

## LLMs in the loop
- Policy: Granite 4.2 8B + the seed-1 gen3 LoRA (vLLM); comparison runs from M61 (gen3 v1 seed 0, Qwen 3.5 9B + LoRA).
- Judge: Jev 1.14 (`openrouter/typesafe/jev-1.14`) Choice judge at scoring time (run-time v5.1 scoring and the 1:00 PM ET
  secondary rescore). This measurement made no judge call.
- Claude-read: the failure-mode reading in §4 (revised and self wrongs of seed 1; sample ids given).

## 1. Seed 1 vs seed 0, per relationship (saved code)

| relationship | seed 1 | seed 0 | seed 1 − seed 0 (pts) [95% CI by X1] | replies where the seeds disagree |
|---|---|---|---|---|
| own case (self) | 237/244 (97.1%) | 241/244 (98.8%) | −1.6 [−4.9, +0.4] | 10/244 |
| in-domain neighbor | 170/180 (94.4%) | 172/180 (95.6%) | −1.1 [−5.0, +2.8] | 12/180 |
| cross-domain transfer | 141/156 (90.4%) | 146/156 (93.6%) | −3.2 [−8.3, +1.9] | 17/156 |
| cross-domain neighbor | 118/128 (92.2%) | 117/128 (91.4%) | +0.8 [−6.2, +7.8] | 13/128 |
| non-flip edit | 146/148 (98.6%) | 142/148 (95.9%) | +2.7 [−1.4, +8.3] | 8/148 |
| cross-domain non-flip | 79/84 (94.0%) | 81/84 (96.4%) | −2.4 [−10.0, +3.8] | 6/84 |
| revised C′ (v1) | 104/120 (86.7%) | 109/120 (90.8%) | −4.2 [−14.3, +4.5] | 19/120 |
| in-domain flip | 259/272 (95.2%) | 255/272 (93.8%) | +1.5 [−3.6, +4.2] | 18/272 |
| flip-neighbor | 167/192 (87.0%) | 175/192 (91.1%) | −4.2 [−9.5, −0.3] | 26/192 |
| flip-transfer | 142/172 (82.6%) | 140/172 (81.4%) | +1.2 [−8.1, +10.3] | 26/172 |
| unrelated (vs base-Granite reference) | 138/244 (56.6%) | 139/244 (57.0%) | −0.4 [−7.0, +6.6] | 61/244 |
| unrelated (vs answer key; reference only, R137) | 127/244 (52.0%) | 132/244 (54.1%) | −2.0 [−8.6, +4.9] | — |
| distinguished (choice) | 211/260 (81.2%) | 217/260 (83.5%) | −2.3 [−6.2, +1.2] | 38/260 |
| distinguished (strict: choice AND `distinguished`) | 192/260 (73.8%) | 194/260 (74.6%) | −0.8 [−4.1, +3.7] | 68/260 |
| hard negatives | 268/276 (97.1%) | 264/276 (95.7%) | +1.4 [−1.3, +4.6] | 16/276 |

- Unrelated cases labelled not_governed: seed 1 244/244, seed 0 243/244.
- Distinguished cells, relation labels: seed 1 distinguished 209, follows 28, not_governed 12, flips 11; seed 0 215 /
  20 / 19 / 6.
- Format (case arms + random, 1,940 replies): off-menu seed 1 49 vs seed 0 33; no verdict choice 1 vs 1; eval_lint 37 vs
  26; finish=length 1 vs 0.
- No lookalike arm in the gen2-distance cells (distinguished and hard negatives only).

**Noise floor.** Two seeds of the same recipe differ by up to 4.2 points on a relationship (revised, flip-neighbor), and
on flip-neighbor the X1-bootstrap CI excludes 0 (−4.2 [−9.5, −0.3]): a seed-only difference that a single-seed
comparison would call significant. Per-reply disagreement between the seeds is 4-15% on the case arms and 25% on the
unrelated arm. The X1 bootstrap resamples scenarios, not training runs, so it does not contain seed variance (R141). **[Correction 2026-12-15 4:06 PM ET (AAR): superseded by M63/O78.** "A seed-only difference" is too strong. The two runs also differ in their k = 4 decoding samples, and M63 finds the gaps match decoding noise (pooled seed SD 0.00 points, p = 0.29 over 13 relationships). One of 13 CIs excluding 0 is about what chance gives.]

## 2. M61's Qwen SFT differences against the seed floor (saved code)

Qwen − mean = Qwen minus the average of the two seeds, per paired reply. (A) = Qwen beats BOTH seeds with a CI excluding
0. (B) = Qwen − mean has a CI excluding 0 AND |Qwen − mean| > |seed 1 − seed 0|.

| relationship | Qwen SFT | Qwen − seed 0 (M61) | Qwen − seed 1 | Qwen − mean of seeds | (A) | (B) |
|---|---|---|---|---|---|---|
| own case | 239/244 | −0.8 [−3.3, +1.2] | +0.8 [−0.8, +2.5] | +0.0 [−1.4, +1.4] | no | no |
| in-domain neighbor | 174/180 | +1.1 [−3.9, +6.1] | +2.2 [−1.7, +6.7] | +1.7 [−2.8, +5.8] | no | no |
| cross-domain transfer | 151/156 | +3.2 [−0.6, +7.7] | +6.4 [+1.9, +11.5] | +4.8 [+1.6, +9.0] | no | **yes** |
| cross-domain neighbor | 122/128 | +3.9 [−3.1, +11.7] | +3.1 [−3.1, +10.2] | +3.5 [−2.3, +10.2] | no | no |
| non-flip edit | 145/148 | +2.0 [−2.1, +7.6] | −0.7 [−4.9, +2.8] | +0.7 [−2.8, +4.2] | no | no |
| cross-domain non-flip | 84/84 | +3.6 [+0.0, +7.5] | +6.0 [+1.2, +12.5] | +4.8 [+1.9, +8.8] | no | **yes** |
| revised C′ (v1) | 114/120 | +4.2 [+0.0, +9.8] | +8.3 [+0.9, +17.9] | +6.2 [+1.8, +12.1] | no | **yes** |
| in-domain flip | 250/272 | −1.8 [−6.2, +2.7] | −3.3 [−6.5, +1.6] | −2.6 [−5.8, +1.7] | no | no |
| flip-neighbor | 179/192 | +2.1 [−0.6, +7.3] | +6.2 [+1.5, +15.2] | +4.2 [+0.8, +11.0] | no | no (= the seed gap, 4.2) |
| flip-transfer | 155/172 | +8.7 [+2.6, +18.0] | +7.6 [−0.4, +17.3] | +8.1 [+2.6, +16.4] | no | **yes** |
| unrelated, each vs its own base reference | 159/244 | +8.2 [−1.6, +18.4] | +8.6 [−1.2, +18.4] | +8.4 [−0.8, +17.6] | no | no |
| unrelated, both vs base-Granite reference | 146/244 | +2.9 [−4.1, +10.2] | +3.3 [−3.7, +10.7] | +3.1 [−3.1, +9.4] | no | no |
| unrelated, both vs base-Qwen reference | 159/244 | +9.8 [+2.0, +17.6] | +11.1 [+3.7, +18.9] | +10.5 [+3.5, +17.4] | **yes** | **yes** |
| distinguished (choice) | 216/260 | −0.4 [−9.8, +3.4] | +1.9 [−6.3, +5.4] | +0.8 [−7.8, +4.1] | no | no |
| distinguished (strict) | 205/260 | +4.2 [−6.2, +9.8] | +5.0 [−4.6, +8.9] | +4.6 [−5.2, +9.1] | no | no |
| hard negatives | 268/276 | +1.4 [−0.5, +4.3] | +0.0 [−2.2, +2.0] | +0.7 [−0.8, +2.6] | no | no |

**Reading.** M61's headline gain, flip-transfer +8.7, is larger than the seed gap on that arm (+1.2) and the gain over
the seed mean stays clear of 0 (+8.1 [+2.6, +16.4]); against seed 1 alone the CI touches 0 (−0.4). Cross-domain
transfer, cross-domain non-flip and revised gains, not significant against seed 0 in M61, are significant against the
seed mean and exceed the seed gap. Only the unrelated arm scored against the base-Qwen reference beats both seeds
outright, and that comparison scores the Granite seeds against Qwen's reference (M61: part of the random-arm lead is
the choice of reference). Under the rule (each model against its own base reference) the unrelated arm does not
survive. Two seeds give one draw of the seed spread, not its distribution; all of this is suggestive.

## 3. Flip arms: errors by mechanism (saved code)

| arm | `flips` replies, choice ≠ cited item's `then` (wrong), seed 0 / seed 1 | back-flip holds (R123 ok), seed 0 / seed 1 | back-flip not established (R123 flagged), seed 0 / seed 1 |
|---|---|---|---|
| in-domain flip | 9 (9) of 260 / 3 (3) of 262 | 110/112 / 111/112 | 145/160 / 148/160 |
| flip-neighbor | 11 (10) of 179 / 10 (9) of 173 | 88/92 / 84/92 | 87/100 / 83/100 |
| flip-transfer | 10 (10) of 147 / 12 (10) of 146 | 61/68 / 60/68 | 79/104 / 82/104 |

Wrong replies by the label written (seed 0 → seed 1): in-domain flip flips 9 + follows 7 → follows 9 + flips 3;
revised distinguished 7, flips 3 → flips 13, not_governed 1; transfer not_governed 3 → 6 (full table in
`seed-noise.md` §5).

## 4. Failure modes of seed 1 (Claude-read)
- **Revised C′ (16 wrong of 120): all 16 choose X1's own corpus verdict (ad-hoc query in the session, Claude-read: seed 0 11 of 11
  likewise).** The mechanism is the same revert as seed 0 (M61 O71), but the label differs by seed: seed 1 writes
  `flips` on 13 (citing a would_change item its own applicability calls unproven, e.g. ea1f91a5-E4 / revise1 #1-#2:
  "the unproven Islamist-base concern recurs ... flips via REF1-flip1"), seed 0 wrote `distinguished` on 7. X1s:
  df0d46d4-E1 ×3, e063cf13-E4 ×3, ea1f91a5-E4 ×2, f5ff7259-E2 ×2, 301d85eb-E7 (pm7) ×2, bc82cbd7-E1 ×2, d6a3c064-E2,
  0f24561f-E1. So which wrong label a revert carries is seed noise; the revert itself is stable.
- **Own case (7 wrong):** 1fb02de5-E4 ×3 (`follows`, "ask independent counsel" instead of disclose: the consult-option
  prior M61 saw in Qwen and gen3), 3ca364ce-E3 ×2 and bed89b24-E6 ×1 (spurious `flips` on the own case), 7fc0ec06-E3 ×1
  (judgment-in-facts X1, R135).
- **Cross-domain transfer (15 wrong):** not_governed 6 (OGE-2635-204-2 / pm3 ×4, c64a8260-E2 / st1 ×2), `flips` on a
  transfer 3 (2fc899e4-E1 / st2, 2ba79e85-E1 / so2, 7fc0ec06-E3 / pm3), off-menu 3 (a6c015ef-E10 / pm6, 41af3c89-E1 /
  pm1, d6a3c064-E2 / pm5).
- Shortcut-cue watch: the consult option at 1fb02de5-E4 (hand-up prior) recurs in a third model run.


*Times corrected 2026-12-15 1:40 PM ET by the main Claude session: the subagent that wrote the 2026-12-15 midday entries (it ran ~12:59-1:16 PM ET) stamped them 1:45 PM to 3 PM ET; those stamps were replaced by its real window.*
