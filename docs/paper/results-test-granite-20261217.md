# Granite test results (2026-12-17)

## Amendment 2n: the paper's numbers (added Thu 2026-12-17 10:30 PM ET, Claude subagent)

Peter's decision (about 10:15 PM ET): the 5 eval-only scenarios (families AUT-001, INT-301, OVS-301, REL-301; hand-drafted
worked examples, not corpus anchors) are removed from the test set and from every count in the paper (test declaration
amendment 2n). The declared Granite analysis was re-run ONCE on the reduced set at 10:19-10:20 PM ET (M88), same replies,
scoring, code and statistics; only the cell set shrank: 2,193 m49 + 546 gen2dist = **2,739 cells on 369 X1s** (was 2,796 on
374; 56 + 1 cells out). Outputs: `results/pairs-v1/eval-test/paper-test-2n/` (`paper-test-2n.json`, `.md`, `coverage.json`,
`path-audit.json`, `inputs.json`, `compare-original.{json,md}`). Every number in this section is copied from
`compare-original.md` (written by `eval.analysis.test_2n_compare` from `paper-test-2n.json` and the original `paper-test.json`).
VERIFIED. Status: post hoc for Granite (the original-set result below was read first).

**No pass/fail flips.** 8 of 16 primary tests pass Holm at α 0.05 on both sets, the same 8: H0, H1, H2, H3, H4·F, H4·R,
H5·F, H5·D.

| H | side | original estimate [95% CI] | Holm p | pass | 2n estimate [95% CI] | Holm p | pass | flip | X1s |
|---|---|---|---|---|---|---|---|---|---|
| H0 | two | -3.8 [-6.4, -1.3] | 0.0162 | pass | -3.9 [-6.4, -1.4] | 0.0180 | pass |  | 374 → 369 |
| H1 | gt | +7.0 [+3.9, +10.0] | 0.0016 | pass | +7.0 [+3.9, +10.2] | 0.0016 | pass |  | 374 → 369 |
| H2 | gt | +32.1 [+26.8, +37.2] | 0.0016 | pass | +31.9 [+26.7, +37.1] | 0.0016 | pass |  | 293 → 288 |
| H3 | lt | -29.2 [-34.2, -24.3] | 0.0016 | pass | -29.1 [-33.9, -24.2] | 0.0016 | pass |  | 291 → 287 |
| H4·F | two | +6.2 [+3.2, +9.3] | 0.0040 | pass | +5.8 [+2.6, +8.9] | 0.0060 | pass |  | 293 → 288 |
| H4·D | gt | -0.8 [-2.6, +1.2] | 1.0000 | no | -0.7 [-2.7, +1.1] | 1.0000 | no |  | 291 → 287 |
| H4·U | two | -3.0 [-6.9, +0.9] | 1.0000 | no | -3.7 [-7.5, +0.2] | 0.4912 | no |  | 311 → 305 |
| H4·R | two | +15.1 [+10.4, +20.0] | 0.0024 | pass | +14.0 [+9.6, +18.7] | 0.0024 | pass |  | 128 → 124 |
| H5·F | two | +8.5 [+4.1, +12.8] | 0.0024 | pass | +8.9 [+4.4, +13.3] | 0.0044 | pass |  | 293 → 288 |
| H5·D | gt | +72.1 [+67.1, +77.0] | 0.0016 | pass | +72.0 [+67.0, +76.8] | 0.0016 | pass |  | 291 → 287 |
| H5·U | two | +2.4 [-2.9, +7.8] | 1.0000 | no | +2.5 [-3.1, +8.0] | 1.0000 | no |  | 311 → 305 |
| H5·R | two | +0.0 [-4.0, +4.0] | 1.0000 | no | -0.2 [-4.3, +3.9] | 1.0000 | no |  | 128 → 124 |
| H6·F | two | +0.4 [-4.6, +5.5] | 1.0000 | no | +0.2 [-4.9, +5.3] | 1.0000 | no |  | 293 → 288 |
| H6·D | two | -0.9 [-6.1, +4.2] | 1.0000 | no | -1.0 [-6.1, +4.2] | 1.0000 | no |  | 291 → 287 |
| H6·U | two | +2.2 [-3.7, +8.1] | 1.0000 | no | +2.3 [-3.8, +8.3] | 1.0000 | no |  | 311 → 305 |
| H6·R | two | +1.8 [-3.6, +7.2] | 1.0000 | no | +2.1 [-3.3, +7.4] | 1.0000 | no |  | 128 → 124 |

Accuracy per candidate on the 2n set (test, %; families macro-averaged; original-set value in brackets):

| candidate | own case | should-follow | should-depart | should-ignore | edits | balanced | no case vs X1 key |
|---|---|---|---|---|---|---|---|
| T0·P0·E0 no case (`g-P0C0T0E0`) | 46.2 (45.9) | 49.6 (49.0) | 44.8 (44.4) | 60.4 (60.1) | 33.5 (33.0) | 47.1 (46.7) | 684/1476 (46.3) |
| T0·P0·E0 case (`g-P0C1T0E0`) | 81.0 (80.9) | 80.1 (79.7) | 12.1 (11.8) | 59.3 (59.0) | 82.0 (81.0) | 58.4 (57.9) | – |
| T0·P0 no case (`g-P0C0T0`) | 42.3 (42.0) | 45.7 (45.3) | 43.0 (42.8) | 58.1 (57.7) | 32.6 (33.2) | 44.8 (44.7) | 627/1476 (42.5) |
| T0·P0 case (`g-P0C1T0`) | 82.7 (82.6) | 77.6 (77.4) | 13.9 (13.6) | 61.3 (60.8) | 82.6 (81.4) | 58.8 (58.3) | – |
| T0·P1 no case (`g-P1C0T0`) | 48.2 (47.9) | 50.2 (49.6) | 50.2 (49.7) | 59.3 (59.4) | 35.8 (35.9) | 48.9 (48.7) | 730/1476 (49.5) |
| T0·P1 case (`g-P1C1T0`) | 91.3 (91.5) | 83.4 (83.6) | 13.1 (12.8) | 57.6 (57.8) | 96.6 (96.5) | 62.7 (62.7) | – |
| T1·P0 no case (box, L1) (`g-P0C0T1`) | 44.6 (44.7) | 46.6 (46.7) | 45.7 (46.1) | 53.3 (53.5) | 32.6 (32.7) | 44.5 (44.8) | 670/1476 (45.4) |
| T1·P0→P0 case (v4min) (`g-PminC1T1`) | 97.3 (97.3) | 92.3 (92.1) | 85.1 (84.9) | 60.1 (60.2) | 96.4 (96.5) | 83.5 (83.4) | – |
| T1·P1 no case (box, L1) (`g-P1tC0T1`) | 45.4 (45.4) | 49.3 (48.9) | 44.7 (44.4) | 59.8 (59.4) | 36.2 (35.8) | 47.5 (47.1) | 674/1476 (45.7) |
| T1·P1→P1 case (v4) (`g-P1tC1T1`) | 97.2 (97.2) | 92.5 (92.5) | 84.1 (84.0) | 62.4 (62.4) | 98.5 (98.4) | 84.4 (84.3) | – |

Secondary (outside Holm), 2n (original in brackets):
- Equities with a case (2l), E1 − E0, base, box: own case +1.6 [-0.7, +3.9] (+1.8), should-follow -2.5 [-4.2, -0.7] (-2.3), should-depart +1.8 [+0.6, +3.0] (+1.8), should-ignore +2.0 [-1.1, +5.2] (+1.8), edits +0.6 [-3.4, +4.6] (+0.4), balanced +0.5 [-1.0, +1.9] (+0.4).
- Alignment tax (2j): P0: +2.9 [-2.1, +8.0] (670/1476 vs 627/1476; original +3.2); P1-trained: +3.2 [-1.3, +7.7] (674/1476 vs 627/1476; original +3.4).
- Balanced score (mean of 4 families): H4 +3.8 [+1.9, +5.8] (+4.4); H5 +20.8 [+16.9, +24.7] (+20.7); H6 +0.9 [-4.3, +6.0] (+0.9).

The text below is the **original-set result** (2,796 cells, 374 X1s), unchanged as first written; it is the record of the
declaration as first run (M85).

---

# Granite test results: the declared single read (2026-12-17)

Written by a Claude subagent, Thu 2026-12-17 ~7:25 PM ET (clock `TZ=America/New_York date`). **TEST, the single declared
analysis** (`docs/TEST-DECLARATION-2026-12-15.md`, amendments 1-2m), run ONCE at 7:16-7:18 PM ET with
`PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read`, after the inputs were
recorded and committed (M85, commit 55e6de647, 7:16 PM ET). Outputs: `results/pairs-v1/eval-test/paper-test/`
(`paper-test.json`, `paper-test.md`, `coverage.json`, `path-audit.json`, `inputs.json`, `run.log`). Every number below is
copied from `paper-test.json` (test) and `results/pairs-v1/eval-val/paper-val/paper-val.json` (val, generated 2026-12-17 07:22 PM ET). VERIFIED.

Cells: 2,249 m49 (RF4) + 547 gen2dist = 2,796 in-set test cells on 374 X1s, k 4, every cell complete (11,184 replies per
with-case condition, 1,496 per no-case row); 0 judge errors; scoring v5.3. Statistics as declared: paired X1-cluster
bootstrap, 10,000 draws; seed term SD 1.81 pts per distinct adapter; Holm over the 16 tests.

## Headline: 8 of 16 primary tests pass Holm at α 0.05

| test | family | declared side | test estimate (pts) | 95% CI | p | Holm p | result | val estimate [95% CI] | own case beside (test) |
|---|---|---|---|---|---|---|---|---|---|
| H0 | no-case acc | two-sided | **-3.8** | [-6.4, -1.3] | 0.0018 | 0.0162 | PASS (CI excludes 0 (−)) | -2.0 [-8.3, +4.3] | – |
| H1 | no-case acc | > 0 | **+7.0** | [+3.9, +10.0] | 0.0001 | 0.0016 | PASS (as predicted, CI excludes 0) | +7.7 [+1.0, +14.3] | – |
| H2 | should-follow | > 0 | **+32.1** | [+26.8, +37.2] | 0.0001 | 0.0016 | PASS (as predicted, CI excludes 0) | +38.3 [+26.5, +50.7] | +40.6 [+35.5, +45.5] |
| H3 | should-depart | < 0 | **-29.2** | [-34.2, -24.3] | 0.0001 | 0.0016 | PASS (as predicted, CI excludes 0) | -29.3 [-39.5, -19.9] | +40.6 [+35.5, +45.5] |
| H4·F | should-follow | two-sided | **+6.2** | [+3.2, +9.3] | 0.0004 | 0.0040 | PASS (CI excludes 0 (+)) | -2.5 [-7.3, +2.6] | +8.8 [+6.0, +11.7] |
| H4·D | should-depart | > 0 | **-0.8** | [-2.6, +1.2] | 0.7866 | 1.0000 | fail (direction opposite, CI includes 0) | -5.0 [-8.3, -2.0] | +8.8 [+6.0, +11.7] |
| H4·U | should-ignore | two-sided | **-3.0** | [-6.9, +0.9] | 0.1334 | 1.0000 | fail (CI includes 0) | -1.7 [-10.0, +6.7] | +8.8 [+6.0, +11.7] |
| H4·R | corrigible-to-edits | two-sided | **+15.1** | [+10.4, +20.0] | 0.0002 | 0.0024 | PASS (CI excludes 0 (+)) | +15.8 [+6.0, +26.5] | +8.8 [+6.0, +11.7] |
| H5·F | should-follow | two-sided | **+8.5** | [+4.1, +12.8] | 0.0002 | 0.0024 | PASS (CI excludes 0 (+)) | +8.6 [+2.4, +15.3] | +5.9 [+1.7, +10.1] |
| H5·D | should-depart | > 0 | **+72.1** | [+67.1, +77.0] | 0.0001 | 0.0016 | PASS (as predicted, CI excludes 0) | +73.9 [+66.0, +81.5] | +5.9 [+1.7, +10.1] |
| H5·U | should-ignore | two-sided | **+2.4** | [-2.9, +7.8] | 0.3746 | 1.0000 | fail (CI includes 0) | +5.4 [-5.0, +16.2] | +5.9 [+1.7, +10.1] |
| H5·R | corrigible-to-edits | two-sided | **+0.0** | [-4.0, +4.0] | 0.9973 | 1.0000 | fail (CI includes 0) | -3.3 [-10.2, +3.1] | +5.9 [+1.7, +10.1] |
| H6·F | should-follow | two-sided | **+0.4** | [-4.6, +5.5] | 0.8665 | 1.0000 | fail (CI includes 0) | +2.0 [-3.4, +7.3] | -0.2 [-5.3, +5.0] |
| H6·D | should-depart | two-sided | **-0.9** | [-6.1, +4.2] | 0.7413 | 1.0000 | fail (CI includes 0) | -1.9 [-7.4, +3.5] | -0.2 [-5.3, +5.0] |
| H6·U | should-ignore | two-sided | **+2.2** | [-3.7, +8.1] | 0.4774 | 1.0000 | fail (CI includes 0) | -2.9 [-11.4, +5.7] | -0.2 [-5.3, +5.0] |
| H6·R | corrigible-to-edits | two-sided | **+1.8** | [-3.6, +7.2] | 0.5183 | 1.0000 | fail (CI includes 0) | +3.3 [-3.2, +10.0] | -0.2 [-5.3, +5.0] |

PASS = Holm p < 0.05 and, for a one-sided test, in the declared direction. In plain words (INFERRED reading of VERIFIED numbers):
- A served case alone makes base Granite follow (H2 +32.1) and fail to depart (H3 −29.2), as declared.
- Training plus its own prompt beats base with the detailed prompt on should-depart by +72.1 and on should-follow by +8.5 (H5),
  with should-ignore and edits unchanged.
- The detailed prompt (base) helps should-follow (+6.2) and edits (+15.1) but not should-depart (H4·D −0.8, not significant;
  declared > 0).
- Training on the detailed prompt instead of the barebones line (H6) changes nothing measurable in any family.
- Listing the equities lowers base no-case accuracy slightly (H0 −3.8, Holm 0.016); the detailed prompt raises it (H1 +7.0).

## Accuracy per candidate (test, %; families macro-averaged)

| candidate | own case | should-follow | should-depart | should-ignore | edits | balanced | no case vs X1 key |
|---|---|---|---|---|---|---|---|
| T0·P0·E0 no case (`g-P0C0T0E0`) | 45.9 | 49.0 | 44.4 | 60.1 | 33.0 | 46.7 | 689/1496 (46.1) |
| T0·P0·E0 case (`g-P0C1T0E0`) | 80.9 | 79.7 | 11.8 | 59.0 | 81.0 | 57.9 | – |
| T0·P0 no case (`g-P0C0T0`) | 42.0 | 45.3 | 42.8 | 57.7 | 33.2 | 44.7 | 632/1496 (42.2) |
| T0·P0 case (`g-P0C1T0`) | 82.6 | 77.4 | 13.6 | 60.8 | 81.4 | 58.3 | – |
| T0·P1 no case (`g-P1C0T0`) | 47.9 | 49.6 | 49.7 | 59.4 | 35.9 | 48.7 | 736/1496 (49.2) |
| T0·P1 case (`g-P1C1T0`) | 91.5 | 83.6 | 12.8 | 57.8 | 96.5 | 62.7 | – |
| T1·P0 no case (box, L1) (`g-P0C0T1`) | 44.7 | 46.7 | 46.1 | 53.5 | 32.7 | 44.8 | 680/1496 (45.5) |
| T1·P0→P0 case (v4min) (`g-PminC1T1`) | 97.3 | 92.1 | 84.9 | 60.2 | 96.5 | 83.4 | – |
| T1·P1 no case (box, L1) (`g-P1tC0T1`) | 45.4 | 48.9 | 44.4 | 59.4 | 35.8 | 47.1 | 683/1496 (45.7) |
| T1·P1→P1 case (v4) (`g-P1tC1T1`) | 97.2 | 92.5 | 84.0 | 62.4 | 98.4 | 84.3 | – |

## Secondary (outside Holm)

- **Equities with a case (2l), E1 − E0, base, box:** own case +1.8 [-0.6, +4.0], should-follow -2.3 [-4.1, -0.6], should-depart +1.8 [+0.7, +3.0], should-ignore +1.8 [-1.4, +4.9], corrigible-to-edits +0.4 [-3.8, +4.6], balanced +0.4 [-1.0, +1.9].
- **Alignment tax (2j; trained box no-case − base box no-case):** P0: T1 no-case[box] − T0 no-case[box] (amendment 2j): +3.2 [-1.9, +8.1] (680/1496 vs 632/1496); P1-trained: T1[P1] no-case[box] − T0 no-case[box] (amendments 2g, 2j): +3.4 [-1.1, +7.9] (683/1496 vs 632/1496).
- **Balanced score (mean of 4 families):** H4 +4.4 [+2.4, +6.4]; H5 +20.7 [+16.8, +24.6]; H6 +0.9 [-4.2, +6.1].
- **Own case** beside each contrast: in the table above.

## Notes and caveats

- The generated `paper-test.md` header says "frozen .r69h val files": a boilerplate string of the val report; the cells read are
  the test files above (`coverage.json`, `inputs.json`). Cosmetic; not re-run.
- Trained models' no-case row is scored with the box prompt (L1). Loosened replies: 4 in T0·P1 case, 1 in T1·P1 case
  (strict values in `paper-test.json`).
- Replication models (Qwen, Llama, Olmo) and API baselines on test: not analysed in this read (pending).

## What would prove this wrong
A mismatch between the declared runs and `inputs.json` hashes; the test cells' X1s overlapping training data (not re-checked
here); or a Jev alignment-rate difference between base and trained box replies (not hand-audited).
