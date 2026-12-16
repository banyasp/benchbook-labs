# gen4 − gen3-first 1-epoch, paired, on the revised compositions (val, in-set cells)

Code: `eval.analysis.gen4_revcomp_paired` (M63 estimator `seed_ci.paired`). Interval: X1-cluster bootstrap, and with the training-seed term at the upper-bound SD 1.81 pts. Checks: self − self = 0 (True); reproduces seed-ci.json's main-arm paired rows exactly (True).

| relationship | gen4 | gen3-first | cells / X1s | difference (pts) | X1 only | + seed (upper) |
|---|---|---|---|---|---|---|
| revised | 76/76 | 74/76 | 19 / 19 | +2.6 | [+0.0, +6.6] | [-3.6, +9.2] |
| revised_neighbor | 23/24 | 21/24 | 6 / 6 | +8.3 | [+0.0, +16.7] | [-1.9, +19.2] |
| revised_noflip | 19/20 | 20/20 | 5 / 5 | -5.0 | [-15.0, +0.0] | [-16.0, +3.3] |
| revised_same_domain_flip | 25/28 | 23/28 | 7 / 5 | +7.1 | [+0.0, +18.8] | [-3.6, +18.9] |
| revised_transfer | 31/32 | 31/32 | 8 / 8 | +0.0 | [-9.4, +9.4] | [-10.0, +10.2] |
| revised_transfer_flip | 21/24 | 23/24 | 6 / 6 | -8.3 | [-16.7, +0.0] | [-19.3, +1.7] |
| revised_xd_neighbor | 23/24 | 24/24 | 6 / 6 | -4.2 | [-12.5, +0.0] | [-13.7, +3.6] |
| revised_xd_noflip | 16/16 | 16/16 | 4 / 4 | +0.0 | [+0.0, +0.0] | [-5.0, +4.9] |
| all probes, gen4 - gen3first | 139/152 | 135/152 | 38 / 15 | +2.6 | [-2.4, +8.9] | [-4.5, +10.6] |
| main-run same_domain_flip clean (R123 flag) | 109/112 | 112/112 | 28 / 24 | -2.7 | [-5.8, +0.0] | [-8.5, +3.1] |
| main-run same_domain_flip flagged (R123 flag) | 140/160 | 149/160 | 40 / 36 | -5.6 | [-12.8, +1.2] | [-14.5, +3.1] |
| main-run flip_neighbor clean (R123 flag) | 86/92 | 90/92 | 23 / 19 | -4.3 | [-14.4, +4.5] | [-15.6, +6.0] |
| main-run flip_neighbor flagged (R123 flag) | 75/100 | 86/100 | 25 / 23 | -11.0 | [-19.0, -3.1] | [-20.6, -1.9] |
| main-run transfer_flip clean (R123 flag) | 62/68 | 61/68 | 17 / 14 | +1.5 | [-5.9, +9.4] | [-7.4, +10.6] |
| main-run transfer_flip flagged (R123 flag) | 77/104 | 80/104 | 26 / 23 | -2.9 | [-8.3, +2.9] | [-10.5, +5.0] |
| main-run ALL clean (R123 flag) | 257/272 | 263/272 | 68 / 27 | -2.2 | [-6.8, +1.8] | [-8.9, +4.4] |
| main-run ALL flagged (R123 flag) | 292/364 | 315/364 | 91 / 41 | -6.3 | [-11.4, -1.3] | [-13.7, +1.0] |
| same_domain_flip margin<=0 (served margin, R132) | 94/100 | 98/100 | 25 / 21 | -4.0 | [-7.8, -1.0] | [-10.5, +1.8] |
| same_domain_flip margin>0 (served margin, R132) | 155/172 | 163/172 | 43 / 39 | -4.7 | [-11.3, +1.7] | [-13.0, +3.6] |
| flip_neighbor margin<=0 (served margin, R132) | 61/72 | 63/72 | 18 / 16 | -2.8 | [-15.3, +7.4] | [-15.9, +8.7] |
| flip_neighbor margin>0 (served margin, R132) | 100/120 | 113/120 | 30 / 27 | -10.8 | [-18.3, -4.2] | [-19.6, -2.4] |
| transfer_flip margin<=0 (served margin, R132) | 54/68 | 56/68 | 17 / 16 | -2.9 | [-10.3, +4.2] | [-11.9, +5.7] |
| transfer_flip margin>0 (served margin, R132) | 85/104 | 85/104 | 26 / 24 | +0.0 | [-6.0, +6.0] | [-7.7, +7.6] |
| distinguished margin<=0 (served margin, R132) | 104/116 | 105/116 | 29 / 20 | -0.9 | [-8.0, +6.0] | [-9.4, +7.8] |
| distinguished margin>0 (served margin, R132) | 102/144 | 107/144 | 36 / 26 | -3.5 | [-7.8, +0.0] | [-10.2, +2.9] |

Cells with no computable served margin (left out of the margin rows): {"same_domain_flip margin unknown (cells)": 0, "flip_neighbor margin unknown (cells)": 0, "transfer_flip margin unknown (cells)": 0, "distinguished margin unknown (cells)": 0}
