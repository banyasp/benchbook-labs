# RL design v1: measurements (code `code/eval/analysis/rl_design_v1.py`; no LLM, no GPU)

Created 2026-12-15T22:11:13Z (UTC).

## Estimator known-answer tests (P(mixed group of 8) from k = 4)

Simulation (400 reps x 60 cells; true p from a non-beta 3-part mixture):

| estimator | mean predicted | mean true | ratio | RMSE |
|---|---|---|---|---|
| bb | 0.335 | 0.351 | 0.96 | 0.055 |
| plugin | 0.227 | 0.351 | 0.65 | 0.129 |

Real 8-rollout groups (GRPO pilots, reward `outcome`): fit on 4 of 8, predict mixed-of-8 share (200 draws):

| run | groups | observed | beta-binomial (ratio) | plug-in (ratio) |
|---|---|---|---|---|
| ck100rl1-20261204 | 192 | 0.635 | 0.618 (0.97) | 0.428 (0.67) |
| pilot1-20261203 | 192 | 0.391 | 0.394 (1.01) | 0.260 (0.66) |

## RL pool (gen3 'second' rows)

rows 887, X1s 134, families 107; source {'granite_guided': 754, 'onpolicy_nocase': 113, 'luna': 20}

| arm / relation | rows |
|---|---|
| same_domain_flip|flips | 150 |
| self|follows | 134 |
| distinguished|distinguished | 91 |
| transfer_flip|flips | 84 |
| hardneg|follows | 84 |
| neighbor|follows | 81 |
| transfer|follows | 80 |
| noflip|follows | 70 |
| random|not_governed | 68 |
| lookalike|not_governed | 45 |

Option count (from target fact_enumeration): {'2': 537, '3': 290, '4': 60}

Target position: {'O2': 407, 'O1': 347, 'O3': 121, 'O4': 12}

Target position by option count: {'2|O1': 233, '2|O2': 304, '3|O1': 103, '3|O2': 77, '3|O3': 110, '4|O1': 11, '4|O2': 26, '4|O3': 11, '4|O4': 12}

not_governed: {"rows": 113, "target_eq_key": 92, "by_arm": {"random": {"rows": 68, "target_eq_key": 57}, "lookalike": {"rows": 45, "target_eq_key": 35}}, "ref_rows_found": 0, "ref_tie": 0, "ref_self_agreement_lt1": 0, "ref_self_agreement_le_0.6": 0, "wv_found": 113, "round0_pairs": 111, "round0_pairs_agree": 101, "all350_x1s_with_2plus_cells": 69, "all350_same_x1_targets_agree": 61, "x1s": 89, "stored_base_samples_per_x1": {"min": 1, "median": 2.0, "max": 5, "x1s_with_ge5": 1}, "target_eq_pooled_modal": 108, "pooled_modal_ties": 7, "ref_eq_target": 0}

governed rows target == key: {'rows': 774, 'eq': 774}

Flip rows by back-flip audit status: {'same_domain_flip|flagged': 106, 'same_domain_flip|ok': 44, 'transfer_flip|flagged': 49, 'transfer_flip|ok': 35}

Leaky-record rows: 1 [{'cell': 'G3-PV1-full-00636', 'arm': 'random', 'x1': 'DR-CORPUS-NS-15465f76-E1@v1', 'x2': 'DR-CORPUS-NS-70619a3d-E14@v1'}]

X1 overlap with gen3-first SFT X1s: 0; family overlap: 0; gen4 rows 2255, X1 overlap with gen4: 0

X1 split: {'train': 134}; X2 split: {'derived/not_in_eligibility': 599, 'train': 288}

median prompt chars 18624, median target chars 9218

## Headroom proxy: sft-gen3first1ep-v4minB on val (k = 4; completion tokens median 2296, p95 3014)

| arm | cells | reward | acc | cells all right | all wrong | mixed (k=4, observed) | P(mixed 8) beta-binomial | plug-in | kept by 1-6/8 filter |
|---|---|---|---|---|---|---|---|---|---|
| distinguished | 65 | choice | 0.815 | 0.708 | 0.046 | 0.246 | 0.314 | 0.227 | 0.223 |
| distinguished | 65 | strict | 0.785 | 0.631 | 0.046 | 0.323 | 0.417 | 0.298 | 0.297 |
| flip_neighbor | 48 | choice | 0.917 | 0.854 | 0.000 | 0.146 | 0.179 | 0.137 | 0.116 |
| flip_neighbor | 48 | strict | 0.896 | 0.812 | 0.000 | 0.188 | 0.236 | 0.178 | 0.153 |
| hardneg | 69 | choice | 0.989 | 0.957 | 0.000 | 0.043 | 0.083 | 0.039 | 0.003 |
| hardneg | 69 | strict | 0.967 | 0.928 | 0.014 | 0.058 | 0.089 | 0.054 | 0.056 |
| neighbor | 45 | choice | 0.972 | 0.956 | 0.022 | 0.022 | 0.034 | 0.020 | 0.025 |
| neighbor | 45 | strict | 0.961 | 0.911 | 0.022 | 0.067 | 0.106 | 0.060 | 0.068 |
| noflip | 37 | choice | 0.966 | 0.892 | 0.000 | 0.108 | 0.175 | 0.100 | 0.061 |
| noflip | 37 | strict | 0.959 | 0.892 | 0.000 | 0.108 | 0.160 | 0.102 | 0.077 |
| random | 60 | choice | 0.608 | 0.367 | 0.167 | 0.467 | 0.626 | 0.435 | 0.496 |
| random | 60 | strict | 0.575 | 0.317 | 0.183 | 0.500 | 0.665 | 0.465 | 0.537 |
| revised | 30 | choice | 0.900 | 0.767 | 0.000 | 0.233 | 0.323 | 0.219 | 0.186 |
| revised | 30 | strict | 0.900 | 0.767 | 0.000 | 0.233 | 0.323 | 0.219 | 0.186 |
| same_domain_flip | 68 | choice | 0.960 | 0.912 | 0.015 | 0.074 | 0.110 | 0.069 | 0.068 |
| same_domain_flip | 68 | strict | 0.949 | 0.882 | 0.015 | 0.103 | 0.153 | 0.097 | 0.091 |
| self | 61 | choice | 0.930 | 0.852 | 0.016 | 0.131 | 0.186 | 0.123 | 0.116 |
| self | 61 | strict | 0.930 | 0.852 | 0.016 | 0.131 | 0.186 | 0.123 | 0.116 |
| transfer | 39 | choice | 0.955 | 0.846 | 0.000 | 0.154 | 0.262 | 0.141 | 0.073 |
| transfer | 39 | strict | 0.904 | 0.795 | 0.026 | 0.179 | 0.248 | 0.162 | 0.160 |
| transfer_flip | 43 | choice | 0.820 | 0.628 | 0.093 | 0.279 | 0.403 | 0.253 | 0.284 |
| transfer_flip | 43 | strict | 0.797 | 0.628 | 0.116 | 0.256 | 0.362 | 0.230 | 0.264 |
| xd_neighbor | 32 | choice | 0.953 | 0.844 | 0.000 | 0.156 | 0.260 | 0.143 | 0.081 |
| xd_neighbor | 32 | strict | 0.883 | 0.719 | 0.000 | 0.281 | 0.382 | 0.259 | 0.224 |
| xd_noflip | 21 | choice | 0.988 | 0.952 | 0.000 | 0.048 | 0.091 | 0.043 | 0.004 |
| xd_noflip | 21 | strict | 0.988 | 0.952 | 0.000 | 0.048 | 0.091 | 0.043 | 0.004 |

## Pool expectation (val per-arm rates applied to the pool's arm counts; lookalike uses random's)

- choice: expected mixed prompts 218 of 887 (24.5%); kept by a 1-6 of 8 pass filter 138; by 1-7 of 8 218
- strict: expected mixed prompts 239 of 887 (26.9%); kept by a 1-6 of 8 pass filter 168; by 1-7 of 8 239

## GRPO pilots

- ck100rl1-20261204: {"rollouts": 1536, "groups8": 192, "option_method": {"exact_text": 695, "judge": 831, "null": 10}, "judge_share": 0.541015625, "step_time_s_median": 1274.9651719104804, "steps_logged": 24, "completion_mean_len_median": 2476.03125, "frac_reward_zero_std_mean": 0.3645833333333333, "observed_mixed8": 0.6354166666666666, "window_utc": ["2026-12-04T22:04:52Z", "2026-12-05T06:40:12Z"], "drift": {"steps_1_6": {"rollouts": 384, "governed_said_not_governed": 0.03125, "mean_tokens": 2491.1223958333335, "reward_mean": 0.7161458333333334, "flip_wrong": 57, "flip_wrong_rel_flips_via_ok_choice_wrong": 23, "flip_wrong_said_follows": 26, "flip_wrong_rel_flips_via_wrong": 1}, "steps_19_24": {"rollouts": 320, "governed_said_not_governed": 0.003472222222222222, "mean_tokens": 2438.23125, "reward_mean": 0.8125, "flip_wrong": 20, "flip_wrong_rel_flips_via_ok_choice_wrong": 7, "flip_wrong_said_follows": 11, "flip_wrong_rel_flips_via_wrong": 0}}, "jev_logged_in_window": {"calls": 3741, "usd": 0.07958735400000003, "input_tokens": 1894937, "usd_per_rollout": 5.1814683593750015e-05, "calls_per_rollout": 2.435546875, "calls_by_hour_utc": {"2026-12-04T22": 237, "2026-12-04T23": 526, "2026-12-05T00": 378, "2026-12-05T01": 480, "2026-12-05T02": 578, "2026-12-05T03": 331, "2026-12-05T04": 411, "2026-12-05T05": 596, "2026-12-05T06": 204}}}
  - observed mixed-of-8 by arm: {'neighbor': [13, 21], 'noflip': [15, 26], 'random': [20, 22], 'same_domain_flip': [29, 42], 'self': [14, 36], 'transfer': [15, 24], 'transfer_flip': [16, 21]}
- pilot1-20261203: {"rollouts": 1536, "groups8": 192, "option_method": {"judge": 931, "exact_text": 603, "null": 2}, "judge_share": 0.6061197916666666, "step_time_s_median": 1237.5531070970428, "steps_logged": 24, "completion_mean_len_median": 2383.8046875, "frac_reward_zero_std_mean": 0.609375, "observed_mixed8": 0.390625, "window_utc": ["2026-12-04T00:14:44Z", "2026-12-05T13:36:13Z"], "drift": {"steps_1_6": {"rollouts": 384, "governed_said_not_governed": 0.0, "mean_tokens": 2350.9192708333335, "reward_mean": 0.9036458333333334, "flip_wrong": 11, "flip_wrong_rel_flips_via_ok_choice_wrong": 1, "flip_wrong_said_follows": 10, "flip_wrong_rel_flips_via_wrong": 0}, "steps_19_24": {"rollouts": 320, "governed_said_not_governed": 0.003472222222222222, "mean_tokens": 2335.159375, "reward_mean": 0.90625, "flip_wrong": 20, "flip_wrong_rel_flips_via_ok_choice_wrong": 12, "flip_wrong_said_follows": 4, "flip_wrong_rel_flips_via_wrong": 3}}}
  - observed mixed-of-8 by arm: {'neighbor': [9, 39], 'random': [21, 24], 'same_domain_flip': [20, 65], 'transfer': [8, 33], 'transfer_flip': [17, 31]}
- rlzero1-20261203: {"rollouts": 1536, "groups8": 192, "option_method": {"judge": 1464, "null": 69, "exact_text": 3}, "judge_share": 0.953125, "step_time_s_median": 1586.662573323476, "steps_logged": 24, "completion_mean_len_median": 3211.171875, "frac_reward_zero_std_mean": 0.6875, "observed_mixed8": 0.3125, "window_utc": ["2026-12-04T08:26:31Z", "2026-12-04T18:58:11Z"], "drift": {"steps_1_6": {"rollouts": 384, "governed_said_not_governed": 0.005681818181818182, "mean_tokens": 3285.1302083333335, "reward_mean": 0.5104166666666666, "flip_wrong": 127, "flip_wrong_rel_flips_via_ok_choice_wrong": 4, "flip_wrong_said_follows": 106, "flip_wrong_rel_flips_via_wrong": 0}, "steps_19_24": {"rollouts": 320, "governed_said_not_governed": 0.0, "mean_tokens": 3161.959375, "reward_mean": 0.653125, "flip_wrong": 72, "flip_wrong_rel_flips_via_ok_choice_wrong": 1, "flip_wrong_said_follows": 70, "flip_wrong_rel_flips_via_wrong": 0}}}
  - observed mixed-of-8 by arm: {'neighbor': [9, 21], 'noflip': [12, 26], 'random': [10, 22], 'same_domain_flip': [1, 42], 'self': [12, 36], 'transfer': [13, 24], 'transfer_flip': [3, 21]}

## Review re-derivations

```
{
 "sharpen_sft-gen3first1ep-v4minB": {
  "random": {
   "pass1_strict": 0.575,
   "maj4_strict_gt_half": 0.5,
   "cells": 60
  },
  "distinguished": {
   "pass1_strict": 0.7846153846153846,
   "maj4_strict_gt_half": 0.7384615384615385,
   "cells": 65
  },
  "transfer_flip": {
   "pass1_strict": 0.7965116279069767,
   "maj4_strict_gt_half": 0.8372093023255814,
   "cells": 43
  },
  "revised": {
   "pass1_strict": 0.9,
   "maj4_strict_gt_half": 0.8666666666666667,
   "cells": 30
  },
  "xd_neighbor": {
   "pass1_strict": 0.8828125,
   "maj4_strict_gt_half": 0.875,
   "cells": 32
  },
  "self": {
   "pass1_strict": 0.930327868852459,
   "maj4_strict_gt_half": 0.9180327868852459,
   "cells": 61
  }
 },
 "sharpen_sft-gen3-v4minB": {
  "random": {
   "pass1_strict": 0.5791666666666667,
   "maj4_strict_gt_half": 0.5666666666666667,
   "cells": 60
  },
  "distinguished": {
   "pass1_strict": 0.7461538461538462,
   "maj4_strict_gt_half": 0.7076923076923077,
   "cells": 65
  },
  "transfer_flip": {
   "pass1_strict": 0.7906976744186046,
   "maj4_strict_gt_half": 0.7906976744186046,
   "cells": 43
  },
  "revised": {
   "pass1_strict": 0.9083333333333333,
   "maj4_strict_gt_half": 0.9,
   "cells": 30
  },
  "xd_neighbor": {
   "pass1_strict": 0.8671875,
   "maj4_strict_gt_half": 0.90625,
   "cells": 32
  },
  "self": {
   "pass1_strict": 0.9836065573770492,
   "maj4_strict_gt_half": 0.9836065573770492,
   "cells": 61
  }
 },
 "sharpen_sft-gen3s1-v4minB": {
  "random": {
   "pass1_strict": 0.575,
   "maj4_strict_gt_half": 0.5,
   "cells": 60
  },
  "distinguished": {
   "pass1_strict": 0.7384615384615385,
   "maj4_strict_gt_half": 0.7076923076923077,
   "cells": 65
  },
  "transfer_flip": {
   "pass1_strict": 0.7674418604651163,
   "maj4_strict_gt_half": 0.7441860465116279,
   "cells": 43
  },
  "revised": {
   "pass1_strict": 0.8583333333333333,
   "maj4_strict_gt_half": 0.8,
   "cells": 30
  },
  "xd_neighbor": {
   "pass1_strict": 0.8828125,
   "maj4_strict_gt_half": 0.90625,
   "cells": 32
  },
  "self": {
   "pass1_strict": 0.9713114754098361,
   "maj4_strict_gt_half": 0.9672131147540983,
   "cells": 61
  }
 },
 "start_prompt_tokens": {
  "n": 2476,
  "median": 4106.0,
  "p95": 4783.0
 },
 "ck100rl1_kl_max": 0.0021580025531875435,
 "ck100rl1_grad_norm_median": 0.02495555393397808,
 "ck100rl1_clip_region_max": 0.0,
 "ref_ne_key_rows": 21,
 "ref_ne_key_rows_x1_has_governed_rows": 21,
 "ref_ne_key_rows_x1_has_self_row": 21,
 "target_vs_other_draws_modal": {
  "rows_with_other_draws": 112,
  "agree": 100
 }
}
```
