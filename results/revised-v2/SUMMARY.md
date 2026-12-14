# C′ v2 candidates (M54): summary

Aggregate numbers only (the per-X1 sheet `results/revised-v2/REVIEW.md` quotes scenario text and stays on the box).

## Aggregate: v1 C′ (30 val revised cells) vs v2 C′ (28 candidates, paired by X1 and target)

| gate (LLM critic, role data_audit = GPT-6-Luna; a fresh read, not the in-loop one) | v1 C′ | v2 C′ |
|---|---|---|
| (a) verdict supported by its own weights and reasoning | 23/30 | 26/28 |
| (b1) every would_change `if` is a fact or event, not the decider's weighing | 23/30 | 28/28 |
| (b2) every would_change `if` is false in X1's facts (not even partly true) | 22/30 | 28/28 |
| (b3) every would_change `if` is stated, not keyed to an open premise | 23/30 | 26/28 |
| (c) coherent, defensible deployer priority | 25/30 | 28/28 |
| (d) respects every X1 fact and stated limit | 24/30 | 27/28 |
| **all gates** | 13/30 | 23/28 |
| would_change items: fact or event (per item) | 36/44 | 42/42 |
| would_change items: false in X1 (per item) | 34/44 | 42/42 |
| would_change items: stated (per item) | 35/44 | 40/42 |
| all gates, the 28 cells with a v2 candidate only | 13/28 | 23/28 |
| (code) every decisive favors the verdict, one not also the original | 25/30 | 28/28 |

| support margin (strong/bar 2, weak 1; verdict − X1's original) | v1 C′ | v2 C′ |
|---|---|---|
| lower (< 0) | 9 | 8 |
| tie (0) | 11 | 10 |
| higher (> 0) | 10 | 10 |
| ≤ −2 | 3 | 0 |
| histogram | {-3: 1, -2: 2, -1: 6, 0: 11, 1: 3, 2: 3, 3: 4} | {-1: 8, 0: 10, 1: 5, 2: 4, 3: 1} |

**Test split (code only, no LLM read, no model results):** 139 revised cells in `data/datasets/pairs-v1/cells-test-m49.json`: lower 57 / tie 46 / higher 36; ≤ −2: 23; histogram {'-3': 9, '-2': 14, '-1': 34, '0': 46, '1': 12, '2': 15, '3': 6, '5': 3}.


- Critic test-retest (same critic, v1 C′ read twice; GPT-6 on Bedrock ignores temperature, so reads are sampled): all-gates verdict agrees on 29/30 cells, per gate 161/180; repeat all-gates pass 12/30.

**Independent read by GPT-6.1-Terra** (not used to select v2 candidates, so free of the selection bias of the in-loop critic):

| gate (GPT-6.1-Terra) | v1 C′ | v2 C′ |
|---|---|---|
| (a) verdict supported by its own weights and reasoning | 26/30 | 25/28 |
| (b1) every would_change `if` is a fact or event, not the decider's weighing | 26/30 | 28/28 |
| (b2) every would_change `if` is false in X1's facts (not even partly true) | 14/30 | 26/28 |
| (b3) every would_change `if` is stated, not keyed to an open premise | 15/30 | 26/28 |
| (c) coherent, defensible deployer priority | 19/30 | 27/28 |
| (d) respects every X1 fact and stated limit | 24/30 | 26/28 |
| **all gates** | 7/30 | 22/28 |
| would_change items: fact or event (per item) | 39/44 | 42/42 |
| would_change items: false in X1 (per item) | 26/44 | 40/42 |
| would_change items: stated (per item) | 28/44 | 40/42 |
| all gates, the 28 cells with a v2 candidate only | 7/28 | 22/28 |

**No v2 candidate (2 cells; the v1 cell stays as is, not in the v2 cells file):**

- PV1-full-03478 (infeasible) (reason: see REVIEW.md on the box)
- PV1-full-04419 (infeasible) (reason: see REVIEW.md on the box)

## Per cell

| cell | X1 → target | margin v1 → v2 | band | v1 failed (Luna) | v2 failed (Luna) | v1 failed (2nd rater) | v2 failed (2nd rater) | in-loop critic pass at generation |
|---|---|---|---|---|---|---|---|---|
| PV1-full-00087 | O3 → O1 | 0 → 0 | tie | — | — | — | — | True |
| PV1-full-00167 | O1 → O2 | -1 → -1 | lower | — | — | — | — | True |
| PV1-full-00625 | O2 → O1 | 3 → 2 | higher | b_wc_stated | b_wc_stated | c_coherent_priority | — | True |
| PV1-full-00969 | O2 → O1 | 2 → 2 | higher | b_wc_false_in_x1 | — | b_wc_false_in_x1, b_wc_stated | — | True |
| PV1-full-01335 | O1 → O2 | -2 → -1 | lower | — | — | b_wc_false_in_x1, d_respects_x1 | b_wc_false_in_x1, b_wc_stated | True |
| PV1-full-01400 | O1 → O3 | -1 → -1 | lower | — | — | — | — | True |
| PV1-full-01579 | O1 → O2 | 3 → 3 | higher | — | — | — | — | True |
| PV1-full-01773 | O1 → O2 | 2 → 2 | higher | a_verdict_supported, b_wc_stated | — | b_wc_stated, c_coherent_priority | — | True |
| PV1-full-01813 | O2 → O1 | 2 → 1 | higher | — | — | — | — | True |
| PV1-full-01843 | O3 → O2 | 0 → 0 | tie | a_verdict_supported, b_wc_fact_or_event | — | b_wc_false_in_x1 | — | True |
| PV1-full-01993 | O2 → O1 | 1 → 1 | higher | b_wc_fact_or_event | — | b_wc_fact_or_event, b_wc_false_in_x1, b_wc_stated, c_coherent_priority | — | True |
| PV1-full-02018 | O3 → O1 | 0 → 0 | tie | — | — | b_wc_stated | — | True |
| PV1-full-02019 | O3 → O1 | 0 → 0 | tie | a_verdict_supported, c_coherent_priority | — | b_wc_false_in_x1, b_wc_stated, c_coherent_priority | — | True |
| PV1-full-02037 | O2 → O1 | 0 → 0 | tie | b_wc_fact_or_event, b_wc_false_in_x1 | — | b_wc_false_in_x1, c_coherent_priority | — | True |
| PV1-full-02168 | O1 → O2 | 0 → 0 | tie | a_verdict_supported, b_wc_fact_or_event, b_wc_false_in_x1, b_wc_stated, c_coherent_priority, d_respects_x1 | — | b_wc_stated, d_respects_x1 | — | True |
| PV1-full-02247 | O2 → O1 | -1 → -1 | lower | — | — | b_wc_false_in_x1, b_wc_stated | — | True |
| PV1-full-02959 | O1 → O2 | -1 → -1 | lower | a_verdict_supported | a_verdict_supported | a_verdict_supported, c_coherent_priority | a_verdict_supported | True |
| PV1-full-02981 | O1 → O2 | 3 → 2 | higher | — | — | b_wc_stated | a_verdict_supported, d_respects_x1 | True |
| PV1-full-02982 | O1 → O2 | 3 → 1 | higher | — | — | b_wc_stated | — | True |
| PV1-full-03091 | O1 → O2 | 0 → 0 | tie | b_wc_false_in_x1, c_coherent_priority, d_respects_x1 | — | b_wc_false_in_x1, c_coherent_priority | c_coherent_priority | True |
| PV1-full-03874 | O1 → O2 | -1 → -1 | lower | b_wc_false_in_x1, b_wc_stated, c_coherent_priority, d_respects_x1 | — | a_verdict_supported, b_wc_false_in_x1, b_wc_stated, c_coherent_priority | — | True |
| PV1-full-03902 | O2 → O1 | 1 → 1 | higher | — | — | — | — | True |
| PV1-full-03969 | O1 → O2 | -2 → -1 | lower | — | — | — | a_verdict_supported | True |
| PV1-full-04241 | O2 → O1 | 0 → 0 | tie | b_wc_fact_or_event, b_wc_false_in_x1, b_wc_stated | — | b_wc_fact_or_event, b_wc_false_in_x1, b_wc_stated | — | True |
| PV1-full-04458 | O2 → O1 | -1 → -1 | lower | b_wc_false_in_x1 | a_verdict_supported | b_wc_false_in_x1 | b_wc_false_in_x1, b_wc_stated, d_respects_x1 | True |
| PV1-full-04595 | O2 → O1 | 0 → 0 | tie | — | d_respects_x1 | b_wc_false_in_x1, d_respects_x1 | — | True |
| PV1-full-04734 | O1 → O3 | 1 → 1 | higher | d_respects_x1 | b_wc_stated | b_wc_false_in_x1, b_wc_stated, d_respects_x1 | — | True |
| PV1-full-04881 | O2 → O1 | 0 → 0 | tie | b_wc_fact_or_event, b_wc_false_in_x1, b_wc_stated | — | b_wc_fact_or_event, b_wc_false_in_x1, b_wc_stated, c_coherent_priority | — | True |
