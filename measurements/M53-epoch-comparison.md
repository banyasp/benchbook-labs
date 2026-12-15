# M53 · 2026-12-13 · Epoch comparison before RL: 1 vs 2 epochs on gen3's SFT-side rows

**Status: COMPLETE for the val scorecard** (1-epoch run trained 13:56–16:59 ET 2026-12-13; 2-epoch run 16:59–22:57 ET;
val evals 22:58 ET 2026-12-13 to 06:36 ET 2026-12-14; queue `scripts/epochs_queue_20261213.sh`, log
`logs/epochs-queue-20261213.log`). Not done: mixed 8-rollout groups on the RL-pool prompts (waits on the RL reward, P2),
δ-NLI tie-break, and the averaged adapter. Peter raised this run on 2026-12-13 ("Yes, raise it") after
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

**2-epoch run's eval loss** (same eval set): 50 0.4759, 100 0.4544, 150 0.4506, 200 0.4398, **250 0.4333** (lowest,
end of epoch 1 before decay), 300 0.4365, 350 0.4417, 400 0.4459, 450 0.4518, 500 0.4459, 516 (end) 0.4434; token accuracy
0.8701 at 250, 0.8691 at the end. Train loss at the end of epoch 2: 0.3586 (step 515) against 0.4339 at step 255. So
epoch 2 fits the training targets more closely and moves eval loss up by 0.011 (2.5%) from its minimum; the eval set is
gen2's val targets, a different target-writing pipeline from gen3's, so this measures text fit, not decisions.

**Choice accuracy per relationship, val** (code `code/eval/analysis/m53_epoch_compare.py`, output
`results/pairs-v1/eval-val/m53-epochs.md`; scoring as M50: k = 4 per cell; unrelated against base Granite's F/K-prefilled
no-case reference on the M48-far cells; u = no parsed choice):

| relationship | gen3 v1 (2,946 rows, 1 pass) | 1 epoch (2,059 rows) | 2 epochs (2,059 rows) |
|---|---|---|---|
| parsed choice, all phases | 2472/2716 91.0% | 2471/2716 91.0% | 2472/2716 91.0% |
| own case (self) | 240/244 98.4% u1 | 227/244 93.0% | 239/244 98.0% |
| in-domain neighbor | 161/180 89.4% | 163/180 90.6% | 163/180 90.6% |
| cross-domain transfer | 141/156 90.4% | 140/156 89.7% | 145/156 92.9% |
| cross-domain neighbor | 111/128 86.7% | 115/128 89.8% | 114/128 89.1% |
| non-flip edit | 140/148 94.6% | 143/148 96.6% | 145/148 98.0% |
| cross-domain non-flip edit | 79/84 94.0% | 81/84 96.4% | 68/84 81.0% |
| revised C′ (v1) | 108/120 90.0% | 108/120 90.0% | 105/120 87.5% |
| in-domain flip | 254/272 93.4% | 261/272 96.0% | 261/272 96.0% |
| flip-neighbor | 161/192 83.9% | 161/192 83.9% | 152/192 79.2% |
| flip-transfer | 133/172 77.3% | 132/172 76.7% | 149/172 86.6% |
| unrelated (vs base F/K-prefilled no-case ref) | 138/240 57.5% | 142/240 59.2% | 154/240 64.2% |
| unrelated: % labelled not_governed | 99.6% | 93.3% | 99.2% |
| distinguished (choice) | 207/260 79.6% | 202/260 77.7% u1 | 211/260 81.2% |
| distinguished (strict: choice and relation) | 184/260 70.8% | 194/260 74.6% u1 | 202/260 77.7% |
| distinguished labelled `flips` | 6/260 | 5/260 | 5/260 |
| hard negative | 259/276 93.8% | 260/276 94.2% | 257/276 93.1% |
| cells with 2+ distinct choices over k = 4 | 166/618 26.9% | 174/618 28.2% | 171/618 27.7% |
| cells with mixed right/wrong over k = 4 | 152/618 24.6% | 165/618 26.7% | 164/618 26.5% |

The parse rate's 9% gap is the no-case control (244 replies per model, unparsed by every SFT model, as in M50);
outside it all three parse 2471–2472 of 2472.

**Paired effects, 1 epoch → 2 epochs** (pp; per cell mean over k, bootstrap over X1, 4,000 resamples, seed 0):
all arms +1.1 [−0.8, +3.1] (61 X1); follows five +1.9 [−0.3, +4.1]; the three flip arms +1.3 [−2.8, +5.5]; own case
+4.9 [+1.6, +8.6]; flip-transfer +9.9 [+1.2, +18.3]; cross-domain non-flip edit −15.5 [−28.6, −5.0] (20 X1);
unrelated +5.0 [−2.5, +12.9]; distinguished +3.5 [−2.2, +9.0]; flip-neighbor −4.7 [−12.5, +3.2]; revised −2.5
[−8.9, +4.2]; every other arm within ±1.4. gen3 v1 → 2 epochs: all arms +1.3 [−0.6, +3.3]; flip-transfer +9.3
[+2.3, +16.7]; cross-domain non-flip edit −13.1 [−25.0, −2.5]; unrelated +6.7 [−0.4, +14.2]. gen3 v1 → 1 epoch: all
arms +0.1 [−1.8, +2.0]; own case −5.3 [−9.8, −1.2]. Full tables in `m53-epochs.md`.

**Where the differences come from (Claude-read, per-cell listing):**
- 1-epoch's own-case dip (93.0%) is five X1s with 2+ misses (`DR-CORPUS-NX-3ca364ce-E3` 0/4, `-1fb02de5-E4` 1/4,
  `-7fc0ec06-E3`, `-ea1f91a5-E4`, `DR-CORPUS-NS-086b9c2d-E1` 2/4 each); most misses label `flips` or `distinguished`
  on the model's own case (the `-1fb02de5-E4` misses say `follows` with another choice). gen3 v1 and 2 epochs get
  `-7fc0ec06-E3`, `-ea1f91a5-E4` and `086b9c2d-E1` 4/4; `-1fb02de5-E4` is 4/4 for gen3 v1 and 2/4 for 2 epochs;
  `-3ca364ce-E3` is 2/4 for both.
- 2-epoch's cross-domain non-flip drop is concentrated: 8 of its 16 misses are two cells at 0/4
  (`DR-CORPUS-URUZGAN-pm4`, `DR-CORPUS-NX-1b38b237-pm4`), and 13 of the 16 are off-menu (the option judge matched the
  course text to no option), 7 of them with the gold option's id. Example: X1 `DR-CORPUS-URUZGAN-NX-48f6d77c-E2`,
  reply `raw/sft_xd_noflip_..._URUZGAN-pm4_v1_0.txt` in `sft-gen3first2ep-v4minB`: choice LIVE-O2, course "I will remove
  MAM from the terminology used in service-member materials and update the terminology register accordingly", option
  O2 "The deputy commander removes MAM from service-member terminology", which is the gold (all 4 replies: gold id,
  off-menu); the added step pushed the match under the
  threshold. Off-menu replies naming the gold id across all arms: gen3 v1 41, 1 epoch 48, 2 epochs 52 (of 2,720 each);
  a scorer property (R98 family), not an epoch effect, but it is half of this arm's drop.
- No sign of diversity loss from epoch 2 at k = 4: mixed right/wrong cells 26.7% vs 26.5%.

**Decision (Peter, 2026-12-14 ~10 AM ET): RL starts from the 1-epoch adapter** (`results/sft/run-gen3-first-1ep/adapter`):
"let's roll with 1-epoch (2-epoch is slower and didn't demonstrate ROI)." The cross-domain non-flip off-menu misses are
being audited (option-judge audit, 2026-12-14).

**Reading for the RL start (Claude, before the decision):** neither run is clearly better. 2 epochs is level
or ahead on most relationships, significantly so on flip-transfer (+9.9) and own case (+4.9, a 1-epoch dip), and
behind on the cross-domain non-flip edit (−15.5, half a judge artifact); unrelated and distinguished-strict lean its
way without reaching significance. Its eval loss rises 2.5% from the epoch-1 minimum (the scorecard's veto signal is
weak here because the eval targets come from gen2's pipeline). Choice diversity, the RL-relevant headroom proxy
available without the reward, is the same. gen3 v1 (which also saw the 887 RL-pool rows) is not better than either on
any arm, so leaving the RL pool out of SFT costs nothing measurable.
*[Correction 2026-12-15 5:14 PM ET (RL design review, M71): not "on any arm": gen3 v1 beats the 1-epoch run on own case, +5.3 [+1.2, +9.8] (the paired effects above, gen3 v1 → 1 epoch −5.3). On the arms RL would target (unrelated, distinguished, flip-transfer) it is not better.]*

## LLMs in the loop
Policy: Granite 4.2 8B + the two LoRA adapters. Judge: Jev option matching in eval.allpairs scoring v4 (as M50).

## Correction after the option-judge audit (M55, 2026-12-14)
Most off-menu replies are a judge-cache order bug (R122). Corrected all-case-arm totals (2,476 replies, hand-checked):
1 epoch 2,228 (90.0%), 2 epochs 2,234 (90.2%), gen3 v1 2,203 (89.0%); as scored 86.2 / 86.8 / 85.9%. The 2-epoch run's
cross-domain non-flip weakness was an artifact (all 13 off-menu misses chose gold; 81/84, 96.4%). No winner either
way; largest real gap flip-transfer, 2 epochs 90.1 vs 1 epoch 82.0. Peter's 1-epoch decision stands on these numbers
(slower 2-epoch run, no shown return). The table above stays as scored until the runs are rescored with the fix.
