# M85 · 2026-12-17 · The declared Granite test read: inputs recorded before any estimate

**Status: INPUTS RECORDED (written before the analysis ran; no test estimate, score or correctness field had been read).**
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

(Added after the single run; see below.)

