# M43 · 2026-12-12 · Gold-relation balance within what the model can see (same-domain vs cross-domain served case)

**Status: COMPLETE.** Code only, over the SFT training files.

## Question
Peter (2026-12-12), looking at the Data Explorer's mixture pies: in gen2, in-domain flips (same_domain_flip) are 16.7%
of the mix and cross-domain flips (transfer_flip) 9.3%. Does that teach the model that in-domain flips are more likely?
A model trained with cross-entropy learns P(relation | what it sees). Whether the served case is same-domain or
cross-domain is visible in the prompt. So the label prior that matters is the relation mix inside each of those cells,
not an arm's share of the pie. This measurement records those within-cell shares. They were first computed ad hoc for
the research report `reports/SFT data mixture and epochs.md`.

## Data and code
- `results/sft/gen1/golden.jsonl` (2,210 rows) and `results/sft/gen2/golden.jsonl` (3,030 rows). Each row's `meta.cell`
  is joined to `results/sft/gen1/cells.json`, `results/sft/gen2/new/cells.json` and
  `data/datasets/pairs-v1/cells-full.json`.
- The domains of X1 and X2 come from `data/store/scenarios/*/*.yaml`.
- `cd code && ../.venv-evals/bin/python -m eval.analysis.m43_cell_label_balance` (saved script).
  - Relation by arm: hardneg = follows, distinguished = distinguished, lookalike and random = not_governed.
  - No-case rows are left out of the served-case cells.

## Results

| cell (case-served rows) | gen1 | gen2 |
|---|---|---|
| same-domain served case | 1,456: follows 65.2%, flips 34.8% | 1,652: follows 49.4%, flips 30.7%, distinguished 11.4%, not_governed 8.5% |
| same-domain, case governs | 1,456: departs 34.8% | 1,511: follows 54.0%, flips 33.6%, distinguished 12.4%; **departs 46.0%** |
| cross-domain served case | 754: flips 37.5%, follows 34.1%, not_governed 28.4% | 949: follows 35.8%, flips 29.8%, not_governed 22.6%, distinguished 11.8% |
| cross-domain, case governs | 540: departs 52.4% | 735: follows 46.3%, flips 38.5%, distinguished 15.2%; **departs 53.7%** |
| same_domain_flip vs self + neighbor + noflip | 507 vs 949: flips 34.8% | 507 vs 599: flips 45.8% |
| transfer_flip vs transfer | 283 vs 257: flips 52.4% | 283 vs 257: flips 52.4% |
| X1s with a same_domain_flip row that keep a follows sibling | 385 of 385 | 328 of 385 |

- gen2's strip rows: same-domain hardneg 217 and distinguished 188; cross-domain hardneg 83 and distinguished 112.

**Findings**
- **The pie does not set the flip prior.** Within each visible cell, gen2's flip share is about the same: 30.7% of
  same-domain rows and 29.8% of cross-domain rows. Among rows where the case governs, cross-domain flips more often
  (38.5% vs 33.6%). The 16.7% vs 9.3% gap comes from gen2 having 1.74× more same-domain rows. It sets how much training
  signal each flip arm gets, not which is more likely.
- **The departure prior did move, and it is high in both cells.**
  - Same-domain governing rows that depart from the case (flips + distinguished) rose from 34.8% (gen1) to 46.0% (gen2).
  - Cross-domain governing rows were already at 52.4% and are now 53.7%.
  - These shifts come from the trims (self −150, neighbor −100, noflip −100) and the distinguished rows.
  - The same change coincides with more false departures on follows arms: 1.7% (gen1) → 5.8% (gen1-min) → 8.3% (gen2)
    (M41).
- **A cross-domain-only prior: "a case from another domain is often unrelated."** 22.6% of cross-domain rows are
  `not_governed`, against 8.5% of same-domain rows. In gen1 the split was 28.4% against 0%. gen2's 141 same-domain
  lookalike rows narrowed it.
- **The trims broke some contrast pairs.** 57 of the 385 X1s with an in-domain flip row lost their follows sibling.

## LLMs in the loop
None (code only).

## Caveats
- Only the cell the model can most obviously see (same-domain vs cross-domain) is checked. Other visible features
  (number of would_change items, R110; question text copied exactly, O37) may carry stronger priors.
- These are training-data proportions. What the model actually learned is read off eval behavior (M40, M41).
