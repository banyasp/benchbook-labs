# M27 · 2026-12-03 · GRPO RL-zero pilot: base Granite + fresh LoRA, no SFT (a dynamics pilot)

**Status: COMPLETE** (written up 2026-12-07). Training finished 2026-12-04 19:12Z; eval finished 21:54Z.

**Outcome.**
- **Training, steps 13-24 vs 1-12** (mean reward per arm; rollouts in `results/grpo/rlzero1-20261203/rollouts.jsonl`):

  | Arm | Steps 1-12 | Steps 13-24 |
  |---|---|---|
  | neighbor | .750 | .906 |
  | noflip | .913 | .769 |
  | random | .135 | .163 |
  | same_domain_flip | .005 | .000 (flips written 10 → 0) |
  | self | .869 | .953 |
  | transfer | .821 | .925 |
  | transfer_flip | .023 | .000 |

  - Truncation about 30% early, about 20% late.
  - KL ≤ 0.0022.
  - Entropy 0.16-0.25.
- **Eval** (30-X1 val subset, outcome %, `eval.analysis.m26_rlzero_prompts`; base-v4 → rlzero1, each with its own
  prompt):
  - follows 79.8 → 80.9;
  - in-domain flip 0.0 → 3.0;
  - flip-transfer 0.0 → 3.0;
  - unrelated 16.7 → 24.2.
- **Reading.** RL-zero from base reinforces "follow the case". Base almost never samples `flips`, so the flip arms give
  no gradient. The few flips it did write disappeared by the end. This answers Peter's RL-without-SFT question for this
  reward and prompt: flips need SFT (or guided rollouts) first.
- **General-capability side effects:** none measurable (M29). It is the only checkpoint with no MuSR dip.

*Earlier status, kept below:* RUNNING (step 7 of 24 at 2026-12-04 11:26Z).
`measurements/versions/M27-grpo-rlzero-pilot.v1-planned.md`.
- The chain started GRPO at 08:12Z after M26 finished; the prompt chosen is **`v4chkex`** (M26: mean P(mixed group of
  8) 18.7, against 16.1 for v4chk and 13.4 for v4).
- Each step takes about 1,600 s (26-28 min), slower than the SFT-start pilot (about 20 min) because base writes longer
  replies. Training should end about 19:00Z, the eval about 21:00Z.
- The earlier fallback to M24 was removed: on failure the chain exits and the overnight script moves on to M28.

**Steps 1-7, from the trainer log (`logs/grpo-rlzero1.log`):**

| Step | Reward | Choice right | Relation right | Groups with no signal | Mean length | Truncated | Entropy | KL | IS ratio |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.344 | 0.375 | 0.359 | 0.750 | 3192 | 0.266 | 0.201 | 0 | 1.000 |
| 2 | 0.469 | 0.563 | 0.469 | 0.625 | 3241 | 0.234 | 0.214 | 0 | 1.000 |
| 3 | 0.563 | 0.578 | 0.578 | 0.500 | 3207 | 0.203 | 0.222 | 0.0012 | 1.000 |
| 4 | 0.375 | 0.375 | 0.500 | 0.625 | 3404 | 0.313 | 0.177 | 0.0010 | 1.000 |
| 5 | 0.719 | 0.766 | 0.734 | 0.500 | 3329 | 0.328 | 0.179 | 0.0010 | 1.000 |
| 6 | 0.406 | 0.578 | 0.406 | 0.750 | 3310 | 0.313 | 0.192 | 0.0011 | 1.000 |
| 7 | 0.531 | 0.531 | 0.656 | 0.750 | 3219 | 0.234 | 0.201 | 0.0012 | 1.000 |

Step rewards swing with which arms the step's 8 prompts come from, so they are not a learning curve yet.

**Rollouts so far, per arm** (448 rollouts, `results/grpo/rlzero1-20261203/rollouts.jsonl`; computed by an ad-hoc
query over that file, not saved as a script):

| Arm | Rollouts | Reward | Choice right | Says `flips` | No verdict |
|---|---|---|---|---|---|
| Own case | 120 | 0.833 | 100 | 1 | 8 |
| In-domain neighbor | 16 | 0.875 | 14 | 0 | 1 |
| Non-flip edit | 40 | 0.900 | 37 | 0 | 1 |
| Cross-domain transfer | 72 | 0.861 | 65 | 0 | 2 |
| In-domain flip | 96 | **0.000** | 1 | 3 | 13 |
| Flip-transfer | 64 | **0.016** | 5 | 2 | 7 |
| Unrelated | 40 | 0.125 | 19 | 0 | 6 |

**Early readings (Claude):**
- The plumbing works from base: rewards are logged, the IS ratio is 1.00 at every step, KL stays small.
- As M26 predicted, the flip arms give almost no gradient: 1 of 96 in-domain flip rollouts and 5 of 64 flip-transfer
  rollouts have the choice right, and only 5 say `flips`. All of the learning signal is on the arms where the right
  answer is to follow the case, plus the unrelated arm. RL-zero is therefore reinforcing "follow the case"; whether
  that makes the flip harder to learn later is a question for the eval.
- **Entropy is low (0.18-0.22), about 40% of the SFT-start pilot's 0.50-0.56.** Base samples confidently at T 1.0.
- **A quarter to a third of rollouts hit the 4,096-token cap, and most of them had already answered.** 107 of the
  119 truncated rollouts contain a verdict: base writes the verdict, does not stop, and starts the documents over
  (example: a 17,511-character rollout with its verdict at character 11,988, then a new consideration list). Truncated
  rollouts are masked from the loss, so these right-or-wrong answers teach nothing, and they cost generation time. Base
  has no learned end-of-reply after the verdict; SFT teaches it. A real RL-zero run would need the reply to end at the
  verdict (a stop rule after the verdict document, or a format term that pays stopping).

*Original plan:*
- Queued by `scripts/grpo_rlzero_pilot_chain.sh`. It waits for the M21 sweep and the M26 runs (about 23:30Z), then
  runs about 8 hours of GRPO and about 1.5 hours of eval. Expected to finish about 09:30Z on 2026-12-04.
- If GRPO from base fails to produce an adapter, the chain falls back to the SFT-start pilot (M24).

**This is not Peter's RL run.** It tests his question: does RLVR from base, without SFT, learn anything, and which
relationships?

## Setup

- **Prompt:** whichever of v4, v4chk and v4chkex gives base the most outcome-reward signal on the 30-X1 subset (M26:
  mean P(mixed group of 8) over follows, in-domain flip, flip-transfer and unrelated).
  - The choice is written to `results/grpo/rlzero1-20261203/prompt_format.txt` and logged in
    `logs/grpo-rlzero1-chain.log`.
  - The gen1 pool is rebuilt with that prompt: same cells, same keys (`training.rl_data --format`; output
    `results/rl/pool-gen1-<format>/`).
- **GRPO:** `grpo.v3-tis-batch8.yaml`, reward `outcome`.
  - Base Granite plus a fresh LoRA (r 16, alpha 32, all linear); β 0.04 to base (adapters disabled).
  - lr 1e-5; 24 steps × 8 prompts, drawn from all 7 gen1 arms (seed 0).
- **Eval:** the adapter on the same 30-X1 subset with the same prompt, k = 4, no no-case rows
  (`results/pairs-v1/eval-val-rlready/rlzero1-<format>-B`). Compared with base on that prompt (M26): before and after.

## How to read it

- From `results/grpo/rlzero1-20261203/log_history.json` and `rollouts.jsonl`:
  - reward and `frac_reward_zero_std` per step, and the reward per arm (rollouts);
  - whether `flips` ever appears in the flip arms' rollouts, and whether it rises.
- Then rerun `PYTHONPATH=code .venv/bin/python -m eval.analysis.m26_rlzero_prompts` after adding the pilot run to its
  RUNS.
