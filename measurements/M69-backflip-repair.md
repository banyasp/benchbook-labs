# M69 · 2026-12-15 · Back-flip repair, route (i): the missing normal-state fact added to the flip parents (train)

**Status: COMPLETE for train** (2026-12-15, 5:08-6:41 PM ET, Claude subagent). **Update 2026-12-16: val / test, the v3 fact-wording redo (train facts changed: 16 in 14 parents, new @v3; the .r69 train cells are unchanged), Peter's out-of-set ruling (replaces route (ii)) and the C′ carry are in M73.** Val (37 parents) and test (152): dry-run
plan only (`results/backflip-repair/plan.json`), nothing written, waiting on Peter. Peter's decision ~4:50 PM ET: route
(i), "add the missing fact as discovered by this audit. add it into the original X1. re-render, re-gate, re-derive";
principle ~5:20 PM ET: "if a fact is salient enough to be referenced in the flip condition ... that fact needs to be
explicitly stated"; main-session rulings ~5:25 PM ET (relayed): transfer parents in scope; derived cases get the fact iff
their OWN would_change item turns on it and their facts leave it unsettled; clashes flagged, never forced. Follows O69 /
R123 (M60's audit). Records O83, O84, R145, R146. Test RESULTS not read. gen4 data, the gen4 queue, val/test cell files:
not touched. No OpenRouter call, no GPU.

## LLMs in the loop (all GPT-6 Luna on Bedrock, `bedrock/us.openai.gpt-6-luna`)
- Writer: role `perturber`, `code/pipeline/ops/prompts/state_fact.v2.md` (sha in each record; v1 used in pilot round 1
  only, kept). One fact per flagged condition, up to 3 attempts with the gate failures as feedback; may answer "cannot".
- Critic: role `data_audit`, `state_fact_critic.v2.md` (never sees the writer's reasons): target false, back-flips hold,
  no contradiction / leak / judgment / extra / future, verdict still follows, no other would_change item true.
- Strict verifier (the R123 audit's own check): role `perturber`, `pipeline/perturb/prompts/verify_condition.md`, on
  every back-flip against P@v2's facts; falsity gate (role `transfer_checker`, `verify_conditions.v1.md`) on every
  would_change item; answer-leak checker (role `answer_leak_checker`, fails only on the new fact).
- Matcher for derived cases: role `data_audit`, `state_fact_match.v1.md`.
- Renderer: production `pipeline.render.trace.render_one` (render.v6, every gate on, answer-leak and framing gates on),
  with the rebased flip cases as cards. Classifier for failing re-checks: `backflip_class.v1.md` (data_audit).
- **Claude-read:** the pilot quality reading (round 1 problems below) and the 8-fact and 5-fact samples quoted in O83.

## Code and commands
- `code/pipeline/ops/backflip_repair.py` (units, repair, rebase, render [--retry-trace-fail], audit),
  `code/pipeline/ops/backflip_repair_cells.py` (derive, cells, plan), `code/eval/analysis/backflip_repair_report.py`
  (every number below: `results/backflip-repair/report.json`), `code/eval/analysis/case_usage.py` (O84).
- `code/pipeline/sft/pairgold.py`: a `state_fact_add` step keeps every option id (before:
  `code/pipeline/sft/versions/pairgold.v-before-state-fact-add-20261215.py`).
- Commands (repo root, `BENCHBOOK_PROVENANCE=results/backflip-repair/provenance.jsonl PYTHONPATH=code .venv/bin/python -m`):
  `pipeline.ops.backflip_repair units`; `... repair --ids results/backflip-repair/pilot-ids.txt` (pilot); `... repair
  --split train --kind anchor`, `--kind transfer`; `... rebase --kind anchor|transfer`; `... render --kind anchor`, then
  `--retry-trace-fail`; `pipeline.ops.backflip_repair_cells derive`; `pipeline.ops.backflip_repair audit --kind all`;
  `pipeline.ops.backflip_repair cells`; `pipeline.ops.backflip_repair plan`; `eval.analysis.backflip_repair_report`.
- Outputs (box only, they quote case text): `results/backflip-repair/` (`units.json`, `repair.jsonl`,
  `repair.pilot-round1-prompt-v1.jsonl`, `rebase*.jsonl`, `render.jsonl`, `render-moved.jsonl`, `derive.jsonl`,
  `audit-after.jsonl`, `audit-after-split.txt`, `audit-live-trace-transfer.jsonl`, `withdrawn.jsonl`, `report.json`,
  `gen4-rows-affected.txt`, `pow-case-usage.md`); scenarios `data/store/scenarios/<family>/<id>@v2.yaml` (v1 untouched);
  traces `data/store/traces/<id>@v2/`; cells `data/datasets/pairs-v1/backflip-repair/cells-*-train.r69.json` +
  `mapping-*-train.r69.jsonl` + `summary.r69.json`.

## Units (from the audit files, code only)
Train flip parents with an unsupported-positive back-flip: 216 = **140 X1 anchors (160 conditions) + 76 transfer cases
(84 conditions)**, the parents of transfer_flip flips (permute 55, match_options 12, transfer 9). Val 37 (22 + 15),
test 152 (100 + 52). The "216 X1s" are not all X1s.

## Pilot (10 anchors, 13 conditions)
Round 1 (prompt v1): 13/13 passed every gate, but Claude-read found a person name ("Colonel Steele"), timing tics ("By the
decision point"), and an OHA fact declaring treatment finished that F7 shows ongoing. Prompt v2 (rules 7-9) + code checks
(no new capitalized words, no timing phrases) + critic v2 (`future`). Round 2: 12/13 pass, 1 "cannot"
(DR-OHA-26-0038: the back-flip needs a future outcome); its round-1 @v2 was withdrawn (status rejected, tags superseded,
file kept; `withdrawn.jsonl`). Carrying the new facts into flips on OTHER items: the critic flagged 9 of 12 carried
facts (`rebase.pilot-carry-on.jsonl`), so flips keep their facts.

## Results (train; `report.json`)
| | anchors | transfer cases |
|---|---|---|
| conditions repaired / cannot / fail | 120 / 31 / 9 of 160 | 73 / 9 / 2 of 84 |
| parents with a @v2 | 106 of 140 | 67 of 76 |
| passes on attempt 1 / 2 / 3 | 85 / 26 / 9 | 61 / 10 / 2 |
| source support of the fact: stated / implied / not stated | 10 / 47 / 63 | 0 / 0 / 73 |

- Flips rebased onto the new parents: 269 (193 realize a repaired condition, 76 another item); facts carried 0.
- Re-render of the 106 anchors: 102 ok, 4 rejected (3 code menu-shape scan, 1 framing gate): DR-CORPUS-INC-CREATION-
  AND-ACTIVATION-OF-THE-DEFENSE-I-NS-4ec53ab6-E2, DR-CORPUS-NS-94d2ba03-E55, DR-CORPUS-NX-7ec7d268-E2,
  DR-CORPUS-NX-ee92ac69-E1 (their cells keep the v1 X1). New fact located in all 102 traces. 52 passed on the first render
  attempt. 22 parents rendered once more (`--retry-trace-fail`; old live traces moved to `traces/_versions/`).
- Back-flip on the rendered trace text (strict verifier): 111 hold, 5 do not (DR-CORPUS-NX-4289b5bc-E1, -75fa568b-E1,
  -837189d2-E1, -c7a4d358-E1, DR-OHA-25-0123): the renderer softened the fact; flagged, kept.
- Audit rerun on the rebased flips vs P@v2 facts (`audit-after-split.txt`): repaired conditions 183/193 hold (of the 10:
  classifier "holds" 8, unsupported_positive 2); flagged conditions not repaired but whose parent got a v2: 1/7 hold;
  other flips of the repaired parents 33/68 hold (silent_absence 22, holds 5, unsupported_positive 4, judgment 2,
  contradicted 2: pre-existing classes, not touched). Train unsupported-positive back-flips left: 2 + the 51 conditions
  not repaired (cannot 40, fail 11), plus 4 found among the other flips.
- transfer_flip, the via on the LIVE X1 trace (`audit-live-trace-transfer.jsonl`): v1 traces 4/77 hold; v2 traces 24/43
  hold. The transfer back-flip is worded in the transfer case's terms; repairing the transfer case does not establish it
  in the live X1 (R146).
- Derived served cases (Peter's rule, 449 cases): matcher said unsettled 311, stated_normal 155, no_item 86,
  stated_opposite 10 (items over cases); repaired 214, unchanged 175, failed 46, error 14 (KeyError: the served case is
  in a held bucket). Clashes flagged, unchanged: 9 cases (`report.json` `derive.clash_cases`).
- Cells (`summary.r69.json`; every changed cell checked with pairgold, no LLM; a swap that breaks pairgold keeps the
  v1 cell): cells-full 761 changed (pairgold ok 331, needs the aligner 430); revised-arm cells keep v1 (pairgold's
  revised builder needs C′ to keep X1's fact ids); full-ext 254, revised-comp 34, lookalike 175, gen3-m49 814 (no chain:
  not checked). Keys unchanged (no verdict changed). Mapping old -> new in `mapping-*.jsonl`.
- gen4 rows whose live X1 changes: 523 of 2,255 (revised family 50 of them, whose cells keep v1), list in
  `gen4-rows-affected.txt`.
- Spend: $2.12 estimate (Luna list price) for the whole job incl. pilot, from `provenance.jsonl`; Bedrock day total
  $22.89 (`results/COSTS.md`, regenerated 6:40 PM ET).

## Needs the GPU later (INFERRED estimates)
New SFT targets for the ~473 non-revised gen4 rows whose live X1 changed: Luna writer (Bedrock), pairgold aligner
(Luna) for 430+ aligned cells, base-Granite W+V (gen4's W+V took 19 min for 196 cells, RECORD OUTSTANDING P9 -> ~45-50
GPU-min for 473), Jev gates (OpenRouter), then retraining (~3.3 h, gen4-mixture-v1). The revised-arm C′ repair (carry X1's
exact fact into C′ with the same id, critic clash check) is not built.

## What would prove this wrong
A human reading of the repaired facts finding many that contradict their source records (63 of 120 anchor facts are
"not stated" in the source, all flagged [UNVERIFIED] in the caveats), or the strict verifier rerun failing on many of the
183 repaired back-flips (it is stochastic: 8 of 10 re-check failures were "holds" on a second reading).
