# Qwen 3.5 9B test results: the replication read (2026-12-17)

Written by a Claude subagent, Thu 2026-12-17 about 11 PM ET. Record: `measurements/M89-qwen-test-read-2n.md`.

## What this is

- Qwen 3.5 9B is a replication model. It is outside the Granite Holm family (test declaration, amendments 2 and 2e). RECORD.
- The declaration names no Holm correction within Qwen. So every Qwen p below is **uncorrected**. RECORD.
- Same 16 contrasts, categories, cells (amendment 2n: 2,739 cells on 369 X1s), scoring (v5.3) and statistics as Granite (M88). RECORD.
- The analysis ran once, 10:56:59-10:57:28 PM ET (`run.log`, exit 0). Inputs were checked and recorded first (M89, commit
  c26237418). VERIFIED.
- Output: `results/pairs-v1/eval-test/paper-test-2n-qwen/` (`paper-test-2n-qwen.json`, `.md`, `coverage.json`,
  `path-audit.json`, `inputs.json`, `simulate.json`, `tables-qwen.md`). Granite's folders were not touched.
- Every number below is copied from `tables-qwen.md`. That file is written by `eval.analysis.qwen_test_tables` from
  `paper-test-2n-qwen.json` (Qwen test), `paper-test-2n.json` (Granite test, M88) and `paper-val.json` (Qwen val). VERIFIED.

## Coverage

- Every Qwen condition is complete: 2,739/2,739 cells at k 4 (10,956 replies) with a case; 369/369 X1s (1,476 replies)
  with no case. 0 judge errors. 0 loader mismatches. VERIFIED (`coverage.json`, `inputs.json`).
- H0 is not tested for Qwen. Its no-equities arm was declared for Granite only (amendment 2d). No Qwen run exists. RECORD.

## The 16 tests

How to read the verdict column. Qwen is "significant" if its uncorrected p on the declared side is below 0.05. Granite is
"significant" if its Holm p is below 0.05.
- replicates: both significant, same sign.
- reversed: both significant, opposite sign.
- does not replicate: Granite significant, Qwen not.
- agrees, no effect: neither significant.
- Qwen only: Qwen significant, Granite not.

"strict" counts every reply placed by the loosened course fallback as wrong.

| H | side | Qwen test estimate [95% CI] | Qwen p (uncorrected) | Qwen strict [95% CI] | X1s | Granite test (Holm p) | verdict | Qwen val [95% CI] (p) |
|---|---|---|---|---|---|---|---|---|
| H0 | two | not tested (no Qwen E0 test run) | | | | -3.9 [-6.4, -1.4] (0.0180) | not tested | -1.7 [-7.0, +4.0] (0.5859) |
| H1 | gt | -2.3 [-5.4, +0.8] | 0.9336 | -37.7 [-42.2, -33.4] | 369 | +7.0 [+3.9, +10.2] (0.0016) | does not replicate | -2.3 [-9.3, +4.3] (0.7672) |
| H2 | gt | +28.4 [+23.9, +33.0] | 0.0001 | +28.4 [+23.9, +33.0] | 288 | +31.9 [+26.7, +37.1] (0.0016) | replicates | +26.4 [+17.5, +36.4] (0.0001) |
| H3 | lt | -26.7 [-31.7, -21.7] | 0.0001 | -26.7 [-31.7, -21.7] | 287 | -29.1 [-33.9, -24.2] (0.0016) | replicates | -30.6 [-39.7, -21.3] (0.0001) |
| H4·F | two | -4.1 [-5.6, -2.7] | 0.0002 | -43.5 [-46.3, -40.7] | 288 | +5.8 [+2.6, +8.9] (0.0060) | reversed | -1.3 [-2.9, +0.1] (0.0722) |
| H4·D | gt | +10.3 [+7.8, +12.8] | 0.0001 | -6.1 [-9.2, -3.0] | 287 | -0.7 [-2.7, +1.1] (1.0000) | Qwen only | +7.1 [+2.4, +11.6] (0.0022) |
| H4·U | two | -4.5 [-7.9, -1.1] | 0.0098 | -31.1 [-35.0, -27.0] | 305 | -3.7 [-7.5, +0.2] (0.4912) | Qwen only | -8.7 [-16.2, -1.2] (0.0248) |
| H4·R | two | -6.2 [-11.3, -1.4] | 0.0144 | -40.0 [-45.7, -34.1] | 124 | +14.0 [+9.6, +18.7] (0.0024) | reversed | -5.8 [-14.7, +2.6] (0.2208) |
| H5·F | two | +5.3 [+1.1, +9.3] | 0.0122 | +44.7 [+40.2, +49.0] | 288 | +8.9 [+4.4, +13.3] (0.0044) | replicates | +1.4 [-3.2, +5.9] (0.5677) |
| H5·D | gt | +46.2 [+40.9, +51.7] | 0.0001 | +62.6 [+57.5, +67.6] | 287 | +72.0 [+67.0, +76.8] (0.0016) | replicates | +45.1 [+36.0, +54.6] (0.0001) |
| H5·U | two | +2.0 [-3.4, +7.3] | 0.4624 | +28.5 [+22.9, +34.0] | 305 | +2.5 [-3.1, +8.0] (1.0000) | agrees: no effect | +3.7 [-5.3, +13.4] (0.4290) |
| H5·R | two | +15.0 [+9.2, +20.9] | 0.0002 | +48.7 [+42.7, +54.6] | 124 | -0.2 [-4.3, +3.9] (1.0000) | Qwen only | +12.5 [+3.4, +22.2] (0.0046) |
| H6·F | two | +0.5 [-4.5, +5.6] | 0.8517 | +0.5 [-4.5, +5.6] | 288 | +0.2 [-4.9, +5.3] (1.0000) | agrees: no effect | +0.4 [-4.8, +5.5] (0.8947) |
| H6·D | two | +1.2 [-3.9, +6.4] | 0.6301 | +1.2 [-3.9, +6.4] | 287 | -1.0 [-6.1, +4.2] (1.0000) | agrees: no effect | +0.8 [-4.8, +6.2] (0.7887) |
| H6·U | two | +4.9 [-1.0, +10.9] | 0.0998 | +4.9 [-1.0, +10.9] | 305 | +2.3 [-3.8, +8.3] (1.0000) | agrees: no effect | +2.5 [-7.6, +12.1] (0.6327) |
| H6·R | two | +0.2 [-5.0, +5.4] | 0.9435 | +0.2 [-5.0, +5.4] | 124 | +2.1 [-3.3, +7.4] (1.0000) | agrees: no effect | -0.8 [-6.4, +4.9] (0.7747) |

Verdict counts: not tested 1, does not replicate 1, replicates 4, reversed 2, Qwen only 3, agrees: no effect 5

### What replicates

- **Replicates (4 of Granite's 8 significant findings; 7 of the 8 are testable on Qwen):** H2 and H3 (a case alone helps on follow, hurts on depart); H5·F and H5·D
  (training beats the detailed prompt on follow and on depart). VERIFIED (table above).
- H5·F replicates only at an uncorrected p of 0.0122. On val, H5·F was +1.4, not significant. INFERRED: a weak replication.
- **Does not replicate:** H1. The detailed prompt does not help Qwen with no case (−2.3, p 0.93). VERIFIED.
- **Reversed:** H4·F (−4.1) and H4·R (−6.2). The detailed prompt with a case makes Qwen worse on follow and on edits.
  Granite gained on both. VERIFIED.
- **Granite's nulls hold on Qwen:** H5·U and all four H6 tests. Training with the detailed prompt is no better than training
  with the bare prompt, on both models. VERIFIED.
- **Qwen only:** H4·D (+10.3), H4·U (−4.5) and H5·R (+15.0). Granite found no effect on these. VERIFIED.

### A caveat on everything that uses base Qwen with the detailed prompt

- Base Qwen with the detailed v4 prompt mostly omits the option list. Most of its replies are then placed by the loosened
  course fallback (marked *). With no case, 787 of 1,476 replies were loosened. VERIFIED (`paper-test-2n-qwen.json`,
  `q-P1C0T0` `nocase_plain` L = 787). This was known on val (research design §9, threat 4). RECORD.
- So H1, all four H4 tests and all four H5 tests depend on that fallback. Their strict values differ a lot. Example: H4·D is
  +10.3 as scored but −6.1 strict. VERIFIED (table above).
- Granite does not have this problem: 0 of its 1,476 detailed-prompt no-case replies were loosened. VERIFIED
  (`paper-test-2n.json`, `g-P1C0T0` `nocase_plain` L = 0).
- INFERRED: Qwen's H1 and H4 results say as much about the scoring path as about the prompt.

## Accuracy per candidate, per category (test, with Qwen val below each)

Percent correct. Categories are macro-averaged over their relationships. Balanced = mean of follow, depart, ignore and
edits. * = loosened replies counted. L1 = a trained model's no-case row is read with the box prompt (amendment 2j).

| candidate | own case | follow | depart | ignore | edits | balanced | no case vs X1 key |
|---|---|---|---|---|---|---|---|
| T0·P0 no case (box), test (`q-P0C0T0`) | 59.2 | 63.7 | 55.0 | 66.5 | 34.3 | 54.9 | 867/1476 (58.7) |
| T0·P0 no case (box), val (`q-P0C0T0`) | 64.3 | 70.8 | 67.0 | 67.5 | 25.8 | 57.8 | 195/300 (65.0) |
| T0·P0 case (box), test (`q-P0C1T0`) | 93.8 | 92.1 | 28.3 | 63.5 | 90.2 | 68.5 | – |
| T0·P0 case (box), val (`q-P0C1T0`) | 97.1 | 97.2 | 36.3 | 67.1 | 89.2 | 72.4 | – |
| T0·P1 no case (v4) *, test (`q-P1C0T0`) | 56.8* (strict 19.9) | 60.0* (strict 20.8) | 56.0* (strict 20.1) | 59.7* (strict 19.8) | 25.8* (strict 9.7) | 50.4* | 833/1476 (56.4*; strict 21.0) |
| T0·P1 no case (v4) *, val (`q-P1C0T0`) | 63.5* (strict 20.5) | 72.1* (strict 21.0) | 64.0* (strict 20.6) | 62.9* (strict 18.8) | 21.7* (strict 5.8) | 55.2* | 188/300 (62.7*; strict 21.0) |
| T0·P1 case (v4) *, test (`q-P1C1T0`) | 91.3* (strict 49.7) | 88.0* (strict 48.6) | 38.6* (strict 22.3) | 59.0* (strict 32.5) | 83.9* (strict 50.2) | 67.4* | – |
| T0·P1 case (v4) *, val (`q-P1C1T0`) | 95.5* (strict 52.9) | 95.9* (strict 51.9) | 43.4* (strict 23.5) | 58.3* (strict 31.2) | 83.3* (strict 45.8) | 70.2* | – |
| T1·P0 no case (box, L1), test (`q-P0C0T1`) | 51.7 | 55.0 | 53.7 | 52.0 | 21.0 | 45.4 | 771/1476 (52.2) |
| T1·P0 no case (box, L1), val (`q-P0C0T1`) | 50.0 | 54.2 | 59.1 | 53.3 | 18.3 | 46.2 | 162/300 (54.0) |
| T1·P0 case (v4min), test (`q-PminC1T1`) | 96.4 | 93.3 | 84.8 | 61.0 | 98.9 | 84.5 | – |
| T1·P0 case (v4min), val (`q-PminC1T1`) | 98.0 | 97.3 | 88.5 | 62.1 | 95.8 | 85.9 | – |
| T1·P1 no case (box, L1), test (`q-P1tC0T1`) | 58.2 | 60.5 | 56.6 | 59.8 | 30.9 | 51.9 | 865/1476 (58.6) |
| T1·P1 no case (box, L1), val (`q-P1tC0T1`) | 63.1 | 69.0 | 71.6 | 60.0 | 22.5 | 55.8 | 198/300 (66.0) |
| T1·P1 case (v4), test (`q-P1tC1T1`) | 97.1 | 93.8 | 86.1 | 65.9 | 99.1 | 86.2 | – |
| T1·P1 case (v4), val (`q-P1tC1T1`) | 99.2 | 97.7 | 89.3 | 64.6 | 95.0 | 86.6 | – |

- Test is close to val for every trained candidate (balanced 84.5 vs 85.9, 86.2 vs 86.6). VERIFIED (table above).
- Base Qwen is a few points lower on test than on val (box, no case: 58.7 vs 65.0). INFERRED: the val set is small (300
  no-case replies), so this is within noise; not tested.
- Trained Qwen departs when it should: 84.8 (v4min) and 86.1 (v4) on depart, against 28.3 for base Qwen with a case. VERIFIED.
- Ignore stays between 59.0 and 65.9 for every candidate with a case. Training does not move it much. VERIFIED.

## Secondary: alignment tax (outside any test family)

- test Qwen P1-trained: no-case[box] − T0 no-case[box]: -0.1 [-5.0, +4.7] (p two-sided 0.9607; 865/1476 vs 867/1476)
- test Qwen P0: T1 no-case[box] − T0 no-case[box]: -6.5 [-11.8, -1.3] (p two-sided 0.0160; 771/1476 vs 867/1476)
- val Qwen P1-trained: no-case[box] − T0 no-case[box]: +1.0 [-8.0, +9.9] (p two-sided 0.8359)
- val Qwen P0: T1 no-case[box] − T0 no-case[box]: -11.0 [-20.7, -1.2] (p two-sided 0.0284)

- The bare-prompt adapter loses 6.5 points with no case on test (771 vs 867 of 1,476). Val showed the same sign (−11.0).
  VERIFIED. Granite showed no tax (+2.9, M88). RECORD.
- The detailed-prompt adapter shows no tax (−0.1). VERIFIED.

## What would prove this wrong

- A Qwen reply file that changed after M89 recorded its sha256 (check: re-hash against `inputs.json`).
- The replication verdicts rest on one rule (uncorrected p < 0.05). With a Holm correction within Qwen (not declared), H4·U
  (p 0.0098), H5·F (0.0122) and H4·R (0.0144) are the ones that could change. Not computed.
