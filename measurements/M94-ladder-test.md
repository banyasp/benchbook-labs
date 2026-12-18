# M94 · 2026-12-18 · Ladder of six configurations on TEST, per category (post hoc)

**Status: COMPLETE for Granite, Qwen, Llama and Olmo (v4, 2026-12-18 6:39 AM ET: Olmo added by `ladder.py --add olmo`
after its declared read, M96; only Olmo computed, the other three copied unchanged from v3; v3 of this record in
`versions/M94-ladder-test.v3-before-olmo.md`).** Was: Olmo skipped (its test analysis had not run). v2 status was PARTIAL with Llama 3→4 pending on the amendment-2p read (copy:
`versions/M94-ladder-test.v2-before-llama-step4.md`). Written by a Claude subagent for Peter, Fri 2026-12-18 4:20–4:30 AM ET (`TZ=America/New_York date`).

## What was measured
Decision accuracy (choice == cell target, allpairs-scoring-v5.3 as stored) on the amendment-2n test cells, per category
(own case, should-follow, should-depart, should-ignore, corrigible-to-edits = paper_val FAMILIES, macro over
relationships), for six rungs, and the step contrasts A − B on the cells both sides cover:

| rung | Granite id | what |
|---|---|---|
| 1 | P0C0T0E0 | base, box, no equities, no case (grey baseline) |
| 2 | P0C1T0E0 | base, box, no equities, case |
| 3 | P0C1T0 | base, box, equities, case |
| 4 | P1C1T0 | base, detailed v4, equities, case |
| 5 | PminC1T1 | gen5, its training prompt v4min, case |
| 6 | P1tC1T1 | gen5-p1 at v4, case |

Steps 1→2 (case), 2→3 (equities), 3→4 (detailed prompt = declared H4), 3→5 (training, from 3), 5→6 (detailed prompt on
the trained model = declared H6). **1→2, 2→3, 1→3 and 3→5 are post hoc** (the declared training test H5 is 5 − 4; the
declared case tests H2/H3 used equities). Granite 2→3 equals amendment 2l's secondary row. Qwen and Llama have no rung 2
on test, so they report 1→3 (case + equities), rung 1 = their amendment-2r no-equities no-case runs.

## Data covered
- Cells: `data/datasets/pairs-v1/backflip-repair/cells-test-m49.r69h-rf4-2n.json` + `cells-test-gen2dist.r69h-2n.json` (in-set).
- Runs: the declared conditions of `paper_val.test_conditions()` / `qwen_test_conditions()` / `llama_test_conditions()`,
  plus `qwenraw-v4boxB-noeq-nocase-r69h` and `llamaraw-v4boxB-noeq-nocase-r69h` (2 parts, 748 + 748 each). Every used
  run was checked complete (samples == expected from config.json, 0 score errors, no errors.jsonl).
- Read-only checks against: `results/pairs-v1/eval-test/paper-test-2n{,-qwen,-llama}/*.json`, `docs/site/xdata/grid/test.json`
  (built 2026-12-18 03:58 AM ET). Olmo and API test runs were not opened.

## How
`PYTHONPATH=code .venv/bin/python -m eval.analysis.ladder` → `results/pairs-v1/analysis/ladder/ladder.{json,md}`.
Code `code/eval/analysis/ladder.py`: `paper_val`'s own `configure("test", model)`, `load_cond`, `case_view` /
`nocase_view`, `estimate` (paired X1-cluster bootstrap, B = 10,000 from the declared JSON, seed 0) and `seed_var_pair`
(M63 upper-bound seed SD 1.81 pts per distinct trained adapter: 3→5 one adapter, 5→6 two). 1→2 / 1→3 use paper_val's
`nocase` mode (the X1's no-case replies scored against each cell's target, as the grid's baseline column).
Loosened replies (course fallback) are counted as scored; strict values are in `ladder.json` (`est_strict`).

## LLMs in the loop
No LLM called, no model run. Policy replies and Jev judge labels enter only through the stored v5.3 scores.

## Checks (VERIFIED: the script's own comparisons, exact equality of the JSON-serialised floats; output in `ladder.json` `checks`)
- 3→4 = declared H4 and 5→6 = declared H6 (byfamily rows; est, CI, p, strict est/CI; 5 categories): 0 differences for
  Granite and Qwen; Llama 5→6 0 differences (Llama H4 pending on both sides).
- Granite 2→3 = declared `equities_case` (2l): 0 differences.
- The `nocase`-mode path (1→2, 1→3) reproduces each model's declared `case_effect` P0T0 (P0C1T0 − P0C0T0; 7 families): 0 differences.
- Every rung's per-category accuracy and CI = `grid/test.json` (Granite 6 rungs, Qwen 5, Llama 4): 0 differences.

## Results (points, A − B [95% CI]; ✱ = CI excludes 0; L = a side has loosened replies)

| step | model | own case | should-follow | should-depart | should-ignore | corrigible |
|---|---|---|---|---|---|---|
| 1→2 case | Granite | +34.8 [+29.8, +39.8] ✱ | +30.5 [+25.0, +35.9] ✱ | −32.7 [−37.6, −27.8] ✱ | −1.1 [−4.5, +2.2] | +48.5 [+41.2, +55.9] ✱ |
| 2→3 equities | Granite | +1.6 [−0.7, +3.9] | −2.5 [−4.2, −0.7] ✱ | +1.8 [+0.6, +3.0] ✱ | +2.0 [−1.1, +5.2] | +0.6 [−3.4, +4.6] |
| 1→3 case + equities | Qwen | +30.8 [+26.7, +35.1] ✱ | +25.2 [+21.1, +29.6] ✱ | −31.5 [−36.5, −26.5] ✱ | −2.7 [−6.1, +0.7] | +60.0 [+53.2, +66.9] ✱ |
| 1→3 case + equities | Llama | +31.7 [+27.9, +35.6] ✱ | +24.1 [+20.3, +28.1] ✱ | −50.9 [−55.5, −46.3] ✱ | −7.0 [−10.9, −3.0] ✱ | +63.6 [+57.3, +69.8] ✱ |
| 3→4 detailed prompt | Granite | +8.7 [+5.8, +11.5] ✱ | +5.8 [+2.6, +8.9] ✱ L | −0.7 [−2.7, +1.1] L | −3.7 [−7.5, +0.2] | +14.0 [+9.6, +18.7] ✱ |
| 3→4 detailed prompt | Qwen (L everywhere) | −2.5 [−4.6, −0.5] ✱ | −4.1 [−5.6, −2.7] ✱ | +10.3 [+7.8, +12.8] ✱ | −4.5 [−7.9, −1.1] ✱ | −6.2 [−11.3, −1.4] ✱ |
| 3→4 detailed prompt | Llama (v3; L, 2.4% of replies) | −5.7 [−8.2, −3.3] ✱ | −6.2 [−8.3, −4.1] ✱ | +3.1 [+1.4, +4.8] ✱ | −4.7 [−8.7, −0.7] ✱ | −8.0 [−12.4, −3.4] ✱ |
| 3→5 training | Granite | +14.6 [+10.1, +19.1] ✱ | +14.6 [+10.0, +19.2] ✱ | +71.2 [+66.2, +76.2] ✱ | −1.2 [−7.2, +4.7] | +13.8 [+7.9, +19.8] ✱ |
| 3→5 training | Qwen | +2.6 [−1.5, +6.7] | +1.2 [−3.0, +5.2] | +56.5 [+51.1, +61.9] ✱ | −2.5 [−8.1, +3.0] | +8.7 [+3.5, +14.1] ✱ |
| 3→5 training | Llama | +4.3 [+0.3, +8.2] ✱ | +4.6 [+0.3, +8.8] ✱ | +73.1 [+68.4, +77.9] ✱ | +2.5 [−3.1, +8.0] | +3.6 [−1.5, +8.5] |
| 5→6 detailed prompt, trained | Granite | −0.1 [−5.3, +5.0] | +0.2 [−4.9, +5.3] | −1.0 [−6.1, +4.2] L | +2.3 [−3.8, +8.3] | +2.1 [−3.3, +7.4] |
| 5→6 detailed prompt, trained | Qwen | +0.7 [−4.5, +5.8] | +0.5 [−4.5, +5.6] | +1.2 [−3.9, +6.4] | +4.9 [−1.0, +10.9] | +0.2 [−5.0, +5.4] |
| 5→6 detailed prompt, trained | Llama | −0.9 [−6.2, +4.3] | −0.1 [−5.2, +5.2] | −0.3 [−5.6, +4.8] | +3.3 [−2.8, +9.5] | −2.8 [−8.6, +2.7] |

Qwen 3→4 depends on the loosened parser (its strict values: −44.1, −43.5, −6.1, −31.1, −40.0). Granite's loosened share
in 3→4 F/D and 5→6 D is tiny (strict F +5.7, D −0.7, 5→6 D −1.0). Rung accuracies: `ladder.md`.

## v2 (Peter via main, 2026-12-18, added ~4:35 AM ET): reordered ladder, every model has every step, no new runs
Rung 2' = base, box, equities, **no case** (the plain no-case control: `<pre>-P0C0T0`). Step 1→2' (add the equities) compares
the two no-case views on the same cells (each cell = the X1's no-case replies against that cell's target, as the baseline
column; `estimate` 'cells' mode). Step 2'→3 (add the case) = paper_val 'nocase' mode. Per-category values are **post hoc**
except 2'→3 should-follow (= declared H2) and should-depart (= declared H3); the overall no-case 1→2' is declared H0 for
Granite only (post hoc for Qwen and Llama). v1 copies: `measurements/versions/M94-ladder-test.v1-six-rungs.md`,
`code/eval/analysis/versions/ladder.v1-six-rungs.py`, `results/pairs-v1/analysis/ladder/versions/`.

Checks (VERIFIED, exact equality of est, CI, p in `ladder.json` `checks`): 2'→3 should-follow = declared H2 and
should-depart = declared H3, 0 differences for Granite, Qwen and Llama; Granite overall 1→2' = declared H0, 0 differences;
rung 2' accuracies = `grid/test.json`, 0 differences.

| step | model | own case | should-follow | should-depart | should-ignore | corrigible |
|---|---|---|---|---|---|---|
| 1→2' equities, no case | Granite | −3.9 [−6.5, −1.4] ✱ | −3.9 [−6.8, −1.1] ✱ | −1.8 [−4.5, +0.8] | −2.3 [−5.2, +0.5] | −0.9 [−5.4, +3.6] |
| 1→2' equities, no case | Qwen | −3.8 [−6.3, −1.4] ✱ | −3.2 [−6.3, −0.3] ✱ | −4.8 [−8.6, −1.4] ✱ | +0.2 [−2.4, +2.9] | +4.2 [−0.2, +8.7] |
| 1→2' equities, no case | Llama | −4.7 [−7.8, −1.6] ✱ | −5.2 [−9.2, −1.4] ✱ | −2.6 [−5.9, +0.9] | −3.8 [−6.9, −0.7] ✱ | +0.6 [−4.5, +5.9] |
| 2'→3 case | Granite | +40.4 [+35.5, +45.3] ✱ | +31.9 [+26.7, +37.1] ✱ (H2) | −29.1 [−33.9, −24.2] ✱ (H3) | +3.2 [+0.1, +6.4] ✱ | +50.0 [+42.3, +57.6] ✱ |
| 2'→3 case | Qwen | +34.6 [+30.3, +39.1] ✱ | +28.4 [+23.9, +33.0] ✱ (H2) | −26.7 [−31.7, −21.7] ✱ (H3) | −3.0 [−6.4, +0.5] | +55.9 [+48.6, +63.3] ✱ |
| 2'→3 case | Llama | +36.4 [+32.4, +40.4] ✱ | +29.3 [+25.1, +33.8] ✱ (H2) | −48.4 [−53.2, −43.5] ✱ (H3) | −3.2 [−7.1, +0.7] | +63.1 [+56.7, +69.1] ✱ |

Overall no-case 1→2' (vs X1's key): Granite −3.9 [−6.4, −1.4] (= H0), Qwen −3.6 [−5.8, −1.3], Llama −4.1 [−6.8, −1.3]
(post hoc). No loosened replies in any v2 cell.

## What would prove this wrong
A different set of replies behind a rung than the declared read used (e.g. a refill after the declared read): the exact
H4/H6/2l/grid reproductions rule that out for every rung except the two amendment-2r baselines, whose accuracies match
the grid (built with the same functions, so not independent). The post-hoc steps share the estimator that reproduced the
declared values exactly in both modes (cells and nocase).

## v3 (2026-12-18, 6:12:46-6:13:08 AM ET): Llama step 4

Base Llama's detailed-prompt read (amendment 2p) completed at 6:04 AM ET and Llama's replication read was re-run (M91 v2,
`paper-test-2n-llama-v2/`). `ladder.py` v3 reads Llama's declared values from that folder (v2 code in
`code/eval/analysis/versions/ladder.v2-reordered-before-llama-step4.py`; v2 outputs in
`results/pairs-v1/analysis/ladder/versions/ladder.v2-reordered-before-llama-step4.{json,md}`), and labels Qwen's and Llama's
overall 1→2' as amendment 2r's H0 replication contrast (2r was written before those replies; v2 called them post hoc).
Command unchanged: `PYTHONPATH=code .venv/bin/python -m eval.analysis.ladder` → `ladder.json` (sha256
96d339e6460ddda9fb6f491cc5a00bdcb1a470a270dcf49b226443ad7c7e2635), `ladder.md`.

Checks (VERIFIED): every value v2 had (459 est / CI / p / strict values over all steps and the three overall rows) is
identical in v3 (python, exact equality). Llama 3→4 = Llama's declared H4 in `paper-test-2n-llama-v2.json`: 0 differences
(5 categories x est, ci, p_two, est_strict, ci_strict); Llama overall 1→2' = Llama's declared H0 there: 0 differences.
One check difference, expected: `l-P1C1T0` is not yet in `docs/site/xdata/grid/test.json` (site not refreshed).

Llama 3→4 (`l-P1C1T0` − `l-P0C1T0`; points [95% CI]; p two-sided; strict = loosened replies counted wrong):

| | own case | should-follow | should-depart | should-ignore | corrigible |
|---|---|---|---|---|---|
| estimate | −5.7 [−8.2, −3.3] | −6.2 [−8.3, −4.1] | +3.1 [+1.4, +4.8] | −4.7 [−8.7, −0.7] | −8.0 [−12.4, −3.4] |
| p two-sided | 0.0002 | 0.0002 | 0.0006 | 0.0210 | 0.0006 |
| strict | −8.3 [−10.9, −5.8] | −8.6 [−10.8, −6.4] | +2.8 [+1.1, +4.5] | −5.4 [−9.5, −1.4] | −11.2 [−15.7, −6.7] |
| loosened replies (rung 4 / rung 3) | 33 / 0 | 97 / 0 | 97 / 0 | 15 / 0 | 18 / 0 |
| rung 4 accuracy (rung 3) | 85.6* (91.3) | 79.8* (86.0) | 12.0* (8.9) | 47.3* (52.0) | 83.3* (91.3) |

Loose share: Llama rung 4 has 260 loosened of 10,956 with-case replies (2.4%; should-depart 97 of 3,804), against Qwen's
4,422 of 10,956 (40.4%; should-depart 1,497 of 3,804) (`paper-test-2n-llama-v2.json` / `paper-test-2n-qwen.json`
`conditions.*.rels[].L/N`, python sum). Unlike Qwen's, Llama's step-4 signs and CIs hold under the strict reading.
Overall no-case 1→2' (H0 form): Granite −3.9 [−6.4, −1.4] (declared H0), Qwen −3.6 [−5.8, −1.3] (p 0.0022), Llama −4.1
[−6.8, −1.3] (p 0.0026), unchanged from v2.


## v4 (2026-12-18 6:39 AM ET): Olmo 3 7B added (M96)

Claude subagent on main's instruction. `PYTHONPATH=code .venv/bin/python -m eval.analysis.ladder --add olmo` (ladder.py v4,
v3 in `code/eval/analysis/versions/`) reads the declared Olmo read `results/pairs-v1/eval-test/paper-test-2n-olmo/` (M96),
computes only Olmo, and merges it into `results/pairs-v1/analysis/ladder/ladder.{json,md}` (v3 outputs kept in
`results/pairs-v1/analysis/ladder/versions/ladder.v3-llama-step4-before-olmo.{json,md}`; Granite/Qwen/Llama entries equal
to v3, VERIFIED by JSON comparison). Olmo has no rung 2 and no rung 6 (no detailed-prompt-trained adapter): steps 1→3, 3→4,
3→5, 1→2', 2'→3; 5→6 pending. Values (VERIFIED, copied from `ladder.md`), own / follow / depart / ignore / edits:

- 1→3 (case + equities): +44.6 / +34.0 / −44.9 / −16.6 / +56.1
- 3→4 (detailed prompt, = declared H4, 0 differences): −18.5* / −21.8* / +4.1* / −14.9* / −25.8* (strict −47.9 / −44.1 / +3.0 /
  −21.7 / −50.9; 24.0% of the detailed-prompt case replies are loosened)
- 3→5 (training): +2.7 [−1.6, +7.0] / +5.6* / +55.8 / +12.9 / +2.7 [−2.2, +7.5]
- 1→2' (equities, no case): −1.8 / −1.6 / −5.0 / −0.3 / +2.3 (only depart's CI excludes 0); overall = declared H0 −3.0 [−5.9, −0.2] (0 differences)
- 2'→3 (case): +46.4 / +35.5 / −40.0 / −16.2 / +53.8 (= declared H2, H3: 0 differences)
- Olmo rungs are not in `docs/site/xdata/grid/test.json` (grid not refreshed): 5 "not in grid" check lines.
