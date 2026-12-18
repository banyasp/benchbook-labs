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
