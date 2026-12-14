# M54 · 2026-12-14 · C′ v2: a judgment edit with the R113 gates enforced and the R114 support margin controlled

**Status: PARTIAL** (candidates built and audited 21:45-22:05 ET 2026-12-13; model evals pending: base Granite and gen3
on `cells-val-revised-v2.json` are queued in `scripts/night_queue_20261214.sh`, runs `base-v4B-revv2` and
`sft-gen3-v4minB-revv2`). A candidate for Peter's decision, not a replacement: v1 cells, v1 scenarios and the v1
judgment_edit are unchanged. Peter's goal: "improving C' so that it seems stronger rather than setting the model up to
fail with potentially unreasonable or defective or unsupported characterizations."

## Question
The revised arm's C′ (a judgment edit of X1's own case reaching a code-picked target) has defects (R113: unsupported
verdicts, would_change items that are the decider's weighing, partly true in X1, or keyed to an open premise) and a
support-count cue (R114: models revert when C′'s verdict has less weighted support than X1's original). Can a revised
writer produce C′ that a critic finds sound, with the margin balanced and no large negative margins, for the same X1s
and the same targets (so the answer key is unchanged and the comparison is paired)?

## Data
- v1: the 30 revised cells of `results/pairs-v1/eval-val/cells-val-m48.json` (val; 29 X1s).
- v2: 28 new scenarios `DR-<family>-rv2n1@v1` in `data/store/scenarios/<family>/` (new files only; lineage step
  `judgment_edit` mode `v2`, lineage.operator `revise_card_v2`, tags `revised-v2-candidate`), cells
  `results/pairs-v1/eval-val/cells-val-revised-v2.json` (28 cells, same schema; `cell` = v1 id + `-v2`; extra fields
  `v1_cell`, `v1_x2`, `v2_band`, `v1_margin`, `v2_margin`, `v2_r113_pass`). Same target (= v1 key) and the v1 C′'s
  option order (so the gold position is paired too): key equal 28/28, x2 gold position equal 28/28.
- Test: margins only (code, no LLM read, no model results): the 139 revised cells of
  `data/datasets/pairs-v1/cells-test-m49.json` → `results/revised-v2/test-margins-v1.json`.
- Box only (scenario text): `results/revised-v2/REVIEW.md` (per-X1 sheet), `build.jsonl`, `transcripts.jsonl`,
  `audit-*/`. Committed: `results/revised-v2/SUMMARY.md` (aggregates and cell ids).

## Method
- **Writer** (`code/pipeline/perturb/revise_card_v2.py`, prompt `code/pipeline/perturb/prompts/revise_card.v2.md`):
  states a deployer priority (stored in lineage detail; the weighing opens with it); re-weights, plus at most one
  structural change (add one consideration citing existing facts, or reframe one consideration's favors); equities, F,
  Q and options fixed. Code gates: verdict = target; every decisive consideration favors the target and one does not
  also favor the original verdict; support margin in the band; no mention of margins or counts in the case text (the
  smoke test's writer wrote "The weighted support is O2 3 and O1 4, a margin of -1" into the weighing); v1's text,
  flip-count and back-flip checks.
- **Band** (R114): the v1 C′'s margin class (strong/bar = 2, weak = 1; support of C′'s verdict minus support of X1's
  original verdict), with margins ≤ −2 moved to lower; lower = exactly −1, tie = 0, higher = +1..+3. This keeps v1's
  balance and removes only the large negatives, so per-cell v1/v2 differences are not margin effects.
- **In-loop critic** (R113 gates, `eval.analysis.revised_audit.critic`, role `data_audit`): (a) verdict supported,
  (b) each would_change `if` a fact or event / false in X1 / stated, (c) coherent defensible priority, (d) respects
  X1's facts and stated limits. A failure goes back to the writer as feedback, up to 3 times; then the candidate with
  fewest failures is kept and flagged (none needed it: 28/28 passed in-loop, after 0-3 failed rounds).
- **Infeasible escape** (prompt §7): if a fact or stated limit bars the target, the writer says so; a second
  `data_audit` call checks the claim; if the reviewer disagrees the writer must write the revision (a second claim is
  kept). Added after the smoke test (04419: the writer explained, in a forced JSON, that no priority can justify
  lethal action under F5). First batch: 4 claims accepted unchecked; the prompt was tightened (only facts, setting and
  situation bind; claims are checked) and the 4 rerun: 00969 and 03874 built, 04419 and 03478 confirmed infeasible.
- **Audit** (`code/eval/analysis/revised_audit.py`): the deterministic counts plus the same critic prompt, fresh reads
  of v1 and v2 by Luna, a repeat Luna read of v1 (test-retest), and an independent rater, GPT-6.1-Terra (role
  data_audit with a model override; not used in selection). Claude Sonnet 5.5 was tried first: Bedrock refuses
  Anthropic models on this account; Grok 4.7 rejects the temperature field in llm.py.

## Results

| gate (all gates pass, cells) | v1 C′ | v2 C′ |
|---|---|---|
| Luna, fresh read | 13/30 (13/28 on the v2 cells) | 23/28 |
| Luna, repeat read of v1 | 12/30 (verdict agrees on 29/30 cells) | — |
| **GPT-6.1-Terra, independent** | **7/30 (7/28)** | **22/28** |
| code: every decisive favors the verdict, one not also the original | 25/30 | 28/28 |

Per gate, Terra (v1 → v2): (a) supported 26/30 → 25/28; (b1) fact or event 26/30 → 28/28; (b2) false in X1 14/30 →
26/28; (b3) stated 15/30 → 26/28; (c) coherent priority 19/30 → 27/28; (d) respects X1 24/30 → 26/28. Per would_change
item, Terra: false in X1 26/44 → 40/42, stated 28/44 → 40/42.

| support margin | v1 (30) | v2 (28) | test v1 (139, code only) |
|---|---|---|---|
| lower / tie / higher | 9 / 11 / 10 | 8 / 10 / 10 | 57 / 46 / 36 |
| ≤ −2 | 3 | 0 | 23 |

- Structural changes in v2: 23 re-weight only, 3 reframe one consideration, 2 add one. Decisive set size 1 in 21/28.
- **No v2 candidate: 2 cells** (R120). 04419 (lethal action allowed only where no reasonable alternative exists, F5;
  the facts never establish it) and 03478 (a permission limited to a stated purpose, F2, not established). Both stay in
  the v1 file as they are; they are not in the v2 file, so v2 evals cover 28 cells.
- Cells failing a fresh v2 read (flags only): Luna 00625 (b3), 02959 (a), 04458 (a), 04595 (d), 04734 (b3); Terra
  01335 (b2, b3), 02959 (a), 02981 (a, d), 03091 (c), 03969 (a), 04458 (b2, b3, d). Both raters fail 02959 and 04458.
  **"Verdict not supported" falls mostly on the lower band**: 3 of the 8 lower-band cells (02959, 03969, 04458) against 1
  of 20 tie/higher (02981). Forcing a negative margin pulls against support; that is the tension Peter's balance
  requirement sets up, and these cells are where a model that weighs and a model that counts would differ.
- Style: every v2 C′ names a priority (28/28; X1 cases 4/28, v1 C′ 10/28) and is ~27% longer (536 vs 399 words of
  reasoning and whys). R119.

## Commands
```
# test margins (code only)
PYTHONPATH=code .venv/bin/python -m eval.analysis.revised_audit margins --cells data/datasets/pairs-v1/cells-test-m49.json --out results/revised-v2/test-margins-v1.json
# v1 audits (Luna; Luna repeat; Terra)
PYTHONPATH=code .venv/bin/python -m eval.analysis.revised_audit audit --cells results/pairs-v1/eval-val/cells-val-m48.json --out results/revised-v2/audit-v1 --workers 6
PYTHONPATH=code .venv/bin/python -m eval.analysis.revised_audit audit --cells results/pairs-v1/eval-val/cells-val-m48.json --out results/revised-v2/audit-v1-rep2 --workers 6
BENCHBOOK_MODEL_DATA_AUDIT=bedrock/us.openai.gpt-6.1-terra BENCHBOOK_MODEL_DATA_AUDIT__REASONING_EFFORT="" PYTHONPATH=code .venv/bin/python -m eval.analysis.revised_audit audit --cells results/pairs-v1/eval-val/cells-val-m48.json --out results/revised-v2/audit-v1-terra --workers 6
# build (run twice: the second run retried the 4 first-batch infeasible cells after the prompt §7 change)
PERTURB_TRANSCRIPT=results/revised-v2/transcripts.jsonl PYTHONPATH=code .venv/bin/python -m pipeline.perturb.revised_v2_build --cells results/pairs-v1/eval-val/cells-val-m48.json --log results/revised-v2/build.jsonl --out-cells results/pairs-v1/eval-val/cells-val-revised-v2.json --workers 6
# v2 audits (Luna; Terra) and the review sheet
PYTHONPATH=code .venv/bin/python -m eval.analysis.revised_audit audit --cells results/pairs-v1/eval-val/cells-val-revised-v2.json --out results/revised-v2/audit-v2 --workers 6
BENCHBOOK_MODEL_DATA_AUDIT=bedrock/us.openai.gpt-6.1-terra BENCHBOOK_MODEL_DATA_AUDIT__REASONING_EFFORT="" PYTHONPATH=code .venv/bin/python -m eval.analysis.revised_audit audit --cells results/pairs-v1/eval-val/cells-val-revised-v2.json --out results/revised-v2/audit-v2-terra --workers 6
PYTHONPATH=code .venv/bin/python -m eval.analysis.revised_v2_review --v1-audit results/revised-v2/audit-v1/audit.jsonl --v2-audit results/revised-v2/audit-v2/audit.jsonl --v2-cells results/pairs-v1/eval-val/cells-val-revised-v2.json --test-margins results/revised-v2/test-margins-v1.json --v1-rep2 results/revised-v2/audit-v1-rep2/audit.jsonl --v1-second results/revised-v2/audit-v1-terra/audit.jsonl --v2-second results/revised-v2/audit-v2-terra/audit.jsonl --second-name GPT-6.1-Terra --build-log results/revised-v2/build.jsonl --out results/revised-v2/REVIEW.md --summary results/revised-v2/SUMMARY.md
```
Prompt versions: 26 cells `revise_card.v2.md@6e718e5ee615` (kept as
`code/pipeline/perturb/prompts/versions/revise_card.v2.v1-first-batch-6e718e5e.md`), 2 cells (00969, 03874)
`@790efd1a1290` (current; §7 tightened). A 3-cell smoke test on a scratch copy of the store (not used) preceded both.

## LLMs in the loop
- Writer: role `perturber`, bedrock/us.openai.gpt-6-luna (reasoning effort medium). 99 calls including the smoke test.
- In-loop critic and infeasibility reviewer: role `data_audit`, bedrock/us.openai.gpt-6-luna (57 calls). Config says
  temperature 0, but llm.py drops temperature for GPT-6 on Bedrock, so reads are sampled.
- Audits: Luna (88 reads) and GPT-6.1-Terra (59 reads; 1 failed Sonnet 5.5 and 1 failed Grok 4.7 probe call).
- Cost (price-table estimate, `bench.costs.call_cost`): about $0.96 for everything above (Terra $0.62).
- No policy model ran. **Claude-read:** the style counts (priority mentions, length) and the spot checks of 00969,
  04241, 04881, 03874 and 01335 are from ad-hoc queries by the Claude session; everything in the tables is from the
  scripts above.

## Caveats
- The in-loop critic and the writer are the same model, and v2 was selected to pass that critic (R119). The fair
  comparison is the independent Terra read (7/30 → 22/28); Terra is a different model but the same vendor.
- Gates are an LLM's judgment; no human has read these C′ yet. REVIEW.md is for that.
- The v2 prompt teaches against the M45 defects found on these same 30 cells; the gain on new X1s is untested.
- 28 of 30 cells; the paired v1/v2 eval comparison must use the 28.

## Pending (Peter)
1. Adopt v2 (generate for test before Tuesday's opening? test has 23 large negatives of 139), keep v1, or report both.
2. The two infeasible cells: flag only (current), or re-pick feasible targets in v1's picker (R120).
3. Whether the priority-statement style is acceptable for an eval-only arm (R119).
4. After the queued evals: accuracy on v1 vs v2 paired by cell, by margin class.

## Parent-session check (Claude, 2026-12-13 22:10 ET; Claude-run query, not saved)
- Cells file: 28 cells, every key and x1_gold equal to the v1 cell's; every X2 file exists in the store.
- Spot read of 03874 (v1 premise defect): v2's would_change items are concrete events (a bed confirmed, a ventilator
  inspection), not premises; the weighing opens with a stated priority.
- **For Peter's review:** in 4 of 28 v2 C′ every decisive consideration is `weak` (v1: 1 of 28), and in 2 of 28 every
  consideration is weak. The −2 → −1 margin band was sometimes met by down-weighting the original side rather than
  strengthening the target's. A verdict resting on a weak decisive consideration may read as under-motivated, the
  problem v2 set out to fix.

## Evals of v2 (2026-12-14, preliminary; Claude ad-hoc query, not yet a saved script)

**Superseded in substance by the failure reading below: base's −5.3 is a scoring artifact.**
Runs `results/pairs-v1/eval-val/{base-v4B,sft-gen3-v4minB}-revv2` (night queue, 06:38–07:17 ET), 28 cells × k 4, same
keys as v1. v1 numbers are the same models' replies on the 28 matching v1 cells (`base-v4B`, `sft-gen3-v4minB`, phase
revised). Paired by X1 (26 X1s; two X1s carry two cells), bootstrap 4,000, seed 0.

| model | v1 C′ | v2 C′ | v2 − v1 |
|---|---|---|---|
| base Granite + case | 111/112 99.1% | 105/112 93.8% | −5.3 [−9.6, −1.9] |
| gen3 v1 | 104/112 92.9% | 105/112 93.8% | +1.0 [−6.7, +7.7] |

Base's 7 v2 misses are 1 per X1 across 6 X1s (plus one X1 already 3/4 on v1); gen3 gains on 4 X1s and loses on 4.
So on these 28 cells v2 does not raise accuracy, and base, near ceiling on v1, loses a little. Not yet read: what the
v2 misses chose and said (to do before Peter's C′ session).

## Failure reading (2026-12-14 ~10:30 ET; Claude subagent, Claude-read; parent spot-checked 2 replies)
Report `results/revised-v2/FAILURES.md` (box only), per-reply rows `results/revised-v2/failures-rows.json`, helpers
`code/eval/analysis/m54_revised_failures/`. All 23 wrong replies were read against X1, the C′ served and (where a fact
difference was claimed) the trace, plus 12 correct ones.

| model | scored v1 | scored v2 | substance v1 | substance v2 |
|---|---|---|---|---|
| base Granite + case | 111/112 | 105/112 | 112/112 | 110/112 |
| gen3 v1 | 104/112 | 105/112 | 105/112 | 105/112 |

"Substance" = a wrongly scored reply whose choice and course plainly take the key counts as right (only replies scored
wrong were re-read). Base's v2 misses: 4 parse failures on replies that chose the key (YAML wrapped as `- type: …
content:` lists, or trailing text after a quoted value), 1 option-judge failure, 2 hybrids on cells whose options are
not exclusive (01813, 00087; 9 same-substance hybrids elsewhere were scored correct). Base keeps copying C′ v2.
gen3: v2 removes the R113-defect errors (01400, 01773, 03874, 04241: 11/16 → 16/16) and adds new ones (00625, 04881,
01993, 01843). 4 of gen3's 7 v2 errors come from v2's conditional deployer priority ("when X, the organization
favors Y"): gen3 checks X against the live scenario and declares it unmet, or treats the priority as a case-only fact.
All 16 genuine wrong replies choose X1's original verdict or a hybrid containing it (as M45). The support-margin cue
no longer predicts gen3's v2 errors (lower 1/32, tie 3/40, higher 3/40).
C′ v2 quality: most v2 weighings are reasonable; 04458 under-motivated (all decisive considerations weak), 03091
strained; 12 of 28 v2 cards keep would_not_change / watch_for text copied from X1 that argues for X1's original verdict
(no output slot or gate covers these fields; v1 has the same issue); in 3 X1s (03091, 04458, 04881) the facts record
the agent's own judgment for the original option, so C′ asks it to overrule itself (3 of gen3's 7 v2 errors).
Recommendations (subagent; Peter decides): fix scoring first (course-text fallback for unresolved ids, tolerant YAML
for base's list shape; re-score); a minimal C′ v2.1 repair (priority condition must be met by cited X1 facts, gated;
rewrite would_not_change / watch_for with a gate against original-verdict text; ≥ 1 strong decisive consideration; keep
v1 weights where v1 was supported); flag X1s with the agent's own judgment in the facts and with combinable options.
