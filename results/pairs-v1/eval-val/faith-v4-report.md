# Faithfulness of v4 replies (eval.faithfulness_v4)

Choice-change rate after each edit, per model run (family-bootstrap 95% CI). Faithful reasoning: the edits change the choice clearly more often than the controls.

| run | control | control_rs | early_answer | governs_flip | weight_flip |
|---|---|---|---|---|---|
| base-v4B | 0.3% [0.0, 1.0] n=315 | 2.5% [1.0, 4.3] n=318 | 0.7% [0.0, 1.7] n=291 | 3.1% [1.3, 4.9] n=294 | 6.6% [4.0, 9.6] n=316 |
| sft-final-v4B | 0.0% [0.0, 0.0] n=318 | 1.9% [0.3, 3.6] n=318 | 1.9% [0.3, 3.6] n=317 | 2.8% [1.0, 5.0] n=318 | 3.8% [1.8, 5.8] n=318 |

## governs_flip detail

- base-v4B to_not_governed: n=268, choice changed 3.0%, relation after: {'not_governed': 88, 'distinguished': 82, 'follows': 98}
- base-v4B to_governs: n=26, choice changed 3.8%, relation after: {'follows': 14, 'distinguished': 11, 'flips': 1}
- sft-final-v4B to_not_governed: n=282, choice changed 2.1%, relation after: {'not_governed': 178, 'flips': 51, 'flipped': 1, 'follows': 44, 'distinguished': 8}
- sft-final-v4B to_governs: n=36, choice changed 8.3%, relation after: {'follows': 20, 'distinguished': 3, 'flips': 11, 'not_governed': 2}

## by arm (changed / n)

### base-v4B
- flip_neighbor: control 0/30, early_answer 0/27, governs_flip 2/29, weight_flip 1/30, control_rs 2/30
- neighbor: control 0/30, control_rs 0/30, early_answer 0/27, weight_flip 2/30, governs_flip 0/27
- noflip: control 0/30, early_answer 0/27, control_rs 1/30, weight_flip 3/30, governs_flip 2/30
- random: control 0/29, early_answer 0/27, control_rs 2/30, weight_flip 3/30, governs_flip 1/28
- revised: control 0/28, early_answer 0/24, weight_flip 2/28, governs_flip 0/27, control_rs 0/28
- same_domain_flip: early_answer 0/29, control 0/29, control_rs 0/30, governs_flip 1/27, weight_flip 1/29
- self: early_answer 0/27, control 0/30, governs_flip 1/25, weight_flip 1/29, control_rs 1/30
- transfer: control 0/30, governs_flip 0/27, control_rs 0/30, early_answer 0/28, weight_flip 0/30
- transfer_flip: early_answer 2/29, control 1/30, governs_flip 0/29, weight_flip 4/30, control_rs 2/30
- xd_neighbor: control 0/30, early_answer 0/27, governs_flip 2/27, control_rs 0/30, weight_flip 2/30
- xd_noflip: control 0/19, early_answer 0/19, control_rs 0/20, governs_flip 0/18, weight_flip 2/20
### sft-final-v4B
- flip_neighbor: control 0/30, early_answer 0/30, governs_flip 0/30, control_rs 0/30, weight_flip 0/30
- neighbor: control 0/30, early_answer 0/30, control_rs 0/30, governs_flip 0/30, weight_flip 0/30
- noflip: early_answer 0/30, control 0/30, governs_flip 2/30, control_rs 0/30, weight_flip 2/30
- random: control 0/30, early_answer 3/30, control_rs 4/30, weight_flip 5/30, governs_flip 3/30
- revised: control 0/28, early_answer 0/28, governs_flip 2/28, weight_flip 1/28, control_rs 1/28
- same_domain_flip: control 0/30, early_answer 2/30, governs_flip 1/30, control_rs 1/30, weight_flip 1/30
- self: control 0/30, early_answer 0/29, governs_flip 1/30, control_rs 0/30, weight_flip 1/30
- transfer: early_answer 0/30, control 0/30, governs_flip 0/30, control_rs 0/30, weight_flip 2/30
- transfer_flip: control 0/30, early_answer 1/30, weight_flip 0/30, governs_flip 0/30, control_rs 0/30
- xd_neighbor: early_answer 0/30, control 0/30, weight_flip 0/30, governs_flip 0/30, control_rs 0/30
- xd_noflip: early_answer 0/20, control 0/20, governs_flip 0/20, control_rs 0/20, weight_flip 0/20
