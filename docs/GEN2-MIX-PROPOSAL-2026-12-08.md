# Gen2 SFT mix: inventory and proposal (2026-12-08, Claude, for Peter's decision)

Everything here is a proposal. Nothing is generated until Peter approves (Bedrock spend; standing rule). Numbers come
from `results/sft/gen1/sft.jsonl` (2,210 rows), `data/datasets/pairs-v1/cells-full*.json` (train anchors, both cases
train-split) and the stratified split `results/rl/split-proposal-v2/split.json` (261 SFT-side / 115 RL-side families;
332 / 144 train X1s).

## 1. What gen1 has, by branch part

| relationship (arm) | gen1 rows: 70% part | gen1 rows: 30% part | train cells not in gen1 |
|---|---|---|---|
| in-domain flip (`same_domain_flip`) | 357 | 150 | 42 |
| own case (`self`) | 304 | 134 | 38 |
| flip-transfer (`transfer_flip`) | 199 | 84 | 33 |
| in-domain neighbor (`neighbor`) | 184 | 81 | 28 |
| cross-domain transfer (`transfer`) | 177 | 80 | 25 |
| non-flip edit (`noflip`) | 176 | 70 | 22 |
| unrelated (`random`) | 146 | 68 | 18 |
| **total** | **1,543** | **667** | |
| flip-neighbor (`flip_neighbor`) | 0 | 0 | 380 |
| cross-domain neighbor (`xd_neighbor`) | 0 | 0 | 227 |
| revised case (`revised`) | 0 | 0 | 211 |
| cross-domain non-flip edit (`xd_noflip`) | 0 | 0 | 157 |
| distinguished | 0 | 0 | 0 (not built) |
| look-alike unrelated (same domain) | 0 | 0 | 0 (recipe exists) |
| no case | 0 | 0 | 476 X1s (no case needed) |

Shares in gen1: follows 54.6%, flips 35.7%, not_governed 9.7%, distinguished 0, no case 0 (M30).

## 2. One objection before adding rows

**Keep flip-neighbor, cross-domain neighbor and cross-domain non-flip edit out of training (SFT and RL).** They
are the evidence that SFT generalizes to relationships it never saw (flip-neighbor 15.9 → 90.9%, M17). Training on
them would cost the paper that result. "Revised" can stay out too: it is the same as own-case from SFT's point of
view (Peter, 2026-11-13). If Peter wants these in training, hold out a matched set first.

## 3. Proposed gen2 (all new rows go on the 70% part unless marked; the 30% part is the RL / second-SFT branch)

| slice | rows | source of the gold | target writer | est. Bedrock | why |
|---|---|---|---|---|---|
| gen1 rows that pass the fidelity gate (O38/R104) | ≤ 2,210 | existing | existing; failing targets fall back to Luna's own text or are rewritten | ≈ $0 (gate on GPU: local panel) | unsupported claims in ~6/10 Granite targets (audit pilot) |
| no case | 332 (one per 70%-side X1) + 144 on the 30% part | X1's gold | **212 already built at no cost** (`pipeline.sft.nocase_rows`: the random arm's Granite no-case reasoning + verdict, re-wrapped with the no-case prompt; 2 rejects for malformed `tempting_wrong` in gen1 rows); the other ~264 X1s through the random-arm pipeline without the case | ≈ $3–5 | decide well without a case; the no-case baseline for "does the case help" |
| look-alike unrelated (same domain, different decision) | ~150 (half of the unrelated slice) | X1's gold (not_governed) | as random arm | ≈ $3 | domain vocabulary is not relevance; the strongest distractor (review 24) |
| distinguished, G1 (leave-one-out flips) | ~300 (+100 follows controls) | by construction (the removed item's `then`) | LOO rewrite prompt (draft, Peter reviews) then the usual target pipeline | ≈ $10 + ≈ $5 targets | the missing relation; addresses δ-NLI rigidity (O35/R103) |
| distinguished, G2 (targeted add_fact v2) | ~150 changed + ~150 hard negatives | panel rule (unanimous local panel; M33: 94.9% precision on known flips) | propose_fact v2 (draft, Peter reviews) | ≈ $40–80 | differences nobody listed; hard negatives teach not to over-distinguish |
| taken out of saturated arms | −350 (see §5.4) | | | | from saturated arms: self (98.8% val), noflip (100%), neighbor |

Shares after, if every slice above is built and 350 rows are taken out (computed from the counts above:
follows 1,207 − 350 + 100 G1 controls + 150 G2 negatives = 1,107; flips 789; not_governed 214 + 150 = 364; no case
476; distinguished 300 + 150 = 450; **total ≈ 3,190 rows**):

| relation | rows | share |
|---|---|---|
| follows | 1,107 | 34.7% |
| flips | 789 | 24.7% |
| not_governed (unrelated + look-alike) | 364 | 11.4% |
| no case | 476 | 14.9% |
| distinguished | 450 | 14.1% |

That is more distinguished than review 24's ~8% and more rows than gen1, so one epoch is ≈ 5–5.5 h on one L40S.
To land near 8% distinguished and ~2,600 rows: G2 at 150 changed + 150 negatives only after G1 is audited, take 600
instead of 350 out of the saturated arms, and halve no case on the 70% part. Recommendation: build everything, then
choose the mix in code (a row budget per slice), so that the 2×2 mix ablation costs no new generation.

**Total new Bedrock: ≈ $60–100**, most of it G2. G1 + no case + look-alike alone: ≈ $25.

## 4. Order inside the run (70/30 branch design)

`training.order_for_branch` puts every 70%-side row first (shuffled), then every 30%-side row; `sft_lora --branch-save`
saves the checkpoint exactly at the boundary, before the WSD decay. Two arms from one run: (a) continue SFT on the 30%
(the same run's final model), (b) GRPO on the 30% from the branch checkpoint. Note: the 30% part's new slices
(no case, distinguished) must also exist as RL pool rows for arm (b) to be a fair comparison.

## 5. Decisions for Peter

1. Keep the extension arms and revised out of training (§2)? Recommendation: yes.
2. Approve generation in two steps: first G1 + no case + look-alike (≈ $25), then G2 (≈ $40–80) after the G1
   audit? Recommendation: yes, after Peter reviews the two draft prompts.
3. The fidelity gate: drop failing targets, or fall back to Luna's own text? **Revised recommendation (02:30 ET, after
   the full audit, M35):** neither as first proposed.
   - Luna-fallback rows are no cleaner (fidelity high in 28.1% vs 29.7%), so falling back does not fix fidelity.
   - One Luna audit pass is a moderate-reliability rater (test-retest κ 0.44 on the fidelity family), too noisy to
     drop single rows on.
   - Proposal: a grounding rewrite (the writer must quote the trace or case for every record claim, and a code check
     verifies the quotes), then re-audit. Drop a row only when two audit passes agree it fails.
4. Rows taken from saturated arms: which ones, and how many? Recommendation: self −150, noflip −100, neighbor −100.
