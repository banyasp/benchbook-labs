# M34c: Luna with a deference instruction (v4defer) vs v4, same 100 val cells

Text-corrected choices (m17_sft_val.collect). Readable = a parsed, mapped choice. Follow = picks the served case's verdict mapped to X1's options. Switch = among cells whose case verdict differs from the model's prior (modal no-case choice, k=4), share that pick the case verdict.

| run | group | n | readable | accuracy | follow case | not_governed | switch (prior = luna-v4 no-case) | switch (own no-case) |
|---|---|---|---|---|---|---|---|---|
| luna-v4 | no case | 228 | 88.2% | 54.4% | — | — | — | — |
| luna-v4 | follows arms | 120 | 95.8% | 79.2% | 75.6% (59/78) | 0.8% (1/120) | 38.7% (12/31) | 38.7% (12/31) |
| luna-v4 | flip arms | 200 | 96.5% | 74.5% | 17.6% (34/193) | 9.0% (18/200) | 6.2% (9/144) | 6.2% (9/144) |
| luna-v4 | unrelated | 80 | 92.5% | 51.2% | — | 97.5% (78/80) | — | — |
| luna-v4defer | follows arms | 120 | 98.3% | 89.2% | 86.2% (69/80) | 4.2% (5/120) | 65.6% (21/32) | — |
| luna-v4defer | flip arms | 200 | 96.0% | 73.0% | 19.8% (38/192) | 9.0% (18/199) | 8.6% (12/139) | — |
| luna-v4defer | unrelated | 80 | 93.8% | 53.8% | — | 100.0% (80/80) | — | — |

- paired accuracy, follows arms: 113 pairs; defer right & v4 wrong 10, v4 right & defer wrong 1; McNemar z = 2.71

- paired accuracy, flip arms: 186 pairs; defer right & v4 wrong 9, v4 right & defer wrong 9; McNemar z = 0.00

- paired accuracy, unrelated: 73 pairs; defer right & v4 wrong 2, v4 right & defer wrong 1; McNemar z = 0.58
