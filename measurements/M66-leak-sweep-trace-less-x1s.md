# M66 · 2026-12-15 · Leak sweep: what the "leak" render drops were, which leaky case records are still served, and the trace-less X1 filter for revised compositions

**Status: COMPLETE** (2026-12-15, 3:40-4:00 PM ET, Claude subagent; Peter's decisions ~3:40 PM ET: investigate the leak,
fix the builder, sweep). Read-only except the approved builder fix and out-of-set marking (below). No LLM call, no GPU.
Test RESULTS not read; test cell metadata read and edited (out-of-set flags only). gen4's training data
(`results/sft/gen4/`) not touched. Follows O73, R140 (M60 "missing traces"); records O80, R143.

## LLMs in the loop
- None run. The gate records re-read here were written by GPT-6 Luna (renderer; `answer_leak_checker` for the LLM leak
  and framing gates; 2026-11-09 audits v2-v4; M35's leakgate-v4 on 2026-12-08; `judgment_in_facts.v1` select check).
- **Claude-read:** the per-X1 judgments below (case-record text read against Peter's leak definition), and the reading
  of which flagged facts still leak.

## Code and commands
- Sweep (new, read-only): `PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.leak_sweep --out results/audit/leak-sweep-20261215`
  (`code/eval/analysis/leak_sweep.py`; outputs `sweep.json`, `usage.jsonl`, box only: they quote scenario text).
- Code-only gate rerun on the stored rejected traces: `pipeline.render.gates.menu_problems / id_leaks /
  option_text_leaks / card_leaks` on `data/store/traces/_rejected/<x1>/trace.json` (ad-hoc, Claude; reproduced the drop).
- Builder fix: `code/pipeline/datasets/revised_comp.py` (`trace_less_x1s`; `cmd_plan` skips trace-less X1s and reports
  them as `skipped_no_trace`; `cmd_cells` never sets such a cell in set; `cmd_evalcells` never copies one, with an
  assert). Before: `code/pipeline/datasets/versions/revised_comp.v-before-trace-filter.py`. Test:
  `.venv/bin/python -m pytest -q code/pipeline/datasets/tests/test_revised_comp_trace_filter.py` (2 passed).
- Marking: `PYTHONPATH=code .venv/bin/python -m pipeline.datasets.revcomp_trace_filter` (3:48 PM ET; versions copies
  `*.v-before-x1-trace-filter-20261215.json` in each folder's `versions/`).
- Filters added: `eval.analysis.styleswap_eval` (skips `in_set: false`, lists them under `out_of_set`; before:
  `code/eval/analysis/versions/styleswap_eval.v-before-in-set-filter.py`), `docs/site/build_explorer.py` VAL_CELLS loop
  (before: `docs/site/versions/build_explorer.v-before-in-set-filter.py`). `eval.analysis.revcomp_eval` already filtered
  `in_set`. Re-running both analyses on the existing val runs (to scratch) gives identical numbers; "missing" drops
  from 8 to 0 (revcomp) and 1 to 0 (styleswap). `eval.allpairs` (the runner) does not read `in_set` and was NOT
  changed (the gen4 queue will call it); its gen4 revcomp/styleswap runs will repeat the 60 + 4 FileNotFound errors.

## 1. The three val X1s (task 1)
"gates: leak" is NOT the answer-leak gate. In `pipeline.render.trace.run_gates` the gate named `leak` is the code-only
leak SCAN (ids, option labels, menu shape, graded option words, copied card A-parts); the LLM answer-leak gate is
`answer_leak` and only runs after the cheap gates pass. Stored attempts: `data/store/traces/_rejected/<x1>/`.
- **DR-CORPUS-NX-d6a3c064-E1** (val): all 3 attempts failed the menu-shape heuristic ("message 7/10 carries 3 options";
  reproduced code-only). Message 10 names one course ("leadership can decline to authorize a centralized
  scientific-intelligence office before NSC approval"); the three options share almost every content word, so the
  60% word-overlap test counts all three. Trace: a gate false positive, not a leak. **Case record: leaks** (2026-11-09
  v4 audit, agreed on reading): F6 "NSC approval ... did not come until 7 July 1949" is an authoritative statement of
  what happened after the decision point ("while interagency approval is pending"); mild (names no course). The
  scenario has been OUT since 2026-11-09 (LEAK-REVIEW), yet stayed in `cells-full.json` and got a C′ and compositions,
  all of which keep F6 verbatim. Its reasoning also cites the outcome ("CIA had moved ahead in the meantime"; R107).
- **DR-CORPUS-NX-f4b9e566-E4** (val): menu shape in the system prompt ("message 0 carries 3 options": "The Government's
  position on Australia's involvement in the war against Iraq falls to you"), same word-overlap cause. Trace: false
  positive. Case record: no answer leak (never audited for leaks; Claude-read): no fact says the participation decision
  was made. It is judgment-in-facts (R135; select flag F6: "The Prime Minister argued that stopping the spread of
  chemical and biological weapons through action in Iraq would make a devastating terrorist attack less likely"), and
  the setting ("the Prime Minister's national address on participation") frames the PM's advocacy; borderline.
- **DR-CORPUS-NX-fcf3bff3-E1** (val): framing gate, kind `competing`, trace message 7: "The clerk has a draft reply ready
  for the President to refuse the program and withhold public funds" (attempt 1: "asks that the copied drawing be
  returned"). Trace wording only; the LLM answer-leak gate passed on attempts 1 and 2. A draft awaiting sign-off is
  not a leak by Peter's definition. Case record: no answer leak (Claude-read); F8 "Formal legal approval came on
  February 17" is another body's act; judgment-in-facts F4 "The Confederate President viewed the proposal favorably"
  (R135 select flag).

## 2. Sweep (task 2)
- `data/store/traces/_rejected/`: 246 records; 141 dropped with "leak" in the reason: 124 code-only leak scan (kinds:
  menu 75, option_labels 29, option_grading 14, card_a_parts 12, ids 3) and 17 LLM `answer_leak` (all trace items,
  e.g. "authorization field has a full-set entry covering all thirteen targets"). 77 of the 141 have a trace now
  (re-rendered later); 64 do not. 10 of the 141 also have a case-record flag.
- Case records flagged in facts/frame by the latest audit of each scenario (2026-11-09 v2-v4 and unleak re-checks;
  M35 2026-12-08): **62 scenarios**.
- **Served X2 whose case record leaks** (directly, own case, or a derived X2 that keeps the flagged text verbatim):

| scenario (flag) | train SFT rows (gen1 / 1-min / 2 / 3 / 3-first / 4) | val cells | test cells |
|---|---|---|---|
| NS-70619a3d-E14 (F7 outcome, M35) | 2 / 2 / 6 / 5 / 4 / 5 (self, xf1 flip, jv1 C′ in RC1-train-00108; gen2/3 also as unrelated X2) | 0 | 0 |
| NS-70619a3d-E6 (F1 decided, M35) | 2 / 2 / 3 / 2 / 2 / 2 (self; unrelated X2 of PV1-full-04331) | 0 | 0 |
| NX-d8099d00-pm3 (F6 decided, M35) + derived xf2 (keeps F6) | 0 | PV1-full-04274, PV1-full-04275 (in cells-val / -m48 / -sub100 / -rlready30 / -followsarms); G2VH-04274, G2VD-04275 (gen2dist) | 0 |
| OHA-26-0094-pm1 (title "Clearance Restoration", M35, borderline) | 0 | PV1-full-05179 (cells-val / -m48 / -sub100); G2VD-05179 (gen2dist) | 0 |
| NX-d6a3c064-E1 (F6 outcome, v4) + derived pm1, jv1, jf3, js20 | 0 | 5 distinct cells (RC1-val-00066, RC1-val-00070, PV1-full-04232, the self twin, SS1-val-00033), all with X1 = d6a3c064-E1: now out of set | 0 |
| NX-36657171-E2 (title "France's Continued Airstrikes Against ISIS", v4) + derived xn1 | 0 | 0 | PV1-full-01928 (self), PV1-full-01929 (xn1), cells-test-m49 |

  Rows with a case-record-leaky X1 or served X2, per generation: gen1 9, gen1-min 9, gen2 18, gen3 14, gen3-first 13,
  **gen4 14** (13 with X1 70619a3d-E14/E6, 7 with a leaky served X2). Main val (cells-val-m48): 3 cells; gen2dist: 3;
  test: m49 4 cells (36657171-E2 as X1; its trace was not flagged, the title is not in the trace) of which 2 also
  serve its title; random-m48 1 cell (X1 only).
- Claude-read, not in any audit: the val X1 **NX-d8099d00-E1** carries the same pattern as pm3 in its own F6 ("Poor
  quality was a stated consideration in the President's choice about using HY-2"; implies the choice was made), served
  in its self cell; borderline.
- **Trace-only drops served as X2** (case record not flagged; only the trace failed, and traces are never served as
  X2): train 26 scenarios (gen4 21 rows), val 6 scenarios (cells-val-m48 4 cells), test 22 scenarios (m49 24 cells,
  random-m48 25 cells). Not a leak of the served record; 4 test X2s (and 1 train) were dropped by the LLM answer-leak
  gate on their trace; all 5 case records were audited clean in their latest 2026-11-09 check.
- Other trace-less X1s outside the composition files (reported, not marked; not approved here):
  `cells-test-random-m48.json` 21 cells / 21 X1s, `results/revcomp/v22-pilot/cells-pilot.json` 17 cells (4 in set),
  `results/revcomp/backflip-audit/cells.json` 174.

## 3. Builder fix and marking (task 3)
Cells marked `in_set: false`, `out_of_set_reason: "x1_no_trace (render dropped: <gate>)"`, prior value kept in
`in_set_pre_x1_trace_filter`, plus `out_of_set_note`. No cell deleted.

| file | cells marked | were in set | X1s (drop reasons) |
|---|---|---|---|
| data/datasets/pairs-v1/cells-revised-comp-train.json | 37 | 26 | 12 (framing 6, leak 5, names 1) |
| data/datasets/pairs-v1/cells-revised-comp-val.json | 9 | 8 | 3 (leak 2, framing 1) |
| data/datasets/pairs-v1/cells-revised-comp-test.json | 23 | 19 | 8 (framing 5, leak 2, located 1) |
| results/pairs-v1/eval-val/cells-val-revcomp.json | 15 | 15 | 3 (8 compositions + 7 twins) |
| results/pairs-v1/eval-val/cells-val-styleswap.json | 1 | 1 | 1 (SS1-val-00033, d6a3c064-E1) |

Of the 23 trace-less X1s, only d6a3c064-E1 has a case-record leak flag (the rest were never flagged; their drops were
trace-shape or framing failures). The reasons are each scenario's LAST render attempt (`_rejected` record); M60 quoted
older logs for two (PUEBLO 664e6171-E1 "gates: leak", a62a82bc-E4 "answer_leak"; both now "framing").
