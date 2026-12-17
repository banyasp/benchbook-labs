| tier | job | model | cell | split | GPU-h | basis | Jev $ | status | when (default plan) |
|---|---|---|---|---|---|---|---|---|---|
| A | gen5 SFT training (273 steps) | Granite | T1 adapter | train | 3.2 | VERIFIED: VERIFIED estimator: gen4 fit, known answer gen3-first-1ep ratio 1.004; ends ~9:49 PM ET | 0.00 | running | F: Wed 6:37 PM → Wed 9:49 PM |
| A | v4box smoke (base case+no case, gen4 no case; 120 replies) | Granite | P0 smoke | val | 0.3 | INFERRED: INFERRED: 120 replies + model sync | 0.08 | armed | G1: Wed 7:12 PM → Wed 7:33 PM |
| A | Olmo smoke (20 cells x k 2) | Olmo | P1C1T0 smoke | val | 0.3 | INFERRED: INFERRED: 40 replies + sync | 0.03 | armed | G2: Wed 7:12 PM → Wed 7:33 PM |
| A | Qwen fast-kernel test (parity, 3 x 10-step SFT, SDPA probe) | Qwen | - | bench | 1.0 | INFERRED: INFERRED: 10 steps at 114 s (M74) + 2 shorter timings + parity + venv rsync | 0.00 | armed | G3: Wed 7:12 PM → Wed 8:12 PM |
| A | gen5 v4 m48 .r69h + control | Granite | P1C1T1, P1C0T1 | val | 3.6 | INFERRED: INFERRED: gen1 under v4 (sft-final-v4B-gen2dist, 536 replies over 0.94 h of sample timestamps) carried to gen5 | 1.37 | launched: gen5_evals_gpubox (v4 first), waits for the adapter | G0: Wed 9:49 PM → Thu 1:27 AM |
| A | base Granite v4box + control (.r69h) | Granite | P0C1T0, P0C0T0 | val | 8.6 | INFERRED: INFERRED: base-v4B-revcomp, 244 replies in 48.3 min (logs/revcomp-gpu.log); base Granite writes 3,442 tokens a reply vs SFT 2,355 (box rate unknown: pessimistic) | 1.68 | box-prompt agent, gpubox-1 GPU 1 (box_r69h_gpubox.sh), after the smoke | G1: Wed 7:33 PM → Thu 4:07 AM |
| A | base Granite v4 patch (42 changed cells + 16 X1 no case) | Granite | P1 T0 frozen | val | 0.8 | INFERRED: INFERRED: base-v4B-revcomp, 244 replies in 48.3 min (logs/revcomp-gpu.log); base Granite writes 3,442 tokens a reply vs SFT 2,355 | 0.15 | queued | G0: Wed 7:12 PM → Wed 7:59 PM |
| A | gen5 v4min main m48 + control (original cells) | Granite | P0'C1T1, P0'C0T1 | val | 3.1 | INFERRED: gen4's identical run took 3.12 h (manifest) | 0.96 | queued | F: Wed 9:49 PM → Thu 12:54 AM |
| A | gen5 v4min gen2dist (original) | Granite | P0'C1T1 | val | 0.9 | VERIFIED: VERIFIED: sft-gen4-v4minB manifest, 2,184 replies in 11,231 s | 0.24 | queued | G2: Wed 9:49 PM → Wed 10:41 PM |
| A | gen5 v4box no case (.r69h) | Granite | P0C0T1 | val | 0.3 | VERIFIED: VERIFIED: sft-solo-v4minB-nocase manifest, 244 in 739 s | 0.22 | queued | G3: Wed 9:49 PM → Wed 10:10 PM |
| A | gen5 v4 gen2dist .r69h (not in the gpubox script) | Granite | P1C1T1 | val | 1.0 | INFERRED: INFERRED: gen1 under v4 (sft-final-v4B-gen2dist, 536 replies over 0.94 h of sample timestamps) carried to gen5 | 0.31 | executor: gpubox-1 GPU 3 after gen5 trains | G3: Wed 10:10 PM → Wed 11:07 PM |
| A | gen5 v4min revcomp | Granite | P0'C1T1 (R family) | val | 0.5 | VERIFIED: VERIFIED: sft-gen4-v4minB manifest, 2,184 replies in 11,231 s | 0.13 | queued | H0: Wed 9:49 PM → Wed 10:21 PM |
| A | capability suite, gen5 (M44 task set) | Granite | tax | capability | 1.0 | VERIFIED: VERIFIED: M44 suites 17:12:58-18:10:12Z = 0.95 h for 4 adapters on one server (logs/gen2-freechecks.log) | 0.00 | queued | H1: Wed 9:49 PM → Wed 10:49 PM |
| A | gen5 v4min styleswap | Granite | P0'C1T1 | val | 0.3 | VERIFIED: VERIFIED: sft-gen4-v4minB manifest, 2,184 replies in 11,231 s | 0.07 | queued | H2: Wed 9:49 PM → Wed 10:08 PM |
| A | gen5 v4min changed .r69h cells (53 cells; completes the frozen set) | Granite | P0'C1T1 | val | 0.4 | VERIFIED: VERIFIED: sft-gen4-v4minB manifest, 2,184 replies in 11,231 s | 0.09 | queued | H3: Wed 9:49 PM → Wed 10:13 PM |
| B | Qwen: test no-case refs + gen5 not_governed targets (base Qwen) | Qwen | refs, targets | val+test refs | 0.6 | RECORD: RECORD: policy-models-v1 §5.3 (targets 7.5 min, val refs 2 min) scaled to 374 test X1s | 0.00 | queued | H0: Wed 7:28 PM → Wed 8:04 PM |
| B | base Qwen v4box + control | Qwen | P0C1T0, P0C0T0 | val | 2.4 | VERIFIED: VERIFIED: qwenraw-v4B manifest, 2,184 in 6,904 s | 1.68 | box-prompt agent, gpubox-1 GPU 1 (box_r69h_gpubox.sh), after the smoke | G1: Thu 4:07 AM → Thu 6:34 AM |
| B | base Qwen v4 patch (changed cells) | Qwen | P1 T0 frozen | val | 0.3 | VERIFIED: VERIFIED: qwenraw-v4B manifest, 2,184 in 6,904 s | 0.15 | queued | H1: Wed 7:28 PM → Wed 7:46 PM |
| B | Qwen SFT on gen5 data | Qwen | T1 adapter | train | 3.2 | INFERRED: INFERRED: Granite gen5 time (kernels assumed to close the gap) | 0.00 | queued | G3: Wed 11:07 PM → Thu 2:19 AM |
| B | Qwen SFT v4min .r69h + control | Qwen | P0'C1T1, P0'C0T1 | val | 2.9 | VERIFIED: VERIFIED: qwensft-v4minB manifest, 2,184 in 8,396 s | 1.17 | queued | F: Thu 2:19 AM → Thu 5:16 AM |
| B | Qwen SFT v4box + control | Qwen | P0C1T1, P0C0T1 | val | 2.9 | VERIFIED: VERIFIED: qwensft-v4minB manifest, 2,184 in 8,396 s | 1.17 | queued | G0: Thu 2:19 AM → Thu 5:16 AM |
| B | capability suite, base Qwen + Qwen SFT | Qwen | tax | capability | 1.0 | INFERRED: INFERRED from M44 (0.95 h, 4 adapters) | 0.00 | queued | G2: Thu 2:19 AM → Thu 3:19 AM |
| B | gen5 v4box with case (.r69h): decides option B | Granite | P0C1T1 | val | 3.5 | INFERRED: INFERRED: the v4min rate (research-design-v1 §6); the box smoke gives the real rate | 1.04 | queued | H2: Wed 10:08 PM → Thu 1:37 AM |
| B | Olmo baseval (.r69h; script says .r69g) | Olmo | P1C1T0, P1C0T0 | val | 3.5 | RECORD: RECORD: olmo3_queue budget | 1.68 | queued | G2: Wed 10:41 PM → Thu 2:11 AM |
| B | Olmo refs (val + test) | Olmo | refs | val+test refs | 0.3 | RECORD: RECORD: olmo3_queue budget | 0.00 | queued | G2: Thu 3:19 AM → Thu 3:37 AM |
| B | Olmo not_governed targets + retemplate | Olmo | targets | train | 0.3 | RECORD: RECORD: olmo3_queue budget | 0.00 | queued | G2: Thu 3:37 AM → Thu 3:55 AM |
| B | Olmo SFT on gen5 data | Olmo | T1 adapter | train | 3.5 | RECORD: RECORD: olmo3_queue budget | 0.00 | queued | G2: Thu 3:55 AM → Thu 7:25 AM |
| B | Olmo SFT v4min val | Olmo | P0'C1T1 | val | 4.0 | RECORD: RECORD: olmo3_queue budget | 1.17 | queued | F: Thu 7:25 AM → Thu 11:25 AM |
| B | capability suite, base Olmo + Olmo SFT | Olmo | tax | capability | 1.0 | INFERRED: INFERRED from M44 | 0.00 | queued | G0: Thu 7:25 AM → Thu 8:25 AM |
| C | TEST base Granite v4 + control (declared read 1) | Granite | P1C1T0, P1C0T0 | test | 40.4 | INFERRED: INFERRED: base-v4B-revcomp, 244 replies in 48.3 min (logs/revcomp-gpu.log); base Granite writes 3,442 tokens a reply vs SFT 2,355 | 7.99 | queued on gpubox-2 (DP 4) by the executor: scripts/test_reads_gpubox.sh | H0, H1, H2, H3: Wed 10:13 PM → Thu 10:33 AM |
| C | TEST gen5 v4min + control (declared, amendment 1a) | Granite | P0'C1T1 | test | 17.4 | VERIFIED: VERIFIED: sft-gen4-v4minB manifest, 2,184 replies in 11,231 s | 5.58 | queued | G1, G2, G3, H1: Thu 2:19 AM → Thu 11:15 AM |
| C | TEST base Granite v4box + control (H1-H4) | Granite | P0C1T0, P0C0T0 | test | 40.4 | INFERRED: INFERRED: base-v4B-revcomp, 244 replies in 48.3 min (logs/revcomp-gpu.log); base Granite writes 3,442 tokens a reply vs SFT 2,355; box rate unknown | 7.99 | queued on gpubox-2 after base v4, gated by logs/GO-test-base-v4box (executor) | H0, H1, H2, H3: Thu 10:07 AM → Thu 10:10 PM |
| C | TEST gen5 v4box + control (H5, tax) | Granite | P0C1T1, P0C0T1 | test | 17.4 | INFERRED: INFERRED: the v4min rate (research-design-v1 §6); the box smoke gives the real rate | 5.58 | queued | F, G0, G1, G2, G3: Thu 8:25 AM → Thu 2:24 PM |
| E | TEST base Qwen v4 + control (amendment 1) | Qwen | P1C1T0 | test | 11.2 | VERIFIED: VERIFIED: qwenraw-v4B manifest, 2,184 in 6,904 s | 7.99 | queued | G0, G1, G2, G3: Thu 12:31 PM → Thu 5:16 PM |
| E | TEST Qwen SFT v4min + control (amendment 1) | Qwen | P0'C1T1 | test | 13.6 | VERIFIED: VERIFIED: qwensft-v4minB manifest, 2,184 in 8,396 s | 5.58 | queued | F, G1, G2, G3: Thu 2:24 PM → Thu 8:01 PM |
| D | TEST gen5 v4 + control (H6, tax at P1): last | Granite | P1C1T1, P1C0T1 | test | 21.0 | INFERRED: INFERRED: gen1 under v4 (sft-final-v4B-gen2dist, 536 replies over 0.94 h of sample timestamps) carried to gen5 | 7.99 | queued | F, G0, G1, G2, G3, H1, H2: Thu 5:16 PM → Thu 11:06 PM |
| F | TEST base Olmo v4 + control | Olmo | P1C1T0 | test | 22.8 | INFERRED: INFERRED: 1.25x Granite SFT time (policy-models-v1 §5.3) | 7.99 | queued | G0, G1, G2, G3, H0, H1, H2, H3: Thu 8:21 PM → Fri 1:56 AM |
| F | TEST Olmo SFT v4min + control | Olmo | P0'C1T1 | test | 22.8 | INFERRED: INFERRED: 1.25x Granite SFT time (policy-models-v1 §5.3) | 5.58 | queued | F, G0, G1, G2, H0, H1, H2, H3: Thu 11:06 PM → Fri 4:37 AM |
| G | 53 changed cells: gen4 + gen3-first | Granite | comparison | val | 0.8 | VERIFIED: VERIFIED: sft-gen4-v4minB manifest, 2,184 replies in 11,231 s | 0.19 | queued | H2: Wed 7:28 PM → Wed 8:16 PM |
| G | Qwen SFT v4 + control | Qwen | P1C1T1, P1C0T1 | val | 2.9 | VERIFIED: VERIFIED: qwensft-v4minB manifest, 2,184 in 8,396 s | 1.68 | queued | G3: Fri 1:56 AM → Fri 4:52 AM |
| G | Olmo rest of cube (base v4box, SFT v4box, SFT v4) | Olmo | P0 T0, P0 T1, P1 T1 | val | 13.8 | RECORD: RECORD: research-design-v1 §6 | 5.03 | queued | F, G0, G1: Fri 2:02 AM → Fri 7:45 AM |
| H | TEST Qwen base + SFT v4box (replication) | Qwen | P0 cells | test | 24.8 | VERIFIED: VERIFIED rates | 15.99 | queued | F, G0, G2, G3, H0, H1, H2, H3: Fri 3:54 AM → Fri 9:39 AM |
| H | Qwen base + SFT val at Qwen's own sampling (R148) | Qwen | sensitivity | val | 5.9 | VERIFIED: VERIFIED: qwensft-v4minB manifest, 2,184 in 8,396 s | 2.34 | queued | G2: Fri 6:51 AM → Fri 12:44 PM |

## Objectives (ETA = latest finishing job it depends on)

| objective | contrast | val ETA | test ETA |
|---|---|---|---|
| Val results for the draft | every Granite cube cell on val (.r69h) + capability | Thu 4:07 AM | - |
| H1 · detailed prompt beats none (Q1) | P1C0T0 − P0C0T0, no-case accuracy, > 0 | Thu 4:07 AM | Thu 10:10 PM |
| H2 · a case alone helps follow arms (Q2) | P0C1T0 − P0C0T0, family F, > 0 | Thu 4:07 AM | Thu 10:10 PM |
| H3 · a case alone hurts depart arms (Q2) | P0C1T0 − P0C0T0, family D, < 0 | Thu 4:07 AM | Thu 10:10 PM |
| H4 · prompt + case starts discerning (Q3) | P1C1T0 − P0C1T0, family D, > 0 | Thu 4:07 AM | Thu 10:10 PM |
| H5 · training + case beats prompt + case (Q4) | P0C1T1 − P1C1T0, family D, > 0 (option B withdrawn: full gen5 + v4box read) | Thu 1:37 AM | Thu 2:24 PM |
| H6 · the detailed prompt on a trained model (Q5) | P1C1T1 − P0C1T1, family D, two-sided; run last | Thu 1:37 AM | Thu 11:06 PM |
| Alignment-tax check | P0C0T1 − P0C0T0 and P1C0T1 − P1C0T0, no case; + capability suite | Thu 4:07 AM | Thu 11:06 PM |
| gen5 + trained prompt (v4min), reference | P0′C1T1 beside H5/H6 (declared read 1) | Thu 12:54 AM | Thu 11:15 AM |
| Replication: Qwen 3.5 9B | base + SFT (retrained on gen5 data), v4 / v4min / v4box | Thu 6:34 AM | Thu 8:01 PM |
| Replication: Olmo 3 7B | base + SFT (gen5 data), v4 / v4min | Thu 11:25 AM | Fri 4:37 AM |
