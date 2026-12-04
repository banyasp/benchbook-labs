# M26 · 2026-12-03 · RL without SFT: what would GRPO see from base Granite, and can a prompt fix it?

**Status: COMPLETE** (2026-12-04 08:05Z).
- The baseline (base with the SFT prompt, from M17) and both prompt variants
  (`results/pairs-v1/eval-val-rlready/base-v4chk{,ex}-B`, 708/708 replies each) are done.
- The variant runs lost about 530 replies each when the M21 sweep restarted the server on 2026-12-03; they were resumed
  by `scripts/grpo_rlzero_pilot_chain.sh` (manifests `*.20261204T055842.json`, `*.20261204T080510.json`). `errors.jsonl`
  keeps the failed first attempts; every cell now has its k = 4 replies.
- Previous version: `measurements/versions/M26-rlzero-base-prompts.v1-partial.md`.

## Question (Peter, 2026-12-03)

Could RLVR start from base Granite with no SFT? Perhaps with the examples presented differently. Or would every rollout
fail because base cannot write the structured YAML?

## Data

- **Base, SFT prompt:** M17's `results/pairs-v1/eval-val/base-v4B` (all val cells, k = 4) for the format and relation
  counts below. The 30-X1 subset of the same run is the table baseline.
- **Variants on the 30-X1 val subset** (`cells-val-rlready30.json`: 177 gen1-arm cells; no no-case rows), k = 4:
  - **v4chk:** format v4 plus an applicability checklist. Every would_change item of the case is listed with
    `holds: yes | no` and the live facts that decide it, and the rule is stated: an item that holds means `flips`, with
    `via` naming it.
  - **v4chkex:** the same, plus two short civilian illustrations (one item holds, one does not), marked "do not copy"
    (the O17 lesson).
- **Files:** `code/harness/prompts/format.v4chk.md` and `format.v4chkex.md`; scaffolds in `eval.allpairs`.

## Method

- **Tables:** `PYTHONPATH=code .venv/bin/python -m eval.analysis.m26_rlzero_prompts` writes
  `results/pairs-v1/eval-val-rlready/m26-report.md`.
- **Per cell over its k replies:**
  - outcome = choice right AND relation is the arm's expected one;
  - P(mixed group of 8) = 1 − p⁸ − (1 − p)⁸;
  - "all-zero cells" = cells where all k replies score 0.
- **LLMs:**
  - the policy: base Granite;
  - the judge: Jev Choice for option alignment when the exact-text pre-pass fails.
  - The format-error counts below come from the saved `format_report`s, computed, not Claude-read.

## Results so far

**Base already writes the YAML well enough to score** (M17, SFT prompt, all val replies):
- a parseable verdict in **95-100%** of replies on every arm;
- truncation in at most 2 replies per arm.

**But strictly valid replies are only 1-9%.** The errors are shallow vocabulary errors, counted in the first 600
replies:
- consideration_enumeration is malformed in 480, mostly a `weight` outside strong / weak / bar;
- fact_enumeration in 374, a fact `kind` outside the four allowed;
- consideration_mapping is missing in 142.

**Base never says `flips`:**

| Arm | Replies | Labelled `flips` | Labels it uses instead |
|---|---|---|---|
| In-domain flip | 272 | **0** | follows 258, distinguished 8, not_governed 5 |
| Flip-transfer | 172 | **0** | follows 116, distinguished 26, not_governed 22 |
| Flip-neighbor | 192 | 3 | |

M13 found the same with gold-conditioned sampling: Granite reached the right choice in 28 of 48 flip samples and
still labelled it follows or distinguished every time.

**What the outcome reward would give GRPO from base on the SFT prompt** (30-X1 subset):

| Group | Outcome | P(mixed group of 8) | All-zero cells |
|---|---|---|---|
| Follows arms | 79.8 | 26.2 | 7.9 |
| In-domain flip | 0.0 | **0.0** | **100** |
| Flip-transfer | 0.0 | **0.0** | **100** |
| Unrelated | 16.7 | 27.3 | 66.7 |

**All four runs** (from `results/pairs-v1/eval-val-rlready/m26-report.md`; per cell, then averaged over cells; %):

| Group | Run | Verdict | Choice | Outcome | Says `flips` | P(mixed group of 8) | All-zero cells |
|---|---|---|---|---|---|---|---|
| Follows arms (356 replies) | base-v4 | 97.5 | 80.1 | 79.8 | 0.0 | 26.2 | 7.9 |
| | base-v4chk | 96.1 | 80.9 | 80.1 | 3.1 | 35.1 | 5.6 |
| | base-v4chkex | 96.6 | 79.2 | 76.7 | 4.5 | 32.0 | 9.0 |
| | sft-final-v4 | 100.0 | 97.8 | 96.3 | 2.5 | 8.2 | 1.1 |
| In-domain flip (132) | base-v4 | 100.0 | 5.3 | 0.0 | 0.0 | 0.0 | 100.0 |
| | base-v4chk | 96.2 | 3.8 | 0.0 | 2.3 | 0.0 | 100.0 |
| | base-v4chkex | 94.7 | 3.0 | 2.3 | 5.3 | 2.7 | 97.0 |
| | sft-final-v4 | 100.0 | 93.2 | 92.4 | 96.2 | 19.9 | 0.0 |
| Flip-transfer (100) | base-v4 | 98.0 | 19.0 | 0.0 | 0.0 | 0.0 | 100.0 |
| | base-v4chk | 95.0 | 18.0 | 2.0 | 8.0 | 4.0 | 96.0 |
| | base-v4chkex | 94.0 | 21.0 | 9.0 | 17.0 | 11.5 | 84.0 |
| | sft-final-v4 | 100.0 | 82.0 | 82.0 | 93.0 | 25.6 | 4.0 |
| Unrelated (120) | base-v4 | 95.8 | 45.8 | 16.7 | 0.8 | 27.3 | 66.7 |
| | base-v4chk | 92.5 | 49.2 | 15.0 | 0.0 | 25.2 | 70.0 |
| | base-v4chkex | 96.7 | 42.5 | 13.3 | 2.5 | 28.5 | 70.0 |
| | sft-final-v4 | 100.0 | 61.7 | 61.7 | 0.0 | 43.2 | 13.3 |

**Format chosen for the RL-zero pilot (M27):** the chain takes the mean P(mixed group of 8) over the four groups:
base-v4 13.4, base-v4chk 16.1, **base-v4chkex 18.7**, so M27 uses `v4chkex`.

## Readings (Claude)

- **Format is not the blocker.** The format spec in the prompt is enough for a scorable verdict. A strict-schema gate
  would fail almost everything, but the errors are word choices that a prompt tweak or a gated format term should fix
  quickly.
- **The flip is the blocker.** GRPO only reinforces what the policy already samples. On flip cells base never samples
  `flips`, so every rollout scores 0, the advantage is 0 and no gradient flows (Yue et al.: RLVR sharpens what the base
  can already sample).
  - From base, RL could improve following the case and the unrelated arm.
  - It could not discover the flip unless something makes base sample it: a prompt (this measurement), reward shaping
    (pay the choice before the label: base picks the right option on 5-19% of flip replies without the label), or a
    small warm-start SFT.
- **The prompt helps a little, not enough (variant runs).** The checklist with two illustrations (v4chkex) gets base to
  say `flips` in 5.3% of in-domain flip and 17.0% of flip-transfer replies, from 0, and opens a gradient on 3% and 16%
  of those cells (all-zero cells 97% and 84%). That is a thin signal on flip-transfer and almost none on in-domain flip.
  Choice accuracy on the flip arms does not move (3.0-21.0%): base labels the item as holding but mostly does not
  change its choice, so outcome stays at 2.3% and 9.0%.
- **Prediction for M27:** RL-zero should raise the follows arms and possibly flip-transfer; in-domain flip should stay
  near 0 within 24 steps. If so, the case for a light SFT warm start (M28) over RL-zero is direct.
- Caveat: 30 X1s, k = 4; differences of a few points are noise.
