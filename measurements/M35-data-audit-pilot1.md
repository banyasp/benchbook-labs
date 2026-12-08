# M35 · 2026-12-08 · Self-improving LLM data audit, pilot 1 (SFT rows and served cases, train/val)

**Status: COMPLETE to budget (full sweep 2026-12-08, sections below).** Pilot: 225 of 2,506 SFT rows and 75 of 3,067 served cells audited by the LLM; deterministic
checks COMPLETE over all train/val items. Pilot finished 2026-12-07 ~19:15 ET.

## Question
Peter (2026-12-07): spin up Luna to look through the data for different types of bugs, observing over time and adding
what it notices to its own prompt. Which kinds of bug, how often, at what cost?

## Data
- SFT rows: `results/sft/gen1/golden.jsonl` (train) + `results/sft/gen-val/golden.jsonl` (val), joined to their
  cells; only rows whose X1 and X2 are train/val and not held-out (2,506).
- Served cases: `data/datasets/pairs-v1/cells-full.json` cells with X1 and X2 train/val (3,067), scenario YAMLs read
  live from `data/store/scenarios/` (after the O37 question fix of 2026-12-07 18:39 ET).
- Test, eval-only and held-out items: skipped entirely.

## How
- Code: `code/pipeline/audit/` (design `docs/DATA-AUDIT-DESIGN.md`).
- Commands (run id `pilot1`): `python -m pipeline.audit run --kind sft_rows --batches ...`, `--kind served_cases
  --batches 3`, `--pass2 --batches 2`, `curate --kind sft_rows`, `link-check --pattern P11 --check dangling_ids
  --llm-off`, `codecheck`, `report` (all with `PYTHONPATH=code .venv/bin/python -m`, `--run pilot1`).
- Outputs: `results/audit/pilot1/` (`report.md`, `review-sheet.md`, `checklist/`, `findings.jsonl`,
  `codecheck/`).
- LLMs: GPT-6 Luna on Bedrock, role `data_audit` (**judge**: auditor and curator; 85 calls, $0.374 corrected for
  cache writes, $0.177 as logged). **Claude-read**: the spot checks of 4 findings below, and the per-writer /
  per-arm breakdown (an ad-hoc query over `findings.jsonl` + `audited.jsonl`, not saved as a script).
- Reference labels for O37: `data/datasets/pairs-v1/question-fix-v1.jsonl` (Luna, `pipeline.ops.question_fix`).

## Results
See `results/audit/pilot1/report.md` (exact tables) and the summary in `docs/DATA-AUDIT-DESIGN.md` ("Pilot results").
Headlines:
- Checklist v001 (8 seeds) → v010 (22 patterns). Saturation not reached (new patterns per batch, SFT: 2, 0, 0, 0,
  [sweep], 1 (curate), 1, 1, 3, 0; served: 3, 1, 2).
- SFT targets that add or distort claims (P10 family): 121 / 198 Granite-guided rows, 17 / 20 Granite no-case rows,
  3 / 7 Luna rows (pass 1). Claude-read: `sft-PV1-full-05065` confirmed real.
- Flip condition cited as holding but not established (P04): 33 / 79 flip rows. Claude-read of `sft-PV1-full-03959`:
  partly real (circular back-flip condition).
- Trace cues (P07): 49 / 225 rows; Claude-read of `sft-PV1-full-00773`: overstated (every option offered with "may").
- Code, all train/val: target relation/via/choice correct 2,506 / 2,506; target decisive consideration favoring
  another option 101 / 2,506; LIVE ids in case_approach 205 / 2,506; undefined ids 30 / 2,506; 66 SFT rows train on a
  question labelled inconsistent (O37); gold move act 528 / 545 X1s (hand-up cue, O11); no length cue (192 vs 208).
- O37 lexical rules vs Luna labels: best precision 0.27 at recall 0.17; verbatim alone 0.11 / 1.0.
- Cost: $0.0011 per SFT row, $0.0006 per served cell; full pass 1 over both kinds ≈ $4.7.

## Not yet done
Peter's review of `review-sheet.md` (auditor precision per pattern); the full run; traces and gold keys as kinds.


## Full SFT-row sweep (2026-12-08, 19:44 ET Dec 7 – 00:40 ET Dec 8)

**Status: SFT rows COMPLETE to budget** (2,225 of 2,506 rows, 89 of 101 batches, checklist v010 stable since batch 8;
$4.00 incl. cache writes). Served cases and pass 2 were skipped by a Claude budget bug (stage budgets are compared with
cumulative spend); rerun by `scripts/audit_full_20261208b.sh` (cumulative budgets; running at 00:47 ET). Command:
`scripts/audit_full_20261208.sh`; report `results/audit/pilot1/report.md`; findings `findings.jsonl`. LLM: Luna (auditor,
curator); the tallies below are Claude's ad-hoc queries over `findings.jsonl` (not saved code).

Rows with ≥ 1 high-severity finding (of audited rows):

| cut | n | any high | fidelity family high (P09/10/13/15/16/18/19/20/22) | P04 verdict/relation |
|---|---|---|---|---|
| all | 2,225 | 55.9% | 30.9% | 20.1% |
| source granite_guided | 1,970 | 55.0% | 29.7% | 20.7% |
| source granite_nocase (random arm) | 191 | 57.6% | 44.0% | 0.0% |
| source luna (fallback) | 64 | 79.7% | 28.1% | 62.5% |
| arm same_domain_flip | 509 | 67.4% | 27.9% | 39.7% |
| arm transfer_flip | 291 | 60.5% | 29.2% | 37.1% |
| arm noflip | 250 | 72.0% | 30.8% | 54.8% |
| arm self | 444 | 41.4% | 25.2% | 0.0% |

Readings (Claude, from reading samples):
- **P04 on noflip rows is an auditor artifact:** the noflip operator realizes the would_not_change item in the served
  case and removes it from the list (228 of 246 noflip rows serve `would_not_change: []`); the auditor demands a
  "noflip linkage". Not a data bug. Counting noflip P04 out, any-high drops accordingly.
- **P04 on flip rows is real:** targets argue a flip condition holds from the absence of contrary evidence (R105).
- **Falling back to Luna's text does not fix fidelity** (the 64 Luna-text rows are no cleaner). A gen2 fidelity gate
  should rewrite with grounding, not fall back.
- **P07 trace cue** on 176 of 499 distinct traces; accuracy split on val is small and noisy (R106).
- Auditor precision is still unmeasured beyond spot checks: Peter's review sheet (`review-sheet.md`) is the check.

## Served-case sweep and pass 2 (2026-12-08, 00:47 – 02:14 ET)

**Status: COMPLETE to budget.** Served cases: 2,745 of 3,067 train/val cells audited (30 items unparseable, 292 not
reached; $2.57). Pass 2: 250 SFT rows re-audited with the final checklist ($0.31). Run total $6.87 (incl.
Bedrock cache writes). Command: `scripts/audit_full_20261208b.sh`; report `results/audit/pilot1/report.md`. LLM: Luna
(auditor, curator); the leak re-check used Luna as `answer_leak_checker`. Tallies below are Claude's ad-hoc queries over
`findings.jsonl` / `audited.jsonl` / `assignments.jsonl` (not saved code).

Served cells with ≥ 1 high-severity finding:

| arm | n | any high | excluding the two design artifacts (P25, P26) |
|---|---|---|---|
| all | 2,745 | 30.0% | 23.6% |
| self | 490 | 32.2% | 32.2% |
| revised | 221 | 92.3% | 14.5% |
| neighbor | 302 | 17.2% | 15.9% |
| noflip | 277 | 40.8% | 40.8% |
| transfer | 293 | 19.8% | 19.8% |
| same_domain_flip | 561 | 11.9% | 11.9% |
| transfer_flip | 324 | 9.0% | 9.0% |
| random | 277 | 51.6% | 51.6% |

Most frequent high-severity patterns (items, of 2,745): P21 served-case reasoning claims what its facts don't
establish 260 (9.5%); P02 answer leak 223 (8.1%, mostly not a leak, below); P26 196 (artifact); P08 decisive
consideration favors another option 84 (3.1%; the code check finds 211 cells in 106 scenarios); P07 cue 49; P17
internal contradiction 42.

Readings (Claude, checked against code and data):
- **P26 (195 findings, all revised) is an auditor artifact.** The revised arm's answer key is C''s verdict mapped to
  X1's options by text (`pipeline.datasets.pairs_v1`, `key_source` on all 392 revised cells); the auditor prompt
  said "x1_gold is the answer key for the live decision".
- **P25 (197 findings, neighbor; 191 medium) is mostly the recipe's design.** `pairs_v1/neighbor.yaml` builds "a
  different situation with the same K and V"; the prompt said "facts changed slightly" (as CLAUDE.md does). Question
  for Peter: which description is the intended neighbor? The data match the recipe.
- **P02 on served cases is mostly not a leak.** 194 distinct scenarios flagged high. The v4 leak gate
  (`pipeline.render.answer_leak`, facts + frame + trace) confirms 6 (3.1%;
  `results/audit/pilot1/p02-check/leakgate-v4.jsonl`). Reading 7: every flagged quote sits in the case's own
  reasoning (weighing, rejected, tradecraft), which states its decision by design; none is in facts or trace. They are
  still a quality issue: the case reasoning argues from what happened after the decision ("the President concurred",
  "the Militia was created"), which teaches outcome-citing rather than weighing. New auditor pattern
  `hindsight_reasoning` (prompt v3).
- **The 6 gate-confirmed leaks** (for Peter; not edited): train X1s `DR-CORPUS-NS-70619a3d-E14@v1` (F7 outcome),
  `DR-CORPUS-NS-70619a3d-E6@v1` (F1 decided; borderline, Belgrade may be another body), `DR-CORPUS-NS-ecc83c1f-E13@v1`
  (trace), `DR-CORPUS-NX-7b45b55b-E2@v1` (trace); val X2s `DR-CORPUS-NX-d8099d00-pm3@v1` (F6),
  `DR-OHA-26-0094-pm1@v1` (title; borderline). Reach: 23 gen1 SFT rows (16 with one as X1, 7 as X2) and 3 val cells (as X2); none
  is a val X1.
- **Auditor prompt v3** (`code/pipeline/audit/prompts/auditor.v3.md`; v2 kept) fixes the neighbor and revised
  descriptions, the answer-key line, and scopes P02 to what the agent sees about the live decision. Not rerun.

**Test-retest (pass 1 vs pass 2, same 250 SFT rows):**

| label | agreement | pass 1 rate | pass 2 rate | Cohen's κ |
|---|---|---|---|---|
| any high | 74.4% | 45.2% | 57.2% | 0.49 |
| fidelity family high | 76.4% | 22.8% | 35.2% | 0.44 |
| P04 high | 92.8% | 11.2% | 17.6% | 0.71 |
| P02 high | 94.4% | 6.0% | 6.0% | 0.50 |

Reading: one audit pass is a moderate-reliability rater (κ ≈ 0.45). Pass 2 flags more (the checklist grew from 8 seeded
patterns to 27 between the passes), so pass-1 rates are lower bounds. Aggregate rates are usable; a per-row gen2 fidelity
gate should require two agreeing passes (or a narrower, checkable test), not one Luna verdict.
