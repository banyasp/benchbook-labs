# M35 · 2026-12-08 · Self-improving LLM data audit, pilot 1 (SFT rows and served cases, train/val)

**Status: PARTIAL** (pilot: 225 of 2,506 SFT rows and 75 of 3,067 served cells audited by the LLM; deterministic
checks COMPLETE over all train/val items). Finished 2026-12-07 ~19:15 ET.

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
