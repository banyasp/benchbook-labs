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
