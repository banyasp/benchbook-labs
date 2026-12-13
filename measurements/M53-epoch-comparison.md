# M53 · 2026-12-13 · Epoch comparison before RL: 1 vs 2 epochs on gen3's SFT-side rows

**Status: PARTIAL** (training the 1-epoch run since 13:56 ET 2026-12-13; queue `scripts/epochs_queue_20261213.sh`,
log `logs/epochs-queue-20261213.log`). Peter raised this run on 2026-12-13 ("Yes, raise it") after
`reports/SFT epochs before RL.md`.

## Design
- Data: `results/sft/gen3-first/golden.jsonl`, gen3 v1's 2,059 SFT-side ("first") rows in their original order; the
  887 RL-pool ("second") rows are left out, so the RL pool stays unseen. gen3 v1 itself trained on all 2,946 rows.
- Runs (same seed 0, sequential order, LR 1e-4 WSD, warmup 13 steps, so identical up to the 1-epoch run's decay):
  `results/sft/run-gen3-first-1ep` (config `sft_lora.v8-first-1ep.yaml`, 258 steps, cosine decay over the last 26) and
  `results/sft/run-gen3-first-2ep` (`sft_lora.v8-first-2ep.yaml`, 516 steps, decay over the last 52). Checkpoints every
  50 steps, all kept; adapters made read-only.
- Evals: both adapters on the val cells as gen3 (`cells-val-m48.json` with the no-case control, `cells-val-gen2dist.json`),
  mode B, scaffold v4min, k = 4: runs `sft-gen3first{1ep,2ep}-v4minB(-gen2dist)`.
- To pick the RL start (scorecard from the report): parse rate as a gate; per-relationship accuracy paired by X1;
  mixed 8-rollout groups on RL-pool prompts (needs the RL reward definition, P2: e.g. which reference not_governed
  cells are scored against); choice diversity; val loss as a veto; δ-NLI as a tie-break. Also an average of the two
  adapters (merged weight deltas).

## Results
Pending.

## LLMs in the loop
Policy: Granite 4.2 8B + the two LoRA adapters. Judge: Jev option matching in eval.allpairs scoring v4 (as M50).
