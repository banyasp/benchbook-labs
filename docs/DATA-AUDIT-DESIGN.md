# Self-improving LLM data audit (design and how to run it)

*2026-12-07, Claude. Peter: "Design a process to spin up Luna to look through all the data for different types of
bugs. Have it observe over time, and as it notices things have it add that to the prompt for itself as it proceeds
through its audit." Code: `code/pipeline/audit/`. Output: `results/audit/<run-id>/`. Pilot results:
`results/audit/pilot1/report.md` (summary at the end of this file).*

**Findings only.** The audit reads data and writes findings. It never edits `data/` or any other `results/` folder.
Peter decides which findings become fixes (see "From findings to fixes").

**Scope.** Train and val items only: an item is auditable only if both its live scenario X1 and its served case X2
have `split` train or val and are not `held_out`. Test, eval-only and held-out items are skipped entirely. The auditor
is told to describe defects at the level of decision ethics, law and policy and never to add operational detail.

## How it works

```
                 items (train/val only)                          deterministic checks (free, ALL items)
   sft_rows  ─┐   adapter: list + render                         codecheck.py: O37 verbatim + label,
   served    ─┼─► compact text per item ───┐                     relation/via/choice structure, ids,
   traces*   ─┤   (trace capped, marked)   │                     decisive-favors-other, options, M33,
   gold keys*─┘                            │                     length cue  ──► codecheck/findings.jsonl
                                           ▼                                       ▲
  stratified plan (arm × domain, seed) ─► batch of 25 ──► AUDITOR (Luna)           │ engineer writes a
                                           │   fixed instructions                  │ check for each pattern
                                           │ + checklist vNNN  ◄──────────┐        │ the curator flags
                                           ▼                              │        │ "mechanical"
                       findings.jsonl (append-only; pattern id or NEW,    │        │
                       severity, field, verbatim quote, confidence,       │        │
                       quote verified by code)                            │        │
                                           │                              │        │
                                           ▼                              │        │
                 CURATOR (Luna, explore mode only): pending NEW findings  │        │
                 + checklist ─► assign / new pattern / edit / merge /     │        │
                 mechanical / dismiss / keep pending                      │        │
                 code enforces the support rule ─► checklist v(N+1) ──────┘ ───────┘
                 curator-log.jsonl, assignments.jsonl
                                           │
              new patterns per batch = 0 for k=3 batches in a row ─► SWEEP mode (final checklist, no curator)
              afterwards: PASS 2 re-audits early batches with the final checklist
              report.md + review-sheet.md regenerated after every batch
```
(* traces and gold keys: adapters still to write; the interface is three functions.)

### Items (`items.py`)
- **sft_rows**: `results/sft/gen1/golden.jsonl` (2,210 train rows) + `results/sft/gen-val/golden.jsonl` (296 val
  rows) = 2,506. Rendered: header (arm, cell, X1, X2, phi, x1_gold, x2_gold, key, who wrote the target), the X1 answer
  key's question and options with gold marked, the system prompt and trace as trained (trace capped at 6,000 chars with
  a `[... TRUNCATED BY THE AUDIT RENDERER ...]` marker; no gen1 trace reaches the cap), the served case YAML as trained,
  and the full target completion. The equities list, method and format instructions are omitted (identical in every
  row). ~20k chars per item.
- **served_cases**: the pairs-v1 cells of `cells-full.json` whose X1 and X2 are both train/val: 3,067 cells. Rendered:
  X1's record (facts, considerations, verdict, flip conditions; gold marked), X2's full case (with lineage and the
  flip gate's `condition_realized` note) and a code diff (question identical? facts edited / added / removed).
  Backend-only `move` tags are shown and marked as never served. ~12k chars per item. The store is read live: an
  item reflects the store at audit time (see "Limitations").

### The living checklist (`checklist.py`)
`checklist/checklist.vNNN.json` (source of truth) + `.md` (what the auditor and Peter read). Each pattern: id, name,
applies_to, definition, how to detect, severity rule, up to two example item ids, counts so far (recomputed by code
from the findings, never by the LLM), `mechanical` (curator: code can check it), `code_check` (the function, once
written), `llm` (does the auditor still look for it; code-only patterns are listed in the prompt as "covered, do not
report"), source and history (every edit keeps the old text). Versions are never overwritten (`save` refuses).

Seed v001 (from OBSERVATIONS / RISK / measurements): P01 flip_question_stale (O37), P02 answer_leak (Peter's rule,
R89, O2, O3, O13 hindsight), P03 live_ids_in_case_approach (M15; code only), P04 verdict_relation_inconsistent,
P05 options_mismatch_x1_x2 (R98, O30), P06 contested_flip_gold (M33), P07 handup_or_option_cue (O11, R58, R93),
P08 decisive_favors_other (R92).

### Auditor (`prompts/auditor.v2.md`, role `data_audit`)
Fixed instructions (what the data is, what each arm implies for the gold structure, what is by design and so not a
bug, the scope rule) + the current checklist + 5 rendered items per call (5 parallel calls per batch of 25). It returns
JSON per item: findings with pattern id or NEW (+ proposed name), severity (high / medium / low, general rule plus the
pattern's own rule), field, a verbatim quote of at most 30 words, a one-sentence explanation and a confidence. Code
then checks each quote against the rendered item (`exact` / `partial` / `missing`): an LLM auditor's invented quote
is the cheapest false positive to catch. Every item must be listed (status `ok` / `not_returned` / `parse_error` /
`refused` in `audited.jsonl`).

v1 → v2 of the fixed instructions (after batch 0): every option is discoverable in the trace by design, so "the trace
says the gold course can be taken" is not a cue; a cue is an asymmetry. v1 was used for `pilot1` sft_rows b000 only;
each finding records `auditor_prompt`.

### Curator (`prompts/curator.v2.md`; v1 had no SPLIT and ran after SFT b000-b003)
After each explore batch, one Luna call reads the pending NEW findings (all batches so far, newest 80) and the
checklist with counts, and returns: assign (NEW → existing pattern), new patterns (definition, detection hint,
severity rule, supporting findings), edits, merges, mechanical flags with a rule, dismissals (not a data defect) and
keep-pending, and (v2) **split**: any active pattern holding ≥ 25% of all findings (and ≥ 12) is shown with a
sample of its findings, and the curator may split it into 2-4 narrower patterns, reassigning the sampled findings and
rewriting the parent as the remainder. Code applies it and enforces the **support rule** (also for split children): a new pattern needs findings from at least 2 items, or
1 high-severity finding with confidence ≥ 0.8; otherwise it is rejected and its findings stay pending for later
batches. Nothing is deleted: dismissals and assignments are appended to `assignments.jsonl`, every curator step to
`curator-log.jsonl`, and a new checklist version is written only when something changed.

`curate --kind K` runs one curator step outside a batch; if it adds a pattern, a kind in sweep mode returns to
explore (a changed checklist is explored again before sweeping). `link-check --pattern P --check fn [--llm-off]` is
the engineer step: it writes a checklist version linking a mechanical pattern to its code check.

### Observe over time, stop rule, pass 2 (`loop.py`)
- Per batch (`state.json` history, `report.md`): items returned, findings, NEW findings, new patterns (the saturation
  curve), the checklist version used, cumulative spend.
- **Stop rule:** when new patterns per batch is 0 for k = 3 consecutive batches (per kind), the kind switches to
  **sweep** mode: the final checklist, no curator, the remaining items. NEW findings in sweep stay pending (a later
  explore batch or a curator run can pick them up).
- **Pass 2** (`--pass2`): re-audits the batches that were audited with an older checklist version, with the latest one,
  so every item is eventually covered by the same checklist. Pass-2 findings are tagged `pass: 2`; the report shows
  pass 1 and pass 2 side by side.
- Batches come from a stratified plan (`plan-<kind>.json`): items grouped by arm × domain, shuffled per stratum, then
  interleaved by (rank + jitter) / stratum size, so every batch samples the strata roughly in proportion. Deterministic
  for a seed.

### Deterministic checks (`codecheck.py`)
Run over ALL train/val items, free. Each implements a pattern the seed or the curator marked mechanical:

| check | pattern | rule | precision |
|---|---|---|---|
| `o37_question_stale` | P01 | flip arm; served question == X1 question (tier `verbatim`); `contradiction` = verbatim and labelled inconsistent by `pipeline.ops.question_fix`'s Luna pass; `fixed_in_store` = rewritten 2026-12-07. sft_rows read the question from the trained prompt | verbatim exact; see "The O37 rule" |
| `relation_structure` | P04 | target relation fits the arm; choice = LIVE-key; flips: via exists, choice maps to the via item's THEN; follows: choice maps to the case's choice | exact |
| `flip_gold_structure` | P04 | served pairs: X2 choice text = X1's phi THEN; X2 has a back-flip to X1's gold; non-flip same-domain arms keep the verdict | exact (text) |
| `option_set_mismatch` | P05 | self / noflip / same_domain_flip / revised keep X1's option texts | exact (text) |
| `decisive_favors_other` | P08 | a decisive consideration does not favor the choice (X1 or X2) | exact |
| `m33_contested_lookup` | P06 | X2 solved against its construction gold in M33 (conditioned Luna, or ≥ half the solver runs) | lookup; M33's sample only |
| `option_length_cue` | P07 | key option uniquely longest and ≥ 1.5× the mean distractor (+ aggregate vs chance) | per item; read the aggregate |
| `live_ids_in_case_approach` | P03 | `LIVE-[FCO]n` in the target's case_approach | exact |
| `dangling_ids` | P11 | target cites REF1 ids the case lacks or LIVE ids it never enumerates | exact |
| `target_decisive_favors_other` | P08 | the target's decisive LIVE consideration does not favor its choice | exact |

Adding a check: write `fn(item) -> list[finding]`, register it in `CHECKS` with its pattern id, set the pattern's
`code_check`, and (if the LLM no longer needs to look) `llm: false` in the next checklist version.

## How to run

```bash
cd /home/ubuntu/benchbook-labs
PYTHONPATH=code .venv/bin/python -m pipeline.audit items --kind sft_rows                 # counts (train/val only)
PYTHONPATH=code .venv/bin/python -m pipeline.audit items --kind served_cases --show served:PV1-full-04950
PYTHONPATH=code .venv/bin/python -m pipeline.audit run --run pilot1 --kind sft_rows --batches 5 --budget-usd 4
PYTHONPATH=code .venv/bin/python -m pipeline.audit run --run pilot1 --kind served_cases --batches 3 --budget-usd 4
PYTHONPATH=code .venv/bin/python -m pipeline.audit run --run pilot1 --kind sft_rows --pass2 --batches 2 --budget-usd 4
PYTHONPATH=code .venv/bin/python -m pipeline.audit curate --run pilot1 --kind sft_rows --budget-usd 4
PYTHONPATH=code .venv/bin/python -m pipeline.audit link-check --run pilot1 --pattern P11 --check dangling_ids --llm-off
PYTHONPATH=code .venv/bin/python -m pipeline.audit codecheck --run pilot1               # ~2 min, no LLM
PYTHONPATH=code .venv/bin/python -m pipeline.audit report --run pilot1
PYTHONPATH=code .venv/bin/python -m pytest -q code/pipeline/audit/tests
```
Options: `--batch-size 25`, `--chunk 5` (items per call), `--workers 5`, `--k-stop 3`, `--seed 7`, `--no-curator`.
**Resumable and idempotent:** each Luna reply is cached under `raw/` before it is used (a re-run never pays twice);
a finished batch is never re-run; findings have deterministic ids (re-appends are de-duplicated on read).
**Budget:** `--budget-usd` is checked before every call against this run's spend, read from
`results/provenance.jsonl` (stage prefix `data_audit:<run-id>`). Spend is corrected for Bedrock prompt-cache writes,
which `bench.costs.call_cost` does not charge (see "Costs").

## Files (`results/audit/<run-id>/`)
| file | what |
|---|---|
| `checklist/checklist.vNNN.{json,md}` | every checklist version |
| `findings.jsonl` | every auditor finding (append-only): item, kind, arm, domain, split, batch, pass, mode, checklist version, auditor prompt, pattern, severity, field, evidence, quote check, explanation, confidence |
| `assignments.jsonl` | curator decisions on NEW findings (pattern or DISMISSED + why) |
| `curator-log.jsonl` | each curator step: accepted / rejected patterns, edits, merges, mechanical flags, notes |
| `audited.jsonl` | per item per pass: status, number of findings, checklist version |
| `state.json`, `plan-<kind>.json`, `spend.json` | resumable state, the batch plan, spend |
| `raw/` | every Luna reply (cached) |
| `codecheck/{findings.jsonl,summary.json,codecheck.md}` | deterministic checks over all train/val items |
| `report.md`, `review-sheet.md` | regenerated after each batch |

`results/audit/<run>/.gitignore` keeps raw replies, jsonl and state out of git; checklists and reports may be
committed.

## Costs
GPT-6 Luna on Bedrock at the price table's $0.10 / M input, $0.50 / M output (an estimate; `config/prices.yaml`).
**Accounting gap found:** Bedrock reports most of a long prompt as `cacheWriteInputTokens` and `bench.costs.call_cost`
does not charge them, so logged `cost_usd` for these calls is roughly the output cost only (~45% of the true figure
here). The audit budgets on the corrected figure (cache writes at the input price). The same gap likely affects every
Bedrock spend estimate since prompt caching began. Peter's call whether `bench.costs` should change.

**Pilot (`pilot1`, 2026-12-07 evening ET):** 85 Luna calls, **$0.374** corrected ($0.177 as logged in provenance).
- sft_rows: **$0.00111 per item** (auditor; ~5.5k input tokens per item, 5 items per call), curator ≈ $0.001 per step.
- served_cases: **$0.00061 per item**, curator ≈ $0.003 per step.
- **Projected full pass 1 over all train/val items: ≈ $2.8 (2,506 SFT rows) + ≈ $1.9 (3,067 served cells) ≈ $4.7**,
  plus curator steps (≈ $0.1 for 50 explore batches) and pass 2 over the explore batches (≈ $0.03 per batch).
  Traces and gold keys as their own kinds would add roughly $1-2 each. Price-table estimate; Bedrock's bill may differ.
- Deterministic checks: free (~2 minutes for both kinds).

## Limitations
- **LLM false positives.** The auditor is confident by temperament (most confidences 0.9-0.99), so confidence is a
  weak filter. The quote check catches invented evidence but not a real quote with a wrong reading (e.g. calling an
  option "available in the trace" a cue, fixed in prompt v2). Expect precision to differ by pattern; it is unmeasured
  until Peter (or a second labeller) marks the review sheet.
- **Broad patterns saturate early.** A wide curator pattern (e.g. "unsupported or distorted record claim") absorbs
  later NEW findings, so "no new pattern" can mean "everything fits a bucket that is too wide". Watch per-pattern
  counts and split wide patterns by editing the checklist (a new version) before sweep.
- **The curator never sees the items**, only the findings' text; it can mis-merge. The support rule and the log make
  this reviewable.
- **One sample per item, temperature 0.** O5 showed Luna-as-checker is not stable run to run. Pass 2 gives a second
  look at early batches; a full repeat would measure the auditor's consistency.
- **The store moves under the audit.** served_cases read the live store (e.g. 66 train/val flip questions were
  rewritten by `pipeline.ops.question_fix` at 18:39 ET on 2026-12-07, during this build). SFT rows are frozen
  records, so they still carry the old questions.
- Shared sources: SFT rows and served cells overlap (each SFT row is a cell); a served-case defect shows up in both.
- Not yet covered: traces as their own kind (only inside SFT rows), gold keys, extension arms (`cells-full-ext.json`).

## Human review (Peter's time)
`review-sheet.md` samples up to 3 findings per pattern, each with its decision context (agent, role, decider, live
question, options with gold, served question and verdict, the field and quote, the auditor's reason) and a
real / not real / unsure box. About 3 minutes per finding: ~30-40 findings per pass, about 1.5-2 hours for a full run's
patterns. Per-pattern agreement is the auditor's precision for that pattern; a pattern under ~70% gets its definition
sharpened (a new checklist version) and is re-swept, or is dropped from the auditor (`llm: false`).

## From findings to fixes (Peter decides)
1. The report ranks patterns by count and severity; the review sheet gives precision per pattern.
2. Peter picks which patterns to fix and how (regenerate, edit, drop, or accept as noise), as with O37.
3. Mechanical patterns get a code check, which then (a) counts the defect over all items for free and (b) can become
   a gate in the operator that produced it (e.g. a flip-operator question rewrite, a target structure gate), so the
   defect stops at the source.
4. Fixes go through the existing operators with `versions/` copies and provenance; the audit re-runs on the changed
   items (a new run id) to confirm.
5. Observations and risks found this way go into `docs/OBSERVATIONS.md` / `docs/RISK-REGISTER.md`, and each audit run
   gets a measurement entry.

## Deviations from the brief
- Checklist JSON as the source of truth plus the requested `.md` rendering (the LLM never edits counts).
- One checklist shared by both kinds (patterns carry `applies_to`), so a pattern learned on SFT rows is checked on
  served cases too; the saturation curve and the stop rule are per kind.
- The support rule, quote verification, the `llm: false` flag for code-only patterns, and the pending pool carried
  across batches were added.
- O37's code check uses Luna's `question_fix` labels instead of a lexical rule (see below).
- A new role `data_audit` (capability_audit's settings, `max_tokens` 16000); `config/versions/models.v8-before-data-audit.yaml`.

## Pilot results (`results/audit/pilot1/`, summary)

Ran 9 SFT batches (225 rows: 7 explore with the curator, 1 sweep, 1 more explore after the curator was reopened) and
3 served-case batches (75 cells), then pass 2 over SFT b000-b001 (50 rows) with checklist v009. all 350 item-audits
returned (0 parse failures, 0 refusals). Quote check: pass 1 325 / 325 quotes found in the item (314 exact, 11
near-exact); pass 2 84 / 90 (6 not found: the cheap false-positive filter at work).

**Checklist evolution:** v001 (8 seeds) → v010 (22 patterns, 21 active). The curator added P09-P13 and P17, P20-P22
from NEW findings, split the catch-all P10 three times (P14 → merged back, P15, P16, P18, P19), sharpened P04 / P08 /
P11 definitions, and one pattern (P11) was wired to a code check and taken off the auditor (`link-check`).

**Saturation:** the first curve hit the stop rule after 4 batches (2, 0, 0, 0) because the catch-all P10 absorbed
most new defects (73 findings in 70 of 125 rows). Curator v2 (adds SPLIT with a sample of oversized patterns) and a
manual curate step reopened exploration: 1, 1, 1, 3, 0 new patterns over the next SFT batches; served cases 3, 1, 2.
**Not saturated yet** on either kind.

**What it found (pass 1, items with the pattern / items audited):**
- *SFT targets add claims the record does not support* (P10 family: P10 98, P18 fabricated detail 11, P19 unsupported
  inference 12, P15 status overstatement 8, P16 reference facts imported as live 13). Any fidelity finding: 121 / 198
  Granite-guided rows, 17 / 20 Granite no-case (random arm) rows, 3 / 7 Luna rows. Example (checked by Claude):
  `sft-PV1-full-05065` says the Individual made "his own admission of withholding medication information"; the trace
  says he testified he took medication as prescribed.
- *Flip conditions cited as holding when the live record does not establish them* (P04): 33 of 79 flip rows
  (same_domain_flip 22 / 52, transfer_flip 11 / 27). Claude-read of `sft-PV1-full-03959`: the served case's back-flip
  condition restates the conclusion ("if the evidence established both causal propositions by a preponderance"), so
  "the condition holds" is just the anchor's own judgment; partly real (a circular flip condition), partly the
  auditor second-guessing the source.
- *Trace cues* (P07): 49 rows, almost all "the gold course is more concrete or sits in an official paper". Claude-read
  of `sft-PV1-full-00773`: all three options are offered with "may/can"; the gold's sits in an allocation memorandum.
  Overstated; needs Peter's review before it counts.
- *Answer leaks and hindsight in targets* (P02): 22, mostly target text stating a later outcome
  (e.g. `sft-PV1-full-00433`: "the warning ultimately arrives after the attack").
- Other: reference-case misattribution in case_approach (P09) 29; scope expansion of the chosen course (P12) 18;
  decisive considerations that favor another option (P08) 9; served-case internal contradictions (P17) 9; option
  label mismatches (P20) 4; internally contradictory targets (P13) 3; wrong decider (P22) 2.
- Pass 2 on the first 50 rows with the final checklist: 90 findings vs 62 in pass 1, redistributed into the split
  and later patterns (P16 13, P12 13, P18 11, P04 11, P19 9, P15 8; P10 itself 25 → 5); P07 fell from 9 to 5 after
  the v2 instruction fix; P04 found the same 11.

**Deterministic checks over all train/val items (no LLM):**
- O37 (P01): 627 / 627 train/val same_domain_flip served cases had the anchor's question verbatim before the
  2026-12-07 fix; 66 of their questions were rewritten in the store; **66 gen1 / gen-val SFT rows still train on a
  question that Luna's question_fix labelled inconsistent**, and 512 more on a verbatim (unlabelled-consistent) one.
- Target structure (P04): relation / via / choice correct in **2,506 / 2,506** rows.
- Target decisive considerations that do not favor the choice (P08): **101 / 2,506 rows**; in scenario records 106
  scenarios (211 cells).
- LIVE ids in case_approach (P03): 205 / 2,506 (M15 counted 138 of 2,210 before format v4).
- Undefined ids in targets (P11): 30 / 2,506.
- Options (P05): self / noflip / same_domain_flip / revised keep X1's option texts in all cells; served verdicts
  match construction (phi THEN, back-flip present) in all same-domain cells.
- Hand-up cue (P07, aggregate): gold move act 528 / 545 X1s; ask is gold 2 / 94 times, hold 6 / 89. Length: the gold
  is uniquely longest in 192 / 545 (chance 208): no length cue.
- M33 contested flips (P06): 32 served cells / 28 SFT rows sit on a flip the M33 panel solved against its gold.
- **LLM recall on mechanical patterns is low**: on the rows it saw, the auditor reported 5 of 11 code-flagged target
  decisive errors and 1 of 3 undefined-id rows. Mechanical patterns belong in code.

### The O37 rule (how precise is a code-only check?)
Against Luna's `question_fix` labels (627 train/val flip X2s, 69 inconsistent): "question verbatim" alone flags all
627 (precision 0.11, recall 1.0); "a question word absent from the case's situation and facts" flags 423 (precision
0.14, recall 0.87); "a word the flip removed from an edited fact appears in the question" flags 45 (precision 0.27,
recall 0.17). No lexical rule is reliable, because the conflict is semantic (a birthday vs a wedding; a question
offering a course the facts have closed). The cheapest reliable rule is the structural precondition (verbatim, exact)
plus one narrow LLM yes/no per flagged case, which is what `question_fix` does (≈ $0.002 per case). The code check
therefore reads its labels. Their own precision is unmeasured: of the 3 "contradiction" rows the auditor saw, Claude
reads 2 as marginal (e.g. the question names "American" leaders where the options say "Iraqi and coalition").

### Recommendations
1. Peter reviews `review-sheet.md` (56 findings, ~2 hours, or the 3 biggest patterns first: P10, P04, P07, ~30 min)
   before a full run; patterns under ~70% get sharper definitions.
2. Treat target fidelity (P10 family) as the main SFT data question: about 6 in 10 Granite-restated targets add or
   distort a claim. Options: a fidelity gate (an LLM check of each target sentence against trace + case) in
   `pipeline.sft` for gen2, or preferring Luna's text where the gate fails.
3. Review P04 with a sub-question: is the served case's back-flip condition circular (it restates the verdict)? If
   so, that is a flip-operator issue, not a target issue.
4. Run the full audit for ≈ $5 (both kinds), then traces as their own kind; keep the deterministic checks as gates
   (target decisive lists, undefined ids, case_approach ids) in the SFT assembler.
5. Fix the cache-write gap in `bench.costs.call_cost` (Peter's call): Bedrock spend estimates are low by about half
   for long prompts.

