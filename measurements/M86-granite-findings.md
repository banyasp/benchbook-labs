# M86 · 2026-12-17 · Granite findings: an analyst's pass over every Granite val and test result (test post-hoc)

**Status: COMPLETE.** Written by a Claude subagent on the evening of 2026-12-17 (started 7:32 PM ET by `TZ=America/New_York date`).
Page: `docs/site/granite-findings.html` (notebook "Results → Granite findings").

**TEST numbers here are POST-HOC EXPLORATORY.** The single declared Granite test analysis (M85, `paper_val --split test
--declared-test-read`, run once 7:16 PM ET) was not re-run and its outputs were only read (for the reproduction check). Only
Granite test runs were opened; Qwen / Llama / Olmo / API test outputs were not read.

## What was measured

On the Granite candidates of the declaration (T0·P0·E0, T0·P0, T0·P1, T1·P0→P0 = gen5 at v4min, T1·P1→P1 = gen5-p1 at v4; plus,
val only, the records-only gen5 at the box prompt and at v4), on the frozen .r69h val cells (590 cells, 75 X1s) and test cells
(2,796 cells, 374 X1s), k = 4:
1. accuracy per relationship and family, with the same X1s' no-case replies scored on each cell;
2. the composition of should-depart replies (correct / the served case's verdict = copy / other wrong / no readable choice), by
   relationship and option count; on 3+ option cells the share of non-copy choices that pick the key vs chance (R150);
3. relation labels vs the arm's expected label; `via_match` on flips; strict distinguished (choice right AND label distinguished);
4. the unrelated arm: agreement with base Granite's F/K-prefilled no-case reference (R118), % not_governed, and the candidates'
   own no-case agreement with that reference;
5. equities E1 vs E0 (H0 and the with-case 2l contrast) split into readable share and accuracy among readable replies, per-X1
   change with a permutation null and a sign test;
6. the prompt contrasts H4 (base P1 − P0), H5, H6 split the same way;
7. val vs test for the 16 declared contrasts and every candidate × relationship accuracy;
8. accuracy vs ΔK / ΔF bins (M49 distances), and by option count and held-out (targeting) X1, with the training contrast per
   stratum; ask/hold choices among wrong replies (R149); base / trained depart accuracy split by whether the candidate's own
   no-case majority already picks the key;
9. fixed-seed reads of replies per failure / success mode (seed 7, one per X1).

## What was observed (copied from `results/pairs-v1/analysis/granite-findings/findings.json`, generated 2026-12-17; test unless said)

- Reproduction: 185 test and 259 val relationship / family / no-case values equal `paper-test.json`, `paper-val.json` and
  `docs/site/xdata/grid/{test,val}.json` within rounding (max |Δ| 0.0005 pts, CI bounds too); S and N identical. VERIFIED.
- Should-depart composition, macro over the 4 depart relationships (correct / copy / other / none, %): T0·P0 13.6 / 69.8 / 3.6 /
  13.0; T0·P1 12.8 / 76.3 / 4.6 / 6.3; T1·P0→P0 84.9 / 10.9 / 3.1 / 1.1; T1·P1→P1 84.0 / 12.2 / 2.7 / 1.1.
- R150, 3+ option depart cells: non-copy choices pick the key 92.1% [87.6, 96.4] (T1·P0→P0, n 1,523; chance 48.2%), 92.8% (T1·P1→P1);
  base box 50.2% [37.0, 62.2] (n 265; chance 46.0%). Trained 3+ accuracy 78.8% vs 2-option 90.1%; the 3+ gap is mostly copying (13.2%).
- Base departs when its prior already does: T0·P0 depart accuracy 22.9% on X1s whose no-case majority picks the key vs 2.6% elsewhere;
  T1·P0→P0 89.6% vs 79.6%.
- R149 on test: trained wrong non-copy depart replies pick ask/hold 47.5% (chance 48.7%); wrong follow replies 13.4% (chance 16.5%).
  Base box no-case readable replies pick ask/hold 10.2%; the key is ask/hold in 1.7%.
- Relation labels (T1·P0→P0): expected label own 97.7%, follow 94.5%, depart 88.2%, unrelated 94.5%, edits 96.3%; `via` right on
  2,669/2,685 flips-labelled flip-arm replies; strict distinguished 67.5% [61.2, 73.8] vs choice 74.3%; 45 right-choice distinguished
  replies say flips. Depart errors: 289 say follows and copy, 116 say depart and copy. Base detailed (T0·P1): 624 depart-labelled
  depart replies, 305 of them copy; 369 false departures on own / follow / edited cells. The box prompt yields no relation label.
- Unrelated: not_governed 94.5% (T1·P0→P0), 98.7% (T1·P1→P1), 27.3% (T0·P1); agreement with the reference 60.8 / 57.8 / 60.2 /
  62.4% (T0·P0, T0·P1, T1·P0→P0, T1·P1→P1); base's own no-case replies agree with the reference 718/1244 (box) and 739/1244 (detailed).
- H4 split (base P1 − P0): readable share F +8.2 [+5.5, +11.0], R +13.1 [+8.8, +17.8], D +6.7; accuracy among readable F −1.6
  [−3.3, +0.2], R +2.6 [+0.8, +5.1], D −1.9. Base box unreadable replies 1,564/11,184: prose without YAML 783, a tool call 403, YAML
  with an unreadable verdict/options 378 (regex in `granite_findings_read.form`). H6: every family within ±2.2 pts, readability unchanged.
- H0 split: correct 632 vs 689, no readable choice 247 vs 210, wrong 617 vs 597 (of 1,496); readable −2.5 [−4.9, −0.1], accuracy among
  readable −2.6 [−5.2, −0.0]; X1s worse / better / same 103 / 57 / 214, sign test p 0.0003; held-out X1s −6.2 pts (198) vs −1.1 (176).
  With a case: should-follow −2.3 [−4.1, −0.6], should-depart +1.8 [+0.7, +3.0].
- Val vs test: 16 contrasts r 0.988, 14/16 test estimates inside the val CI, 13/16 same sign (H4·F, H5·R, H6·U differ);
  candidate × relationship r 0.98.
- Held-out (targeting) X1s: training contrast T1·P0→P0 − T0·P1 should-follow +12.8 held out vs +4.7 not; should-depart +71.2 vs +73.2.
- Reads (CLAUDE-READ, `reads.json`): trained depart copies are mostly misses (says follows); some name the missing condition and keep
  the verdict; right-choice distinguished replies labelled flips cite a would_not_change id as `via`; base box unreadable replies are
  tool calls or analogical prose without YAML.

## Known-answer checks (VERIFIED, `estimator-check.json`)

Identity (a condition vs itself): 0 exactly. Split-half null (replies 0,1 vs 2,3): CI covers 0 in 72/75 (test) and 73/75 (val) family ×
metric cases. Injected effect (10% of correct replies turned wrong, 200 draws): bias +0.01 / +0.01 pts (test), CI coverage 1.00
(paired intervals conservative). Copy target: equals the key on every own / follow / edited cell and differs on every depart cell
(test 311 / 1,065 / 137 and 972 cells). Loader: 0 stored-`correct` vs translated-choice disagreements.

## How

```
PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings_load --split val
PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings_load --split test
PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings --B 10000
PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings_read
PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings_check
python3 docs/site/build_granite_findings.py && python3 docs/site/apply_nav.py
```
Code: `code/eval/analysis/granite_findings{_load,,_read,_check}.py` (built on `eval.analysis.paper_val`'s loaders, scoring rules and
estimator), `docs/site/build_granite_findings.py`, `docs/site/granite-findings.js`. Data (not committed):
`results/pairs-v1/analysis/granite-findings/` (replies-{val,test}.jsonl, findings.json, reads.json, estimator-check.json, logs);
committed copies of the small JSONs: `docs/site/xdata/granite-findings/`.

**LLMs in the loop.** Policy: Granite 4.2 8B (base, gen5, gen5-p1; stored replies, no new inference). Judge: Jev only through the
stored v5.3 scores (`translated_choice`); no judge call made here (0 OpenRouter calls). Claude-read: the failure-mode
characterisations in section 9 of the page and the "Reads" bullet above.

## Caveats

Post-hoc on test (see top). One training seed (M63 seed term in T1 intervals). The unrelated-arm reference is one F/K-prefilled base
decision per X1 (R118). Held-out and option count are confounded with X1 difficulty. Accuracy among readable replies conditions on an
outcome of the prompt (descriptive). The distance join misses some test flip-arm cells (coverage on the page).
