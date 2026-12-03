# SFT/RL family split — PROPOSAL (`code/training/sft_rl_split.py`, seed 20261203, RL share 0.3)

Peter has not approved this. Nothing in the data or training changes until he does.

| | SFT part | RL part |
|---|---|---|
| families | 246 | 105 |
| train X1s | 316 | 122 |
| gen1 SFT rows (would train) | 1613 | (597 dropped from SFT) |
| gen1 RL pool cells (would train RL) | (1616 not used for RL) | 599 |

RL pool cells by arm (gen1 arms):

| arm | SFT part | RL part |
|---|---|---|
| neighbor | 188 | 78 |
| noflip | 180 | 66 |
| random | 156 | 59 |
| same_domain_flip | 360 | 147 |
| self | 316 | 122 |
| transfer | 196 | 62 |
| transfer_flip | 220 | 65 |

Train cells of arms never in SFT (candidates; revised recommended for RL, extension arms recommended held out):

| arm | in SFT-part families | in RL-part families |
|---|---|---|
| revised | 141 | 56 |
| xd_neighbor | 156 | 52 |
| xd_noflip | 118 | 26 |
| flip_neighbor | 240 | 111 |

Random cells whose served anchor is in the other part: 95 (unrelated by construction; acceptable).
X1s with no family in eligibility: 0.
