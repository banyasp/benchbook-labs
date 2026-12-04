# M26 · 2026-12-03 · RL without SFT: what would GRPO see from base Granite, and can a prompt fix it?

**Status: PARTIAL.**
- The baseline (base with the SFT prompt, from M17) is complete.
- The two prompt variants are running: `results/pairs-v1/eval-val-rlready/base-v4chk{,ex}-B`. They are finished by
  `scripts/grpo_rlzero_pilot_chain.sh` and expected by about 23:30Z.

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

The variant rows will be filled in when the runs complete.

## Readings so far (Claude)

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
