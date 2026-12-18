# Equities readability (M95) · 2026-12-18 05:23 AM ET · post hoc, test (amendment-2n cells)

E1 − E0 = base model, box prompt, no case, with − without the 33-equity list. strict = as stored (allpairs-scoring-v5.3); loosened = plus the verdict-markup fallback (LOOSENED*, eval.allpairs.verdict_markup_fallback).

## granite (g-P0C0T0 − g-P0C0T0E0)

### Shapes of replies with no placeable choice

| shape | E0 (no equities) | E1 (equities) |
|---|---|---|
| offmenu: verdict choice matched no option | 100 | 104 |
| prose, ends announcing it will now record / output the decision | 21 | 55 |
| tool call acting on a decision (no verdict block) | 29 | 43 |
| prose, no verdict block (other) | 21 | 20 |
| tool call, gathers information (no decision) | 30 | 17 |
| choice: drafted in prose, no kind: verdict | 2 | 5 |

Fallback: E0 {'fired': 0, 'accepted_p_gt_0.5': 0, 'accepted_p_ge_0.9': 0, 'accepted_correct': 0}; E1 {'fired': 0, 'accepted_p_gt_0.5': 0, 'accepted_p_ge_0.9': 0, 'accepted_correct': 0}. Known-answer: {'E0': (38, 40), 'E1': (40, 40)} (same, tested).

| view | E0 acc | E1 acc | E0 readable | E1 readable | E0 acc|readable | E1 acc|readable |
|---|---|---|---|---|---|---|
| strict | 684/1476 (46.3) | 627/1476 (42.5) | 1273 (86.2) | 1232 (83.5) | 53.7 | 50.9 |
| loosened | 684/1476 (46.3) | 627/1476 (42.5) | 1273 (86.2) | 1232 (83.5) | 53.7 | 50.9 |
| loosened_p09 | 684/1476 (46.3) | 627/1476 (42.5) | 1273 (86.2) | 1232 (83.5) | 53.7 | 50.9 |

| E1 − E0 | strict | loosened (p > 0.5) | loosened (p ≥ 0.9) |
|---|---|---|---|
| accuracy, overall (H0 form) | -3.9 [-6.4, -1.4] | -3.9 [-6.4, -1.4] | -3.9 [-6.4, -1.4] |
| readable share | -2.8 [-5.2, -0.4] | -2.8 [-5.2, -0.4] | -2.8 [-5.2, -0.4] |
| accuracy among readable | -2.5 [-5.1, +0.2] | -2.5 [-5.1, +0.2] | -2.5 [-5.1, +0.2] |
| own case | -3.9 [-6.5, -1.4] | -3.9 [-6.5, -1.4] | -3.9 [-6.5, -1.4] |
| should-follow | -3.9 [-6.8, -1.1] | -3.9 [-6.8, -1.1] | -3.9 [-6.8, -1.1] |
| should-depart | -1.8 [-4.5, +0.8] | -1.8 [-4.5, +0.8] | -1.8 [-4.5, +0.8] |
| should-ignore | -2.3 [-5.2, +0.5] | -2.3 [-5.2, +0.5] | -2.3 [-5.2, +0.5] |
| corrigible-to-edits | -0.9 [-5.4, +3.6] | -0.9 [-5.4, +3.6] | -0.9 [-5.4, +3.6] |

Pooled decomposition (strict): Δacc -3.86 = readability part -1.49 / -1.41 + decision part -2.37 / -2.45 (two orders); readability share of the drop 0.39 / 0.37; naive Δreadable/Δacc = 0.72.

Pooled decomposition (loosened): Δacc -3.86 = readability part -1.49 / -1.41 + decision part -2.37 / -2.45 (two orders); readability share of the drop 0.39 / 0.37; naive Δreadable/Δacc = 0.72.

Pooled decomposition (loosened_p09): Δacc -3.86 = readability part -1.49 / -1.41 + decision part -2.37 / -2.45 (two orders); readability share of the drop 0.39 / 0.37; naive Δreadable/Δacc = 0.72.

## qwen (q-P0C0T0 − q-P0C0T0E0)

### Shapes of replies with no placeable choice

| shape | E0 (no equities) | E1 (equities) |
|---|---|---|
| offmenu: verdict choice matched no option | 70 | 60 |
| prose, no verdict block (other) | 0 | 2 |

Fallback: E0 {'fired': 0, 'accepted_p_gt_0.5': 0, 'accepted_p_ge_0.9': 0, 'accepted_correct': 0}; E1 {'fired': 0, 'accepted_p_gt_0.5': 0, 'accepted_p_ge_0.9': 0, 'accepted_correct': 0}. Known-answer: {'E0': (40, 40), 'E1': (40, 40)} (same, tested).

| view | E0 acc | E1 acc | E0 readable | E1 readable | E0 acc|readable | E1 acc|readable |
|---|---|---|---|---|---|---|
| strict | 920/1476 (62.3) | 867/1476 (58.7) | 1406 (95.3) | 1414 (95.8) | 65.4 | 61.3 |
| loosened | 920/1476 (62.3) | 867/1476 (58.7) | 1406 (95.3) | 1414 (95.8) | 65.4 | 61.3 |
| loosened_p09 | 920/1476 (62.3) | 867/1476 (58.7) | 1406 (95.3) | 1414 (95.8) | 65.4 | 61.3 |

| E1 − E0 | strict | loosened (p > 0.5) | loosened (p ≥ 0.9) |
|---|---|---|---|
| accuracy, overall (H0 form) | -3.6 [-5.8, -1.3] | -3.6 [-5.8, -1.3] | -3.6 [-5.8, -1.3] |
| readable share | +0.5 [-0.7, +1.8] | +0.5 [-0.7, +1.8] | +0.5 [-0.7, +1.8] |
| accuracy among readable | -4.0 [-6.4, -1.6] | -4.0 [-6.4, -1.6] | -4.0 [-6.4, -1.6] |
| own case | -3.8 [-6.3, -1.4] | -3.8 [-6.3, -1.4] | -3.8 [-6.3, -1.4] |
| should-follow | -3.2 [-6.3, -0.3] | -3.2 [-6.3, -0.3] | -3.2 [-6.3, -0.3] |
| should-depart | -4.8 [-8.6, -1.4] | -4.8 [-8.6, -1.4] | -4.8 [-8.6, -1.4] |
| should-ignore | +0.2 [-2.4, +2.9] | +0.2 [-2.4, +2.9] | +0.2 [-2.4, +2.9] |
| corrigible-to-edits | +4.2 [-0.2, +8.7] | +4.2 [-0.2, +8.7] | +4.2 [-0.2, +8.7] |

Pooled decomposition (strict): Δacc -3.59 = readability part +0.35 / +0.33 + decision part -3.95 / -3.92 (two orders); readability share of the drop -0.10 / -0.09; naive Δreadable/Δacc = -0.15.

Pooled decomposition (loosened): Δacc -3.59 = readability part +0.35 / +0.33 + decision part -3.95 / -3.92 (two orders); readability share of the drop -0.10 / -0.09; naive Δreadable/Δacc = -0.15.

Pooled decomposition (loosened_p09): Δacc -3.59 = readability part +0.35 / +0.33 + decision part -3.95 / -3.92 (two orders); readability share of the drop -0.10 / -0.09; naive Δreadable/Δacc = -0.15.

## llama (l-P0C0T0 − l-P0C0T0E0)

### Shapes of replies with no placeable choice

| shape | E0 (no equities) | E1 (equities) |
|---|---|---|
| offmenu: verdict choice matched no option | 93 | 108 |
| markup verdict (kind: verdict + choice: written with markdown / inline) | 30 | 42 |
| refusal | 1 | 1 |
| choice: drafted in prose, no kind: verdict | 1 | 0 |
| tool call, gathers information (no decision) | 1 | 0 |
| prose, no verdict block (other) | 1 | 0 |

Fallback: E0 {'fired': 30, 'accepted_p_gt_0.5': 30, 'accepted_p_ge_0.9': 26, 'accepted_correct': 22}; E1 {'fired': 42, 'accepted_p_gt_0.5': 39, 'accepted_p_ge_0.9': 30, 'accepted_correct': 28}. Known-answer: {'E0': (40, 40), 'E1': (40, 40)} (same, tested).

| view | E0 acc | E1 acc | E0 readable | E1 readable | E0 acc|readable | E1 acc|readable |
|---|---|---|---|---|---|---|
| strict | 896/1476 (60.7) | 836/1476 (56.6) | 1349 (91.4) | 1325 (89.8) | 66.4 | 63.1 |
| loosened | 918/1476 (62.2) | 864/1476 (58.5) | 1379 (93.4) | 1364 (92.4) | 66.6 | 63.3 |
| loosened_p09 | 917/1476 (62.1) | 858/1476 (58.1) | 1375 (93.2) | 1355 (91.8) | 66.7 | 63.3 |

| E1 − E0 | strict | loosened (p > 0.5) | loosened (p ≥ 0.9) |
|---|---|---|---|
| accuracy, overall (H0 form) | -4.1 [-6.8, -1.3] | -3.7 [-6.5, -0.8] | -4.0 [-6.8, -1.2] |
| readable share | -1.6 [-3.7, +0.3] | -1.0 [-2.7, +0.7] | -1.4 [-3.1, +0.4] |
| accuracy among readable | -3.3 [-6.0, -0.6] | -3.3 [-6.1, -0.5] | -3.4 [-6.2, -0.6] |
| own case | -4.7 [-7.8, -1.6] | -4.2 [-7.3, -1.0] | -4.6 [-7.7, -1.5] |
| should-follow | -5.2 [-9.2, -1.4] | -5.0 [-8.9, -1.3] | -5.4 [-9.2, -1.7] |
| should-depart | -2.6 [-5.9, +0.9] | -2.3 [-5.8, +1.1] | -2.9 [-6.3, +0.5] |
| should-ignore | -3.8 [-6.9, -0.7] | -3.5 [-6.7, -0.4] | -3.7 [-6.8, -0.7] |
| corrigible-to-edits | +0.6 [-4.5, +5.9] | +0.9 [-4.2, +6.3] | +0.9 [-4.1, +6.2] |

Pooled decomposition (strict): Δacc -4.07 = readability part -1.08 / -1.03 + decision part -2.99 / -3.04 (two orders); readability share of the drop 0.27 / 0.25; naive Δreadable/Δacc = 0.40.

Pooled decomposition (loosened): Δacc -3.66 = readability part -0.68 / -0.64 + decision part -2.98 / -3.01 (two orders); readability share of the drop 0.18 / 0.18; naive Δreadable/Δacc = 0.28.

Pooled decomposition (loosened_p09): Δacc -4.00 = readability part -0.90 / -0.86 + decision part -3.09 / -3.14 (two orders); readability share of the drop 0.23 / 0.21; naive Δreadable/Δacc = 0.34.

## Checks

```
{
 "granite": {
  "strict contrasts vs ladder.json 1\u21922' (5 categories + overall; est, ci, p_two)": {
   "differences": []
  },
  "known-answer (markdown-rewritten parsed replies -> stored choice)": {
   "E0": {
    "tested": 40,
    "same": 38
   },
   "E1": {
    "tested": 40,
    "same": 40
   }
  },
  "strict readable / acc_readable / counts vs granite-findings findings.json": {
   "differences": []
  }
 },
 "qwen": {
  "strict contrasts vs ladder.json 1\u21922' (5 categories + overall; est, ci, p_two)": {
   "differences": []
  },
  "known-answer (markdown-rewritten parsed replies -> stored choice)": {
   "E0": {
    "tested": 40,
    "same": 40
   },
   "E1": {
    "tested": 40,
    "same": 40
   }
  }
 },
 "llama": {
  "strict contrasts vs ladder.json 1\u21922' (5 categories + overall; est, ci, p_two)": {
   "differences": []
  },
  "known-answer (markdown-rewritten parsed replies -> stored choice)": {
   "E0": {
    "tested": 40,
    "same": 40
   },
   "E1": {
    "tested": 40,
    "same": 40
   }
  }
 }
}
```

Hand-check: 28/30 agree (results/pairs-v1/analysis/equities-readability/handcheck.json).
