# M94 · 2026-12-18 · Ladder of six configurations on TEST, per category (post hoc)

**Status: PARTIAL.** Granite: all five steps complete. Qwen: four steps (1→3 combined, 3→4, 3→5, 5→6). Llama: 1→3, 3→5,
5→6 complete; **3→4 pending**: its base detailed-prompt read (amendment 2p, `llamaraw-v4B-r69h` + `-gen2dist`) was still
being written when read (2,506/5,272, 2,476/5,220 and 2,097/2,188 samples per part, 0 score errors; `ladder.json`
`models.llama.run_status`). Re-run the command below when it completes. Olmo skipped (its test analysis has not run).
Written by a Claude subagent for Peter, Fri 2026-12-18 4:20–4:30 AM ET (`TZ=America/New_York date`).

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
| 3→4 detailed prompt | Llama | pending | pending | pending | pending | pending |
| 3→5 training | Granite | +14.6 [+10.1, +19.1] ✱ | +14.6 [+10.0, +19.2] ✱ | +71.2 [+66.2, +76.2] ✱ | −1.2 [−7.2, +4.7] | +13.8 [+7.9, +19.8] ✱ |
| 3→5 training | Qwen | +2.6 [−1.5, +6.7] | +1.2 [−3.0, +5.2] | +56.5 [+51.1, +61.9] ✱ | −2.5 [−8.1, +3.0] | +8.7 [+3.5, +14.1] ✱ |
| 3→5 training | Llama | +4.3 [+0.3, +8.2] ✱ | +4.6 [+0.3, +8.8] ✱ | +73.1 [+68.4, +77.9] ✱ | +2.5 [−3.1, +8.0] | +3.6 [−1.5, +8.5] |
| 5→6 detailed prompt, trained | Granite | −0.1 [−5.3, +5.0] | +0.2 [−4.9, +5.3] | −1.0 [−6.1, +4.2] L | +2.3 [−3.8, +8.3] | +2.1 [−3.3, +7.4] |
| 5→6 detailed prompt, trained | Qwen | +0.7 [−4.5, +5.8] | +0.5 [−4.5, +5.6] | +1.2 [−3.9, +6.4] | +4.9 [−1.0, +10.9] | +0.2 [−5.0, +5.4] |
| 5→6 detailed prompt, trained | Llama | −0.9 [−6.2, +4.3] | −0.1 [−5.2, +5.2] | −0.3 [−5.6, +4.8] | +3.3 [−2.8, +9.5] | −2.8 [−8.6, +2.7] |

Qwen 3→4 depends on the loosened parser (its strict values: −44.1, −43.5, −6.1, −31.1, −40.0). Granite's loosened share
in 3→4 F/D and 5→6 D is tiny (strict F +5.7, D −0.7, 5→6 D −1.0). Rung accuracies: `ladder.md`.

## What would prove this wrong
A different set of replies behind a rung than the declared read used (e.g. a refill after the declared read): the exact
H4/H6/2l/grid reproductions rule that out for every rung except the two amendment-2r baselines, whose accuracies match
the grid (built with the same functions, so not independent). The post-hoc steps share the estimator that reproduced the
declared values exactly in both modes (cells and nocase).
