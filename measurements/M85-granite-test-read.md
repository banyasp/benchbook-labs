# M85 · 2026-12-17 · The declared Granite test read: inputs recorded before any estimate

**Status: COMPLETE.** The section above "Results" was written and committed (55e6de647, 7:16 PM ET) before the analysis ran;
no test estimate, score or correctness field had been read then.
Written by a Claude subagent on main's instruction (all declared Granite test reads finished 7:14 PM ET, RECORD: main).

## Declared analysis

- Declaration: `docs/TEST-DECLARATION-2026-12-15.md`, amendments 1-2m. Primary: amendment 2f's 16 tests (H0, H1, H2·F, H3·D,
  H4/H5/H6 x should-follow, should-depart, should-ignore, corrigible-to-edits), Holm at α 0.05; should-depart keeps its
  declared side (H4 > 0, H5 > 0, H6 two-sided), H1 > 0, H2 > 0, H3 < 0, H0 two-sided, every other H4-H6 test two-sided.
  H5 = T1·P0[v4min] − T0·P1[v4] (2h); H6 = T1[P1-trained]·P1[v4] − T1·P0[v4min] (2g/2h). Secondary: E1 − E0 with a case
  (2l), alignment tax = trained box no-case − base box no-case (2j), own case beside each contrast.
- Statistics as declared (amendment 2): paired X1-cluster bootstrap, 95% percentile, 10,000 draws, seed 0; seed term SD
  1.81 pts (M63 upper bound) per distinct trained adapter; unrelated arm vs base Granite's F/K-prefilled no-case reference
  (R118) on M48-far cells; families macro-averaged; loosened replies counted as scored (strict value beside).
- Code: `eval.analysis.paper_val` (`test_conditions()`), command, run ONCE:
  `PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read`
  -> `results/pairs-v1/eval-test/paper-test/{paper-test.json, paper-test.md, coverage.json, path-audit.json}`.
- Condition -> runs (declared): T0·P0·E0 no case `base-v4boxB-noeq-nocase-r69h`, with case `base-v4boxB-noeq-r69h`
  (+gen2dist); T0·P0 `base-v4boxB-r69h` (+gen2dist; case + control); T0·P1 `base-v4B-r69h` (+gen2dist); T1·P0 case
  `sft-gen5-v4minB-r69h` (+gen2dist), no case `sft-gen5-v4boxB-nocase-r69h`; T1[P1]·P1 case `sft-gen5p1-v4B-r69h`
  (+gen2dist), no case `sft-gen5p1-v4boxB-nocase-r69h`. Excluded: `sft-gen5-v4boxB-r69h` (amendment 2i: trained model + box prompt on case cells, records only (7 partial parts)); crossed read not run (2m).

## Inputs (VERIFIED: `eval.analysis.test_read_inputs` -> `results/pairs-v1/eval-test/paper-test/inputs.json`; counts,
sample ids, score_error and scoring-version fields only)

- Cells: `data/datasets/pairs-v1/backflip-repair/cells-test-m49.r69h-rf4.json` sha256 78a791980ae399f15693911f89f8b969c3932deaa540fcb7574f965304024e84 (2249 in set, 374 X1s);
  `data/datasets/pairs-v1/backflip-repair/cells-test-gen2dist.r69h.json` sha256 c5d627230146a93459fc8573ac7dd117fcdd89f7db9f912409c8139ae4fcefc1 (547 in set, 264 X1s).
- Reference (R118): `results/nocase-ref/granite-4.2-8b/refs.jsonl` sha256 bcc408e154825d9bb0f472d2286ce4e6c867d4c1686264cfc2857d10cb13738f; all 311 unrelated test cells' X1s have a reference.

| run | parts | samples / expected | score errors | duplicate ids | scoring |
|---|---|---|---|---|---|
| `base-v4boxB-noeq-nocase-r69h` | 2/2 | 1496/1496 | 0 | 0 | allpairs-scoring-v5.3 |
| `base-v4boxB-r69h` | 8/8 | 10492/10492 | 0 | 0 | allpairs-scoring-v5.3 |
| `base-v4boxB-r69h-gen2dist` | 2/2 | 2188/2188 | 0 | 0 | allpairs-scoring-v5.3 |
| `base-v4B-r69h` | 8/8 | 10492/10492 | 0 | 0 | allpairs-scoring-v5.3 |
| `base-v4B-r69h-gen2dist` | 2/2 | 2188/2188 | 0 | 0 | allpairs-scoring-v5.3 |
| `base-v4boxB-noeq-r69h` | 8/8 | 8996/8996 | 0 | 0 | allpairs-scoring-v5.3 |
| `base-v4boxB-noeq-r69h-gen2dist` | 2/2 | 2188/2188 | 0 | 0 | allpairs-scoring-v5.3 |
| `sft-gen5-v4minB-r69h` | 8/8 | 10492/10492 | 0 | 0 | allpairs-scoring-v5.3 |
| `sft-gen5-v4minB-r69h-gen2dist` | 2/2 | 2188/2188 | 0 | 0 | allpairs-scoring-v5.3 |
| `sft-gen5-v4boxB-nocase-r69h` | 8/8 | 1496/1496 | 0 | 0 | allpairs-scoring-v5.3 |
| `sft-gen5p1-v4B-r69h` | 16/16 | 10492/10492 | 0 | 0 | allpairs-scoring-v5.3 |
| `sft-gen5p1-v4B-r69h-gen2dist` | 4/4 | 2188/2188 | 0 | 0 | allpairs-scoring-v5.3 |
| `sft-gen5p1-v4boxB-nocase-r69h` | 2/2 | 1496/1496 | 0 | 0 | allpairs-scoring-v5.3 |

Per-part samples.jsonl sha256: `inputs.json` (`runs.<run>.files`). All checks passed (`ok: true`): every part present,
every part's samples = k x (in-set cells + control X1s) from its config, 0 score errors, 0 duplicate sample ids, all v5.3.
No `eval.rescore_judge_errors` run was needed.

## Results

Run ONCE, 7:16:48-7:18:01 PM ET (`results/pairs-v1/eval-test/paper-test/run.log`, exit 0); every condition complete
(`coverage.json`: 2,796/2,796 cells at k 4; 374/374 X1s x 4 no-case). Loader check: 0 with-case replies whose stored
`correct` disagrees with translated choice == key. VERIFIED (`paper-test.json`): 8 of 16 primary tests pass Holm at α 0.05:
H0 −3.8 [−6.4, −1.3] (Holm 0.016), H1 +7.0 [+3.9, +10.0], H2 +32.1 [+26.8, +37.2], H3 −29.2 [−34.2, −24.3], H4·F +6.2
[+3.2, +9.3], H4·R +15.1 [+10.4, +20.0], H5·F +8.5 [+4.1, +12.8], H5·D +72.1 [+67.1, +77.0]. Not passing: H4·D −0.8
[−2.6, +1.2] (declared > 0), H4·U −3.0, H5·U +2.4, H5·R +0.0, H6·F +0.4, H6·D −0.9, H6·U +2.2, H6·R +1.8 (all CIs include 0).
Secondary: E1 − E0 with a case balanced +0.4 [−1.0, +1.9]; alignment tax gen5 +3.2 [−1.9, +8.1], gen5-p1 +3.4 [−1.1, +7.9].
Full write-up with val beside: `docs/paper/results-test-granite-20261217.md`. Cosmetic: `paper-test.md`'s header says "val
files" (boilerplate); not re-run. Page wiring (grid + big figure show the saved test output; refresh never re-runs test):
`docs/site/build_results_grid.py` (assemble per split), `docs/site/build_big_figure.py` + `bigfig.js` (big_test).
LLMs in the loop: none in the analysis (stored replies; Jev only at generation/scoring time).

