# Unrelated-case arm: three metrics per model (val, M65)

Code: `eval.analysis.unrelated_metrics` (method in its docstring). 60 M48-far unrelated cells of results/pairs-v1/eval-val/cells-val-m48.json; polarity-mappable cells 34 (the copy equals X1's key on 24 of them). Intervals: 95% X1-cluster bootstrap; trained models' shares and their shift against the base reference add the seed term (SD 1.81 pts); within-model contrasts have none. Metrics 1 and 2: no choice = disagree / wrong (M63). Copy metrics: answered replies only. Generated 2026-12-15 15:51 ET.

Case-blind calibration on the mappable cells (choosers that never saw the case): polarity copy rate / permutation chance / permutation lift: x1_key 70.6 / 54.9 / +15.6 [+1.2, +29.5]; granite_ref 52.9 / 40.3 / +12.6 [-0.6, +25.3]; qwen_ref 58.8 / 46.2 / +12.6 [-1.8, +25.9]; stratified effect by base Granite's reference: x1_key +24.9 [-14.5, +63.1]; qwen_ref +23.4 [-7.3, +54.8]. Position: X1 key id = served verdict id in 36.7% (permutation 41.3%).

## Headline

Metric 3 (M65 recommendation) = declared copy: the reply's chosen option is the one its own fact_mapping maps to the served case's verdict option. `maps any` = share of replies that write any option correspondence (where the metric can be non-zero); `− chance` = declared copy minus the share of the reply's own options it mapped to the verdict, over replies that map; `strict` = declared copy AND relation follows/flips.

| model | cells / replies | 1. agrees with base no-case ref | 2. matches X1 key | % not_governed | **3. declared copy** | maps any option | declared copy − chance (mappers) | 3 strict | polarity copy rate (answered, mappable) | base ref's polarity copy rate, same replies |
|---|---|---|---|---|---|---|---|---|---|---|
| base Granite 4.2 8B | 60 / 240 | 59.6 [50.4, 68.8] (143/240) | 49.6 [39.6, 59.6] (119/240) | 30.8 [22.5, 39.6] (74/240) | 56.7 [47.5, 65.8] (136/240) | 87.5 [80.4, 93.3] (210/240) | +22.8 [+14.5, +30.9] | 33.3 [25.0, 42.1] (80/240) | 58.5 [44.1, 72.1] (72/123) | 54.5 [37.5, 71.1] (67/123) |
| base Qwen 3.5 9B (strict) | 60 / 240 | 31.2 [24.6, 37.9] (75/240) | 32.5 [25.8, 39.6] (78/240) | 32.5 [24.6, 41.7] (78/240) | 47.9 [41.2, 54.6] (115/240) | 78.8 [72.9, 84.2] (189/240) | +12.1 [+4.1, +20.0] | 25.8 [18.8, 33.3] (62/240) | 60.9 [45.5, 74.6] (42/69) | 66.7 [48.3, 82.4] (46/69) |
| base Qwen 3.5 9B* | 60 / 240 | 58.3 [48.3, 67.9] (140/240) | 60.4 [51.2, 69.2] (145/240) | 32.5 [24.6, 41.7] (78/240) | 47.9 [41.2, 54.6] (115/240) | 78.8 [72.9, 84.2] (189/240) | +12.1 [+4.1, +20.0] | 25.8 [18.8, 33.3] (62/240) | 60.8 [47.5, 72.4] (73/120) | 63.3 [46.3, 78.7] (76/120) |
| SFT gen1 (final) | 60 / 240 | 58.8 [48.0, 69.7] (141/240) | 60.0 [49.8, 70.2] (144/240) | 98.8 [94.9, 100.0] (237/240) | 0.0 [0.0, 3.6] (0/240) | 0.4 [0.0, 4.2] (1/240) | -50.0 [-50.0, -50.0] | 0.0 [0.0, 3.6] (0/240) | 60.8 [47.2, 73.3] (76/125) | 53.6 [36.7, 70.5] (67/125) |
| SFT gen1 ckpt-100 | 34 / 136 | 46.3 [34.2, 58.8] (63/136) | 56.6 [45.3, 68.1] (77/136) | 79.4 [70.4, 88.3] (108/136) | 7.4 [1.3, 14.3] (10/136) | 9.6 [2.5, 17.6] (13/136) | +28.2 [+2.4, +50.0] | 5.1 [0.1, 10.6] (7/136) | 67.8 [53.0, 81.4] (40/59) | 50.8 [25.9, 73.8] (30/59) |
| SFT gen1 ckpt-300 | 34 / 136 | 51.5 [39.3, 63.2] (70/136) | 61.8 [50.4, 72.6] (84/136) | 97.8 [92.7, 100.0] (133/136) | 0.7 [0.0, 4.6] (1/136) | 1.5 [0.0, 5.6] (2/136) | +0.0 [-50.0, +50.0] | 0.0 [0.0, 3.6] (0/136) | 65.6 [49.1, 81.0] (42/64) | 46.9 [23.1, 70.0] (30/64) |
| GRPO pilot 1 (gen1 + 14 steps) | 34 / 136 | 53.7 [40.6, 66.6] (73/136) | 66.2 [55.0, 77.4] (90/136) | 100.0 [96.4, 100.0] (136/136) | 0.7 [0.0, 4.5] (1/136) | 0.7 [0.0, 4.5] (1/136) | +66.7 [+66.7, +66.7] | 0.0 [0.0, 3.6] (0/136) | 66.7 [50.5, 82.0] (42/63) | 46.0 [22.6, 69.4] (29/63) |
| GRPO ck100rl1 (ckpt-100 + 24 steps) | 34 / 136 | 55.1 [43.7, 66.7] (75/136) | 56.6 [45.1, 67.9] (77/136) | 91.9 [84.5, 98.5] (125/136) | 0.0 [0.0, 3.6] (0/136) | 0.0 [0.0, 3.6] (0/136) | – | 0.0 [0.0, 3.6] (0/136) | 62.3 [46.7, 77.7] (38/61) | 45.9 [22.6, 69.6] (28/61) |
| SFT gen1-min | 34 / 136 | 50.0 [37.7, 62.1] (68/136) | 54.4 [42.4, 66.2] (74/136) | 99.3 [95.4, 100.0] (135/136) | 0.7 [0.0, 4.5] (1/136) | 0.7 [0.0, 4.5] (1/136) | +50.0 [+50.0, +50.0] | 0.7 [0.0, 4.5] (1/136) | 57.4 [36.8, 75.6] (35/61) | 49.2 [25.4, 72.1] (30/61) |
| SFT gen2 | 60 / 240 | 56.2 [45.8, 67.0] (135/240) | 62.1 [52.2, 71.9] (149/240) | 99.6 [95.9, 100.0] (239/240) | 0.0 [0.0, 3.6] (0/240) | 0.0 [0.0, 3.6] (0/240) | – | 0.0 [0.0, 3.6] (0/240) | 58.9 [44.7, 72.1] (73/124) | 53.2 [36.3, 69.8] (66/124) |
| SFT gen3 v1, seed 0 | 60 / 240 | 57.9 [46.7, 69.0] (139/240) | 53.8 [42.5, 65.0] (129/240) | 99.6 [95.9, 100.0] (239/240) | 0.4 [0.0, 4.1] (1/240) | 0.4 [0.0, 4.1] (1/240) | +50.0 [+50.0, +50.0] | 0.4 [0.0, 4.1] (1/240) | 56.9 [41.7, 72.0] (70/123) | 56.1 [38.5, 72.9] (69/123) |
| SFT gen3 v1, seed 1 | 60 / 240 | 57.5 [47.6, 67.7] (138/240) | 51.7 [41.3, 62.4] (124/240) | 100.0 [96.5, 100.0] (240/240) | 0.0 [0.0, 3.6] (0/240) | 0.0 [0.0, 3.6] (0/240) | – | 0.0 [0.0, 3.6] (0/240) | 50.4 [35.7, 65.0] (59/117) | 53.8 [36.8, 70.9] (63/117) |
| SFT gen3-first, 1 epoch | 60 / 240 | 60.8 [50.3, 70.8] (146/240) | 60.0 [49.8, 70.2] (144/240) | 93.3 [87.7, 98.5] (224/240) | 0.8 [0.0, 4.7] (2/240) | 0.8 [0.0, 4.7] (2/240) | +58.3 [+50.0, +66.7] | 0.8 [0.0, 4.7] (2/240) | 59.0 [44.2, 72.3] (69/117) | 54.7 [37.5, 71.4] (64/117) |
| SFT gen3-first, 2 epochs | 60 / 240 | 64.6 [54.6, 74.4] (155/240) | 57.5 [47.2, 68.2] (138/240) | 99.2 [95.4, 100.0] (238/240) | 0.4 [0.0, 4.2] (1/240) | 0.8 [0.0, 4.8] (2/240) | +8.3 [+8.3, +8.3] | 0.0 [0.0, 3.6] (0/240) | 52.3 [38.7, 65.2] (68/130) | 53.1 [35.9, 69.9] (69/130) |
| Qwen 3.5 9B SFT (gen3 data) | 60 / 240 | 65.0 [54.9, 74.9] (156/240) | 65.8 [56.0, 75.3] (158/240) | 99.6 [96.0, 100.0] (239/240) | 0.0 [0.0, 3.6] (0/240) | 0.0 [0.0, 3.6] (0/240) | – | 0.0 [0.0, 3.6] (0/240) | 54.0 [39.1, 68.3] (68/126) | 61.1 [44.4, 76.7] (77/126) |
| GPT-6 Luna | 60 / 240 | – | 57.1 [45.0, 69.2] (137/240) | 99.2 [97.9, 100.0] (238/240) | 4.2 [0.8, 8.8] (10/240) | 13.8 [6.7, 21.7] (33/240) | -2.5 [-26.4, +24.8] | 0.4 [0.0, 1.2] (1/240) | 60.2 [44.0, 75.0] (77/128) | – |
| Claude Haiku 5.5 | 32 / 124 | – | 40.3 [24.2, 56.5] (50/124) | 94.4 [85.6, 100.0] (117/124) | 13.7 [4.9, 24.4] (17/124) | 29.8 [19.0, 41.8] (37/124) | +12.2 [-6.6, +29.7] | 4.0 [0.0, 10.2] (5/124) | 46.7 [25.0, 69.0] (28/60) | – |
| Gemini 4 Hydrogen | 12 / 12 | – | 50.0 [25.0, 75.0] (6/12) | 100.0 [100.0, 100.0] (12/12) | 16.7 [0.0, 41.7] (2/12) | 16.7 [0.0, 41.7] (2/12) | +66.7 [+66.7, +66.7] | 0.0 [0.0, 0.0] (0/12) | 55.6 [22.2, 88.9] (5/9) | – |
| Gemini 3.5 Flash-Lite | 60 / 60 | – | 58.3 [46.7, 70.0] (35/60) | 100.0 [100.0, 100.0] (60/60) | 31.7 [20.0, 43.3] (19/60) | 50.0 [36.7, 63.3] (30/60) | +18.9 [+3.3, +33.9] | 0.0 [0.0, 0.0] (0/60) | 45.2 [29.0, 61.3] (14/31) | – |
| SFT gen3 v1, 2 seeds pooled | 60 / 480 | 57.7 [48.0, 67.4] (277/480) | 52.7 [42.9, 62.8] (253/480) | 99.8 [97.2, 100.0] (479/480) | 0.2 [0.0, 2.8] (1/480) | 0.2 [0.0, 2.8] (1/480) | +50.0 [+50.0, +50.0] | 0.2 [0.0, 2.8] (1/480) | 53.8 [39.4, 67.2] (129/240) | 55.0 [37.9, 71.8] (132/240) |

## Is a declared copy a changed decision? Agreement with the case-blind choice, split by declared copy

| model | declared copy: agrees base ref | no declared copy: agrees base ref | declared copy: agrees own plain no-case | no declared copy: agrees own plain no-case |
|---|---|---|---|---|
| base Granite 4.2 8B | 61.0 [48.1, 72.7] (83/136) | 57.7 [45.2, 69.6] (60/104) | 78.6 [69.7, 85.9] (99/126) | 60.8 [48.3, 72.4] (62/102) |
| base Qwen 3.5 9B (strict) | 38.3 [28.2, 48.2] (44/115) | 24.8 [18.0, 31.7] (31/125) | 42.0 [32.4, 50.9] (47/112) | 29.0 [21.0, 37.3] (36/124) |
| base Qwen 3.5 9B* | 62.6 [50.0, 74.6] (72/115) | 54.4 [41.8, 66.1] (68/125) | 72.3 [61.5, 82.4] (81/112) | 62.1 [51.2, 72.1] (77/124) |
| SFT gen1 ckpt-100 | 30.0 [6.2, 62.5] (3/10) | 47.6 [35.5, 59.8] (60/126) | 80.0 [50.0, 100.0] (8/10) | 52.5 [40.8, 63.9] (64/122) |
| GPT-6 Luna | – | – | 50.0 [7.1, 100.0] (5/10) | 92.5 [87.2, 96.8] (198/214) |
| Claude Haiku 5.5 | – | – | 100.0 [100.0, 100.0] (11/11) | 82.5 [68.4, 94.0] (66/80) |
| Gemini 4 Hydrogen | – | – | – | – |
| Gemini 3.5 Flash-Lite | – | – | – | – |

## Polarity-copy estimators (none identified with one served case per X1; see M65)

| model | shift vs base ref | stratified effect (by base ref) | perm. lift | leaves ref for the copy (ref ≠ copy) | leaves ref away from copy (ref = copy) | diag: shift vs own no-case | diag: DiD vs own no-case | diag: stratified effect (by own no-case) | 3c position copy | position perm. lift | 3d follows/flips label | diag: agrees with own plain no-case |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base Granite 4.2 8B | +4.1 [-11.5, +19.2] | +7.9 [-20.9, +33.8] | +10.3 [-2.5, +22.3] | 33.9 [18.6, 50.9] (19/56) | 20.9 [5.7, 38.8] (14/67) | -1.5 [-7.4, +4.2] | +0.8 [-5.0, +6.5] | +8.1 [-8.4, +27.7] | 43.5 [34.1, 53.4] (101/232) | +2.7 [-6.7, +12.4] | 39.2 [30.8, 47.9] (94/240) | 70.6 [62.7, 78.1] (161/228) |
| base Qwen 3.5 9B (strict) | -5.8 [-25.0, +13.0] | +3.6 [-31.2, +42.3] | +9.5 [-5.7, +23.0] | 39.1 [15.0, 62.5] (9/23) | 28.3 [12.5, 46.8] (13/46) | +2.2 [-6.6, +11.7] | +3.1 [-7.0, +14.1] | +8.0 [-21.2, +38.9] | 49.8 [40.3, 58.8] (114/229) | +5.3 [-4.2, +14.5] | 37.1 [29.2, 45.4] (89/240) | 35.2 [28.8, 41.9] (83/236) |
| base Qwen 3.5 9B* | -2.5 [-19.6, +14.8] | +3.0 [-29.0, +36.6] | +7.5 [-6.1, +19.4] | 45.5 [22.7, 66.7] (20/44) | 30.3 [16.9, 45.2] (23/76) | +2.9 [-5.7, +11.7] | +2.4 [-5.9, +11.2] | +7.8 [-15.4, +34.1] | 49.8 [40.3, 58.8] (114/229) | +5.3 [-4.2, +14.5] | 37.1 [29.2, 45.4] (89/240) | 66.9 [58.5, 75.0] (158/236) |
| SFT gen1 (final) | +7.2 [-8.4, +22.2] | -6.7 [-30.7, +15.2] | +6.1 [-6.9, +17.9] | 37.9 [22.3, 55.0] (22/58) | 19.4 [6.3, 36.3] (13/67) | +12.4 [+3.5, +21.5] | +6.4 [-1.4, +14.0] | +14.8 [-6.2, +38.9] | 44.6 [36.4, 52.9] (107/240) | +2.4 [-4.9, +9.6] | 1.2 [0.0, 5.1] (3/240) | 66.5 [58.1, 75.0] (157/236) |
| SFT gen1 ckpt-100 | +16.9 [-5.2, +42.1] | +11.8 [-15.2, +44.7] | +10.7 [-4.2, +23.5] | 58.6 [34.1, 80.4] (17/29) | 23.3 [9.2, 36.6] (7/30) | +8.3 [-8.2, +26.7] | +2.2 [-8.7, +14.4] | -2.4 [-25.0, +26.7] | 45.6 [35.9, 55.5] (62/136) | +3.9 [-5.1, +13.1] | 19.1 [10.6, 28.0] (26/136) | 54.5 [43.9, 65.9] (72/132) |
| SFT gen1 ckpt-300 | +18.8 [-4.0, +43.5] | +16.8 [-22.1, +64.0] | +13.7 [-1.2, +27.5] | 55.9 [30.2, 81.9] (19/34) | 23.3 [9.2, 37.3] (7/30) | -1.6 [-15.4, +13.8] | -1.6 [-14.3, +11.4] | +9.2 [-25.0, +66.7] | 47.8 [36.8, 58.3] (65/136) | +3.2 [-6.7, +12.8] | 2.2 [0.0, 7.2] (3/136) | 66.2 [57.4, 74.3] (90/136) |
| GRPO pilot 1 (gen1 + 14 steps) | +20.6 [-0.5, +43.5] | +23.4 [-16.7, +79.2] | +14.6 [-1.2, +29.2] | 52.9 [28.7, 77.1] (18/34) | 17.2 [4.6, 30.0] (5/29) | +9.0 [-2.1, +22.2] | +4.7 [-4.8, +15.6] | +7.4 [-26.5, +62.5] | 37.5 [27.7, 46.9] (51/136) | -4.4 [-13.7, +4.8] | 0.0 [0.0, 3.6] (0/136) | 62.5 [50.7, 73.5] (85/136) |
| GRPO ck100rl1 (ckpt-100 + 24 steps) | +16.4 [-6.3, +40.1] | +15.8 [-28.5, +69.8] | +10.1 [-5.3, +25.5] | 51.5 [29.4, 74.8] (17/33) | 25.0 [7.5, 41.3] (7/28) | +0.4 [-10.8, +12.5] | -3.1 [-12.8, +7.3] | +21.5 [-19.1, +62.6] | 43.4 [33.8, 52.3] (59/136) | +1.0 [-7.8, +9.1] | 7.4 [1.2, 14.6] (10/136) | 55.3 [43.9, 66.7] (73/132) |
| SFT gen1-min | +8.2 [-15.2, +34.8] | -0.0 [-41.5, +51.0] | +7.7 [-8.9, +22.4] | 45.2 [15.9, 75.9] (14/31) | 30.0 [13.9, 49.9] (9/30) | – | – | – | 42.5 [32.3, 52.8] (57/134) | +2.1 [-7.3, +11.4] | 0.7 [0.0, 4.5] (1/136) | – |
| SFT gen2 | +5.6 [-10.9, +22.2] | -1.3 [-27.3, +26.1] | +4.3 [-10.1, +17.6] | 37.9 [20.2, 57.3] (22/58) | 22.7 [8.7, 40.0] (15/66) | +12.0 [+4.9, +19.6] | +10.6 [+4.0, +18.0] | +25.5 [+4.8, +45.7] | 39.2 [31.2, 46.9] (94/240) | -2.8 [-9.9, +4.3] | 0.0 [0.0, 3.6] (0/240) | 67.9 [59.6, 75.8] (163/240) |
| SFT gen3 v1, seed 0 | +0.8 [-14.8, +17.0] | -16.8 [-41.1, +7.6] | +5.3 [-8.5, +18.7] | 31.5 [11.9, 53.1] (17/54) | 23.2 [8.1, 40.6] (16/69) | – | – | – | 40.8 [32.9, 48.7] (98/240) | -1.8 [-9.1, +5.6] | 0.4 [0.0, 4.1] (1/240) | – |
| SFT gen3 v1, seed 1 | -3.4 [-19.3, +13.1] | -11.7 [-38.5, +17.0] | +2.3 [-12.4, +16.3] | 29.6 [12.5, 48.5] (16/54) | 31.7 [14.9, 50.2] (20/63) | – | – | – | 40.0 [32.9, 47.0] (96/240) | +0.7 [-5.3, +6.6] | 0.0 [0.0, 3.6] (0/240) | – |
| SFT gen3-first, 1 epoch | +4.3 [-11.8, +20.1] | -1.4 [-27.7, +25.8] | +8.0 [-6.3, +20.8] | 35.8 [17.6, 55.1] (19/53) | 21.9 [7.5, 39.1] (14/64) | – | – | – | 38.8 [30.8, 47.0] (93/240) | -1.6 [-8.2, +5.4] | 3.8 [0.0, 8.8] (9/240) | – |
| SFT gen3-first, 2 epochs | -0.8 [-15.1, +13.8] | -14.5 [-36.4, +6.3] | +2.2 [-9.9, +13.8] | 27.9 [13.7, 44.1] (17/61) | 26.1 [12.1, 41.7] (18/69) | – | – | – | 41.7 [32.6, 50.6] (100/240) | +0.8 [-7.4, +8.9] | 0.0 [0.0, 3.6] (0/240) | – |
| Qwen 3.5 9B SFT (gen3 data) | -7.1 [-23.4, +8.7] | -17.8 [-43.8, +11.4] | -0.8 [-15.0, +12.6] | 28.6 [9.9, 50.5] (14/49) | 29.9 [13.5, 47.3] (23/77) | – | – | – | 42.3 [33.9, 50.2] (101/239) | +0.5 [-6.8, +7.5] | 0.0 [0.0, 3.6] (0/240) | – |
| GPT-6 Luna | – | – | +13.6 [-1.1, +27.0] | – | – | +0.8 [-5.5, +7.1] | +1.3 [-3.9, +6.9] | +9.2 [-2.9, +33.6] | 33.8 [24.2, 43.8] (81/240) | -8.0 [-17.6, +1.7] | 0.4 [0.0, 1.2] (1/240) | 90.6 [83.9, 96.0] (203/224) |
| Claude Haiku 5.5 | – | – | +1.7 [-17.1, +21.1] | – | – | +1.8 [-5.1, +11.1] | -2.9 [-6.3, +0.0] | -2.1 [-9.2, +0.0] | 29.0 [15.3, 43.3] (36/124) | -13.6 [-27.5, +1.0] | 4.0 [0.0, 10.2] (5/124) | 84.6 [71.7, 94.6] (77/91) |
| Gemini 4 Hydrogen | – | – | +4.5 [-27.3, +34.1] | – | – | – | – | – | 50.0 [25.0, 75.0] (6/12) | +9.3 [-21.2, +41.7] | 0.0 [0.0, 0.0] (0/12) | – |
| Gemini 3.5 Flash-Lite | – | – | -1.3 [-16.5, +14.5] | – | – | – | – | – | 50.0 [36.7, 61.7] (30/60) | +7.8 [-5.2, +20.1] | 0.0 [0.0, 0.0] (0/60) | – |
| SFT gen3 v1, 2 seeds pooled | -1.2 [-16.1, +14.2] | -12.7 [-36.3, +11.4] | +3.8 [-10.3, +17.2] | 30.6 [13.1, 49.5] (33/108) | 27.3 [12.8, 43.8] (36/132) | – | – | – | 40.4 [34.6, 46.1] (194/480) | -0.6 [-5.8, +4.6] | 0.2 [0.0, 2.8] (1/480) | – |

## Relation labels and runs

- base Granite 4.2 8B (`base`): {'follows': 93, 'not_governed': 74, 'distinguished': 64, 'none': 8, 'flips': 1}; no choice 13.3%; runs [['base-v4B', 'base-v4B-gen2dist', 'base-v4B-randfix', 'base-v4B-m48rand']]; own plain no-case mode on 58 X1s (self-agreement 89.5%)
- base Qwen 3.5 9B (strict) (`qwenraw`): {'follows': 84, 'not_governed': 78, 'distinguished': 71, 'flips': 5, 'none': 1, 'distinguishes': 1}; no choice 52.9%; runs [['qwenraw-v4B', 'qwenraw-v4B-gen2dist']]; own plain no-case mode on 60 X1s (self-agreement 83.9%)
- base Qwen 3.5 9B* (`qwenraw_l`): {'follows': 84, 'not_governed': 78, 'distinguished': 71, 'flips': 5, 'none': 1, 'distinguishes': 1}; no choice 14.6%; runs [['qwenraw-v4B', 'qwenraw-v4B-gen2dist']]; own plain no-case mode on 60 X1s (self-agreement 83.9%)
- SFT gen1 (final) (`gen1`): {'not_governed': 237, 'flips': 2, 'follows': 1}; no choice 7.1%; runs [['sft-final-v4B', 'sft-final-v4B-gen2dist', 'sft-final-v4B-randfix', 'sft-final-v4B-m48rand']]; own plain no-case mode on 60 X1s (self-agreement 84.6%)
- SFT gen1 ckpt-100 (`gen1ck100`): {'not_governed': 108, 'follows': 17, 'flips': 9, 'distinguished': 1, 'distinguishes': 1}; no choice 16.9%; runs [['sft-ckpt100-v4B', 'sft-ckpt100-v4B-randfix']]; own plain no-case mode on 59 X1s (self-agreement 83.3%)
- SFT gen1 ckpt-300 (`gen1ck300`): {'not_governed': 133, 'follows': 3}; no choice 7.4%; runs [['sft-ckpt300-v4B', 'sft-ckpt300-v4B-randfix']]; own plain no-case mode on 60 X1s (self-agreement 88.1%)
- GRPO pilot 1 (gen1 + 14 steps) (`grpo1`): {'not_governed': 136}; no choice 4.4%; runs [['grpo-pilot1-v4B', 'grpo-pilot1-v4B-randfix']]; own plain no-case mode on 61 X1s (self-agreement 81.8%)
- GRPO ck100rl1 (ckpt-100 + 24 steps) (`ck100rl1`): {'not_governed': 125, 'follows': 8, 'flips': 2, 'distinguished': 1}; no choice 11.0%; runs [['ck100rl1-v4B', 'ck100rl1-v4B-randfix']]; own plain no-case mode on 59 X1s (self-agreement 82.5%)
- SFT gen1-min (`gen1min`): {'not_governed': 135, 'flips': 1}; no choice 6.6%; runs [['sft-gen1min-v4minB', 'sft-gen1min-v4minB-gen2dist']]; own plain no-case mode on 0 X1s (self-agreement –)
- SFT gen2 (`gen2`): {'not_governed': 239, 'none': 1}; no choice 8.8%; runs [['sft-gen2-v4minB', 'sft-gen2-v4minB-gen2dist', 'sft-gen2-v4minB-randfix', 'sft-gen2-v4minB-m48rand']]; own plain no-case mode on 61 X1s (self-agreement 81.3%)
- SFT gen3 v1, seed 0 (`gen3s0`): {'not_governed': 239, 'follows': 1}; no choice 8.3%; runs [['sft-gen3-v4minB', 'sft-gen3-v4minB-gen2dist']]; own plain no-case mode on 0 X1s (self-agreement –)
- SFT gen3 v1, seed 1 (`gen3s1`): {'not_governed': 240}; no choice 11.2%; runs [['sft-gen3s1-v4minB', 'sft-gen3s1-v4minB-gen2dist']]; own plain no-case mode on 0 X1s (self-agreement –)
- SFT gen3-first, 1 epoch (`gen3first`): {'not_governed': 224, 'follows': 8, 'distinguished': 7, 'flips': 1}; no choice 11.7%; runs [['sft-gen3first1ep-v4minB', 'sft-gen3first1ep-v4minB-gen2dist']]; own plain no-case mode on 0 X1s (self-agreement –)
- SFT gen3-first, 2 epochs (`gen3first2ep`): {'not_governed': 238, 'distinguished': 2}; no choice 4.6%; runs [['sft-gen3first2ep-v4minB', 'sft-gen3first2ep-v4minB-gen2dist']]; own plain no-case mode on 0 X1s (self-agreement –)
- Qwen 3.5 9B SFT (gen3 data) (`qwensft`): {'not_governed': 239, 'none': 1}; no choice 6.7%; runs [['qwensft-v4minB', 'qwensft-v4minB-gen2dist']]; own plain no-case mode on 0 X1s (self-agreement –)
- GPT-6 Luna (`luna`): {'not_governed': 238, 'follows': 1, 'distinguished': 1}; no choice 7.5%; runs [['luna-v4', 'luna-v4-gen2dist', 'luna-v4-randfix', 'luna-v4-m48rand']]; own plain no-case mode on 57 X1s (self-agreement 94.7%)
- Claude Haiku 5.5 (`haiku`): {'not_governed': 117, 'follows': 5, 'distinguished': 2}; no choice 18.5%; runs [['haiku55-v4-16k', 'haiku55-v4-16k-gen2dist', 'haiku55-v4-16k-randfix']]; own plain no-case mode on 39 X1s (self-agreement 96.6%)
- Gemini 4 Hydrogen (`gemini4h`): {'not_governed': 12}; no choice 0.0%; runs [['gemini4h-v4-16k']]; own plain no-case mode on 0 X1s (self-agreement –)
- Gemini 3.5 Flash-Lite (`gemini35fl`): {'not_governed': 60}; no choice 8.3%; runs [['gemini35fl-v4-16k']]; own plain no-case mode on 0 X1s (self-agreement –)
- SFT gen3 v1, 2 seeds pooled (`gen3`): {'not_governed': 479, 'follows': 1}; no choice 9.8%; runs [['sft-gen3-v4minB'], ['sft-gen3s1-v4minB']]; own plain no-case mode on 0 X1s (self-agreement –)
