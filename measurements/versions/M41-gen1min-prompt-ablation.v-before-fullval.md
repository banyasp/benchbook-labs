# M41 · 2026-12-11 · gen1-min: gen1's rows with the one-line prompt (prompt vs data ablation)

**Status: PARTIAL.** Training and the follows-arm eval are complete. The distinguished/hardneg eval
(`sft-gen1min-v4minB-gen2dist`) started 01:39Z (20:39 ET). The full val eval (`sft-gen1min-v4minB`) is queued after it.

## Question
M40 found that gen2 (one-line prompt, new data) loses 8.9 points against gen1 (full v4 prompt) on the follows-type
arms. The cross-prompt swap could not split that drop between the prompt and the data, because each adapter is tied to
its training prompt. gen1-min trains on exactly gen1's rows and targets with gen2's one-line prompt and gen2's recipe.
It fills the missing cell:

| | full prompt (v4) | one-line prompt (v4min) |
|---|---|---|
| gen1 data | gen1 (M31/M40) | **gen1-min (this)** |
| gen2 data | — | gen2 (M40) |

- gen1 → gen1-min = the prompt's effect (same rows).
- gen1-min → gen2 = the data's effect (same prompt). The data change includes trims, the new arms, the no-case rows and
  the grounding rewrite.
- One caveat: gen1 trained 2 epochs on the v3 config, and gen1-min trains 1 epoch on the v5-wsd-branch config. So
  "prompt" here is prompt + recipe.

## Data and training
- `results/sft/gen1-min/golden.jsonl` has 2,210 rows, built by
  `PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen2_assemble --gen1-only --out results/sft/gen1-min`.
  - Rows: gen1's rows and completions unchanged, re-prompted with v4min. No trims, no new arms, no grounding.
  - Arms: self 438, same_domain_flip 507, transfer_flip 283, neighbor 265, transfer 257, noflip 246, random 214.
  - Relation targets: follows 1,206 (54.6%), flips 790 (35.7%), not_governed 214 (9.7%).
  - gen2 for comparison: follows 1,156 (38.2%), flips 790 (26.1%), not_governed 355 (11.7%), distinguished 300
    (9.9%), no-case 429 (14.2%).
- Run: `scripts/gen1min_train_eval.sh`, `training.sft_lora --config code/training/configs/sft_lora.v5-wsd-branch.yaml
  --data results/sft/gen1-min/golden.jsonl --eval-data results/sft/gen2/val/golden.jsonl --out results/sft/run-gen1-min
  --branch-save`.
  - 277 steps, 1 epoch, 21:12–00:27Z (16:12–19:27 ET). Branch checkpoint at step 193.
  - Final val loss 0.4233 on gen2's val set; gen2's own was 0.4319.
  - Mean train loss 0.483. Log `logs/sft-gen1-min.log`.

## Eval: follows-type arms (val, 212 cells, k = 4)
`eval.allpairs run --run results/pairs-v1/eval-val/sft-gen1min-v4minB-followsarms --cells
results/pairs-v1/eval-val/cells-val-followsarms.json --model sft --mode B --scaffold v4min -k 4 --max-tokens 8000
--concurrency 24 --no-control` (00:28–01:39Z, 19:28–20:39 ET).

| arm | gen1, v4 | **gen1-min, v4min** | gen2, v4min |
|---|---|---|---|
| self | 241/244 98.8% | **241/244 98.8%** | 229/244 93.9% |
| neighbor | 171/180 95.0% | **159/180 88.3%** | 155/180 86.1% |
| transfer | 152/156 97.4% | **134/156 85.9%** | 138/156 88.5% |
| revised | 115/120 95.8% | **106/120 88.3%** | 91/120 75.8% |
| noflip | 148/148 100.0% | **143/148 96.6%** | 138/148 93.2% |
| all five | 827/848 97.5% | **783/848 92.3%** | 751/848 88.6% |

**Decomposition.** The effects are paired by cell (mean of k = 4). The 95% CI is a bootstrap over X1 (4,000
resamples, seed 0).

| arm | prompt effect (gen1 → gen1-min) | data effect (gen1-min → gen2) |
|---|---|---|
| all five | −5.2 [−7.4, −3.0] | −3.8 [−7.5, −0.4] |
| self | +0.0 [−1.6, +1.6] | −4.9 [−8.6, −1.2] |
| neighbor | −6.7 [−11.7, −2.2] | −2.2 [−10.6, +5.6] |
| transfer | −11.5 [−17.9, −5.1] | +2.6 [−5.1, +10.3] |
| revised | −7.5 [−14.5, −2.3] | −12.5 [−23.4, −1.6] |
| noflip | −3.4 [−6.1, −0.7] | −3.4 [−10.4, +2.0] |

- **Both contribute: the prompt about 5 points, the data about 4.** They hit different arms.
- **The prompt (with the recipe) costs neighbor and transfer.**
  - Most of gen1-min's errors there are labelled `follows` with the wrong option: neighbor 16 of 21, transfer 14 of
    22. The model says the case governs, then carries the case's choice onto the wrong live option.
  - Reading: the v4 method text ("map the facts… map the options") helps the option mapping across rewritten facts
    and domains, and the one-liner loses that help. Not yet tested directly.
- **The data costs self and revised.**
  - These are departures from a case that applies. On self + revised, gen2's 44 wrong replies say `flips` 23,
    `distinguished` 16, `follows` 4, `not_governed` 1; gen1-min's 17 wrong replies say `flips` 14, `follows` 3.
  - Across all five follows arms (right or wrong choice), gen2 labels 26 replies `distinguished` (19 wrong) and 47
    `flips` (44 wrong); gen1-min labels 0 and 45 (27 wrong). (Corrected 2026-12-11 by Claude: an earlier wording read
    these all-arm label counts as self/revised errors.)
  - Revised errors: gen2 14 distinguished + 14 flips, against gen1-min 13 flips.
  - self errors: gen2 9 flips + 2 distinguished, against gen1-min 1 flip.
  - Consistent with gen2's mix: 41.9% of case-served gen2 rows depart from the case (flips + distinguished), against
    35.7% in gen1. The follows share falls from 54.6% to 44.4%.
  - The grounding rewrite changed 1,045 of gen2's 1,206 follows targets. It is a second data change and not separated
    here.
- **Structure is intact under both prompts.** Every gen1-min and gen2 one-liner reply has all seven YAML documents
  (fact_enumeration through verdict). Median completion: gen1 v4 2,270 tokens, gen1-min 2,213, gen2 2,233. So the
  one-line prompt does not shorten or skip the reasoning; the losses are in what it concludes.

## LLMs in the loop
- Policy: Granite 4.2 8B with the gen1-min LoRA, local vLLM.
- No judge. Choice scoring is deterministic (`eval.allpairs`).
- **Claude-read:** the decomposition, error labels, document counts and token medians come from unsaved ad-hoc queries
  over each run's `samples.jsonl` and `raw/`. Unparsed replies count as wrong (there were none).

## Caveats
- One seed. k = 4 replies per cell are not independent; the CIs resample X1s.
- "Prompt effect" also includes the recipe change (gen1: v3 config, 2 epochs; gen1-min: v5-wsd-branch, 1 epoch).
- gen1's v4 baseline (Nov 14) used the method text before Peter's 2026-12-11 wording edit to `analogical.v1.md`; that
  text is not in any v4min prompt.
