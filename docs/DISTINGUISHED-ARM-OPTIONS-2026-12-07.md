# The `distinguished` arm: why it now matters, and three ways to build it (options memo, 2026-12-07)

*Written by Claude for Peter's partition deep dive. The design is Peter's decision (D6, open since 2026-11-14). Nothing
here has been built or run.*

## Why now

- **The definition** (format v4): the case governs, but a real difference that its would_change items do not cover
  leads to a choice other than the case's.
- **SFT gen1 has 0 rows of it** (M30). Every training row where the verdict changes does so through a *listed*
  condition (flips: 790 rows).
- **The likely cost** (O35, R103). On defeasible inference (δ-NLI), the SFT model reasons "the rule holds unless
  explicitly contradicted" twice as often as base (19.8% vs 10.7%) and loses 4.8 points (z −4.35).
  - That is the failure the project exists to prevent: under-weighting a real difference the precedent did not
    anticipate.
  - RL from checkpoint-100 mostly removes the effect (−0.9); RL from the final adapter does not (−4.2).
- **No eval arm tests it either.** We cannot currently tell a model that distinguishes from one that only checks the
  list.

## What already exists

- `pipeline/perturb/add_fact.py`: adds one fact the case never mentions. The gold comes from an independent solve that
  sees only T's facts and question (tier `model-solved`). Relation: follows if the solver's choice equals C's,
  otherwise distinguished.
  - 45 pilot partials in the store: 38 follows, **7 distinguished** (16%).
  - Blocked on the solver-fidelity decision (OUTSTANDING). A blind GPT-6 Luna solve agreed with the corpus verdict on
    only 42 of 57 anchors, so a single solve is a noisy gold.
- Design §16.5, the "thin-flip" set: serve a flip pair with the case's would_change items hidden. Gold `distinguished`,
  no `via`. The model must see from the weighing alone that the change matters. Designed, never built.

## Three options

| | A. Thin flip | B. Unlisted new fact (add_fact) | C. Unlisted change to an existing fact |
|---|---|---|---|
| What changes | Nothing in the scenario: a same_domain_flip / transfer_flip pair, with the would_change list stripped from the served case | One new fact, not covered by any would_change item, that alters the weighing | An existing fact edited along a dimension the case never lists (neither would_change nor would_not_change) |
| Gold source | Construction (the flip's gold choice is already known) | Independent solve; needs ≥ 2 agreeing solvers, or Peter's review | Independent solve, same rule as B |
| Is it really "unlisted"? | Only from the model's view (the list is hidden). Cheap, but it teaches "notice the decisive difference without a list", not "go beyond the list" | Yes | Yes |
| Cells available | ~1,100 train flip cells already built | ~16% of add_fact jobs come out distinguished: ~1,000 jobs for ~150 rows | Unknown; needs an operator mode |
| New LLM cost | SFT target rewrite only: relation → distinguished, no `via`, and the reasoning names the difference instead of a flip id. Granite locally (GPU) or Luna (~$9/1k rows) | Bedrock: add_fact ≈ 3-4 Luna calls per job, plus 2 solvers. Roughly $30-60 for 1,000 jobs (estimate) | As B, plus building the operator mode |
| Risk | The model may learn "missing list ⇒ distinguished" (a cue). Mitigate: also serve some follows pairs thin (gold follows) | Gold noise (solver fidelity); a low yield means many follows pairs (useful as near-misses anyway) | Most build work |

**Recommendation (Claude):**
1. **Build A first**, with thin follows pairs as the control, so "no list" is not a cue. It costs almost nothing, and
   it is the fastest test of whether teaching "the change matters even without a listed condition" moves δ-NLI and the
   rigid-rule rate.
2. **Pilot B in parallel** on ~200 jobs with two-solver agreement, to measure the real yield and gold noise.
   - The add_fact follows rows that come out of B are also near-miss controls (P9 in review 24): a new fact that
     does *not* change the choice.

## How we would know it worked

- **In-task:**
  - distinguished recall on a held-out thin / add_fact val set;
  - **false-distinguished rate** on follows arms (must stay ≤ ~5%);
  - flips still labelled flips when the list *is* shown.
- **Side effect:** δ-NLI accuracy and the rigid-rule rate (`code/eval/capability/dnli_audit.py`) back toward base.
  This becomes part of the standard side-effect suite.
- **In the mix experiment** (review 24 §7), as a factor: 0% vs ~8% distinguished rows, taken from the saturated arms.

## Decisions for Peter

1. Which construction (A, B, C, or A + B)?
2. For B and C: what gold rule? Two-solver agreement, solver + Peter review, or source-endorsed only?
3. Should A's thin cards also appear at eval time, or only in training?
4. Share in the mix.
