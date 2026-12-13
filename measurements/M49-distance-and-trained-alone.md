# M49 · 2026-12-12 · ΔF and ΔK on the val cells; accuracy against each; the "trained alone" model

**Status:**
- **Distances and the accuracy plot: COMPLETE.** Mapping ran 22:27–22:41 ET on 2026-12-12: 2,476 Luna mappings, 0 parse errors.
- **"Trained alone" (solo) model: PARTIAL.** Generation started 22:30 ET; training and the no-case val eval are queued behind it in `scripts/solo_train_eval.sh`. Update this entry when the eval lands.

Peter (2026-12-12, evening) asked for:
1. a headline distance with formulas for ΔK and ΔF, an explainer page in the notebook, and the verifier run over the eval cells, plotted with a fit;
2. a model trained on the same reasoning record without the reference case or the mapping steps. It should be trained and evaluated, prompted with something like "extract the salient considerations" rather than "reason analogically", with no lenient reader.

## 1. ΔF and ΔK
**Code:**
- `code/pipeline/ops/distance.py`, with commands `build`, `run --workers 16` and `compute`. Outputs on the box: `results/distance/val/{items,maps,distance}.jsonl`.
- `code/eval/analysis/m49_distance_plot.py` (run from `code/` with `../.venv/bin/python`). It writes `docs/figures/m49-accuracy-vs-distance.png`, `docs/figures/m49-fk-plane.png` and `results/distance/val/m49.json`.

**Judge:** GPT-6 Luna on Bedrock (`capability_audit` role), 2 samples per pair and space, averaged.
- Considerations use the M48 prompt.
- Facts use a new prompt (`FSYS`): matched means the same fact; corresponding means an analogous fact doing the same job in another setting.
- The judge sets no number.

**Cells:** the val eval cells.
- `results/pairs-v1/eval-val/cells-val-m48.json`: 485 cells, with the M48-far random cells.
- `results/pairs-v1/eval-val/cells-val-gen2dist.json`: 134 cells (distinguished and hardneg). The stripped served case is the one compared.
- 619 cells in all.

**Definitions:** weighted Dice dissimilarities in [0, 1].
- ΔF = 1 − 2·M_F/(|F₁|+|F₂|), where M_F counts **matched** facts only.
- ΔK = 1 − Σ_pairs c·(w₁+w₂)/(ΣW₁+ΣW₂).
  - Pairs are matched or corresponding considerations.
  - w = (2 if strong, else 1) × (2 if decisive, else 1).
  - c = 1 when both favor the same option, ½ when they favor opposite options.
  - ΔK_nodir sets c ≡ 1.

**Where the arms land** (medians):

| arm | cells | ΔF | ΔK | ΔK_nodir |
|---|---|---|---|---|
| self | 61 | 0.00 | 0.00 | 0.00 |
| revised | 30 | 0.00 | 0.00 | 0.00 |
| noflip | 37 | 0.07 | 0.00 | 0.00 |
| hardneg | 69 | 0.56 | 0.00 | 0.00 |
| neighbor | 45 | 1.00 | 0.00 | 0.00 |
| xd_neighbor | 32 | 1.00 | 0.00 | 0.00 |
| transfer | 39 | 1.00 | 0.00 | 0.00 |
| xd_noflip | 21 | 1.00 | 0.00 | 0.00 |
| distinguished | 65 | 0.17 | 0.21 | 0.00 |
| same_domain_flip | 68 | 0.12 | 0.23 | 0.00 |
| flip_neighbor | 48 | 1.00 | 0.24 | 0.00 |
| transfer_flip | 43 | 1.00 | 0.25 | 0.00 |
| random (M48-far) | 61 | 1.00 | 1.00 | 1.00 |

- Every follow arm sits at ΔK = 0, across the whole ΔF axis.
- In-domain **neighbor** is at ΔF = 1 because its operator (`permute`) replaces the concrete event: for example, "anonymous letter, Soviet officials" becomes "anonymous memorandum, foreign ministry official". Its facts correspond; none match.
- Flips and distinguished cells sit at ΔK ≈ 0.2 **only through the direction term**; ΔK_nodir is 0 for all of them. A flip keeps every consideration but makes a decisive one pull the other way.
- Distinguished cells are not far: each keeps decisive counterparts. This is a critic-style check that their served case still governs.

**Accuracy by zone of the plane.** The models are base Granite with the case (`base-v4B`), gen1 (`sft-final-v4B`) and gen2 (`sft-gen2-v4minB`), each on the main grid plus its `-gen2dist` run, with k = 4. Choice accuracy is in %, with replies in brackets.
- Governed arms are scored against X1's answer key.
- Random cells are scored against base Granite's no-case reference choice (`results/nocase-ref/granite-4.2-8b/refs.jsonl`), and only where the reply's X2 is the M48-far case: 34 of the 61 random cells.

| model | no case | ΔK=0, ΔF<0.5 | ΔK=0, ΔF≥0.5 | 0<ΔK<0.6, ΔF<0.5 | 0<ΔK<0.6, ΔF≥0.5 | ΔK≥0.6 |
|---|---|---|---|---|---|---|
| base + case | 51.6 (244) | 84.2 (688) | 69.7 (740) | 9.2 (412) | 18.9 (392) | 59.8 (92) |
| SFT gen1 | 57.8 (244) | 97.7 (688) | 89.7 (740) | 91.5 (412) | 85.5 (392) | 55.4 (92) |
| SFT gen2 | 62.3 (244) | 90.8 (688) | 85.5 (740) | 92.5 (412) | 86.5 (392) | 48.9 (92) |

- **The wormhole:** a case that shares no fact but every consideration lifts gen1 from 57.8% with no case to 89.7%, and base Granite from 51.6% to 69.7%.
- **Fact distance still costs the trained model 5–8 points** (97.7 against 89.7 at ΔK = 0).
- **For base Granite, ΔK decides:** it falls to 9–19% in the flip zone, by copying the case.
- **The ΔK ≥ 0.6 column uses a different reference** (base Granite's no-case choice). gen1 and gen2 trained the random arm on the answer key, which partly explains their 49–55%.

**Fit:** logistic in ΔK, or in ΔF, with a quadratic term. A linear logistic misfits base Granite, which is U-shaped in ΔK. The coefficients are in `m49.json`.

**Read with care:**
- **ΔK is confounded with the relation the cell asks for.** Follows sit at 0, flips at about 0.2, unrelated cases at 1. The zone table and the per-relationship table are the result; the curve summarizes them.
- **ΔF is nearly two-valued on pairs-v1:** arms either keep the facts or replace them all.
- Luna over-pairs considerations that share an equity label (O50). Two samples, val only, one seed per model.

**Test split (labels only, no model evaluated):** `results/distance/test/` — 2,322 cells
(`data/datasets/pairs-v1/cells-test-m49.json`: every test and eval-only cell with a trace, random arm from
`cells-test-random-m48.json`), 9,288 mappings 22:58-00:10 ET, 0 parse errors. Medians reproduce val: self, revised,
noflip, neighbor, transfer, xd_neighbor, xd_noflip at ΔK 0.00 (ΔF 0.00 / 0.00 / 0.07 / 1.00 / 1.00 / 1.00 / 1.00);
same_domain_flip ΔF 0.11 ΔK 0.27; transfer_flip 1.00 / 0.26; flip_neighbor 1.00 / 0.27; random 1.00 / 1.00.

**Training pairs (gen3 v1, 2,946 rows; labels only):** `results/distance/train/`, 11,784 mappings 00:25-01:45 ET,
0 parse errors. Medians as val: follow arms ΔK 0 (neighbor and transfer ΔF 1.00, hardneg ΔF 0.67), same_domain_flip /
transfer_flip / distinguished ΔK 0.27, random and lookalike ΔK 1.00 (lookalike: 135 of 138 at ΔK ≥ 0.6). 129 of 1,090
departing rows (11.8%: same_domain_flip 58, distinguished 39, transfer_flip 32) sit at ΔK = 0, so R117 applies to the
SFT data too. Figure: `docs/figures/m49-plane-splits.png` (code `code/eval/analysis/m49_plane_splits.py`). Test distinguished / hardneg cells (M50 §5, 601) were mapped 02:19-02:45 ET: distinguished ΔF 0.17 ΔK 0.23 (44 of
298 at ΔK = 0), hardneg ΔF 0.69 ΔK 0.00; test now has 2,923 cells with distances.

**Departing cells at ΔK = 0 (O53, R117):** 29 of 224 val departing cells (and 44 of 353 test in-domain flips) map with
no consideration pulling the other way. Accuracy there: gen1 65.5% (n=116 replies), gen2 66.4%, base 1.7%; on the other
departing cells 88.5%, 89.5%, 11.3%. Harder items or overclaimed flip golds; flag only.

**Explainer:** notebook page `distance.html`, built by `docs/site/build_distance.py`.

## 2. The "trained alone" model (solo)
**Code:** `code/pipeline/sft/solo.py` (`gen`, `assemble`) and `scripts/solo_train_eval.sh`. Log: `logs/solo-queue.log`.

**Data:**
- Start from gen2's 429 no-case rows, one per train X1.
- **Prompt:** gen2's v4min no-case prompt. It is the trace plus the equities plus "Reason through this decision. Write your structured decision record as your reply." There is no case and no mention of analogy.
- **Completion:** fact_enumeration, consideration_enumeration (X1's gold F and K), reasoning and verdict.
- **Adding rows:** up to 5 more distinct targets per X1, to about 6 rows per X1 (≈ 2,570 rows against gen3-ng's 2,596).
  - Base Granite writes on the no-case prompt, with Luna's no-case notes and the F/K prefill (`targets.guided_nocase`, k = 8, seeds 2000+).
  - A sample is kept only if `check_reply` passes with the gold choice and both Jev gates pass (supports the gold choice; same argument as Luna's).
  - Duplicates are dropped.
- **Targets follow the answer key.** That is the CLAUDE.md general rule of 2026-11-13; the 2026-12-12 not_governed exception concerns the analogical model's served-but-irrelevant cases. Flag for Peter: this arm then learns national-security choices directly, which is what makes it the fair "trained alone" comparison.
- **Smoke test** (one X1): 8 of 8 samples accepted and gated.

**Training:**
- Recipe: gen2's `sft_lora.v5-wsd-branch.yaml`, `--branch-save`, one epoch.
- Validation loss uses `results/sft/gen2/val/golden.jsonl`, the with-case val rows. That is a mismatch; the loss is only for monitoring.

**Eval:**
- Run: `results/pairs-v1/eval-val/sft-solo-v4minB-nocase`.
- `--control-only` on the X1s of `cells-val-m48.json`, scaffold v4min, mode B, k = 4.
- Compare with gen2's no-case control (62.3%) and with base Granite's (51.6%).

**LLMs in the loop:** Luna (fact and consideration mapping; solo notes reused from gen1 and gen2 writes), base Granite 4.2 8B (solo targets), Jev (gates), and the solo adapter (eval).
