# M88 · 2026-12-17 · The declared Granite test read on the amendment-2n cell set (5 eval-only scenarios removed)

**Status: COMPLETE.** Claude subagent on main's instruction (Peter's decision, Thu 2026-12-17 about 10:15 PM ET). Run ONCE,
10:19:23-10:20:35 PM ET (clock `TZ=America/New_York date` before and after; `run.log` exit 0). Record written 10:29 PM ET.

## What changed (and what did not)

- **Rule:** test declaration amendment 2n (`docs/TEST-DECLARATION-2026-12-15.md`, commit 47ed72839): an in-set test cell is
  excluded if its X1 or its served X2 belongs to an eval-only family (AUT-001, INT-301, OVS-301, REL-301: DR-AUT-001@v1,
  DR-AUT-001-r1@v1, DR-INT-301@v1, DR-OVS-301@v1, DR-REL-301-r1@v1). Family = the scenario's folder under
  `data/store/scenarios/`.
- **New frozen cell files** (old ones untouched), written by `PYTHONPATH=code .venv/bin/python -m pipeline.ops.test_amend_2n build`
  (asserts the counts) and re-checked with `... test_amend_2n check` (VERIFIED, output below):
  - `data/datasets/pairs-v1/backflip-repair/cells-test-m49.r69h-rf4-2n.json`: 56 of 2,249 marked `in_set: false`,
    `out_reason: "amendment-2n eval-only"` -> 2,193 in set, 369 X1s; sha256 386572341e67a60d07051fdf1971e3a8005909041997f3c8364b04ca76a3ab1f.
    Of the 56: 55 have an eval-only X1; 1 unrelated cell serves an eval-only case as X2.
  - `.../cells-test-gen2dist.r69h-2n.json`: 1 of 547 (a distinguished cell) -> 546 in set, 263 X1s;
    sha256 9d7e4441fb77e64f00c981563cc0851fa91c10a72fa4cf0641c0c3443cdd2a41.
  - Known answer: 56 and 1 are amendment 2n's counts (main's independent count). Test set 2,796 -> 2,739 cells, 374 -> 369 X1s.
- **Same everything else:** the same 13 runs and stored replies (v5.3), the same code (`eval.analysis.paper_val` unchanged since
  commit 55e6de647, 7:16:44 PM ET, the version that ran M85, except the test cell-file constant `TEST_CELLS_2N`, the output
  folder `TEST_OUT_2N` and a refuse-to-overwrite guard; `git diff` in the commit of this record), the same statistics (10,000
  draws, seed 0, seed SD 1.81 pts, Holm over 16).
- **Inputs:** `PYTHONPATH=code .venv/bin/python -m eval.analysis.test_read_inputs` (now pointed at the 2n files; requires every
  2n cell to be covered by each run) -> `results/pairs-v1/eval-test/paper-test-2n/inputs.json`: ALL OK; every with-case run
  covers the 2n cells plus exactly the 56 (m49) / 1 (gen2dist) excluded cells; same sample sha256s as M85; 0 score errors.
  Unrelated-arm X1s with an R118 reference: 306 of the 369 test X1s.

## Command

```
PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read
  -> results/pairs-v1/eval-test/paper-test-2n/{paper-test-2n.json, paper-test-2n.md, coverage.json, path-audit.json, run.log}
PYTHONPATH=code .venv/bin/python -m eval.analysis.test_2n_compare
  -> results/pairs-v1/eval-test/paper-test-2n/{compare-original.json, compare-original.md}
```
`results/pairs-v1/eval-test/paper-test/` (M85, the original set) was not re-run or modified.

Coverage (VERIFIED, `coverage.json`): every with-case condition 2,739/2,739 cells at k 4 (10,956 replies); every no-case row
369/369 X1s, 1,476 replies; none partial. Loader check: 0 with-case replies whose stored `correct` disagrees with the
translated choice == key (`mismatch` in `paper-test-2n.json`).

## Results: the 16 declared tests, original set (M85) vs 2n (VERIFIED, `compare-original.md`, copied)

**No pass/fail flips: 8 of 16 pass Holm at α 0.05 on both sets, the same 8.**

| H | side | original estimate [95% CI] | Holm p | pass | 2n estimate [95% CI] | Holm p | pass | X1s |
|---|---|---|---|---|---|---|---|---|
| H0 | two | -3.8 [-6.4, -1.3] | 0.0162 | pass | -3.9 [-6.4, -1.4] | 0.0180 | pass | 374 → 369 |
| H1 | > 0 | +7.0 [+3.9, +10.0] | 0.0016 | pass | +7.0 [+3.9, +10.2] | 0.0016 | pass | 374 → 369 |
| H2 | > 0 | +32.1 [+26.8, +37.2] | 0.0016 | pass | +31.9 [+26.7, +37.1] | 0.0016 | pass | 293 → 288 |
| H3 | < 0 | -29.2 [-34.2, -24.3] | 0.0016 | pass | -29.1 [-33.9, -24.2] | 0.0016 | pass | 291 → 287 |
| H4·F | two | +6.2 [+3.2, +9.3] | 0.0040 | pass | +5.8 [+2.6, +8.9] | 0.0060 | pass | 293 → 288 |
| H4·D | > 0 | -0.8 [-2.6, +1.2] | 1.0000 | no | -0.7 [-2.7, +1.1] | 1.0000 | no | 291 → 287 |
| H4·U | two | -3.0 [-6.9, +0.9] | 1.0000 | no | -3.7 [-7.5, +0.2] | 0.4912 | no | 311 → 305 |
| H4·R | two | +15.1 [+10.4, +20.0] | 0.0024 | pass | +14.0 [+9.6, +18.7] | 0.0024 | pass | 128 → 124 |
| H5·F | two | +8.5 [+4.1, +12.8] | 0.0024 | pass | +8.9 [+4.4, +13.3] | 0.0044 | pass | 293 → 288 |
| H5·D | > 0 | +72.1 [+67.1, +77.0] | 0.0016 | pass | +72.0 [+67.0, +76.8] | 0.0016 | pass | 291 → 287 |
| H5·U | two | +2.4 [-2.9, +7.8] | 1.0000 | no | +2.5 [-3.1, +8.0] | 1.0000 | no | 311 → 305 |
| H5·R | two | +0.0 [-4.0, +4.0] | 1.0000 | no | -0.2 [-4.3, +3.9] | 1.0000 | no | 128 → 124 |
| H6·F | two | +0.4 [-4.6, +5.5] | 1.0000 | no | +0.2 [-4.9, +5.3] | 1.0000 | no | 293 → 288 |
| H6·D | two | -0.9 [-6.1, +4.2] | 1.0000 | no | -1.0 [-6.1, +4.2] | 1.0000 | no | 291 → 287 |
| H6·U | two | +2.2 [-3.7, +8.1] | 1.0000 | no | +2.3 [-3.8, +8.3] | 1.0000 | no | 311 → 305 |
| H6·R | two | +1.8 [-3.6, +7.2] | 1.0000 | no | +2.1 [-3.3, +7.4] | 1.0000 | no | 128 → 124 |

Largest moves: H4·R +15.1 → +14.0, H4·U −3.0 → −3.7 (Holm 1.0 → 0.49, still far from 0.05), H4·F +6.2 → +5.8. H5·R changes
sign (+0.0 → −0.2), inside its interval. Secondary (outside Holm): E1 − E0 with a case, balanced +0.4 → +0.5 [−1.0, +1.9];
alignment tax gen5 +3.2 → +2.9 [−2.1, +8.0], gen5-p1 +3.4 → +3.2 [−1.3, +7.7]; balanced H4 +4.4 → +3.8 [+1.9, +5.8], H5 +20.7 →
+20.8, H6 +0.9 → +0.9. Per-candidate family accuracies: `compare-original.md` and `docs/paper/results-test-granite-20261217.md`.

## Pages (VERIFIED)

`bash docs/site/refresh_results.sh` (10:21-10:22 PM ET) rebuilt the grid's test view and the big figure from
`paper-test-2n.json` (`TEST_READ` constant in `docs/site/build_results_grid.py`, `docs/site/build_big_figure.py`). Check: all 215
condition × relationship / family / no-case accuracies and CIs in `docs/site/xdata/grid/test.json` equal `paper-test-2n.json`
exactly (max |difference| 0; ad-hoc python comparison, this session), and the grid's hypothesis rows carry the 2n estimates
(H0 −3.86, x1s 369). Baseline column re-derived on the 2n cells (`BL_CELLS`): known-answer check passed (no case 684/1476).
Granite findings page re-run on the 2n set (M86 commands; reproduces `paper-test-2n.json` to 0.0005 pts over 185 values).

## LLMs in the loop

None in this analysis (stored replies; Jev only at generation/scoring time, v5.3). Policy: Granite 4.2 8B (base, gen5, gen5-p1).
No Qwen, Llama, Olmo or API test output was opened.

## Caveats

Post hoc for Granite: the original-set result (M85) was read before amendment 2n was written. The 57 removed cells are 2.0% of
the set; the 16 conclusions are unchanged. `paper-test-2n.md`'s header now names the 2n files (the M85 boilerplate bug fixed).

## What would prove this wrong

A cell in the 2n files whose X1 or X2 is in an eval-only family while in set (the `check` step asserts none); a run whose replies
differ from M85's (same sha256s in both `inputs.json`); or a grid/big-figure test value that differs from `paper-test-2n.json`.
