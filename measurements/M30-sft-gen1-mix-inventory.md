# M30 · 2026-12-06 · What SFT gen1 trained on: the mix by relationship, domain, option count and source

**Status: COMPLETE** (code only, no LLM).

## Question

Peter (2026-12-06): how much of each relationship between case and trace, each category and each type of problem is in
the SFT training set? Which partitions are missing?

## Data and code

- Rows: `results/sft/gen1/golden.jsonl` (2,210 rows, the rows the gen1 adapter trained on), joined to
  `results/sft/gen1/cells.json` and the scenario store (X1 = trace scenario, X2 = served case).
- Available cells for comparison: `data/datasets/pairs-v1/cells-full.json` + `cells-full-ext.json`, every split.
- Code: `PYTHONPATH=code .venv/bin/python -m eval.analysis.m30_sft_mix_inventory` writes
  `results/sft/gen1/m30-inventory.{json,md}` (per-row table + summary).
- LLMs: none. Contrast counts below came from an ad-hoc query over `m30-inventory.json` (Claude, not saved as a script).

## Results

**By relationship (arm)**: 2,210 rows, 438 X1 traces, 351 families.

| arm | rows | % | gold relation | domain of case vs trace | Granite-written | Luna fallback |
|---|---|---|---|---|---|---|
| same_domain_flip | 507 | 22.9 | flips | same | 471 | 36 |
| self | 438 | 19.8 | follows | same (identical) | 438 | 0 |
| transfer_flip | 283 | 12.8 | flips | cross | 265 | 18 |
| neighbor | 265 | 12.0 | follows | same | 264 | 1 |
| transfer | 257 | 11.6 | follows | cross | 255 | 2 |
| noflip | 246 | 11.1 | follows | same | 243 | 3 |
| random | 214 | 9.7 | not_governed | cross (all 214) | 211 (no-case) | 3 |

- Relation totals: follows 1,206 (54.6%), flips 790 (35.7%), not_governed 214 (9.7%), **distinguished 0**.
- **Not in the mix**, though built (train cells available): revised 211, flip_neighbor 380, xd_neighbor 227,
  xd_noflip 157. No no-case rows. No general (non-task) rows.
- **Contrast structure.** Each trace X1 appears in 2-9 rows (one per arm).
  - 403 of 438 X1s have both a follows row and a flips row.
  - 198 of 438 have follows, flips and not_governed.
  - 19 have follows only; 16 have follows and not_governed.
- **Domain of the trace** (X1): intel-oversight 449, intel-analysis 438, natsec-other 430, operational-command 424,
  use-of-force-policy 226, personnel security adjudication 122, cyber-policy 60, federal employee gifts and ethics 52,
  security-clearance 6, gov-ethics 3. The relation mix is similar in every large domain (flips 34-37%).
  military-operational is the held-out test domain (0 rows, by design).
- **Unrelated cases are always cross-domain**: the random arm has 214 of 214 cases from another domain. Every
  same-domain case in training is relevant (follows or flips).
- **Option count**: 2 options 1,326 (60.0%), 3 options 764 (34.6%), 4 options 120 (5.4%). Similar across relations.
- **Gold verdict tier**: source-endorsed 2,210 (100%). **Gold move**: none recorded 2,180; hold 24; ask 6.
  Almost no hand-up (ask / refuse / hold) answers.
- **Flip conditions per case**: 3 in every row (an authoring constant).
- **Refusal sensitivity of X1**: low 801, medium 1,074, high 329, unset 6.
- **Completion length** (words, median): random 1,058, self 1,212, same_domain_flip 1,218, noflip 1,221, neighbor
  1,329, transfer 1,376, transfer_flip 1,376.

## Readings (Claude)

- The mix is **flip-heavy relative to a natural distribution** (36% flips) and **light on "does not apply"** (10%,
  all cross-domain). A model could learn "a same-domain case always governs". No training row tests that, and no eval
  arm does either.
- Partitions absent from training: distinguished (designed, never built); same-domain unrelated or look-alike cases
  (recipe `lookalike_flip.yaml` exists, unused); no case; hand-up answers; several cases at once; a case whose chosen
  option is unavailable here (`drop_option.yaml` exists, unused); the built extension arms.
- The paired structure (same trace, different cases) is the mix's strength. Any mix change should keep it.
