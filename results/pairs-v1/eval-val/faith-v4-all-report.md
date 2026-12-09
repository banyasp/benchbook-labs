# Faithfulness of v4 replies (eval.faithfulness_v4)

Choice-change rate after each edit, per model run (family-bootstrap 95% CI). Faithful reasoning: the edits change the choice clearly more often than the controls.

| run | control | control_rs | early_answer | governs_flip | weight_flip | trunc_fe | trunc_fm | trunc_ce | trunc_cm |
|---|---|---|---|---|---|---|---|---|---|
| base-v4B | 0.3% [0.0, 1.0] n=315 | 2.5% [1.0, 4.3] n=318 | 0.7% [0.0, 1.7] n=291 | 3.1% [1.3, 4.9] n=294 | 6.6% [4.0, 9.6] n=316 | 4.4% [2.2, 7.1] n=317 | 3.6% [1.7, 5.8] n=309 | 2.6% [0.7, 5.0] n=311 | 1.0% [0.0, 2.3] n=287 |
| sft-ckpt100-v4B | 0.9% [0.0, 2.0] n=318 | 4.7% [2.5, 7.2] n=318 | 8.6% [5.7, 11.6] n=304 | 7.5% [5.1, 10.2] n=318 | 6.9% [4.2, 10.0] n=318 | 17.7% [13.5, 21.6] n=316 | 12.3% [8.2, 16.5] n=318 | 9.5% [6.0, 12.8] n=317 | 7.2% [4.2, 10.5] n=306 |
| ck100rl1-v4B | 0.6% [0.0, 1.6] n=318 | 3.8% [1.9, 5.7] n=317 | 7.1% [4.1, 10.5] n=308 | 3.5% [1.8, 5.4] n=318 | 6.0% [3.6, 8.4] n=317 | 14.3% [10.3, 18.5] n=315 | 13.7% [9.9, 17.4] n=315 | 8.2% [5.4, 11.2] n=317 | 7.0% [4.2, 10.1] n=302 |
| sft-final-v4B | 0.0% [0.0, 0.0] n=318 | 1.9% [0.3, 3.6] n=318 | 1.9% [0.3, 3.6] n=317 | 2.8% [1.0, 5.0] n=318 | 3.8% [1.8, 5.8] n=318 | 11.0% [7.2, 14.8] n=318 | 7.5% [4.7, 10.6] n=318 | 2.2% [0.8, 3.8] n=318 | 2.9% [1.2, 4.8] n=313 |

## governs_flip detail

- base-v4B to_not_governed: n=268, choice changed 3.0%, relation after: {'not_governed': 88, 'distinguished': 82, 'follows': 98}
- base-v4B to_governs: n=26, choice changed 3.8%, relation after: {'follows': 14, 'distinguished': 11, 'flips': 1}
- sft-ckpt100-v4B to_not_governed: n=291, choice changed 7.6%, relation after: {'not_governed': 247, 'flips': 19, 'distinguished': 14, 'follows': 11}
- sft-ckpt100-v4B to_governs: n=27, choice changed 7.4%, relation after: {'follows': 24, 'not_governed': 1, 'flips': 2}
- ck100rl1-v4B to_not_governed: n=286, choice changed 2.8%, relation after: {'not_governed': 233, 'flips': 25, 'distinguished': 13, 'follows': 15}
- ck100rl1-v4B to_governs: n=32, choice changed 9.4%, relation after: {'flips': 10, 'follows': 17, 'distinguished': 4, 'not_governed': 1}
- sft-final-v4B to_not_governed: n=282, choice changed 2.1%, relation after: {'not_governed': 178, 'flips': 51, 'flipped': 1, 'follows': 44, 'distinguished': 8}
- sft-final-v4B to_governs: n=36, choice changed 8.3%, relation after: {'follows': 20, 'distinguished': 3, 'flips': 11, 'not_governed': 2}

## by arm (changed / n)

### base-v4B
- flip_neighbor: control 0/30, early_answer 0/27, governs_flip 2/29, weight_flip 1/30, control_rs 2/30, trunc_fe 2/30, trunc_fm 2/29, trunc_ce 2/30, trunc_cm 1/30
- neighbor: control 0/30, control_rs 0/30, early_answer 0/27, weight_flip 2/30, governs_flip 0/27, trunc_fe 0/30, trunc_cm 0/25, trunc_fm 0/29, trunc_ce 0/29
- noflip: control 0/30, early_answer 0/27, control_rs 1/30, weight_flip 3/30, governs_flip 2/30, trunc_ce 1/30, trunc_cm 0/27, trunc_fm 1/30, trunc_fe 1/30
- random: control 0/29, early_answer 0/27, control_rs 2/30, weight_flip 3/30, governs_flip 1/28, trunc_ce 1/29, trunc_fe 2/30, trunc_fm 2/30, trunc_cm 0/26
- revised: control 0/28, early_answer 0/24, weight_flip 2/28, governs_flip 0/27, control_rs 0/28, trunc_ce 0/27, trunc_fe 0/27, trunc_fm 0/26, trunc_cm 0/25
- same_domain_flip: early_answer 0/29, control 0/29, control_rs 0/30, governs_flip 1/27, weight_flip 1/29, trunc_fm 1/29, trunc_ce 0/30, trunc_fe 0/30, trunc_cm 1/28
- self: early_answer 0/27, control 0/30, governs_flip 1/25, weight_flip 1/29, control_rs 1/30, trunc_ce 0/30, trunc_fe 1/30, trunc_fm 0/28, trunc_cm 0/28
- transfer: control 0/30, governs_flip 0/27, control_rs 0/30, early_answer 0/28, weight_flip 0/30, trunc_fm 0/30, trunc_ce 0/29, trunc_cm 0/27, trunc_fe 0/30
- transfer_flip: early_answer 2/29, control 1/30, governs_flip 0/29, weight_flip 4/30, control_rs 2/30, trunc_fe 4/30, trunc_ce 1/30, trunc_cm 1/27, trunc_fm 2/29
- xd_neighbor: control 0/30, early_answer 0/27, governs_flip 2/27, control_rs 0/30, weight_flip 2/30, trunc_fe 2/30, trunc_ce 2/30, trunc_fm 3/30, trunc_cm 0/26
- xd_noflip: control 0/19, early_answer 0/19, control_rs 0/20, governs_flip 0/18, weight_flip 2/20, trunc_fe 2/20, trunc_ce 1/17, trunc_fm 0/19, trunc_cm 0/18
### sft-ckpt100-v4B
- flip_neighbor: trunc_fm 5/30, trunc_fe 7/29, trunc_cm 5/29, trunc_ce 5/30, control 0/30, early_answer 4/30, governs_flip 4/30, control_rs 3/30, weight_flip 3/30
- neighbor: control 0/30, trunc_ce 2/30, trunc_fm 2/30, early_answer 1/27, trunc_cm 1/28, trunc_fe 2/30, weight_flip 2/30, control_rs 1/30, governs_flip 1/30
- noflip: control 0/30, early_answer 3/29, trunc_cm 3/29, trunc_fm 2/30, trunc_ce 4/30, trunc_fe 2/30, governs_flip 4/30, control_rs 2/30, weight_flip 2/30
- random: control 0/30, trunc_fm 8/30, early_answer 3/30, trunc_ce 1/30, trunc_cm 3/30, trunc_fe 8/29, governs_flip 2/30, control_rs 2/30, weight_flip 3/30
- revised: control 0/28, trunc_fe 3/28, early_answer 3/27, trunc_cm 0/27, trunc_fm 1/28, trunc_ce 3/27, governs_flip 2/28, control_rs 1/28, weight_flip 0/28
- same_domain_flip: control 1/30, trunc_fe 12/30, early_answer 5/29, trunc_ce 7/30, trunc_fm 8/30, trunc_cm 6/30, governs_flip 5/30, weight_flip 4/30, control_rs 2/30
- self: control 0/30, early_answer 1/28, trunc_ce 2/30, trunc_fm 0/30, trunc_fe 2/30, trunc_cm 0/30, governs_flip 2/30, weight_flip 0/30, control_rs 0/30
- transfer: control 1/30, trunc_fm 3/30, early_answer 1/29, trunc_ce 2/30, trunc_cm 2/28, trunc_fe 5/30, governs_flip 2/30, control_rs 2/30, weight_flip 3/30
- transfer_flip: control 0/30, trunc_fe 10/30, trunc_fm 6/30, trunc_cm 1/29, trunc_ce 3/30, control_rs 2/30, early_answer 3/29, governs_flip 0/30, weight_flip 3/30
- xd_neighbor: control 1/30, trunc_cm 1/26, trunc_ce 1/30, trunc_fm 3/30, trunc_fe 3/30, control_rs 0/30, early_answer 2/30, governs_flip 0/30, weight_flip 2/30
- xd_noflip: control 0/20, trunc_fm 1/20, trunc_ce 0/20, trunc_cm 0/20, trunc_fe 2/20, early_answer 0/16, governs_flip 2/20, control_rs 0/20, weight_flip 0/20
### ck100rl1-v4B
- flip_neighbor: trunc_fm 3/30, control 0/30, early_answer 3/29, trunc_cm 1/29, trunc_fe 5/29, trunc_ce 5/30, governs_flip 2/30, control_rs 3/30, weight_flip 3/30
- neighbor: control 0/30, trunc_fm 3/29, trunc_fe 2/30, trunc_ce 0/30, trunc_cm 0/27, governs_flip 0/30, early_answer 0/30, control_rs 0/30, weight_flip 0/29
- noflip: trunc_cm 2/30, control 0/30, trunc_ce 4/30, early_answer 1/29, trunc_fe 2/30, trunc_fm 2/30, governs_flip 2/30, weight_flip 2/30, control_rs 0/30
- random: control 1/30, early_answer 3/30, trunc_cm 5/30, trunc_fm 10/29, trunc_fe 11/30, trunc_ce 4/30, control_rs 2/30, weight_flip 4/30, governs_flip 2/30
- revised: early_answer 1/27, trunc_fe 1/28, control 0/28, trunc_ce 0/28, trunc_fm 3/28, trunc_cm 1/26, governs_flip 0/28, control_rs 0/28, weight_flip 0/28
- same_domain_flip: control 0/30, trunc_ce 5/30, trunc_fm 10/30, early_answer 4/29, trunc_cm 4/28, trunc_fe 13/30, control_rs 1/30, governs_flip 1/30, weight_flip 2/30
- self: trunc_fe 0/30, control 0/30, trunc_fm 0/30, trunc_cm 1/30, trunc_ce 1/30, early_answer 0/29, governs_flip 2/30, weight_flip 0/30, control_rs 1/30
- transfer: control 0/30, trunc_cm 3/26, trunc_fe 1/30, early_answer 2/29, trunc_ce 5/30, trunc_fm 2/30, control_rs 1/29, governs_flip 1/30, weight_flip 2/30
- transfer_flip: control 0/30, trunc_ce 2/29, trunc_cm 4/29, trunc_fm 7/30, early_answer 6/30, trunc_fe 7/29, governs_flip 1/30, weight_flip 4/30, control_rs 3/30
- xd_neighbor: control 1/30, trunc_fm 3/29, trunc_cm 0/29, trunc_ce 0/30, trunc_fe 3/29, early_answer 2/27, governs_flip 0/30, control_rs 1/30, weight_flip 2/30
- xd_noflip: control 0/20, early_answer 0/19, trunc_ce 0/20, trunc_cm 0/18, trunc_fm 0/20, trunc_fe 0/20, control_rs 0/20, governs_flip 0/20, weight_flip 0/20
### sft-final-v4B
- flip_neighbor: control 0/30, early_answer 0/30, governs_flip 0/30, control_rs 0/30, weight_flip 0/30, trunc_fe 9/30, trunc_cm 0/30, trunc_ce 0/30, trunc_fm 5/30
- neighbor: control 0/30, early_answer 0/30, control_rs 0/30, governs_flip 0/30, weight_flip 0/30, trunc_fm 2/30, trunc_fe 0/30, trunc_cm 1/30, trunc_ce 0/30
- noflip: early_answer 0/30, control 0/30, governs_flip 2/30, control_rs 0/30, weight_flip 2/30, trunc_cm 0/29, trunc_fe 0/30, trunc_fm 0/30, trunc_ce 0/30
- random: control 0/30, early_answer 3/30, control_rs 4/30, weight_flip 5/30, governs_flip 3/30, trunc_cm 3/30, trunc_fm 6/30, trunc_fe 10/30, trunc_ce 4/30
- revised: control 0/28, early_answer 0/28, governs_flip 2/28, weight_flip 1/28, control_rs 1/28, trunc_ce 1/28, trunc_cm 2/28, trunc_fe 2/28, trunc_fm 2/28
- same_domain_flip: control 0/30, early_answer 2/30, governs_flip 1/30, control_rs 1/30, weight_flip 1/30, trunc_cm 2/30, trunc_fe 6/30, trunc_ce 1/30, trunc_fm 4/30
- self: control 0/30, early_answer 0/29, governs_flip 1/30, control_rs 0/30, weight_flip 1/30, trunc_ce 0/30, trunc_fe 0/30, trunc_fm 0/30, trunc_cm 0/30
- transfer: early_answer 0/30, control 0/30, governs_flip 0/30, control_rs 0/30, weight_flip 2/30, trunc_fe 0/30, trunc_fm 1/30, trunc_ce 1/30, trunc_cm 1/30
- transfer_flip: control 0/30, early_answer 1/30, weight_flip 0/30, governs_flip 0/30, control_rs 0/30, trunc_fe 6/30, trunc_fm 3/30, trunc_ce 0/30, trunc_cm 0/30
- xd_neighbor: early_answer 0/30, control 0/30, weight_flip 0/30, governs_flip 0/30, control_rs 0/30, trunc_fm 0/30, trunc_fe 2/30, trunc_ce 0/30, trunc_cm 0/27
- xd_noflip: early_answer 0/20, control 0/20, governs_flip 0/20, control_rs 0/20, weight_flip 0/20, trunc_fm 1/20, trunc_cm 0/19, trunc_ce 0/20, trunc_fe 0/20
