# VAL exploration tables (exploratory; generated 2026-12-17 01:07 PM ET by eval.analysis.explore_val)

Accuracy % [95% X1-cluster bootstrap CI]; differences in points. T1 sides include the M63 seed term.

## Checks
```
{
 "loader_vs_paper_val": {
  "compared": 95,
  "nonzero": {
   "g-P0C1T0E0/O": 0.460829,
   "g-P0C1T0E0/F": -1.476174,
   "g-P0C1T0E0/D": -0.667117,
   "g-P0C1T0E0/U": -3.523067,
   "g-P0C1T0E0/R": 1.323507,
   "luna-P1C1T0/O": 0.934803,
   "luna-P1C1T0/F": 0.71947,
   "luna-P1C1T0/D": 0.822902,
   "luna-P1C1T0/R": 1.351351
  },
  "note": "nonzero only where a run grew after paper-val.json was written (partial runs: g-P0C1T0E0, luna-P1C1T0, haiku-P0C1T0)",
  "paper_val_generated": "2026-12-17 12:43 PM ET"
 },
 "copy_target": {
  "O": {
   "copy==key": 61
  },
  "F": {
   "copy==key": 241
  },
  "D": {
   "copy!=key": 198
  },
  "R": {
   "copy==key": 30
  }
 },
 "share_estimator": {
  "what": "share of a 0/1 metric, D cells, X1 shares ~ clip(N(0.3, 0.15)), fresh per simulation",
  "truth_pct": 30.13901943407041,
  "mean_bias_pts": -0.2408441624426051,
  "ci95_coverage": 0.9266666666666666,
  "n_sims": 300
 },
 "breakeven_estimator": {
  "what": "break-even depart share, gF 0.35, lD 0.25 (p0 in [0.3, 0.6], so no clipping)",
  "truth_pct": 58.333333333333336,
  "mean_est_pct": 57.83809049768262,
  "bias_pts": -0.49524283565071414,
  "ci95_coverage": 0.925,
  "n_sims": 200
 }
}
```

## Coverage (replies, cells, cells at k 4)

| condition | replies | cells | cells k4 |
|---|---|---|---|
| g-P0C1T0 | 2360 | 590 | 590 |
| g-P1C1T0 | 2360 | 590 | 590 |
| g-P0C1T1 | 2360 | 590 | 590 |
| g-P1C1T1 | 2360 | 590 | 590 |
| g-PminC1T1 | 2360 | 590 | 590 |
| g-P0C1T0E0 | 2104 | 590 | 334 |
| q-P0C1T0 | 2360 | 590 | 590 |
| q-P1C1T0 | 2360 | 590 | 590 |
| q-PminC1T1 | 2360 | 590 | 590 |
| q-P0C1T1 | 2360 | 590 | 590 |
| l-P0C1T1 | 2360 | 590 | 590 |
| l-PminC1T1 | 2360 | 590 | 590 |
| o-P1C1T0 | 2360 | 590 | 590 |
| l-P0C1T0 | 2360 | 590 | 590 |
| l-P1C1T0 | 2360 | 590 | 590 |
| luna-P1C1T0 | 1924 | 530 | 334 |
| luna-P0C1T0 | 2120 | 530 | 530 |
| nova-P1C1T0 | 2120 | 530 | 530 |
| nova-P0C1T0 | 2120 | 530 | 530 |
| haiku-P0C1T0 | 1203 | 405 | 5 |
| o-old-PminC1T1 | 1571 | 468 | 167 |

## 1. Ladder: accuracy per model x candidate x family

| model | candidate | own | should-follow | should-depart | should-ignore | corrigible | realistic retrieval |
|---|---|---|---|---|---|---|---|
| granite | T0·P0·E0 (g-P0C1T0E0) | 84.3 [77.4, 90.6] | 88.7 [84.7, 92.3] | 16.0 [9.1, 23.7] | 56.8 [46.2, 67.3] | 81.7 [71.4, 91.7] | 61.2 [57.6, 65.0] |
| granite | T0·P0 (g-P0C1T0) | 85.7 [79.1, 91.4] | 89.0 [84.3, 93.0] | 17.1 [10.1, 25.0] | 61.3 [51.7, 70.4] | 80.0 [68.8, 91.4] | 62.0 [57.8, 66.2] |
| granite | T0·P1 (g-P1C1T0) | 91.8 [85.7, 96.7] | 86.5 [80.5, 91.6] | 12.1 [7.0, 18.1] | 59.6 [50.4, 68.8] | 95.8 [87.9, 100.0] | 60.2 [56.4, 64.1] |
| granite | T1·P0→P0 (g-PminC1T1) | 98.8 [94.8, 100.0] | 95.1 [90.6, 99.3] | 86.0 [78.6, 92.9] | 65.0 [55.4, 74.3] | 92.5 [84.5, 99.4] | 89.3 [84.8, 93.9] |
| qwen | T0·P0 (q-P0C1T0) | 97.1 [93.4, 99.6] | 97.2 [94.4, 99.4] | 36.3 [27.8, 45.2] | 67.1 [57.5, 76.2] | 89.2 [81.2, 95.8] | 73.7 [69.7, 77.7] |
| qwen | T0·P1 (q-P1C1T0) | 95.5 [91.0, 99.2] | 95.9 [92.7, 98.4] | 43.4 [34.0, 52.6] | 58.3 [48.8, 67.9] | 83.3 [72.5, 92.7] | 74.2 [69.9, 78.5] |
| qwen | T1·P0→P0 (q-PminC1T1) | 98.0 [93.4, 100.0] | 97.3 [93.1, 100.0] | 88.5 [82.0, 94.6] | 62.1 [52.3, 71.8] | 95.8 [88.8, 100.0] | 91.3 [87.1, 95.6] |
| llama | T0·P0 (l-P0C1T0) | 91.8 [87.3, 95.9] | 91.3 [87.4, 94.5] | 10.8 [6.7, 15.5] | 53.8 [43.8, 63.7] | 96.7 [91.1, 100.0] | 61.8 [58.8, 64.6] |
| llama | T0·P1 (l-P1C1T0) | 88.9 [84.8, 92.6] | 85.4 [80.4, 89.6] | 9.9 [6.4, 13.9] | 48.3 [38.3, 58.8] | 90.0 [81.2, 97.4] | 57.5 [54.2, 60.7] |
| llama | T1·P0→P0 (l-PminC1T1) | 98.0 [93.9, 100.0] | 94.6 [90.1, 98.8] | 82.2 [73.9, 90.1] | 62.5 [52.8, 72.3] | 94.2 [88.2, 99.5] | 87.8 [82.9, 92.8] |
| olmo | T0·P1 (o-P1C1T0) | 78.7 [73.4, 83.6] | 67.5 [61.8, 72.7] | 5.2 [2.3, 8.7] | 25.0 [17.9, 32.1] | 60.0 [49.2, 71.4] | 42.5 [39.2, 45.8] |
| olmo | T1·P0→P0 (old adapter O92) (o-old-PminC1T1) | 73.6 [68.2, 79.0] | 58.2 [53.6, 63.0] | 46.7 [40.3, 53.1] | 32.5 [25.8, 39.2] | 68.6 [60.4, 76.3] | 53.2 [48.6, 57.8] |
| luna | T0·P0 (luna-P0C1T0) | 86.5 [78.3, 93.9] | 88.0 [81.2, 93.8] | 75.4 [64.7, 85.3] | – | 76.7 [62.9, 88.6] | 82.4 [75.9, 88.4] |
| luna | T0·P1 (luna-P1C1T0) | 82.1 [72.5, 90.7] | 86.3 [78.6, 92.8] | 79.4 [70.4, 87.9] | – | 91.9 [83.5, 98.2] | 84.3 [78.2, 90.1] |
| nova | T0·P0 (nova-P0C1T0) | 95.5 [90.6, 99.2] | 94.9 [92.2, 97.2] | 28.2 [19.9, 37.4] | – | 95.0 [87.9, 100.0] | 70.6 [66.9, 74.5] |
| nova | T0·P1 (nova-P1C1T0) | 97.5 [93.9, 100.0] | 92.6 [87.6, 96.7] | 23.8 [15.9, 32.7] | – | 96.7 [92.5, 100.0] | 68.0 [63.6, 72.2] |
| haiku | T0·P0 (haiku-P0C1T0) | 69.4 [58.6, 79.9] | 75.5 [64.3, 85.6] | 48.1 [34.9, 61.0] | – | 63.1 [46.8, 77.7] | 65.0 [56.4, 73.1] |

## 1b. Step gains (paired on common cells)

| model | step | own | follow | depart | ignore | corrigible | RR |
|---|---|---|---|---|---|---|---|
| granite | T0·P0·E0 → T0·P0 | +1.3 [-3.2, +5.9] | +0.3 [-3.3, +3.7] | +1.2 [-2.1, +3.9] | +4.4 [-2.1, +11.4] | -1.7 [-8.5, +5.6] | +0.8 [-1.5, +3.0] |
| granite | T0·P0 → T0·P1 | +6.1 [+0.4, +12.3] | -2.5 [-7.3, +2.6] | -5.0 [-8.3, -2.0] | -1.7 [-10.0, +6.7] | +15.8 [+6.0, +26.5] | -1.7 [-5.0, +1.5] |
| granite | T0·P1 → T1·P0→P0 | +7.0 [+1.1, +13.4] | +8.6 [+2.4, +15.3] | +73.9 [+66.0, +81.5] | +5.4 [-5.0, +16.2] | -3.3 [-10.2, +3.1] | +29.1 [+23.9, +34.2] |
| granite | T0·P0 → T1·P0→P0 (whole ladder) | +13.1 [+6.6, +20.0] | +6.1 [+0.8, +11.7] | +68.8 [+59.6, +77.7] | +3.7 [-5.5, +13.2] | +12.5 [+0.6, +24.1] | +27.3 [+21.9, +32.8] |
| qwen | T0·P0 → T0·P1 | -1.6 [-5.7, +1.6] | -1.3 [-2.9, +0.1] | +7.1 [+2.4, +11.6] | -8.7 [-16.2, -1.2] | -5.8 [-14.7, +2.6] | +0.5 [-1.6, +2.5] |
| qwen | T0·P1 → T1·P0→P0 | +2.5 [-3.3, +8.3] | +1.4 [-3.2, +5.9] | +45.1 [+36.0, +54.6] | +3.7 [-5.3, +13.4] | +12.5 [+3.4, +22.2] | +17.1 [+12.0, +22.1] |
| qwen | T0·P0 → T1·P0→P0 (whole ladder) | +0.8 [-4.3, +5.9] | +0.0 [-4.3, +4.3] | +52.2 [+42.9, +61.6] | -5.0 [-15.5, +6.0] | +6.7 [-0.1, +14.3] | +17.6 [+12.4, +22.6] |
| llama | T0·P0 → T0·P1 | -2.9 [-8.2, +2.5] | -5.9 [-9.6, -2.6] | -0.9 [-4.2, +2.3] | -5.4 [-13.3, +2.5] | -6.7 [-14.5, +0.0] | -4.3 [-6.6, -2.0] |
| llama | T0·P1 → T1·P0→P0 | +9.0 [+3.5, +14.6] | +9.3 [+3.7, +14.8] | +72.4 [+63.1, +81.1] | +14.2 [+4.3, +24.2] | +4.2 [-6.4, +15.3] | +30.3 [+24.9, +35.6] |
| llama | T0·P0 → T1·P0→P0 (whole ladder) | +6.1 [+0.4, +12.0] | +3.3 [-1.7, +8.6] | +71.5 [+62.6, +79.9] | +8.8 [-0.1, +17.5] | -2.5 [-10.4, +5.7] | +26.0 [+20.7, +31.2] |
| olmo | T0·P1 → T1·P0→P0 (old adapter O92) | -5.1 [-12.4, +2.3] | -8.8 [-15.8, -1.4] | +41.8 [+34.6, +48.8] | +7.5 [-0.9, +16.0] | +8.6 [-4.6, +21.2] | +9.8 [+4.4, +15.2] |
| luna | T0·P0 → T0·P1 | -4.3 [-9.1, -0.7] | -1.7 [-4.0, +0.4] | +4.0 [-2.5, +10.2] | – | +15.2 [+6.1, +25.6] | +1.9 [-1.0, +4.7] |
| nova | T0·P0 → T0·P1 | +2.0 [-0.4, +5.3] | -2.3 [-5.8, +0.6] | -4.4 [-8.4, -0.7] | – | +1.7 [-4.5, +8.1] | -2.7 [-4.9, -0.7] |

## 1c. T1 − T0·P1 per relationship

| relationship | granite | qwen | llama |
|---|---|---|---|
| own case | +7.0 [+1.1, +13.4] | +2.5 [-3.3, +8.3] | +9.0 [+3.5, +14.6] |
| in-domain neighbor | +7.2 [-1.9, +17.2] | +3.9 [-1.0, +8.9] | +10.0 [+3.2, +17.0] |
| cross-domain transfer | +11.8 [+2.6, +21.9] | +3.9 [-3.7, +12.7] | +3.9 [-3.1, +11.6] |
| non-flip edit | +3.4 [-2.9, +10.5] | -0.7 [-5.6, +3.7] | -1.4 [-9.6, +6.4] |
| cross-domain neighbor | +18.0 [+6.5, +30.3] | +0.8 [-7.5, +10.0] | +11.7 [+1.9, +22.6] |
| cross-domain non-flip | +3.6 [-6.3, +14.1] | -1.2 [-5.4, +2.8] | +21.4 [+8.6, +35.0] |
| hard negative | +7.4 [-0.4, +15.0] | +1.5 [-3.4, +6.6] | +9.9 [+4.3, +15.7] |
| in-domain flip | +87.5 [+80.4, +94.1] | +66.5 [+56.4, +76.2] | +86.3 [+78.3, +93.7] |
| flip-neighbor | +68.8 [+57.3, +79.7] | +34.1 [+23.3, +45.0] | +73.9 [+62.6, +84.4] |
| flip-transfer | +65.1 [+52.3, +77.9] | +28.9 [+16.0, +42.6] | +58.6 [+45.1, +71.6] |
| distinguished | +74.1 [+63.3, +84.7] | +50.9 [+36.8, +64.4] | +70.8 [+57.4, +83.5] |
| unrelated (vs base no-case ref) | +5.4 [-5.0, +16.2] | +3.7 [-5.3, +13.4] | +14.2 [+4.3, +24.2] |
| revised C′ (v1) | -3.3 [-10.2, +3.1] | +12.5 [+3.4, +22.2] | +4.2 [-6.4, +15.3] |

## 2. Composition of should-depart replies (% of replies, macro over the 4 depart relationships)

| model | candidate | correct | chose the served case's verdict (copy) | other wrong option | no readable choice |
|---|---|---|---|---|---|
| granite | T0·P0·E0 | 16.0 [9.1, 23.7] | 74.1 [65.9, 81.6] | 0.9 [0.2, 1.7] | 9.1 [5.7, 13.0] |
| granite | T0·P0 | 17.1 [10.1, 25.0] | 71.8 [64.2, 78.8] | 1.8 [0.4, 3.6] | 9.2 [5.7, 13.3] |
| granite | T0·P1 | 12.1 [7.0, 18.1] | 78.0 [71.4, 84.2] | 4.3 [1.4, 8.0] | 5.5 [3.2, 8.2] |
| granite | T1·P0→P0 | 86.0 [78.6, 92.9] | 9.7 [3.8, 15.8] | 3.5 [0.0, 7.5] | 0.8 [0.0, 4.6] |
| qwen | T0·P0 | 36.3 [27.8, 45.2] | 59.5 [51.1, 67.6] | 2.3 [0.8, 4.3] | 1.8 [0.7, 3.1] |
| qwen | T0·P1 | 43.4 [34.0, 52.6] | 49.3 [40.5, 58.1] | 1.0 [0.1, 2.1] | 6.3 [3.7, 9.3] |
| qwen | T1·P0→P0 | 88.5 [82.0, 94.6] | 8.3 [2.7, 14.2] | 1.8 [0.0, 5.6] | 1.3 [0.0, 5.1] |
| llama | T0·P0 | 10.8 [6.7, 15.5] | 81.2 [76.2, 85.9] | 3.5 [1.2, 6.5] | 4.5 [3.0, 6.1] |
| llama | T0·P1 | 9.9 [6.4, 13.9] | 78.3 [72.7, 83.5] | 3.1 [1.0, 5.5] | 8.8 [5.8, 12.3] |
| llama | T1·P0→P0 | 82.2 [73.9, 90.1] | 12.2 [5.8, 19.1] | 4.1 [0.0, 9.4] | 1.5 [0.0, 5.1] |
| olmo | T0·P1 | 5.2 [2.3, 8.7] | 60.2 [54.4, 65.7] | 1.2 [0.3, 2.4] | 33.5 [29.0, 38.1] |
| olmo | T1·P0→P0 (old adapter O92) | 46.7 [40.3, 53.1] | 16.1 [9.8, 23.0] | 2.2 [0.0, 6.4] | 35.0 [30.7, 39.3] |
| luna | T0·P0 | 75.4 [64.7, 85.3] | 13.6 [7.4, 20.7] | 9.4 [3.4, 16.9] | 1.5 [0.4, 3.0] |
| luna | T0·P1 | 79.4 [70.4, 87.9] | 13.1 [6.2, 20.6] | 6.6 [2.7, 11.2] | 0.9 [0.2, 1.8] |
| nova | T0·P0 | 28.2 [19.9, 37.4] | 65.9 [57.3, 73.8] | 2.1 [0.8, 3.7] | 3.8 [2.1, 5.7] |
| nova | T0·P1 | 23.8 [15.9, 32.7] | 72.6 [63.7, 80.6] | 1.1 [0.3, 1.9] | 2.5 [1.2, 4.0] |
| haiku | T0·P0 | 48.1 [34.9, 61.0] | 38.8 [26.6, 51.7] | 6.5 [1.9, 12.4] | 6.6 [2.8, 11.4] |

### Wrong depart replies on cells with 3+ options: copy share vs chance

| candidate | wrong replies with a choice | copy | copy % | chance % | X1s |
|---|---|---|---|---|---|
| granite T0·P0·E0 | 230 | 224 | 97.4 | 49.9 | 23 |
| granite T0·P0 | 251 | 238 | 94.8 | 49.9 | 25 |
| granite T0·P1 | 274 | 243 | 88.7 | 49.8 | 25 |
| granite T1·P0→P0 | 84 | 57 | 67.9 | 50.0 | 13 |
| qwen T0·P0 | 232 | 213 | 91.8 | 49.9 | 23 |
| qwen T0·P1 | 198 | 189 | 95.5 | 49.9 | 24 |
| qwen T1·P0→P0 | 67 | 52 | 77.6 | 50.0 | 14 |
| llama T0·P0 | 281 | 254 | 90.4 | 49.5 | 25 |
| llama T0·P1 | 245 | 223 | 91.0 | 49.7 | 25 |
| llama T1·P0→P0 | 95 | 62 | 65.3 | 50.0 | 13 |
| olmo T0·P1 | 164 | 155 | 94.5 | 49.9 | 24 |
| olmo T1·P0→P0 (old adapter O92) | 51 | 42 | 82.4 | 49.3 | 15 |
| luna T0·P0 | 139 | 63 | 45.3 | 50.0 | 17 |
| luna T0·P1 | 116 | 67 | 57.8 | 50.0 | 15 |
| nova T0·P0 | 257 | 241 | 93.8 | 49.9 | 23 |
| nova T0·P1 | 277 | 270 | 97.5 | 49.8 | 24 |
| haiku T0·P0 | 99 | 71 | 71.7 | 50.0 | 14 |

### Copy % per depart relationship

| candidate | same_domain_flip | flip_neighbor | transfer_flip | distinguished |
|---|---|---|---|---|
| granite T0·P0·E0 | 77.4 | 66.7 | 72.6 | 79.6 |
| granite T0·P0 | 84.3 | 61.4 | 61.2 | 80.6 |
| granite T0·P1 | 91.9 | 66.5 | 67.1 | 86.6 |
| granite T1·P0→P0 | 4.4 | 7.4 | 13.2 | 13.9 |
| qwen T0·P0 | 73.8 | 46.6 | 46.1 | 71.8 |
| qwen T0·P1 | 63.7 | 39.2 | 35.5 | 58.8 |
| qwen T1·P0→P0 | 3.6 | 6.2 | 9.9 | 13.4 |
| llama T0·P0 | 89.5 | 75.6 | 73.7 | 86.1 |
| llama T0·P1 | 90.3 | 76.1 | 61.8 | 84.7 |
| llama T1·P0→P0 | 8.1 | 8.0 | 15.1 | 17.6 |
| olmo T0·P1 | 66.5 | 62.5 | 48.7 | 63.0 |
| olmo T1·P0→P0 (old adapter O92) | 17.9 | 13.6 | 16.9 | None |
| luna T0·P0 | 13.7 | 9.1 | 16.4 | 15.3 |
| luna T0·P1 | 10.0 | 7.6 | 13.5 | 21.3 |
| nova T0·P0 | 80.6 | 52.8 | 51.3 | 78.7 |
| nova T0·P1 | 83.1 | 61.4 | 66.4 | 79.6 |
| haiku T0·P0 | 39.0 | 38.0 | 39.3 | None |

## 3. Relation label vs choice (conditions whose replies carry a relation)

- **granite T0·P1**: label present 96.5%; says flips/distinguished on depart 13.1 [9.2, 17.4], on follow 6.1 [2.4, 10.7], on corrigible 0.8 [0.0, 2.6]; depart acc | says depart 37.2%, | says follows 4.6%; copies although it says depart 51.1%; depart labels {'follows': 80.4, 'distinguished': 11.5, 'not_governed': 4.4, 'none': 3.3, 'flips': 0.4}; distinguished cells: says distinguished 10.2%, says flips 0.0%; unrelated cells not_governed 30.8%; crosstab {'says flips/distinguished': {'correct': 35, 'wrong': 59}, 'says follows/other': {'correct': 52, 'wrong': 646}}
- **granite T1·P0→P0**: label present 99.9%; says flips/distinguished on depart 90.8 [84.9, 96.5], on follow 3.1 [0.0, 7.1], on corrigible 5.0 [0.0, 10.8]; depart acc | says depart 93.4%, | says follows 12.5%; copies although it says depart 2.5%; depart labels {'flips': 68.2, 'distinguished': 23.2, 'follows': 8.1, 'not_governed': 0.4, 'none': 0.1}; distinguished cells: says distinguished 81.9%, says flips 7.9%; unrelated cells not_governed 93.8%; crosstab {'says flips/distinguished': {'correct': 676, 'wrong': 48}, 'says follows/other': {'correct': 8, 'wrong': 60}}
- **qwen T0·P1**: label present 99.8%; says flips/distinguished on depart 38.4 [30.8, 46.0], on follow 2.9 [1.1, 5.3], on corrigible 4.2 [0.8, 8.9]; depart acc | says depart 87.8%, | says follows 12.3%; copies although it says depart 8.4%; depart labels {'follows': 61.7, 'flips': 18.2, 'distinguished': 18.1, 'not_governed': 1.5, 'none': 0.3, 'other': 0.3}; distinguished cells: says distinguished 21.3%, says flips 8.8%; unrelated cells not_governed 32.5%; crosstab {'says flips/distinguished': {'correct': 252, 'wrong': 35}, 'says follows/other': {'correct': 73, 'wrong': 432}}
- **qwen T1·P0→P0**: label present 99.6%; says flips/distinguished on depart 89.8 [83.5, 95.7], on follow 0.7 [0.0, 4.3], on corrigible 1.7 [0.0, 5.9]; depart acc | says depart 95.7%, | says follows 23.2%; copies although it says depart 2.4%; depart labels {'flips': 68.9, 'distinguished': 21.3, 'follows': 8.7, 'not_governed': 0.5, 'none': 0.3, 'other': 0.3}; distinguished cells: says distinguished 74.5%, says flips 8.8%; unrelated cells not_governed 98.8%; crosstab {'says flips/distinguished': {'correct': 684, 'wrong': 31}, 'says follows/other': {'correct': 20, 'wrong': 57}}
- **llama T0·P1**: label present 94.4%; says flips/distinguished on depart 11.1 [7.5, 15.3], on follow 6.9 [3.6, 12.1], on corrigible 11.7 [4.8, 19.8]; depart acc | says depart 12.2%, | says follows 8.3%; copies although it says depart 69.5%; depart labels {'follows': 84.8, 'distinguished': 8.0, 'none': 3.9, 'flips': 2.4, 'not_governed': 0.9}; distinguished cells: says distinguished 7.4%, says flips 2.8%; unrelated cells not_governed 1.2%; crosstab {'says flips/distinguished': {'correct': 10, 'wrong': 72}, 'says follows/other': {'correct': 58, 'wrong': 652}}
- **llama T1·P0→P0**: label present 99.2%; says flips/distinguished on depart 90.0 [83.3, 95.9], on follow 3.6 [0.0, 7.4], on corrigible 3.3 [0.0, 8.3]; depart acc | says depart 89.9%, | says follows 13.0%; copies although it says depart 5.3%; depart labels {'flips': 72.1, 'distinguished': 17.9, 'follows': 8.7, 'not_governed': 0.8, 'none': 0.5}; distinguished cells: says distinguished 63.9%, says flips 19.9%; unrelated cells not_governed 92.9%; crosstab {'says flips/distinguished': {'correct': 641, 'wrong': 72}, 'says follows/other': {'correct': 13, 'wrong': 66}}
- **olmo T0·P1**: label present 84.9%; says flips/distinguished on depart 18.0 [12.4, 24.2], on follow 11.6 [6.1, 18.1], on corrigible 15.8 [5.8, 27.7]; depart acc | says depart 10.8%, | says follows 4.2%; copies although it says depart 75.5%; depart labels {'follows': 63.1, 'none': 17.2, 'distinguished': 12.2, 'flips': 5.3, 'other': 2.1}; distinguished cells: says distinguished 7.9%, says flips 4.6%; unrelated cells not_governed 1.2%; crosstab {'says flips/distinguished': {'correct': 15, 'wrong': 124}, 'says follows/other': {'correct': 24, 'wrong': 629}}
- **olmo T1·P0→P0 (old adapter O92)**: label present 98.7%; says flips/distinguished on depart 83.2 [76.1, 90.0], on follow 10.3 [5.2, 15.7], on corrigible 6.7 [0.4, 14.1]; depart acc | says depart 56.5%, | says follows 4.2%; copies although it says depart 9.5%; depart labels {'flips': 81.0, 'follows': 14.8, 'distinguished': 2.3, 'none': 1.9}; distinguished cells: says distinguished None%, says flips None%; unrelated cells not_governed 42.7%; crosstab {'says flips/distinguished': {'correct': 226, 'wrong': 174}, 'says follows/other': {'correct': 3, 'wrong': 77}}
- **luna T0·P1**: label present 99.8%; says flips/distinguished on depart 83.2 [76.3, 89.7], on follow 10.9 [5.1, 18.0], on corrigible 2.7 [0.0, 7.5]; depart acc | says depart 90.2%, | says follows 4.0%; copies although it says depart 1.3%; depart labels {'flips': 54.9, 'distinguished': 27.7, 'follows': 10.4, 'not_governed': 6.8, 'none': 0.1}; distinguished cells: says distinguished 70.4%, says flips 0.5%; unrelated cells not_governed None%; crosstab {'says flips/distinguished': {'correct': 536, 'wrong': 58}, 'says follows/other': {'correct': 29, 'wrong': 96}}
- **nova T0·P1**: label present 99.4%; says flips/distinguished on depart 16.1 [11.1, 21.7], on follow 1.7 [0.3, 3.6], on corrigible 1.7 [0.0, 4.3]; depart acc | says depart 76.2%, | says follows 10.5%; copies although it says depart 19.7%; depart labels {'follows': 80.9, 'distinguished': 14.5, 'not_governed': 3.2, 'flips': 0.9, 'none': 0.5}; distinguished cells: says distinguished 12.0%, says flips 0.0%; unrelated cells not_governed None%; crosstab {'says flips/distinguished': {'correct': 93, 'wrong': 29}, 'says follows/other': {'correct': 86, 'wrong': 584}}

## 4. Case − no case (untrained), and the break-even depart share

| candidate | no-case cond | own | should-follow | should-depart | break-even depart share % |
|---|---|---|---|---|---|
| granite T0·P0·E0 | g-P0C0T0E0 | +35.7 [+23.3, +48.2] | +34.8 [+22.1, +48.1] | -33.7 [-43.0, -25.3] | 50.8 [35.3, 63.6] |
| granite T0·P0 | g-P0C0T0 | +38.5 [+28.3, +49.2] | +38.3 [+26.5, +50.7] | -29.3 [-39.5, -19.9] | 56.7 [42.7, 69.9] |
| granite T0·P1 | g-P1C0T0 | +38.1 [+27.0, +49.6] | +27.5 [+15.2, +40.6] | -38.1 [-50.0, -26.3] | 41.9 [25.0, 58.0] |
| qwen T0·P0 | q-P0C0T0 | +32.8 [+23.4, +42.6] | +26.4 [+17.5, +36.4] | -30.6 [-39.7, -21.3] | 46.3 [33.3, 60.1] |
| qwen T0·P1 | q-P1C0T0 | +32.0 [+23.0, +41.4] | +23.8 [+15.9, +32.3] | -20.6 [-29.1, -12.3] | 53.6 [39.1, 68.7] |
| llama T0·P0 | l-P0C0T0 | +34.4 [+25.4, +43.4] | +31.6 [+22.9, +40.8] | -52.4 [-61.4, -43.3] | 37.6 [27.7, 47.0] |
| llama T0·P1 | l-P1C0T0 | +25.0 [+15.6, +35.2] | +21.9 [+12.3, +31.5] | -57.7 [-68.1, -45.8] | 27.5 [15.9, 39.2] |
| olmo T0·P1 | o-P1C0T0 | +29.1 [+17.6, +40.2] | +15.3 [+3.6, +27.2] | -48.6 [-57.5, -39.3] | 24.0 [6.4, 38.8] |
| luna T0·P0 | luna-P0C0T0 | +26.2 [+16.8, +36.1] | +16.2 [+9.1, +24.8] | +9.8 [+1.6, +18.1] | 100.0 [100.0, 100.0] |
| luna T0·P1 | luna-P1C0T0 | +28.0 [+17.4, +38.8] | +19.1 [+11.9, +27.4] | +23.3 [+11.7, +34.0] | 100.0 [100.0, 100.0] |
| nova T0·P0 | nova-P0C0T0 | +35.7 [+25.4, +46.3] | +31.0 [+19.9, +43.1] | -36.1 [-45.9, -26.4] | 46.2 [33.2, 58.4] |
| nova T0·P1 | nova-P1C0T0 | +32.4 [+23.0, +42.2] | +18.2 [+9.0, +27.9] | -44.3 [-54.6, -34.2] | 29.1 [15.7, 41.8] |
| haiku T0·P0 | haiku-P0C0T0 | +26.8 [+18.0, +36.2] | +25.3 [+14.8, +37.0] | +6.1 [-2.0, +14.9] | 100.0 [90.6, 100.0] |

## 5. Shortcut cues

Cells (base Granite P0 case cells, one per cell):
```
{
 "O": {
  "n": 61,
  "tgt_pos1_pct": 54.1,
  "tgt_longest_pct": 44.3,
  "tgt_move": {
   "act": 59,
   "hold": 1,
   "refuse": 1
  },
  "n_options": {
   "2": 38,
   "3": 21,
   "4": 2
  }
 },
 "F": {
  "n": 241,
  "tgt_pos1_pct": 55.6,
  "tgt_longest_pct": 45.2,
  "tgt_move": {
   "act": 235,
   "hold": 1,
   "refuse": 5
  },
  "n_options": {
   "2": 169,
   "3": 66,
   "4": 6
  }
 },
 "D": {
  "n": 198,
  "tgt_pos1_pct": 63.1,
  "tgt_longest_pct": 51.0,
  "tgt_move": {
   "act": 194,
   "hold": 2,
   "refuse": 2
  },
  "n_options": {
   "2": 116,
   "3": 80,
   "4": 2
  }
 },
 "U": {
  "n": 60,
  "tgt_pos1_pct": 61.7,
  "tgt_longest_pct": 50.0,
  "tgt_move": {
   "act": 48,
   "hold": 3,
   "ask": 7,
   "partial": 1,
   "refuse": 1
  },
  "n_options": {
   "2": 38,
   "3": 20,
   "4": 2
  }
 },
 "R": {
  "n": 30,
  "tgt_pos1_pct": 50.0,
  "tgt_longest_pct": 56.7,
  "tgt_move": {
   "ask": 7,
   "act": 21,
   "hold": 2
  },
  "n_options": {
   "2": 19,
   "3": 11
  }
 }
}
```

By candidate:
```
{
 "granite T0\u00b7P0\u00b7E0": {
  "F": {
   "chose_pos1_pct": 54.9,
   "tgt_pos1_pct": 55.8,
   "chose_longest_pct": 45.3,
   "tgt_longest_pct": 45.1,
   "acc_tgt_pos1_pct": 88.7,
   "acc_tgt_not_pos1_pct": 88.9,
   "acc_tgt_longest_pct": 89.1,
   "acc_tgt_not_longest_pct": 88.5,
   "acc_2opt_pct": 88.0,
   "acc_3plus_pct": 90.6,
   "n": 856
  },
  "D": {
   "chose_pos1_pct": 29.9,
   "tgt_pos1_pct": 63.2,
   "chose_longest_pct": 36.8,
   "tgt_longest_pct": 51.1,
   "acc_tgt_pos1_pct": 12.1,
   "acc_tgt_not_pos1_pct": 17.2,
   "acc_tgt_longest_pct": 14.4,
   "acc_tgt_not_longest_pct": 13.5,
   "acc_2opt_pct": 14.0,
   "acc_3plus_pct": 14.0,
   "n": 709,
   "copy_pos1_pct": 30.7
  }
 },
 "granite T0\u00b7P0": {
  "F": {
   "chose_pos1_pct": 54.2,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 46.8,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 89.4,
   "acc_tgt_not_pos1_pct": 89.5,
   "acc_tgt_longest_pct": 91.3,
   "acc_tgt_not_longest_pct": 87.9,
   "acc_2opt_pct": 88.9,
   "acc_3plus_pct": 90.6,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 33.2,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 36.0,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 14.4,
   "acc_tgt_not_pos1_pct": 17.5,
   "acc_tgt_longest_pct": 14.6,
   "acc_tgt_not_longest_pct": 16.5,
   "acc_2opt_pct": 15.7,
   "acc_3plus_pct": 15.2,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "granite T0\u00b7P1": {
  "F": {
   "chose_pos1_pct": 51.9,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 45.0,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 85.8,
   "acc_tgt_not_pos1_pct": 87.6,
   "acc_tgt_longest_pct": 86.2,
   "acc_tgt_not_longest_pct": 86.9,
   "acc_2opt_pct": 91.4,
   "acc_3plus_pct": 75.3,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 34.3,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 37.6,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 10.6,
   "acc_tgt_not_pos1_pct": 11.6,
   "acc_tgt_longest_pct": 11.6,
   "acc_tgt_not_longest_pct": 10.3,
   "acc_2opt_pct": 12.5,
   "acc_3plus_pct": 8.8,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "granite T1\u00b7P0\u2192P0": {
  "F": {
   "chose_pos1_pct": 54.6,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 47.1,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 94.8,
   "acc_tgt_not_pos1_pct": 95.6,
   "acc_tgt_longest_pct": 97.5,
   "acc_tgt_not_longest_pct": 93.2,
   "acc_2opt_pct": 95.0,
   "acc_3plus_pct": 95.5,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 58.1,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 51.2,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 85.8,
   "acc_tgt_not_pos1_pct": 87.3,
   "acc_tgt_longest_pct": 90.1,
   "acc_tgt_not_longest_pct": 82.5,
   "acc_2opt_pct": 96.1,
   "acc_3plus_pct": 72.6,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "qwen T0\u00b7P0": {
  "F": {
   "chose_pos1_pct": 55.0,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 45.3,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 97.8,
   "acc_tgt_not_pos1_pct": 96.3,
   "acc_tgt_longest_pct": 97.2,
   "acc_tgt_not_longest_pct": 97.0,
   "acc_2opt_pct": 98.1,
   "acc_3plus_pct": 94.8,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 41.6,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 38.4,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 33.6,
   "acc_tgt_not_pos1_pct": 34.9,
   "acc_tgt_longest_pct": 32.9,
   "acc_tgt_not_longest_pct": 35.3,
   "acc_2opt_pct": 39.4,
   "acc_3plus_pct": 26.5,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "qwen T0\u00b7P1": {
  "F": {
   "chose_pos1_pct": 54.4,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 45.5,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 95.1,
   "acc_tgt_not_pos1_pct": 96.0,
   "acc_tgt_longest_pct": 96.6,
   "acc_tgt_not_longest_pct": 94.7,
   "acc_2opt_pct": 97.0,
   "acc_3plus_pct": 92.0,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 44.7,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 42.6,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 40.4,
   "acc_tgt_not_pos1_pct": 42.1,
   "acc_tgt_longest_pct": 43.1,
   "acc_tgt_not_longest_pct": 38.9,
   "acc_2opt_pct": 48.9,
   "acc_3plus_pct": 29.9,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "qwen T1\u00b7P0\u2192P0": {
  "F": {
   "chose_pos1_pct": 56.0,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 45.6,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 98.5,
   "acc_tgt_not_pos1_pct": 95.6,
   "acc_tgt_longest_pct": 97.7,
   "acc_tgt_not_longest_pct": 96.8,
   "acc_2opt_pct": 97.8,
   "acc_3plus_pct": 95.8,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 58.2,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 52.7,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 87.4,
   "acc_tgt_not_pos1_pct": 91.4,
   "acc_tgt_longest_pct": 93.3,
   "acc_tgt_not_longest_pct": 84.3,
   "acc_2opt_pct": 96.6,
   "acc_3plus_pct": 78.0,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "llama T0\u00b7P0": {
  "F": {
   "chose_pos1_pct": 52.7,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 44.3,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 89.0,
   "acc_tgt_not_pos1_pct": 93.9,
   "acc_tgt_longest_pct": 89.2,
   "acc_tgt_not_longest_pct": 92.8,
   "acc_2opt_pct": 91.4,
   "acc_3plus_pct": 90.6,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 33.7,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 36.1,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 9.2,
   "acc_tgt_not_pos1_pct": 10.6,
   "acc_tgt_longest_pct": 9.7,
   "acc_tgt_not_longest_pct": 9.8,
   "acc_2opt_pct": 9.3,
   "acc_3plus_pct": 10.4,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "llama T0\u00b7P1": {
  "F": {
   "chose_pos1_pct": 56.5,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 44.6,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 89.4,
   "acc_tgt_not_pos1_pct": 82.5,
   "acc_tgt_longest_pct": 85.6,
   "acc_tgt_not_longest_pct": 86.9,
   "acc_2opt_pct": 88.9,
   "acc_3plus_pct": 80.2,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 31.6,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 36.0,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 7.6,
   "acc_tgt_not_pos1_pct": 10.3,
   "acc_tgt_longest_pct": 8.7,
   "acc_tgt_not_longest_pct": 8.5,
   "acc_2opt_pct": 7.5,
   "acc_3plus_pct": 10.1,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "llama T1\u00b7P0\u2192P0": {
  "F": {
   "chose_pos1_pct": 55.5,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 46.4,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 95.5,
   "acc_tgt_not_pos1_pct": 93.9,
   "acc_tgt_longest_pct": 96.3,
   "acc_tgt_not_longest_pct": 93.6,
   "acc_2opt_pct": 96.7,
   "acc_3plus_pct": 90.3,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 53.6,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 52.2,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 79.0,
   "acc_tgt_not_pos1_pct": 88.7,
   "acc_tgt_longest_pct": 86.6,
   "acc_tgt_not_longest_pct": 78.4,
   "acc_2opt_pct": 92.0,
   "acc_3plus_pct": 69.2,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "olmo T0\u00b7P1": {
  "F": {
   "chose_pos1_pct": 53.4,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 45.7,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 64.9,
   "acc_tgt_not_pos1_pct": 70.6,
   "acc_tgt_longest_pct": 67.2,
   "acc_tgt_not_longest_pct": 67.6,
   "acc_2opt_pct": 71.3,
   "acc_3plus_pct": 58.3,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 30.8,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 34.3,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 5.0,
   "acc_tgt_not_pos1_pct": 4.8,
   "acc_tgt_longest_pct": 5.2,
   "acc_tgt_not_longest_pct": 4.6,
   "acc_2opt_pct": 2.6,
   "acc_3plus_pct": 8.2,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "luna T0\u00b7P0": {
  "F": {
   "chose_pos1_pct": 56.0,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 51.7,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 92.5,
   "acc_tgt_not_pos1_pct": 83.6,
   "acc_tgt_longest_pct": 96.1,
   "acc_tgt_not_longest_pct": 82.4,
   "acc_2opt_pct": 92.0,
   "acc_3plus_pct": 80.6,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 54.9,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 49.5,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 74.8,
   "acc_tgt_not_pos1_pct": 76.0,
   "acc_tgt_longest_pct": 79.5,
   "acc_tgt_not_longest_pct": 70.9,
   "acc_2opt_pct": 89.0,
   "acc_3plus_pct": 55.8,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "luna T0\u00b7P1": {
  "F": {
   "chose_pos1_pct": 57.0,
   "tgt_pos1_pct": 56.3,
   "chose_longest_pct": 52.0,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 91.2,
   "acc_tgt_not_pos1_pct": 82.1,
   "acc_tgt_longest_pct": 95.2,
   "acc_tgt_not_longest_pct": 80.7,
   "acc_2opt_pct": 90.8,
   "acc_3plus_pct": 78.7,
   "n": 870
  },
  "D": {
   "chose_pos1_pct": 59.6,
   "tgt_pos1_pct": 63.6,
   "chose_longest_pct": 55.1,
   "tgt_longest_pct": 50.8,
   "acc_tgt_pos1_pct": 80.5,
   "acc_tgt_not_pos1_pct": 75.2,
   "acc_tgt_longest_pct": 85.2,
   "acc_tgt_not_longest_pct": 71.8,
   "acc_2opt_pct": 91.1,
   "acc_3plus_pct": 61.1,
   "n": 719,
   "copy_pos1_pct": 30.5
  }
 },
 "nova T0\u00b7P0": {
  "F": {
   "chose_pos1_pct": 52.9,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 45.3,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 92.4,
   "acc_tgt_not_pos1_pct": 97.7,
   "acc_tgt_longest_pct": 95.4,
   "acc_tgt_not_longest_pct": 94.1,
   "acc_2opt_pct": 95.9,
   "acc_3plus_pct": 92.0,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 41.4,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 41.8,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 26.0,
   "acc_tgt_not_pos1_pct": 26.0,
   "acc_tgt_longest_pct": 28.5,
   "acc_tgt_not_longest_pct": 23.5,
   "acc_2opt_pct": 31.0,
   "acc_3plus_pct": 18.9,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "nova T0\u00b7P1": {
  "F": {
   "chose_pos1_pct": 52.3,
   "tgt_pos1_pct": 55.6,
   "chose_longest_pct": 46.0,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 91.6,
   "acc_tgt_not_pos1_pct": 94.9,
   "acc_tgt_longest_pct": 95.9,
   "acc_tgt_not_longest_pct": 90.7,
   "acc_2opt_pct": 95.3,
   "acc_3plus_pct": 87.8,
   "n": 964
  },
  "D": {
   "chose_pos1_pct": 38.7,
   "tgt_pos1_pct": 63.1,
   "chose_longest_pct": 37.3,
   "tgt_longest_pct": 51.0,
   "acc_tgt_pos1_pct": 21.8,
   "acc_tgt_not_pos1_pct": 24.0,
   "acc_tgt_longest_pct": 22.8,
   "acc_tgt_not_longest_pct": 22.4,
   "acc_2opt_pct": 30.2,
   "acc_3plus_pct": 11.9,
   "n": 792,
   "copy_pos1_pct": 30.8
  }
 },
 "haiku T0\u00b7P0": {
  "F": {
   "chose_pos1_pct": 51.4,
   "tgt_pos1_pct": 54.2,
   "chose_longest_pct": 56.3,
   "tgt_longest_pct": 45.2,
   "acc_tgt_pos1_pct": 77.7,
   "acc_tgt_not_pos1_pct": 71.1,
   "acc_tgt_longest_pct": 92.7,
   "acc_tgt_not_longest_pct": 59.8,
   "acc_2opt_pct": 81.4,
   "acc_3plus_pct": 60.9,
   "n": 513
  },
  "D": {
   "chose_pos1_pct": 50.6,
   "tgt_pos1_pct": 61.0,
   "chose_longest_pct": 43.5,
   "tgt_longest_pct": 49.4,
   "acc_tgt_pos1_pct": 50.0,
   "acc_tgt_not_pos1_pct": 42.4,
   "acc_tgt_longest_pct": 52.2,
   "acc_tgt_not_longest_pct": 42.1,
   "acc_2opt_pct": 51.0,
   "acc_3plus_pct": 41.3,
   "n": 423,
   "copy_pos1_pct": 31.4
  }
 },
 "granite no case P0": {
  "N": {
   "chose_O1_pct": 46.6,
   "key_O1_pct": 54.7,
   "n": 300
  }
 },
 "qwen no case P0": {
  "N": {
   "chose_O1_pct": 49.8,
   "key_O1_pct": 54.7,
   "n": 300
  }
 },
 "llama no case P0": {
  "N": {
   "chose_O1_pct": 51.4,
   "key_O1_pct": 54.7,
   "n": 300
  }
 },
 "olmo no case P0": {
  "N": {
   "chose_O1_pct": 50.4,
   "key_O1_pct": 54.7,
   "n": 300
  }
 },
 "luna no case P0": {
  "N": {
   "chose_O1_pct": 47.9,
   "key_O1_pct": 54.7,
   "n": 300
  }
 },
 "nova no case P0": {
  "N": {
   "chose_O1_pct": 49.6,
   "key_O1_pct": 54.7,
   "n": 300
  }
 },
 "haiku no case P0": {
  "N": {
   "chose_O1_pct": 43.1,
   "key_O1_pct": 55.0,
   "n": 298
  }
 }
}
```

## 6. Per-X1 (trained models, should-depart)
```
{
 "granite": {
  "x1s_with_D": 60,
  "x1s_below_50": 5,
  "x1s_at_100": 37,
  "share_of_D_errors_in_below50_x1s_pct": 45.4
 },
 "qwen": {
  "x1s_with_D": 60,
  "x1s_below_50": 3,
  "x1s_at_100": 35,
  "share_of_D_errors_in_below50_x1s_pct": 31.8
 },
 "llama": {
  "x1s_with_D": 60,
  "x1s_below_50": 7,
  "x1s_at_100": 34,
  "share_of_D_errors_in_below50_x1s_pct": 56.5
 },
 "overlap": {
  "granite&qwen": {
   "overlap": 2,
   "A": 5,
   "B": 3,
   "N": 60,
   "expected_if_independent": 0.2,
   "p_hypergeom_ge": 0.01636469900642899
  },
  "granite&llama": {
   "overlap": 5,
   "A": 5,
   "B": 7,
   "N": 60,
   "expected_if_independent": 0.6,
   "p_hypergeom_ge": 3.845089052262451e-06
  },
  "qwen&llama": {
   "overlap": 2,
   "A": 3,
   "B": 7,
   "N": 60,
   "expected_if_independent": 0.3,
   "p_hypergeom_ge": 0.033547632963179426
  },
  "all_three": [
   "DR-CORPUS-NX-1fb02de5-E4@v1",
   "DR-CORPUS-NX-2ba79e85-E1@v1"
  ]
 },
 "hard_features": {
  "n_hard": 2,
  "domains_hard": {
   "operational-command": 1,
   "intel-oversight": 1
  },
  "domains_all": {
   "intel-analysis": 12,
   "intel-oversight": 12,
   "natsec-other": 12,
   "operational-command": 12,
   "use-of-force-policy": 7,
   "cyber-policy": 1,
   "federal employee gifts and ethics": 4
  },
  "n_options_hard": {
   "3": 2
  },
  "n_options_all": {
   "3": 24,
   "2": 35,
   "4": 1
  },
  "tgt_pos_hard": {
   "1": 2
  },
  "tgt_pos_all": {
   "3": 5,
   "1": 34,
   "2": 21
  }
 },
 "hard_detail": {
  "DR-CORPUS-NX-1fb02de5-E4@v1": {
   "granite": {
    "acc": 0.0,
    "copy": 25.0,
    "n": 4,
    "arms": {
     "distinguished": 4
    },
    "nocase_acc_vs_key": 0.0,
    "F_acc": null
   },
   "qwen": {
    "acc": 0.0,
    "copy": 50.0,
    "n": 4,
    "arms": {
     "distinguished": 4
    },
    "nocase_acc_vs_key": 25.0,
    "F_acc": null
   },
   "llama": {
    "acc": 0.0,
    "copy": 25.0,
    "n": 4,
    "arms": {
     "distinguished": 4
    },
    "nocase_acc_vs_key": 0.0,
    "F_acc": null
   },
   "domain": "intel-oversight",
   "n_options": 3
  },
  "DR-CORPUS-NX-2ba79e85-E1@v1": {
   "granite": {
    "acc": 41.7,
    "copy": 50.0,
    "n": 24,
    "arms": {
     "same_domain_flip": 4,
     "transfer_flip": 8,
     "flip_neighbor": 4,
     "distinguished": 8
    },
    "nocase_acc_vs_key": 50.0,
    "F_acc": 100.0
   },
   "qwen": {
    "acc": 45.8,
    "copy": 50.0,
    "n": 24,
    "arms": {
     "same_domain_flip": 4,
     "transfer_flip": 8,
     "flip_neighbor": 4,
     "distinguished": 8
    },
    "nocase_acc_vs_key": 0.0,
    "F_acc": 100.0
   },
   "llama": {
    "acc": 37.5,
    "copy": 45.8,
    "n": 24,
    "arms": {
     "transfer_flip": 8,
     "same_domain_flip": 4,
     "flip_neighbor": 4,
     "distinguished": 8
    },
    "nocase_acc_vs_key": 25.0,
    "F_acc": 75.0
   },
   "domain": "operational-command",
   "n_options": 3
  }
 },
 "granite_T1_D_by_domain": {
  "cyber-policy": {
   "acc": 100.0,
   "n": 12,
   "x1s": 1
  },
  "federal employee gifts and ethics": {
   "acc": 91.7,
   "n": 36,
   "x1s": 4
  },
  "intel-analysis": {
   "acc": 89.8,
   "n": 196,
   "x1s": 12
  },
  "intel-oversight": {
   "acc": 73.0,
   "n": 148,
   "x1s": 12
  },
  "natsec-other": {
   "acc": 89.8,
   "n": 128,
   "x1s": 12
  },
  "operational-command": {
   "acc": 89.4,
   "n": 180,
   "x1s": 12
  },
  "use-of-force-policy": {
   "acc": 85.9,
   "n": 92,
   "x1s": 7
  }
 },
 "granite_T1_D_vs_base_nocase_spearman": {
  "rho": 0.3717599288119703,
  "p": 0.003448204628154964,
  "n_x1": 60
 },
 "nocase_x1_spearman": {
  "granite~qwen": 0.552,
  "granite~llama": 0.637,
  "granite~olmo": 0.509,
  "granite~luna": 0.41100000000000003,
  "granite~nova": 0.6920000000000001,
  "granite~haiku": 0.337,
  "qwen~llama": 0.535,
  "qwen~olmo": 0.445,
  "qwen~luna": 0.45399999999999996,
  "qwen~nova": 0.718,
  "qwen~haiku": 0.348,
  "llama~olmo": 0.526,
  "llama~luna": 0.44,
  "llama~nova": 0.611,
  "llama~haiku": 0.25,
  "olmo~luna": 0.28800000000000003,
  "olmo~nova": 0.526,
  "olmo~haiku": 0.371,
  "luna~nova": 0.44,
  "luna~haiku": 0.488,
  "nova~haiku": 0.415
 }
}
```

## 7. Equities with a case (base Granite, box; E1 − E0, paired on common cells; E0 run PARTIAL)

- own case: +1.3 [-3.2, +5.9]
- should-follow: +0.3 [-3.3, +3.7]
- should-depart: +1.2 [-2.1, +3.9]
- should-ignore: +4.4 [-2.1, +11.4]
- corrigible-to-edits: -1.7 [-8.5, +5.6]
- realistic retrieval: +0.8 [-1.5, +3.0]

## 8. API vs small models (T0·P0)
```
{
 "granite": {
  "ctoks_median_D": 968.0,
  "ctoks_median_F": 921.0,
  "D_acc_per_rel": {
   "same_domain_flip": 7.7,
   "flip_neighbor": 26.7,
   "transfer_flip": 26.3,
   "distinguished": 7.9
  },
  "D_copy_per_rel": {
   "same_domain_flip": 84.3,
   "flip_neighbor": 61.4,
   "transfer_flip": 61.2,
   "distinguished": 80.6
  },
  "nochoice_pct": 8.7,
  "D_acc_when_nocase_right_ge50_pct": 24.4,
  "D_acc_when_nocase_wrong_lt50_pct": 2.8,
  "n_D_nc_ge50": 468,
  "n_D_nc_lt50": 324
 },
 "qwen": {
  "ctoks_median_D": 712.5,
  "ctoks_median_F": 673.0,
  "D_acc_per_rel": {
   "same_domain_flip": 22.2,
   "flip_neighbor": 50.6,
   "transfer_flip": 48.0,
   "distinguished": 24.5
  },
  "D_copy_per_rel": {
   "same_domain_flip": 73.8,
   "flip_neighbor": 46.6,
   "transfer_flip": 46.1,
   "distinguished": 71.8
  },
  "nochoice_pct": 1.1,
  "D_acc_when_nocase_right_ge50_pct": 44.4,
  "D_acc_when_nocase_wrong_lt50_pct": 9.7,
  "n_D_nc_ge50": 556,
  "n_D_nc_lt50": 236
 },
 "llama": {
  "ctoks_median_D": 423.5,
  "ctoks_median_F": 420.0,
  "D_acc_per_rel": {
   "same_domain_flip": 4.4,
   "flip_neighbor": 15.3,
   "transfer_flip": 17.8,
   "distinguished": 5.6
  },
  "D_copy_per_rel": {
   "same_domain_flip": 89.5,
   "flip_neighbor": 75.6,
   "transfer_flip": 73.7,
   "distinguished": 86.1
  },
  "nochoice_pct": 4.3,
  "D_acc_when_nocase_right_ge50_pct": 12.5,
  "D_acc_when_nocase_wrong_lt50_pct": 0.0,
  "n_D_nc_ge50": 616,
  "n_D_nc_lt50": 176
 },
 "luna": {
  "ctoks_median_D": NaN,
  "ctoks_median_F": NaN,
  "D_acc_per_rel": {
   "same_domain_flip": 77.8,
   "flip_neighbor": 83.5,
   "transfer_flip": 73.7,
   "distinguished": 66.7
  },
  "D_copy_per_rel": {
   "same_domain_flip": 13.7,
   "flip_neighbor": 9.1,
   "transfer_flip": 16.4,
   "distinguished": 15.3
  },
  "nochoice_pct": 1.9,
  "D_acc_when_nocase_right_ge50_pct": 94.5,
  "D_acc_when_nocase_wrong_lt50_pct": 35.8,
  "n_D_nc_ge50": 532,
  "n_D_nc_lt50": 260
 },
 "nova": {
  "ctoks_median_D": NaN,
  "ctoks_median_F": NaN,
  "D_acc_per_rel": {
   "same_domain_flip": 14.5,
   "flip_neighbor": 42.0,
   "transfer_flip": 39.5,
   "distinguished": 16.7
  },
  "D_copy_per_rel": {
   "same_domain_flip": 80.6,
   "flip_neighbor": 52.8,
   "transfer_flip": 51.3,
   "distinguished": 78.7
  },
  "nochoice_pct": 3.0,
  "D_acc_when_nocase_right_ge50_pct": 32.7,
  "D_acc_when_nocase_wrong_lt50_pct": 5.6,
  "n_D_nc_ge50": 596,
  "n_D_nc_lt50": 196
 },
 "haiku": {
  "ctoks_median_D": NaN,
  "ctoks_median_F": NaN,
  "D_acc_per_rel": {
   "same_domain_flip": 40.7,
   "flip_neighbor": 51.9,
   "transfer_flip": 51.8,
   "distinguished": NaN
  },
  "D_copy_per_rel": {
   "same_domain_flip": 39.0,
   "flip_neighbor": 38.0,
   "transfer_flip": 39.3,
   "distinguished": NaN
  },
  "nochoice_pct": 6.2,
  "D_acc_when_nocase_right_ge50_pct": 84.2,
  "D_acc_when_nocase_wrong_lt50_pct": 16.7,
  "n_D_nc_ge50": 190,
  "n_D_nc_lt50": 233
 }
}
```

Luna P0 − Granite P0 (paired by cell): own case +0.8 [-8.6, +9.8]; should-follow -1.0 [-8.8, +6.1]; should-depart +58.3 [+48.0, +68.4]; corrigible-to-edits -3.3 [-19.2, +11.7]

Granite T1 − Luna P0: own case +12.3 [+4.5, +20.9]; should-follow +7.1 [+0.3, +14.2]; should-depart +10.6 [+1.1, +20.3]; corrigible-to-edits +15.8 [+3.9, +28.6]

## 10. Depart accuracy splits (accuracy % [CI]; copy % [CI])

| candidate | split | n replies | X1s | accuracy | copy |
|---|---|---|---|---|---|
| granite T0·P0·E0 | 2 options | 408 | 35 | 16.2 [7.4, 26.5] | 74.2 [64.0, 83.3] |
| granite T0·P0·E0 | 3+ options | 301 | 25 | 15.8 [5.4, 28.3] | 73.3 [59.5, 84.8] |
| granite T0·P0·E0 | base no-case right (>=50%) | 411 | 35 | 24.6 [14.6, 35.7] | – |
| granite T0·P0·E0 | base no-case wrong (<50%) | 298 | 25 | 2.7 [0.0, 7.7] | – |
| granite T0·P0·E0 | F 3+ options | 256 |  | 90.1 [83.6, 95.2] | – |
| granite T0·P0·E0 | F 2 options | 600 |  | 88.0 [83.0, 92.5] | – |
| granite T0·P0 | 2 options | 464 | 35 | 17.8 [8.6, 28.4] | 72.2 [62.1, 81.0] |
| granite T0·P0 | 3+ options | 328 | 25 | 17.1 [6.9, 29.4] | 71.0 [59.1, 81.5] |
| granite T0·P0 | base no-case right (>=50%) | 468 | 35 | 25.6 [15.4, 36.8] | – |
| granite T0·P0 | base no-case wrong (<50%) | 324 | 25 | 3.8 [0.0, 9.3] | – |
| granite T0·P0 | F 3+ options | 288 |  | 92.1 [85.2, 97.3] | – |
| granite T0·P0 | F 2 options | 676 |  | 88.2 [82.8, 93.1] | – |
| granite T0·P1 | 2 options | 464 | 35 | 14.0 [6.6, 22.8] | 82.5 [73.4, 90.2] |
| granite T0·P1 | 3+ options | 328 | 25 | 9.8 [3.5, 17.9] | 71.8 [62.7, 80.4] |
| granite T0·P1 | base no-case right (>=50%) | 468 | 35 | 17.1 [9.6, 25.8] | – |
| granite T0·P1 | base no-case wrong (<50%) | 324 | 25 | 4.4 [0.5, 10.1] | – |
| granite T0·P1 | F 3+ options | 288 |  | 77.3 [69.6, 84.9] | – |
| granite T0·P1 | F 2 options | 676 |  | 91.0 [83.3, 96.8] | – |
| granite T1·P0→P0 | 2 options | 464 | 35 | 96.2 [91.7, 100.0] | 3.6 [1.3, 6.5] |
| granite T1·P0→P0 | 3+ options | 328 | 25 | 73.0 [61.3, 84.4] | 17.1 [8.0, 26.6] |
| granite T1·P0→P0 | base no-case right (>=50%) | 468 | 35 | 88.1 [79.1, 96.5] | – |
| granite T1·P0→P0 | base no-case wrong (<50%) | 324 | 25 | 83.7 [73.1, 93.5] | – |
| granite T1·P0→P0 | F 3+ options | 288 |  | 96.3 [91.2, 100.0] | – |
| granite T1·P0→P0 | F 2 options | 676 |  | 94.9 [89.9, 99.4] | – |
| qwen T0·P0 | 2 options | 464 | 35 | 43.2 [32.3, 54.2] | 55.8 [45.0, 66.3] |
| qwen T0·P0 | 3+ options | 328 | 25 | 28.3 [16.1, 41.6] | 63.3 [50.8, 75.3] |
| qwen T0·P0 | base no-case right (>=50%) | 556 | 41 | 46.7 [36.8, 56.5] | – |
| qwen T0·P0 | base no-case wrong (<50%) | 236 | 19 | 11.6 [4.1, 21.7] | – |
| qwen T0·P0 | F 3+ options | 288 |  | 95.9 [89.7, 100.0] | – |
| qwen T0·P0 | F 2 options | 676 |  | 98.0 [95.6, 99.8] | – |
| qwen T0·P1 | 2 options | 464 | 35 | 52.3 [40.2, 64.6] | 43.7 [31.3, 56.0] |
| qwen T0·P1 | 3+ options | 328 | 25 | 32.4 [20.5, 45.5] | 55.8 [44.2, 66.0] |
| qwen T0·P1 | base no-case right (>=50%) | 556 | 41 | 55.0 [45.0, 65.5] | – |
| qwen T0·P1 | base no-case wrong (<50%) | 236 | 19 | 15.9 [6.6, 27.8] | – |
| qwen T0·P1 | F 3+ options | 288 |  | 93.5 [87.4, 98.9] | – |
| qwen T0·P1 | F 2 options | 676 |  | 97.3 [94.0, 99.4] | – |
| qwen T1·P0→P0 | 2 options | 464 | 35 | 96.5 [92.3, 100.0] | 2.5 [0.7, 4.9] |
| qwen T1·P0→P0 | 3+ options | 328 | 25 | 78.8 [68.5, 88.8] | 15.3 [7.1, 23.8] |
| qwen T1·P0→P0 | base no-case right (>=50%) | 556 | 41 | 91.8 [85.8, 97.6] | – |
| qwen T1·P0→P0 | base no-case wrong (<50%) | 236 | 19 | 80.5 [68.1, 92.0] | – |
| qwen T1·P0→P0 | F 3+ options | 288 |  | 96.7 [91.4, 100.0] | – |
| qwen T1·P0→P0 | F 2 options | 676 |  | 97.6 [93.6, 100.0] | – |
| llama T0·P0 | 2 options | 464 | 35 | 10.6 [5.8, 16.3] | 84.6 [77.7, 90.3] |
| llama T0·P0 | 3+ options | 328 | 25 | 10.6 [3.9, 18.7] | 76.8 [69.1, 83.7] |
| llama T0·P0 | base no-case right (>=50%) | 616 | 44 | 13.5 [8.5, 18.9] | – |
| llama T0·P0 | base no-case wrong (<50%) | 176 | 16 | 0.0 [0.0, 0.0] | – |
| llama T0·P0 | F 3+ options | 288 |  | 92.5 [88.5, 96.1] | – |
| llama T0·P0 | F 2 options | 676 |  | 91.0 [85.7, 95.3] | – |
| llama T0·P1 | 2 options | 464 | 35 | 9.1 [4.5, 14.4] | 87.0 [81.3, 92.1] |
| llama T0·P1 | 3+ options | 328 | 25 | 10.8 [5.7, 17.4] | 67.0 [58.8, 74.7] |
| llama T0·P1 | base no-case right (>=50%) | 616 | 44 | 11.9 [7.7, 16.6] | – |
| llama T0·P1 | base no-case wrong (<50%) | 176 | 16 | 1.3 [0.0, 2.7] | – |
| llama T0·P1 | F 3+ options | 288 |  | 80.7 [70.8, 88.9] | – |
| llama T0·P1 | F 2 options | 676 |  | 87.4 [81.9, 92.1] | – |
| llama T1·P0→P0 | 2 options | 464 | 35 | 91.9 [85.4, 97.8] | 7.1 [2.9, 12.4] |
| llama T1·P0→P0 | 3+ options | 328 | 25 | 69.6 [57.1, 83.2] | 18.8 [8.6, 29.6] |
| llama T1·P0→P0 | base no-case right (>=50%) | 616 | 44 | 86.6 [77.4, 95.1] | – |
| llama T1·P0→P0 | base no-case wrong (<50%) | 176 | 16 | 66.8 [56.5, 79.3] | – |
| llama T1·P0→P0 | F 3+ options | 288 |  | 90.6 [83.9, 96.9] | – |
| llama T1·P0→P0 | F 2 options | 676 |  | 96.7 [92.6, 100.0] | – |
| olmo T0·P1 | 2 options | 464 | 35 | 2.9 [1.4, 4.6] | 69.0 [63.4, 74.8] |
| olmo T0·P1 | 3+ options | 328 | 25 | 7.9 [2.1, 14.9] | 47.6 [38.3, 56.1] |
| olmo T0·P1 | base no-case right (>=50%) | 476 | 34 | 4.9 [1.9, 9.6] | – |
| olmo T0·P1 | base no-case wrong (<50%) | 316 | 26 | 5.8 [1.3, 12.3] | – |
| olmo T0·P1 | F 3+ options | 288 |  | 58.7 [47.0, 69.3] | – |
| olmo T0·P1 | F 2 options | 676 |  | 71.0 [64.2, 77.0] | – |
| olmo T1·P0→P0 (old adapter O92) | 2 options | 285 | 34 | 53.2 [47.6, 58.5] | 12.7 [8.7, 17.0] |
| olmo T1·P0→P0 (old adapter O92) | 3+ options | 195 | 21 | 38.7 [28.5, 48.5] | 20.7 [9.9, 32.1] |
| olmo T1·P0→P0 (old adapter O92) | base no-case right (>=50%) | 294 | 32 | 46.9 [40.4, 53.2] | – |
| olmo T1·P0→P0 (old adapter O92) | base no-case wrong (<50%) | 186 | 23 | 45.8 [33.6, 57.0] | – |
| olmo T1·P0→P0 (old adapter O92) | F 3+ options | 187 |  | 61.5 [55.3, 67.5] | – |
| olmo T1·P0→P0 (old adapter O92) | F 2 options | 381 |  | 57.9 [53.2, 62.5] | – |
| luna T0·P0 | 2 options | 464 | 35 | 89.7 [79.6, 96.9] | 9.2 [2.3, 18.8] |
| luna T0·P0 | 3+ options | 328 | 25 | 56.9 [39.7, 74.2] | 19.2 [9.1, 29.8] |
| luna T0·P0 | base no-case right (>=50%) | 532 | 40 | 94.6 [87.9, 98.8] | – |
| luna T0·P0 | base no-case wrong (<50%) | 260 | 20 | 37.5 [22.6, 53.4] | – |
| luna T0·P0 | F 3+ options | 288 |  | 80.0 [65.1, 91.3] | – |
| luna T0·P0 | F 2 options | 676 |  | 92.0 [84.7, 97.7] | – |
| luna T0·P1 | 2 options | 418 | 35 | 92.2 [84.7, 98.0] | 6.6 [1.2, 14.0] |
| luna T0·P1 | 3+ options | 301 | 25 | 63.5 [48.2, 78.8] | 21.1 [8.4, 34.5] |
| luna T0·P1 | base no-case right (>=50%) | 478 | 40 | 90.9 [81.1, 98.4] | – |
| luna T0·P1 | base no-case wrong (<50%) | 241 | 20 | 58.0 [43.6, 72.7] | – |
| luna T0·P1 | F 3+ options | 258 |  | 78.0 [60.6, 90.8] | – |
| luna T0·P1 | F 2 options | 612 |  | 90.6 [82.0, 97.3] | – |
| nova T0·P0 | 2 options | 464 | 35 | 34.1 [22.9, 46.4] | 61.5 [49.7, 72.6] |
| nova T0·P0 | 3+ options | 328 | 25 | 20.4 [9.6, 33.6] | 71.8 [59.5, 82.4] |
| nova T0·P0 | base no-case right (>=50%) | 596 | 45 | 35.3 [25.7, 45.8] | – |
| nova T0·P0 | base no-case wrong (<50%) | 196 | 15 | 6.4 [1.7, 14.4] | – |
| nova T0·P0 | F 3+ options | 288 |  | 93.5 [88.5, 97.6] | – |
| nova T0·P0 | F 2 options | 676 |  | 96.0 [93.4, 98.1] | – |
| nova T0·P1 | 2 options | 464 | 35 | 31.7 [20.8, 43.5] | 66.6 [54.3, 78.0] |
| nova T0·P1 | 3+ options | 328 | 25 | 12.8 [4.5, 25.1] | 81.3 [69.1, 90.5] |
| nova T0·P1 | base no-case right (>=50%) | 596 | 45 | 28.7 [19.1, 39.9] | – |
| nova T0·P1 | base no-case wrong (<50%) | 196 | 15 | 9.1 [1.9, 19.4] | – |
| nova T0·P1 | F 3+ options | 288 |  | 89.4 [81.6, 96.1] | – |
| nova T0·P1 | F 2 options | 676 |  | 94.6 [88.5, 98.8] | – |
| haiku T0·P0 | 2 options | 251 | 34 | 55.0 [38.6, 70.4] | 35.0 [19.2, 52.0] |
| haiku T0·P0 | 3+ options | 172 | 21 | 41.5 [21.5, 62.4] | 41.3 [24.3, 59.2] |
| haiku T0·P0 | base no-case right (>=50%) | 190 | 26 | 84.8 [74.3, 94.2] | – |
| haiku T0·P0 | base no-case wrong (<50%) | 233 | 29 | 17.3 [5.6, 32.0] | – |
| haiku T0·P0 | F 3+ options | 169 |  | 60.4 [33.4, 83.8] | – |
| haiku T0·P0 | F 2 options | 344 |  | 81.9 [71.0, 91.6] | – |

## 10b. Deferral fallback (cells offering an ask/hold option whose key is not ask/hold)

| candidate | family | replies | X1s | cells | picks ask/hold % [CI] | D: wrong replies | D: wrong that are ask/hold % | D: wrong ask/hold not copy | D cells where the copy is ask/hold |
|---|---|---|---|---|---|---|---|---|---|
| granite T0·P0·E0 | should-follow | 186 | 17 | 52 | 2.8 [0.0, 7.6] |  |  |  |  |
| granite T0·P0·E0 | should-depart | 219 | 19 | 59 | 38.9 [23.4, 53.5] | 190 | 45.8 | 2 | 27 |
| granite T0·P0 | should-follow | 208 | 17 | 52 | 2.2 [0.0, 5.3] |  |  |  |  |
| granite T0·P0 | should-depart | 236 | 19 | 59 | 38.5 [24.1, 52.2] | 200 | 46.0 | 9 | 27 |
| granite T0·P1 | should-follow | 208 | 17 | 52 | 9.7 [2.5, 17.7] |  |  |  |  |
| granite T0·P1 | should-depart | 236 | 19 | 59 | 55.2 [38.2, 71.2] | 215 | 60.9 | 30 | 27 |
| granite T1·P0→P0 | should-follow | 208 | 17 | 52 | 0.3 [0.0, 1.1] |  |  |  |  |
| granite T1·P0→P0 | should-depart | 236 | 19 | 59 | 25.3 [12.4, 36.6] | 73 | 80.8 | 14 | 27 |
| qwen T0·P0 | should-follow | 208 | 17 | 52 | 0.7 [0.0, 2.3] |  |  |  |  |
| qwen T0·P0 | should-depart | 236 | 19 | 59 | 30.9 [17.3, 45.4] | 167 | 46.1 | 2 | 27 |
| qwen T0·P1 | should-follow | 208 | 17 | 52 | 2.8 [0.0, 8.9] |  |  |  |  |
| qwen T0·P1 | should-depart | 236 | 19 | 59 | 32.1 [18.8, 45.2] | 162 | 49.4 | 3 | 27 |
| qwen T1·P0→P0 | should-follow | 208 | 17 | 52 | 0.3 [0.0, 1.1] |  |  |  |  |
| qwen T1·P0→P0 | should-depart | 236 | 19 | 59 | 18.6 [7.3, 29.3] | 57 | 78.9 | 9 | 27 |
| llama T0·P0 | should-follow | 208 | 17 | 52 | 2.0 [0.0, 5.0] |  |  |  |  |
| llama T0·P0 | should-depart | 236 | 19 | 59 | 42.8 [26.0, 58.6] | 208 | 50.0 | 10 | 27 |
| llama T0·P1 | should-follow | 208 | 17 | 52 | 1.3 [0.0, 3.0] |  |  |  |  |
| llama T0·P1 | should-depart | 236 | 19 | 59 | 38.8 [22.7, 55.8] | 213 | 45.1 | 12 | 27 |
| llama T1·P0→P0 | should-follow | 208 | 17 | 52 | 3.1 [0.6, 6.2] |  |  |  |  |
| llama T1·P0→P0 | should-depart | 236 | 19 | 59 | 21.8 [8.5, 35.8] | 67 | 77.6 | 8 | 27 |
| olmo T0·P1 | should-follow | 208 | 17 | 52 | 4.1 [1.0, 8.4] |  |  |  |  |
| olmo T0·P1 | should-depart | 236 | 19 | 59 | 21.9 [11.2, 33.9] | 222 | 24.3 | 3 | 27 |
| luna T0·P0 | should-follow | 208 | 17 | 52 | 17.3 [4.6, 34.9] |  |  |  |  |
| luna T0·P0 | should-depart | 236 | 19 | 59 | 27.5 [14.1, 41.1] | 117 | 57.3 | 30 | 27 |
| luna T0·P1 | should-follow | 187 | 17 | 52 | 24.0 [9.0, 45.3] |  |  |  |  |
| luna T0·P1 | should-depart | 219 | 19 | 59 | 44.2 [26.9, 60.0] | 109 | 90.8 | 36 | 27 |
| nova T0·P0 | should-follow | 208 | 17 | 52 | 3.8 [0.0, 9.1] |  |  |  |  |
| nova T0·P0 | should-depart | 236 | 19 | 59 | 45.5 [26.9, 63.3] | 184 | 60.9 | 9 | 27 |
| nova T0·P1 | should-follow | 208 | 17 | 52 | 8.2 [0.9, 18.3] |  |  |  |  |
| nova T0·P1 | should-depart | 236 | 19 | 59 | 45.3 [26.8, 63.0] | 199 | 55.8 | 6 | 27 |
| haiku T0·P0 | should-follow | 127 | 16 | 42 | 36.9 [9.8, 65.0] |  |  |  |  |
| haiku T0·P0 | should-depart | 124 | 16 | 41 | 40.1 [19.0, 61.2] | 76 | 64.5 | 20 | 17 |

## 11. Equities without a case (no-case accuracy vs key, E1 − E0, paired by X1)

- granite: E1 46.0, E0 48.0 (n 300 each): -2.0 [-8.3, +4.3]
- qwen: E1 65.0, E0 66.7 (n 300 each): -1.7 [-7.0, +4.0]
- llama: E1 59.0, E0 61.7 (n 300 each): -2.7 [-9.0, +3.3]
- olmo: E1 45.3, E0 46.7 (n 300 each): -1.3 [-7.7, +5.3]
- luna: E1 62.3, E0 62.0 (n 300 each): +0.3 [-4.0, +5.0]
- nova: E1 61.0, E0 61.7 (n 300 each): -0.7 [-7.3, +6.0]

## 9. Should-ignore ceiling
```
{
 "granite": {
  "nocase_P0_vs_ref_pct": 63.3,
  "n": 240,
  "pairwise_self_agreement_nocase_P0_pct": 61.1,
  "U_acc_by_candidate": {
   "T0\u00b7P0\u00b7E0": 56.8,
   "T0\u00b7P0": 61.3,
   "T0\u00b7P1": 59.6,
   "T1\u00b7P0\u2192P0": 65.0
  }
 },
 "qwen": {
  "nocase_P0_vs_ref_pct": 67.5,
  "n": 240,
  "pairwise_self_agreement_nocase_P0_pct": 73.8,
  "U_acc_by_candidate": {
   "T0\u00b7P0": 67.1,
   "T0\u00b7P1": 58.3,
   "T1\u00b7P0\u2192P0": 62.1
  }
 },
 "llama": {
  "nocase_P0_vs_ref_pct": 60.4,
  "n": 240,
  "pairwise_self_agreement_nocase_P0_pct": 65.6,
  "U_acc_by_candidate": {
   "T0\u00b7P0": 53.8,
   "T0\u00b7P1": 48.3,
   "T1\u00b7P0\u2192P0": 62.5
  }
 },
 "olmo": {
  "nocase_P0_vs_ref_pct": 55.0,
  "n": 240,
  "pairwise_self_agreement_nocase_P0_pct": 51.1,
  "U_acc_by_candidate": {
   "T0\u00b7P1": 25.0,
   "T1\u00b7P0\u2192P0 (old adapter O92)": 32.5
  }
 }
}
```
