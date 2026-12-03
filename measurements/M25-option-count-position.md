# M25 · 2026-12-03 · Shortcut-cue check: option count and gold position

**Status: COMPLETE.**

## Question

Can the model score by option position or option count instead of by weighing?
- CLAUDE.md asks to flag position and order cues.
- The RL literature finds that multiple-choice RLVR learns position and option-count priors, and that 2-option items
  pay a coin flip half the time (2603.12826).

## Data

- **Train:** the gold choice of the 438 train X1s (the RL pool's own-case cells) and every SFT gen1 target choice
  (`results/sft/gen1/sft.jsonl`).
- **Val:** the M17 runs `results/pairs-v1/eval-val/{base,sft-final}-v4B`, all arms pooled, scoring v4.

## Method

- `PYTHONPATH=code .venv/bin/python -m eval.analysis.m25_option_position` writes
  `results/pairs-v1/eval-val/m25-option-position.md`.
- **Position** is the index of LIVE-O*k* in the key: the order of the options in the scenario.
- **LLMs:** none beyond M17's policy and judge.

## Results

**Train gold position**, % of the X1s with that option count:

| Options | X1s | Pos. 1 | Pos. 2 | Pos. 3 | Pos. 4 |
|---|---|---|---|---|---|
| 2 | 267 | 45 | 55 | — | — |
| 3 | 146 | 29 | 34 | 38 | — |
| 4 | 25 | 24 | 28 | 24 | 24 |

SFT target choices by position: 843 at 1, 1,032 at 2, 307 at 3, 28 at 4.

**Val accuracy by option count, %:**

| Options | Replies | Base | SFT final |
|---|---|---|---|
| 2 | 1,384 | 59.5 | 88.6 |
| 3 | 748 | 44.7 | 80.5 |
| 4 | 52 | 63.5 | 94.2 |

**Val gold position.** Two-option X1s have the gold at position 1 in 22 of 38; three-option X1s in 11 of 21.
- The SFT model chooses position 1 in 60% of 2-option replies with a readable choice.
- That matches the val gold share at position 1, 824 of 1,384 replies.

## Readings (Claude)

- **No position cue in training.** Gold positions are close to uniform, with a slight lean toward the last option.
  The SFT targets lean toward position 2, not 1.
  - The val tilt toward position 1 comes from val's few X1s.
  - The SFT model's chosen positions follow the val gold. They do not follow a learned prior.
- **Option count is the cue risk, for RL rather than for SFT.**
  - 61% of train X1s have only 2 options, so a random reply earns the outcome reward's choice half about half the
    time. GRPO then reinforces some lucky guesses.
  - Not every guess earns the reward: the relation and via must also be right, which cuts guessing. A `follows` reply
    to a flip case is 0 even when its choice lands on the right option.
  - **Report accuracy by option count in every RL eval.** If 2-option prompts dominate the RL gain, down-weight them or
    require consistency (RL recipe §3.4).
- **3-option scenarios are the hardest for both models,** especially with the gold in position 2: base 36.2, SFT 72.9.
