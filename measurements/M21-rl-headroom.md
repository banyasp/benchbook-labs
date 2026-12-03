# M21 · 2026-12-03 · How much GRPO signal is left after SFT? (RL-readiness per relationship and checkpoint)

**Status: PARTIAL.**
- Part A (from M17's replies) is complete.
- Part B (gen1 checkpoints 100 and 200 on a 30-X1 val subset) is planned. It is registered in `runs.yaml` and starts
  after the GRPO smoke test.

## Question

GRPO learns only from groups whose rewards differ. Advantage is the reward minus the group mean, so a group of 8
identical rewards gives no gradient. After SFT gen1, what share of prompts would still give mixed groups?
- Which relationships still give signal?
- How does that share change with SFT depth (checkpoint 100 → 200 → 300 → final)?

The literature says over-SFT shrinks this share and lowers RL's result
(`context/research/22-sft-rlvr-recipe-literature-2026-12-03.md` §1).

## Data

- **Part A:** the M17 val runs, `results/pairs-v1/eval-val/{base,sft-ckpt300,sft-final}-v4B`.
  - 485 cells plus no case, k = 4 per cell.
  - T = 1.0, top_p 0.95 (the policy role's sampling).
  - Scoring v4.
- **Part B:** `results/pairs-v1/eval-val-rlready/sft-ckpt{100,200}-v4B`.
  - Cells: `results/pairs-v1/eval-val/cells-val-rlready30.json`, 177 gen1-arm cells of 30 val X1s, one X1 per family
    (seed 20261203), plus no case.
  - Same settings as Part A. M17 already holds checkpoint-300 and the final adapter on the same cells.

## Method

- **Code:** `PYTHONPATH=code .venv/bin/python -m eval.analysis.m21_rl_headroom` writes
  `results/pairs-v1/eval-val/m21-rl-headroom.md` (+ `.json`).
- **Per cell over its k replies:**
  - p = the share with the choice right;
  - P(mixed group of 8) = 1 − p⁸ − (1 − p)⁸, with p estimated from k = 4. A cell with all 4 right counts as 0, so this
    underestimates when the true p is just below 1.
- **Candidate rewards.** These are illustrations, not Peter's reward:
  - **outcome** = the choice is right AND the relation label is the arm's expected one. via is not available, because
    the eval key is X1's no-case key.
  - **struct** = the mean of the structural rows present: facts_enum, considerations_enum and decisive. The mapping rows
    are None under the no-case key.
- **Part B command:** `scripts/sft_rlready_chain.sh`.
- **LLMs:**
  - the policy: Granite with LoRA;
  - the judge: Jev Choice, for option alignment only when the exact-text pre-pass fails.
  - No numbers were Claude-read.

## Results (Part A)

**P(mixed group of 8) under a choice reward, %, per relationship.** "All right" is the % of cells with all 4 replies
right.

| Relationship | base | SFT ckpt-300 | SFT final | final: all right |
|---|---|---|---|---|
| No case | 34.4 | 36.3 | 47.8 | 29.5 |
| Own case | 21.0 | 4.6 | 4.4 | 95.1 |
| In-domain neighbor | 32.8 | 18.0 | 16.2 | 82.2 |
| Non-flip edit | 22.6 | 2.4 | 0.0 | 100.0 |
| Cross-domain transfer | 40.6 | 13.8 | 9.2 | 89.7 |
| In-domain flip | 6.9 | 15.1 | 13.6 | 85.3 |
| Flip-transfer | 17.8 | 36.9 | 27.6 | 60.5 |
| Unrelated case | 55.2 | 51.5 | 45.6 | 39.3 |
| **All 7 gen1 arms** | **27.6** | **21.1** | **17.7** | **77.7** |
| Cross-domain neighbor* | 37.1 | 20.0 | 29.3 | 68.8 |
| Flip-neighbor* | 25.1 | 32.8 | 19.5 | 77.1 |
| Revised | 3.0 | 12.3 | 12.3 | 86.7 |

\* = not in gen1 SFT.

- **Outcome (choice AND relation), share of cells whose 4 outcomes differ** (all 7 gen1 arms): base 20.1%, ckpt-300
  24.9%, final 18.6%.
- **Struct**, share of cells whose within-cell sd > 0.02: base 93.8%, ckpt-300 76.3%, final 74.6%. Mean sd 0.12, 0.09,
  0.09.

## Readings (Claude)

- **After gen1 SFT, an outcome reward would get a gradient from only about one prompt in five.**
- **Where the signal remains:**
  - the unrelated arm (46%; here the model has to decide without help from the case);
  - no case (48%);
  - flip-transfer (28%);
  - the cross-domain neighbor (29%, an extension arm).
- **Own case, non-flip and transfer are saturated** (0-9%). Those prompts would be filtered out.
- **On training prompts it will be lower still,** because the model has seen them (M20: no-case accuracy is 7 points
  higher on train). So the RL pool, which is the gen1 train cells, will mostly be filtered out at the final adapter.
  This is the quantitative reason for the data split proposed in `docs/RL-RECIPE-2026-12-03.md` §3.1.
- **ckpt-300 and the final adapter barely differ** (21.1 vs 17.7). Part B checks whether earlier checkpoints keep more
  signal without losing the flip.
- **Dense structural rows vary within most cells** (75%). But part of that variation is judge noise, and these rows
  are the hackable ones. So they are a later addition, gated on a correct outcome, not the main signal.

## Caveats

- k = 4 per cell, so p is coarse. P(mixed) is an estimate from 4 samples, not a measured rate at 8.
- Val is not the RL pool (train). This is an upper bound on the RL pool's mixed share at the same checkpoint.
- GRPO samples at top_p 1.0; the evals used 0.95. That leaves slightly more diversity in GRPO.
