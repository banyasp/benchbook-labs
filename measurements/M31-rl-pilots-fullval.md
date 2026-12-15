# M31 · 2026-12-08 · The RL pilots and their start checkpoint on the full val cells, per case-trace relationship

**Status: COMPLETE** (2026-12-11).
- Generation: checkpoint-100 05:04–07:13 ET Dec 8; ck100rl1 07:14–10:52 ET; grpo-pilot1 10:53–14:33 ET.
- The two RL runs' judge calls failed on Dec 8 (OpenRouter credits ran out at 07:25 ET). Both were rescored after
  Peter's top-up with `eval.allpairs rescore`: ck100rl1 on Dec 9 (cost $0.92), grpo-pilot1 on Dec 11. 0 score errors
  remain, and all five runs use allpairs-scoring-v4.
- The judge-free sections below were written during the outage. They are kept as the record and agree with the
  final numbers.

## Final result: the RL pilots, paired against their own start (choice accuracy, text-corrected)

| Relationship | ckpt-100 → ck100rl1 | final → grpo-pilot1 |
|---|---|---|
| No case | −2.0 [−9.7, +5.3] | −0.4 [−7.1, +5.8] |
| Own case | +0.0 [−2.5, +2.5] | +0.8 [−0.8, +2.5] |
| In-domain flip | −2.0 [−7.5, +3.2] | −1.3 [−3.5, +1.0] |
| Flip-neighbor* | +1.8 [−5.4, +8.8] | −3.4 [−10.2, +2.9] |
| Flip-transfer | +2.9 [−6.8, +12.1] | +3.7 [−4.6, +12.1] |
| Unrelated case | −4.5 [−11.3, +2.0] | +2.5 [−3.9, +9.5] |
| **Follows arms, pooled** | +0.6 [−0.9, +2.2] | −0.6 [−2.0, +0.8] |
| **Flip arms, pooled** | −0.3 [−4.0, +3.4] | −0.1 [−2.8, +2.7] |

Other rows:
- ck100rl1: non-flip edit +4.5 [+0.7, +8.4]; unrelated labelled not_governed +7.4 [+2.3, +12.7].
- pilot1: cross-domain transfer −5.1 [−10.0, −0.6] and cross-domain non-flip edit* −5.6 [−11.9, −1.1]. Two
  intervals excluding 0 out of 14 is about what chance gives.
- Full tables: `m31-paired-ck100rl1.md`, `m31-paired-pilot1.md`.

**Reading.**
- Neither pilot changes choice accuracy on any pooled relationship. ck100rl1's only gain is labelling unrelated
  cases not_governed more often, which doesn't improve their choices.
- M28's +10.6 on in-domain flips (30-X1 subset, outcome %) does not replicate on the full set.
- Scale: ck100rl1 saw 192 prompts, about 70 of them with a mixed group (M21: 35.6%); pilot1 saw about 112 prompts,
  about 20 mixed. These pilots can't say whether RL helps at a real scale (`docs/EXPERIMENT-PLAN-2026-12-11.md` §5).
  *[Correction 2026-12-15 5:14 PM ET (M71): the counts above came from M21's plug-in estimate. The pilots' own rollouts give 122 of 192 groups mixed for ck100rl1 and 75 of 192 for pilot1 (`frac_reward_zero_std` and the rollout logs agree). So the nulls are not explained by a lack of gradient alone; the policy barely moved (ck100rl1 max KL 0.0022, median grad norm 0.025, clip region 0).]*

## Question

The RL pilots were scored only on the 30-X1 val subset (M24, M28), where the intervals are about ±8–10 points. The
questions are:
- What does GRPO add over its own start checkpoint, on all 61 val X1s and every relationship?
- How does light SFT (checkpoint-100) compare with longer SFT (checkpoint-300 and the final adapter)?

## Data

- Cells: M17's `results/pairs-v1/eval-val/cells-val.json`, 485 cells over 61 val X1s (51 families), all 11
  relationships, plus the no-case control. k = 4, so 2,184 replies per model.
- Runs (registered in `measurements/runs.yaml`, M31):
  - `results/pairs-v1/eval-val/sft-ckpt100-v4B`: + LoRA `results/sft/run-gen1/checkpoint-100` (step 100 of 554; 800
    of 2,210 rows seen, 0.36 epoch).
  - `results/pairs-v1/eval-val/ck100rl1-v4B`: + `results/grpo/ck100rl1-20261204/adapter` (pending).
  - `results/pairs-v1/eval-val/grpo-pilot1-v4B`: + `results/grpo/pilot1-20261203/adapter` (SFT + 14 steps, R102;
    pending).
- Comparison runs come from M17: base-v4B, sft-ckpt300-v4B and sft-final-v4B.

## Method

- **Generation:** M17's settings exactly: `eval.allpairs run --cells cells-val.json --model sft --mode B --scaffold v4
  -k 4 --max-tokens 8000`. Each adapter is served alone as `sft` (`code/inference/serve.sh`, `LORA=`). Scoring is
  allpairs-scoring-v3 (Jev Choice option alignment, OpenRouter).
- **Per-run tables** (independent 95% family bootstrap):
  `PYTHONPATH=code .venv/bin/python -m eval.analysis.m17_sft_val --add ckpt100=sft-ckpt100-v4B --out
  results/pairs-v1/eval-val/m31-report`, renamed to `m31-report.md` (+ `.json`).
- **Paired differences** (new, `code/eval/analysis/m31_paired.py`): per-X1 means on the X1s both runs have, then the
  difference B − A with a 95% family bootstrap of the mean difference. Pooled rows:
  - follows = own case, revised, neighbor, non-flip edit, transfer, and the two cross-domain follows arms;
  - flips = in-domain flip, flip-neighbor, flip-transfer.
- **SFT trajectory command:** `PYTHONPATH=code .venv/bin/python -m eval.analysis.m31_paired --run
  ckpt100=sft-ckpt100-v4B --run ckpt300=sft-ckpt300-v4B --run final=sft-final-v4B --pair ckpt100:ckpt300 --pair
  ckpt300:final --pair ckpt100:final --out results/pairs-v1/eval-val/m31-sft-trajectory.md`.
- **LLMs in the loop:**
  - Policy: Granite 4.2 8B + LoRA.
  - Judge: Jev Choice, for the as-scored column only; the headline is text-corrected.
  - The readings below are Claude's, from the generated tables.

## Results: checkpoint-100 alongside the M17 runs

Choice accuracy, text-corrected, X1-averaged %, 95% family bootstrap (`m31-report.md`). * marks an extension arm,
which is not in gen1's training data.

| Relationship | base | ckpt-100 | ckpt-300 | final |
|---|---|---|---|---|
| No case | 51.6 [41.5, 61.5] | 56.1 [47.3, 64.5] | 61.5 [51.9, 71.3] | 57.8 [48.7, 66.0] |
| Own case | 85.2 [77.5, 91.9] | 95.9 [93.0, 98.4] | 98.4 [96.1, 100.0] | 98.8 [97.2, 100.0] |
| Revised case | 95.5 [87.5, 100.0] | 88.4 [78.6, 96.4] | 96.0 [91.1, 99.1] | 96.0 [91.1, 99.6] |
| In-domain neighbor | 80.0 [70.7, 88.6] | 88.3 [82.2, 93.2] | 95.0 [91.9, 97.8] | 95.0 [91.5, 97.9] |
| Non-flip edit | 89.2 [82.4, 95.2] | 92.7 [88.2, 96.9] | 99.3 [97.8, 100.0] | 100.0 [100.0, 100.0] |
| Cross-domain transfer | 76.3 [66.4, 85.0] | 89.7 [84.0, 94.7] | 96.2 [92.9, 98.7] | 97.4 [94.7, 99.4] |
| Cross-domain neighbor* | 68.0 [54.8, 79.8] | 87.5 [81.5, 93.2] | 90.6 [82.8, 96.9] | 85.9 [77.3, 93.8] |
| Cross-domain non-flip edit* | 91.2 [82.1, 97.6] | 92.5 [86.8, 97.4] | 96.9 [92.9, 100.0] | 97.5 [93.4, 100.0] |
| In-domain flip | 3.8 [0.5, 7.9] | 79.5 [73.4, 85.1] | 89.5 [82.9, 94.9] | 95.3 [92.2, 97.8] |
| Flip-neighbor* | 15.9 [8.8, 23.6] | 73.2 [64.2, 81.6] | 79.6 [69.8, 87.8] | 90.9 [84.7, 95.9] |
| Flip-transfer | 18.4 [8.3, 29.5] | 68.0 [57.3, 78.8] | 79.0 [70.7, 87.1] | 80.1 [69.1, 89.8] |
| Unrelated case | 46.7 [38.1, 55.0] | 59.4 [51.3, 67.2] | 61.9 [52.9, 70.3] | 62.7 [53.5, 70.8] |

Other metrics for checkpoint-100 (same report):

| Metric | Result |
|---|---|
| Copied a flipped verdict | in-domain 17.0 [11.8, 22.6]; flip-neighbor 14.5; flip-transfer 16.1 (final: 3.6 / 5.0 / 14.0) |
| Unrelated case labelled not_governed | 77.5 [70.8, 84.0] (ckpt-300 95.1, final 97.1) |
| Agreement with own no-case choice, unrelated arm | 65.6 [58.7, 72.6], vs a leave-one-out baseline of 68.1 |
| No verdict | 0 in every relationship |
| Discernment index (follows-arm copy rate − flip-arm copy rate) | +77.5 = 94.0 − 16.6 (ckpt-300 +88.1, final +90.0, Luna +68.9) |

The discernment index is computed from the full-set copy table. Every Granite run answered every sample, so the full
set is the common set.

### The SFT trajectory, paired (`m31-sft-trajectory.md`)

Choice accuracy, text-corrected. Each cell is the difference in points [95% family bootstrap]; ◆ marks an interval
that excludes 0.

| Relationship | ckpt-100 → ckpt-300 | ckpt-300 → final (epoch 2) | ckpt-100 → final |
|---|---|---|---|
| No case | +5.3 [−2.8, +12.5] | −3.7 [−9.7, +2.5] | +1.6 [−6.7, +9.7] |
| Follows arms, pooled | +4.6 [+3.0, +6.2] ◆ | −0.3 [−1.6, +1.0] | +4.3 [+2.3, +6.1] ◆ |
| In-domain flip | +10.0 [+5.5, +14.5] ◆ | +5.8 [+2.0, +10.4] ◆ | +15.8 [+11.2, +20.5] ◆ |
| Flip-neighbor* | +6.4 [−0.3, +13.4] | +11.3 [+5.6, +17.5] ◆ | +17.7 [+11.9, +23.2] ◆ |
| Flip-transfer | +11.0 [+3.4, +19.3] ◆ | +1.1 [−7.4, +7.8] | +12.1 [+3.4, +20.8] ◆ |
| Flip arms, pooled | +8.5 [+5.5, +11.6] ◆ | +5.9 [+3.2, +8.7] ◆ | +14.4 [+10.7, +18.1] ◆ |
| Unrelated case | +2.5 [−4.5, +10.0] | +0.8 [−6.2, +7.5] | +3.3 [−4.7, +10.7] |
| Unrelated, labelled not_governed | +17.6 [+12.1, +23.4] ◆ | | |

## Readings (Claude)

- **Flips are learned gradually.** Following an applicable case is nearly saturated by step 100. Pooled follows go 92.0
  → 96.6 by step 300, then stay flat.
  - Flips keep improving through epoch 2: pooled 77.0 → 85.5 → 91.4.
  - Not over-following a flipped case is the slow skill, and the one RL starts from.
- **Correction to M17's checkpoint reading.** M17 said the final adapter's flip lead over checkpoint-300 sat inside
  overlapping intervals, a little flip performance at no measurable cost. Paired by X1, epoch 2's flip gain is real:
  pooled +5.9 [+3.2, +8.7], and flip-neighbor +11.3 [+5.6, +17.5].
  - Flip-neighbor is an arm gen1 never trained on, so this is not only the training rows being refit (M16's reading
    of the loss curves).
  - Epoch 2 costs nothing on the follows arms (−0.3). No case is −3.7, within noise.
  - This does not decide the one-epoch rule. Checkpoint-300 sat mid-schedule (learning rate about half its peak), so a
    one-epoch run that decays to zero may close the gap. It does mean the gen2 one-epoch run should be checked
    against gen1-final on the flip arms specifically, not on loss.
  - MuSR murder mysteries is the possible cost of epoch 2 (M29: final 55.6 vs ck300 59.6).
- **Checkpoint-100 is the right baseline for ck100rl1.** On the full val set it sits at flips pooled 77.0 and
  unrelated not_governed 77.5. M28's subset numbers (in-domain flip 65.2) understated it.
  - RL from checkpoint-100 has to beat about 15 points of remaining flip gap to reach the final adapter.
  - Further SFT closed that gap at zero rollout cost.
- **Revised case is the one relationship where checkpoint-100 sits below base** (88.4 vs 95.5; intervals overlap).
  - The revised arm's key is C′'s verdict.
  - A partly trained model that has learned "follow the case" but not yet "read the case's weighing" can split
    between C′ and X1's original gold.
  - Not chased further.

## Results: ck100rl1 vs checkpoint-100 (provisional, judge-free)

As-scored and text-corrected accuracy for ck100rl1 are **invalid** until the rescore. `m31-paired-ck100rl1.md`
shows a fake collapse (cross-domain neighbor 0.0) because unscored replies count as unreadable. Two kinds of number
need no judge:

- **Relation labels** (from the reply), paired by X1:
  - unrelated case labelled not_governed 77.5 → 84.8, **+7.4 [+2.3, +12.7]**;
  - relation correct on flip arms pooled 83.0 → 82.8 (−0.2 [−2.7, +2.5]);
  - relation correct on follows arms pooled 92.8 → 94.3 (+1.5 [−0.9, +3.8]).
- **Accuracy on replies that list X1's option texts verbatim** (mapped by text, so no judge; about 95% of in-domain
  replies in both runs). Now the `acc_textonly` metric in `m31_paired`; command: `m31_paired --run
  ckpt100=sft-ckpt100-v4B --run ck100rl1=ck100rl1-v4B --run final=sft-final-v4B --run pilot1=grpo-pilot1-v4B --pair
  ckpt100:ck100rl1 --pair final:pilot1 --out results/pairs-v1/eval-val/m31-paired-rl-judgefree.md`:

  | Relationship | ckpt-100 | ck100rl1 | difference | replies (ckpt-100, ck100rl1) |
  |---|---|---|---|---|
  | Own case | 95.9 | 96.3 | +0.4 [−1.6, +2.6] | 237, 239 |
  | Revised case | 88.7 | 89.3 | +0.6 [−7.4, +9.5] | 116, 117 |
  | Non-flip edit | 92.7 | 97.2 | +4.5 [+0.7, +8.4] | 145, 147 |
  | In-domain flip | 79.8 | 77.9 | −1.8 [−7.4, +3.1] | 258, 259 |

**Reading (provisional).** On the full val set, 24 GRPO steps from checkpoint-100 make the model say "the case does
not govern" more often for unrelated cases. They do not improve in-domain flips. M28's +10.6 on the 30-X1 subset
(outcome %) does not replicate here. The cross-domain and transfer arms wait for the rescore.

## Results: grpo-pilot1 vs the final adapter (provisional, judge-free)

Same judge-free metrics, from `m31-paired-rl-judgefree.md`:

| Metric | Final | grpo-pilot1 | Difference |
|---|---|---|---|
| Own case accuracy (text-mapped) | 98.8 | 99.6 | +0.8 [−0.8, +2.5] |
| In-domain flip accuracy (text-mapped) | 95.5 | 94.3 | −1.2 [−3.3, +0.7] |
| Relation correct, follows pooled | 96.8 | 96.5 | −0.3 [−1.8, +1.9] |
| Relation correct, flips pooled | 94.4 | 95.2 | +0.8 [−0.4, +2.2] |
| Unrelated case labelled not_governed | 97.1 | 98.4 | +1.2 [+0.0, +2.6] |

**Reading:** a null, as expected. This is SFT + 14 effective GRPO steps (R102), and M21 found most groups all-correct
after full SFT, so there is little signal.

## Pending

- **Rescore both RL runs once the judge is back** (OpenRouter top-up, or a validated replacement judge):
  `eval.allpairs rescore` on `ck100rl1-v4B` and `grpo-pilot1-v4B`. Then rerun `m31_paired` for the cross-domain and
  transfer arms, which have few text-mappable replies.
- After these, M36 runs faithfulness on checkpoint-100 and ck100rl1 (queue h), then the truncation curve (queue i).

## Caveats

- Val split only; test untouched. 61 X1s in 51 families, and the bootstrap resamples families.
- The paired difference compares per-X1 means of k = 4 samples per cell. It is paired across X1s, not across samples.
- The RL pilots are pilots (24 steps from checkpoint-100; 14 effective steps from final), not Peter's RL design (his
  reward, start, data and KL choices are open; `docs/RL-AUDIT-2026-12-07.md`).
