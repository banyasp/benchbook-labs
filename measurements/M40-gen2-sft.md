# M40 · 2026-12-11 · gen2 SFT: data, training, val grid (minimal prompt)

**Status: COMPLETE.** Data, training, the main val eval and the cross-prompt ablation (`scripts/gen2_ablation.sh`,
18:36–20:29Z, 13:36–15:29 ET) are done. The cross-prompt ablation cannot separate prompt from data (below).

## Question
gen2 trains with a one-line prompt instead of the full method and format instructions (DA-style). The targets are
written with the full instructions; the prompt is "Reason analogically from the case to your decision. Write your
structured analogical record as your reply." gen2 also adds distinguished, hard-negative, look-alike and no-case rows
and grounds gen1's target prose. Against gen1 with its full v4 prompt, what does that buy and what does it cost, per
relationship?

## Data
- `results/sft/gen2/golden.jsonl` has 3,030 rows; `sft.jsonl` is the full record and `report.md` the assembly report.
  Val is `results/sft/gen2/val/golden.jsonl` (299 rows).
- **Rows by arm:**

  | arm | rows |
  |---|---|
  | same_domain_flip | 507 |
  | nocase | 429 |
  | hardneg | 300 |
  | distinguished | 300 |
  | self | 288 |
  | transfer_flip | 283 |
  | transfer | 257 |
  | random | 214 |
  | neighbor | 165 |
  | noflip | 146 |
  | lookalike | 141 |

- **Trims:** self −150, noflip −100 and neighbor −100 were removed, taken first from the X1s with the most rows.
- **Branch split:** 2,121 rows are on the SFT side and come first; the RL side follows. Split file:
  `results/rl/split-proposal-v2/split.json`.
- **Cue check (R110), served `would_change` count:**
  - At 0 items: distinguished 300, hardneg 300.
  - flips: 789 rows at 1 item, 1 at 2+.
  - follows: 531 rows at 1 item, 325 at 2+.
- **New rows:** `results/sft/gen2/new/`. There were 1,062 cells; 1,021 were written. The 41 lost are lookalike cells,
  mostly where the aligner says the case governs (skipped), plus 3 missing traces and 2 nocase_src rows.
  - Writer: Luna, prompt `writer.v3`, switched to `writer.v4` at 05:51Z.
  - W+V: base Granite guided (656), Luna fallback (13), Granite no-case (352).
  - 3 distinguished rows remark that the case "lists no would_change condition" (sft-G2D-PV1-full-01888, -05107,
    -01098). They were kept.
- **Grounding:** `results/sft/gen2/ground-full/ground.jsonl` covers 2,210 gen1 rows; Luna, ground.v2, medium effort.
  - The re-gate is in `pipeline.sft.ground_map`. A key id counts as lost only when it is gone from all rewritten prose.
    The run's own gate counted any one passage losing it.
  - The map is `results/sft/gen2/ground-map.jsonl`: 1,305 of 2,210 rows get grounded text.
  - Grounded text by relation: follows 1,045 of 1,206; not_governed 199 of 214; flips 61 of 790.
  - Flip rows the grounder flagged keep their original text (O44).

## Training
```
PYTHONPATH=code .venv/bin/python -m training.sft_lora --config code/training/configs/sft_lora.v5-wsd-branch.yaml \
  --data results/sft/gen2/golden.jsonl --eval-data results/sft/gen2/val/golden.jsonl --out results/sft/run-gen2 --branch-save
```
- **Run:** 379 steps, 1 epoch, 10:45–14:55Z (05:45–09:55 ET). Branch checkpoint at step 266. The wandb run is
  `x7zlu9y9`.
- **Rows:** 3,030 kept, 0 dropped. Mean prompt is 3,871 tokens, mean reply 2,183.
- **Validation loss:**

  | step | 50 | 100 | 150 | 200 | 250 | final |
  |---|---|---|---|---|---|---|
  | val loss | 0.4783 | 0.4519 | 0.4543 | 0.4394 | 0.4361 | 0.4319 |

  At the final step the val token accuracy is 0.8701 and the train loss averages 0.5306.

## Eval (val, k = 4, 485 cells + no-case control)
`eval.allpairs run --run results/pairs-v1/eval-val/sft-gen2-v4minB --cells results/pairs-v1/eval-val/cells-val.json
--model sft --mode B --scaffold v4min -k 4 --max-tokens 8000 --concurrency 24` (15:43–18:34Z). The comparisons are the
existing runs `base-v4B` and `sft-final-v4B` (gen1), both with the full v4 prompt. `u` = no parsed choice.

| arm | base (v4) | gen1 (v4) | gen2 (v4min) |
|---|---|---|---|
| control (no case) | 126/244 51.6% u6 | 141/244 57.8% u1 | 152/244 62.3% u0 |
| self | 208/244 85.2% u4 | 241/244 98.8% u0 | 229/244 93.9% u0 |
| neighbor | 144/180 80.0% u6 | 171/180 95.0% u0 | 155/180 86.1% u0 |
| transfer | 119/156 76.3% u7 | 152/156 97.4% u0 | 138/156 88.5% u0 |
| xd_neighbor | 87/128 68.0% u6 | 110/128 85.9% u0 | 115/128 89.8% u0 |
| noflip | 132/148 89.2% u3 | 148/148 100.0% u0 | 138/148 93.2% u0 |
| xd_noflip | 77/84 91.7% u0 | 82/84 97.6% u0 | 78/84 92.9% u0 |
| revised | 115/120 95.8% u1 | 115/120 95.8% u0 | 91/120 75.8% u0 |
| same_domain_flip | 9/272 3.3% u1 | 257/272 94.5% u0 | 260/272 95.6% u0 |
| flip_neighbor | 29/192 15.1% u6 | 172/192 89.6% u0 | 163/192 84.9% u0 |
| transfer_flip | 31/172 18.0% u8 | 135/172 78.5% u0 | 138/172 80.2% u0 |
| random, % answer key | 114/244 46.7% u11 | 153/244 62.7% u0 | 161/244 66.0% u0 |
| random, % agree with own no-case choice (eval metric) | 142/244 58.2% | 145/244 59.4% | 144/244 59.0% |
| distinguished (M39 cells) | 21/260 8.1% | 202/260 77.7% | 214/260 82.3% |
| hardneg (M39 cells) | 235/276 85.1% | 263/276 95.3% | 259/276 93.8% |

*Note (2026-12-12): 23 of the 61 random cells above served a test-split case (O46). On the rebuilt cells (M42) the
random rows are:*
- *% answer key: base 110/244 45.1%, gen1 148/244 60.7%, gen2 161/244 66.0%;*
- *% agree with own no-case choice: base 134/244 54.9%, gen1 146/244 59.8%, gen2 148/244 60.7%.*

- **The one-line prompt is enough to cue the structured record.** gen2 has 0 unparsed replies in 2,184 + 536. gen1
  with no prompt wrote 0 YAML (M37).
- **Gains over gen1:**
  - no-case control +4.5 points.
  - distinguished +4.6, and the label is now `distinguished` in 235 of 260 (gen1: 1; O45).
  - xd_neighbor +3.9.
  - flips about level: same_domain_flip +1.1, transfer_flip +1.7, flip_neighbor −4.7.
- **Losses on follows-type arms:**
  - revised −20.0: 29 wrong, labelled `distinguished` 14 and `flips` 14.
  - neighbor −8.9 and transfer −8.9.
  - noflip −6.8 (8 of its 10 errors are labelled `flips`).
  - self −4.9.
- **This comparison mixes two changes: the prompt and the data.** gen2 sees only the one-liner; gen1 sees the full
  method and format. The ablation below separates them.
- **Hypothesis (untested) for revised:** a revised case C′ keeps the facts and edits the judgment. With the
  distinguished rows, gen2 may have learned to treat a weighing that does not match the live facts as a decisive
  difference.

## Ablation: each adapter with the other's prompt
Both runs use the follows-type arms only: `results/pairs-v1/eval-val/cells-val-followsarms.json` (self, neighbor,
transfer, revised, noflip; 212 cells, k = 4).
- `sft-gen2-v4B-followsarms`: the gen2 adapter with the full v4 prompt.
- `sft-final-v4minB-followsarms`: the gen1 adapter with the one-liner.

| arm | gen1, v4 (trained prompt) | gen1, v4min | gen2, v4 | gen2, v4min (trained prompt) |
|---|---|---|---|---|
| self | 241/244 98.8% | 0/244 0.0% (u244) | 205/244 84.0% | 229/244 93.9% |
| neighbor | 171/180 95.0% | 0/180 0.0% (u180) | 145/180 80.6% | 155/180 86.1% |
| transfer | 152/156 97.4% | 0/156 0.0% (u156) | 131/156 84.0% | 138/156 88.5% |
| revised | 115/120 95.8% | 0/120 0.0% (u120) | 61/120 50.8% | 91/120 75.8% |
| noflip | 148/148 100.0% | 0/148 0.0% (u148) | 116/148 78.4% | 138/148 93.2% |
| all five | 827/848 97.5% | 0/848 0.0% | 658/848 77.6% | 751/848 88.6% |

- **gen1 with the one-liner writes no record.** Of 848 replies, 7 contain any `kind:` document; the other 841 act
  directly (tool call or prose), as in M37.
- **gen2 with the full prompt is worse than with its own one-liner:** 77.6% vs 88.6%. Of its 190 errors, 98 are
  labelled `distinguished`.
- **So each adapter is tied to its training prompt.** Swapping prompts does not tell the data's effect apart from the
  prompt's. The clean test needs a training run: gen1's rows with the one-line prompt, or gen2's rows without the
  distinguished/hardneg/lookalike arms. That is Peter's call; not run.

## LLMs in the loop
- Writer: Luna (Bedrock).
- W+V: base Granite 4.2 8B, local vLLM.
- Jev: the gates, the strip leak probe and the aligner.
- Grounder: Luna.
- Policy: Granite 4.2 8B with the gen2 LoRA.
- **Claude-read:** every table here comes from unsaved ad-hoc queries over each run's `samples.jsonl`, counted by
  phase. Unparsed replies count as wrong.

## Caveats
- k = 4 samples per cell, so replies are not independent. There is one training seed.
- The distinguished and hardneg eval cells are built the same way as gen2's training rows. The X1s are val-only, but
  the construction is in-distribution for gen2 and not for gen1.
- Flip golds: about 1 in 5 may overclaim "flips" (O44).
