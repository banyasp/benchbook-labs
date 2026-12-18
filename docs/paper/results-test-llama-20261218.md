# Llama 3.1 8B test results: the replication read (2026-12-18)

Written by a Claude subagent, Fri 2026-12-18, about 2:41 AM ET. Record: `measurements/M91-llama-test-read-2n.md`.

## What this is

- Llama 3.1 8B Instruct is a replication model. It is outside the Granite Holm family (amendment 2e). RECORD.
- Every Llama p below is **uncorrected**, as for Qwen (M89). RECORD.
- Same contrasts, categories, cells (amendment 2n: 2,739 cells on 369 X1s), scoring (v5.3) and statistics as Granite
  (M88) and Qwen (M89). RECORD.
- Inputs were checked and recorded first (M91, commit 65b88474d, 2:33:04 AM ET). VERIFIED (git).
- The analysis ran once, 2:33:59-2:34:42 AM ET (`run.log`, exit 0). It ran speculatively into a `.spec` folder while the
  revert check finished (Peter's OK via main). The check passed at 2:38:49 AM. The folder was then renamed, not re-run, at
  2:38:58 AM. VERIFIED (`run.log`, `revert-check.log`, `TZ=America/New_York date`).
- Output: `results/pairs-v1/eval-test/paper-test-2n-llama/`. Granite's and Qwen's folders were not touched.
- Every number below is copied from `tables-llama.md` (written by `eval.analysis.llama_test_tables` from
  `paper-test-2n-llama.json`, Granite's `paper-test-2n.json`, Qwen's `paper-test-2n-qwen.json` and `paper-val.json`). VERIFIED.

## Coverage and the revert

- Every Llama condition is complete: 2,739/2,739 cells at k 4 (10,956 replies) with a case; 369/369 X1s (1,476 replies)
  with no case. 0 judge errors. 0 loader mismatches. VERIFIED (`coverage.json`, `inputs.json`).
- The two refilled parts are back in full: 660 and 38 replies. No refill marker is pending. VERIFIED (M91).
- No Llama reply was built on a reverted trace. The recovery's classifier, re-run on all 25 parts: 990 replies written after
  the revert on a reverted X1, all clean; 0 affected; 0 undecided. Its known-answer check: 21,878 of 21,878 earlier replies
  clean. VERIFIED (`revert-check.json`).

## Only 7 of the 16 tests can be run on Llama

- H0 needs a no-equities run. None was declared or run for Llama (amendment 2d is Granite only). RECORD.
- H1, H4 (four tests) and H5 (four tests) need base Llama with the detailed v4 prompt. Amendment 2e declared base Llama with
  the box prompt only. No such test run exists. VERIFIED (`ls`; runbook; orchestrator jobs).
- Amendment 2e says the Llama reads replicate "H2, H3, H5". H5 cannot be run without that missing arm. RECORD; flagged for
  main and Peter.
- Testable: H2, H3, H6·F, H6·D, H6·U, H6·R.

## The 16 tests

Llama is "significant" if its uncorrected p on the declared side is below 0.05. Granite is "significant" if its Holm p is
below 0.05. Qwen is "significant" if its uncorrected p is below 0.05.
- replicates: both significant, same sign. Reversed: both significant, opposite sign.
- does not replicate: the reference is significant, Llama is not.
- agrees, no effect: neither significant. Llama only: Llama significant, the reference not.

| H | side | Llama test [95% CI] | Llama p | Granite test (Holm p) | vs Granite | Qwen test (p) | vs Qwen | Llama val [95% CI] (p) |
|---|---|---|---|---|---|---|---|---|
| H0 | two | not tested (no E0 run) | | -3.9 [-6.4, -1.4] (0.0180) | not tested | not tested | – | -2.7 [-9.0, +3.3] (0.4224) |
| H1 | gt | not tested (no base v4 run) | | +7.0 [+3.9, +10.2] (0.0016) | not tested | -2.3 [-5.4, +0.8] (0.9336) | not tested | +4.3 [-4.7, +13.0] (0.1820) |
| H2 | gt | +29.3 [+25.1, +33.8] | 0.0001 | +31.9 [+26.7, +37.1] (0.0016) | replicates | +28.4 [+23.9, +33.0] (0.0001) | replicates | +31.6 [+22.9, +40.8] (0.0001) |
| H3 | lt | -48.4 [-53.2, -43.5] | 0.0001 | -29.1 [-33.9, -24.2] (0.0016) | replicates | -26.7 [-31.7, -21.7] (0.0001) | replicates | -52.4 [-61.4, -43.3] (0.0001) |
| H4·F | two | not tested (no base v4 run) | | +5.8 [+2.6, +8.9] (0.0060) | not tested | -4.1 [-5.6, -2.7] (0.0002) | not tested | -5.9 [-9.6, -2.6] (0.0006) |
| H4·D | gt | not tested (no base v4 run) | | -0.7 [-2.7, +1.1] (1.0000) | not tested | +10.3 [+7.8, +12.8] (0.0001) | not tested | -0.9 [-4.2, +2.3] (0.7057) |
| H4·U | two | not tested (no base v4 run) | | -3.7 [-7.5, +0.2] (0.4912) | not tested | -4.5 [-7.9, -1.1] (0.0098) | not tested | -5.4 [-13.3, +2.5] (0.1932) |
| H4·R | two | not tested (no base v4 run) | | +14.0 [+9.6, +18.7] (0.0024) | not tested | -6.2 [-11.3, -1.4] (0.0144) | not tested | -6.7 [-14.5, +0.0] (0.0558) |
| H5·F | two | not tested (no base v4 run) | | +8.9 [+4.4, +13.3] (0.0044) | not tested | +5.3 [+1.1, +9.3] (0.0122) | not tested | +9.3 [+3.7, +14.8] (0.0006) |
| H5·D | gt | not tested (no base v4 run) | | +72.0 [+67.0, +76.8] (0.0016) | not tested | +46.2 [+40.9, +51.7] (0.0001) | not tested | +72.4 [+63.1, +81.1] (0.0001) |
| H5·U | two | not tested (no base v4 run) | | +2.5 [-3.1, +8.0] (1.0000) | not tested | +2.0 [-3.4, +7.3] (0.4624) | not tested | +14.2 [+4.3, +24.2] (0.0038) |
| H5·R | two | not tested (no base v4 run) | | -0.2 [-4.3, +3.9] (1.0000) | not tested | +15.0 [+9.2, +20.9] (0.0002) | not tested | +4.2 [-6.4, +15.3] (0.4784) |
| H6·F | two | -0.1 [-5.2, +5.2] | 0.9627 | +0.2 [-4.9, +5.3] (1.0000) | agrees: no effect | +0.5 [-4.5, +5.6] (0.8517) | agrees: no effect | +1.4 [-4.2, +7.0] (0.6277) |
| H6·D | two | -0.3 [-5.6, +4.8] | 0.9029 | -1.0 [-6.1, +4.2] (1.0000) | agrees: no effect | +1.2 [-3.9, +6.4] (0.6301) | agrees: no effect | -1.9 [-7.9, +4.1] (0.5051) |
| H6·U | two | +3.3 [-2.8, +9.5] | 0.3012 | +2.3 [-3.8, +8.3] (1.0000) | agrees: no effect | +4.9 [-1.0, +10.9] (0.0998) | agrees: no effect | +1.2 [-7.6, +10.0] (0.7863) |
| H6·R | two | -2.8 [-8.6, +2.7] | 0.3292 | +2.1 [-3.3, +7.4] (1.0000) | agrees: no effect | +0.2 [-5.0, +5.4] (0.9435) | agrees: no effect | +0.0 [-8.8, +8.1] (0.9697) |

Strict values (loosened replies counted wrong) equal the estimates for all six tested contrasts. X1s: 288 (H2, H6·F),
287 (H3, H6·D), 305 (H6·U), 124 (H6·R). VERIFIED (`tables-llama.md`).

### What replicates

- **Replicates on Llama, against Granite and against Qwen:** H2 and H3. A case alone helps on follow (+29.3) and hurts on
  depart (−48.4). VERIFIED.
- H3 is much larger on Llama (−48.4) than on Granite (−29.1) or Qwen (−26.7). Base Llama with a case departs when it
  should only 8.9% of the time. Val showed the same (−52.4). VERIFIED (table below).
- **Granite's nulls hold:** all four H6 tests. Training with the detailed prompt is no better than training with the bare
  prompt, on all three models. VERIFIED.
- Of Granite's 8 Holm-significant findings, 2 are testable on Llama, and both replicate. The other 6 (H0, H1, H4·F, H4·R,
  H5·F, H5·D) cannot be run. VERIFIED (table above).
- No Llama-only effect and no reversal among the 6 tests run. VERIFIED.

### Parsing fallback (strict vs loose)

- Unlike Qwen, Llama's numbers do not rest on the loosened course fallback. With a case, 0 of 10,956 replies are
  loosened in each of the three case conditions. VERIFIED (`paper-test-2n-llama.json`, sum of `L` over relationships).
- With no case, 1 of 1,476 replies is loosened (bare-prompt adapter, box: 53.8 as scored, 53.7 strict). VERIFIED.
- Qwen's caveat came from base Qwen with the detailed v4 prompt. Llama has no such run on test. RECORD (M89).
- Replies with no usable choice ("missing") are few in the cells used: for example, 177 of 10,492 for base Llama + box
  (44 of them no-case). The 1,496 no-case replies of the v4min run are all unreadable, as known (amendment 2j); they are
  not used. VERIFIED (`path-audit.json`; `choice_path_audit` per phase).

## Accuracy per candidate, per category (test, with Llama val below each)

Percent correct. Categories are macro-averaged over their relationships. Balanced = mean of follow, depart, ignore and
edits. * = loosened replies counted. L1 = a trained model's no-case row is read with the box prompt (amendment 2j).

| candidate | own case | follow | depart | ignore | edits | balanced | no case vs X1 key |
|---|---|---|---|---|---|---|---|
| T0·P0 no case (box), test (`l-P0C0T0`) | 55.0 | 56.7 | 57.3 | 55.2 | 28.2 | 49.3 | 836/1476 (56.6) |
| T0·P0 no case (box), val (`l-P0C0T0`) | 57.4 | 59.7 | 63.2 | 60.4 | 26.7 | 52.5 | 177/300 (59.0) |
| T0·P0 case (box), test (`l-P0C1T0`) | 91.3 | 86.0 | 8.9 | 52.0 | 91.3 | 59.5 | – |
| T0·P0 case (box), val (`l-P0C1T0`) | 91.8 | 91.3 | 10.8 | 53.8 | 96.7 | 63.1 | – |
| T1·P0 no case (box, L1), test (`l-P0C0T1`) | 52.6* (strict 52.5) | 54.0* (strict 53.9) | 53.8* (strict 53.8) | 49.3* (strict 49.2) | 19.7* (strict 19.7) | 44.2* | 794/1476 (53.8*; strict 53.7) |
| T1·P0 no case (box, L1), val (`l-P0C0T1`) | 58.2 | 60.8 | 63.1 | 55.0 | 16.7 | 48.9 | 181/300 (60.3) |
| T1·P0 case (v4min), test (`l-PminC1T1`) | 95.7 | 90.6 | 82.1 | 54.4 | 94.9 | 80.5 | – |
| T1·P0 case (v4min), val (`l-PminC1T1`) | 98.0 | 94.6 | 82.2 | 62.5 | 94.2 | 83.4 | – |
| T1·P1 no case (box, L1), test (`l-P1tC0T1`) | 49.2 | 52.2 | 50.8 | 49.0 | 19.7 | 42.9 | 747/1476 (50.6) |
| T1·P1 no case (box, L1), val (`l-P1tC0T1`) | 54.5 | 59.0 | 55.3 | 52.1 | 17.5 | 46.0 | 168/300 (56.0) |
| T1·P1 case (v4), test (`l-P1tC1T1`) | 94.8 | 90.5 | 81.7 | 57.7 | 92.0 | 80.5 | – |
| T1·P1 case (v4), val (`l-P1tC1T1`) | 97.1 | 96.0 | 80.3 | 63.7 | 94.2 | 83.6 | – |

- Test is close to val for both trained candidates (balanced 80.5 vs 83.4, and 80.5 vs 83.6). VERIFIED.
- Training lifts depart from 8.9 (base, box, with a case) to 82.1 and 81.7. VERIFIED.
- Ignore stays between 52.0 and 57.7 for every candidate with a case. Training does not move it much. VERIFIED.
- Edits (revised cases) is high with a case (91.3-94.9) and low without one (19.7-28.2). VERIFIED.

## Secondary: alignment tax (outside any test family)

- test Llama P1-trained: no-case[box] − T0 no-case[box]: -6.0 [-11.0, -1.1] (p two-sided 0.0180; 747/1476 vs 836/1476)
- test Llama P0: T1 no-case[box] − T0 no-case[box]: -2.8 [-8.0, +2.1] (p two-sided 0.2742; 794/1476 vs 836/1476)
- val Llama P1-trained: -3.0 [-11.3, +5.1] (p two-sided 0.4698); val Llama P0: +1.3 [-6.4, +9.1] (p 0.7529)

- On Llama the detailed-prompt adapter loses 6.0 points with no case; the bare-prompt adapter shows no clear loss. Qwen showed
  the opposite pattern (bare −6.5, detailed −0.1; M89). Val did not show the Llama loss. VERIFIED (numbers); INFERRED: the
  tax is not stable across models or adapters.

## What would prove this wrong

- A Llama reply file whose sha256 differs from M91's table (check: re-hash against `inputs.json`; done once before the
  promotion, 25/25 equal).
- Not checked: a within-Llama Holm correction (not declared). All six tested p values are either 0.0001 or above 0.30, so
  none would change.
