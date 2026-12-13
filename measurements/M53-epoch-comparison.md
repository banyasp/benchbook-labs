# M53 · 2026-12-13 · Epoch comparison before RL: 1 vs 2 epochs on gen3's SFT-side rows

**Status: PARTIAL** (1-epoch run trained 13:56–16:59 ET 2026-12-13; 2-epoch run training since 16:59 ET, 516 steps at
~35 s/step, due ~22:00 ET; val evals of both follow; queue `scripts/epochs_queue_20261213.sh`,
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

**Training (1-epoch run, `results/sft/run-gen3-first-1ep`, wandb aiu5bdjc; read from `log_history.json`).** 258 steps,
0 rows dropped for length, adapter and checkpoints 50–258 read-only. Eval loss / token accuracy on the gen2 val
targets (`results/sft/gen2/val/golden.jsonl`), next to gen3 v1 (`results/sft/run-gen3`, same eval set) at the same step:

| step | 1-epoch run | gen3 v1 |
|---|---|---|
| 50 | 0.4759 / 0.8618 | 0.4784 / 0.8611 |
| 100 | 0.4547 / 0.8655 | 0.4558 / 0.8655 |
| 150 | 0.4508 / 0.8659 | 0.4511 / 0.8659 |
| 200 | 0.4403 / 0.8684 | 0.4394 / 0.8685 |
| 250 | 0.4341 / 0.8698 | 0.4345 / 0.8700 |
| 258 (end, decayed) | 0.4325 / 0.8703 | — |
| 369 (gen3 end) | — | 0.4282 / 0.8710 |

The two runs track each other step for step (the first 258 steps of gen3 are the same 2,059 rows in the same order;
the 1-epoch run's learning rate decays over its last 26 steps where gen3's stayed flat). The 2-epoch run's first
logged step matches the 1-epoch run's exactly (step 5: loss 1.097, lr 3.077e-05), as the shared-prefix design intends.

Choice accuracy per relationship: pending (val evals after the 2-epoch run).

## LLMs in the loop
Policy: Granite 4.2 8B + the two LoRA adapters. Judge: Jev option matching in eval.allpairs scoring v4 (as M50).
