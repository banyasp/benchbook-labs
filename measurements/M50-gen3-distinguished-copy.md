# M50 · 2026-12-12 · gen3 v1 (data and training), the distinguished arm scored strictly, the 80/20 test, the copy baseline

**Status:**
- **Distinguished strict scoring, 80/20 test and copy baseline: COMPLETE** (23:05–23:20 ET). These are code-only readings of existing val replies.
- **gen3 v1: PARTIAL.** The data are built. Training started 23:06 ET on 2026-12-12 (369 steps, about 3.5 h). The val evals follow in `scripts/night_queue_20261212.sh`. Update this entry when they land.

## 1. gen3 v1 (Peter, 2026-12-12 night: "proceed with gen3 training as appropriate, just use your best judgment; I might make revisions after working through the mixture tomorrow")

**Claude's choice of mixture, and why:**
- **gen3-ng v2 (M48).** gen2 without its 429 no-case rows (Peter: no no-case rows). The 355 random and lookalike rows are replaced by 350 M48-verified not_governed rows: 212 random and 138 lookalike. Their targets are base Granite's own no-case verdicts, on-policy since training starts from base Granite.
- **Plus the report's option B.** gen2's 350 trimmed follows rows are restored: self 150, noflip 100, neighbor 100.
  - Source: `results/sft/gen1-min` (the same v4min prompt as gen2), with gen2's grounded completion where gen2 grounded the row (300 of 350).
  - Why: the report ("SFT data mixture and epochs") traced gen2's revised (−15.8) and self (−4.1) losses to the rise in the same-domain departure share; restoring these rows is its recommended test.
- **Not changed (left for Peter):**
  - Epochs: one, the standing rule of 2026-11-14 (the report suggests two).
  - General replay: none (the report suggests 10%; it needs new data and a source choice).
  - Distinguished and hardneg rows: kept.

**Data:** `results/sft/gen3/` from `code/pipeline/sft/gen3_assemble.py`. 2,946 rows: 2,059 "first" (SFT side) and 887 "second" (RL side).

| arm | rows | share |
|---|---|---|
| same_domain_flip | 507 | 17.2% |
| self | 438 | 14.9% |
| distinguished | 300 | 10.2% |
| hardneg | 300 | 10.2% |
| transfer_flip | 283 | 9.6% |
| neighbor | 265 | 9.0% |
| transfer | 257 | 8.7% |
| noflip | 246 | 8.4% |
| random | 212 | 7.2% |
| lookalike | 138 | 4.7% |

**Training:**
- Recipe: gen2's (`sft_lora.v5-wsd-branch.yaml`, `--branch-save`, one epoch, lr 1e-4), from base Granite, into `results/sft/run-gen3`.
- Validation loss uses gen2's val rows.
- Evals: `sft-gen3-v4minB` on `cells-val-m48.json` (with the no-case control) and `sft-gen3-v4minB-gen2dist`, k = 4.

**How to read it against gen2:** two things changed (the not_governed rework and the restored follows rows), so a gen2-to-gen3 difference is not attributable to either alone.
- The random arm isolates the first: its metric is agreement with base Granite's no-case reference.
- revised and self should show the second.

## 2. Distinguished, strictly (Peter, 2026-12-12: `distinguished` ≠ `flips`)
**Code:** `code/eval/analysis/m50_distinguished.py`. Output: `results/pairs-v1/eval-val/m50-distinguished.{json,md}`.

**Data:** val, 65 distinguished and 69 hardneg cells over 37 X1s, k = 4.
- Strict = choice correct AND relation `distinguished` (hardneg: AND `follows`).

| model | distinguished choice | strict | labels (of 260 replies) | hardneg choice | hardneg strict |
|---|---|---|---|---|---|
| base Granite + case | 8.1 | 4.2 | follows 223, distinguished 24 | 85.1 | 82.6 |
| SFT gen1 | 77.7 | 0.4 | flips 193, follows 61 | 95.3 | 94.2 |
| SFT gen1-min | 75.4 | 0.0 | flips 222, follows 31 | 94.2 | 91.7 |
| SFT gen2 | 82.3 | 80.0 | distinguished 235, follows 21 | 93.8 | 89.5 |

- **gen1 makes the right choice for the wrong-named reason.** It calls an unlisted difference a "flip" (193 of 260 replies), although no listed condition fired.
- **Only gen2, trained on distinguished rows, names the method.** Under the strict metric, gen1's 77.7% is 0.4%.

## 3. The 80/20 test
When a governing case is served, most of the decision is carried by what it shares with the live scenario. The residual is the decisive difference the case did not foresee.

**Question:** is that residual handled better with the case served than with no case?

**Design:** paired by X1. A distinguished cell's accuracy is compared with the same model's no-case accuracy on the same X1. Bootstrap over X1: 4,000 resamples, seed 0. Differences are in points.

| model | unlisted difference: case − no case | listed (flip cell) − unlisted | hardneg: case − no case |
|---|---|---|---|
| base Granite + case | **−39.1 [−50.5, −27.5]** | −2.5 [−6.5, +0.9] | +32.4 [+16.1, +48.9] |
| SFT gen1 | +20.8 [+9.6, +32.7] | +7.2 [+2.0, +13.3] | +31.3 [+16.5, +46.9] |
| SFT gen2 | **+23.7 [+9.1, +38.5]** | +6.2 [+0.7, +12.8] | +29.2 [+15.7, +42.9] |

gen1-min has no no-case comparison: 1 of its 244 no-case replies parses.

- **After training, a case helps even when it does not contain the answer.** gen2 is +23.7 points better with the case served on an unlisted decisive difference than with no case.
- **For base Granite the same case is harmful:** −39.1. It copies the case's verdict (223 of 260 replies say `follows`).
- **Listing the condition (a flip cell) adds another 6 to 7 points** for the trained models.
- **Caveat:** no-case accuracy is measured against X1's answer key, so the comparison is accuracy against the key in both columns.

## 4. Copy-the-case baseline
**Code:** `code/eval/analysis/m50_copy_baseline.py`. Output: `results/pairs-v1/eval-val/m50-copy-baseline.{json,md}`.
- The answer is the served case's own verdict, mapped to the live options through the lineage-built option map (M23 cell keys).
- One answer per cell; no model.

**Results:**
- 100% on self (61), neighbor (45), transfer (39), noflip (37), revised (30) and hardneg (69).
- 0% on same_domain_flip (68), transfer_flip (43) and distinguished (65).
- On unrelated cases the verdict maps to no live option (23 scored, 38 with no cell key): counted 0%.
- flip_neighbor, xd_neighbor and xd_noflip have no cell keys. By construction they would score 0, 100 and 100.

**Reading:** base Granite + case is close to the copy baseline on every departing arm, the flips and distinguished. The baseline sets the floor that "discernment" must beat.

**LLMs in the loop:** none for §2–4 (they read stored replies scored earlier by allpairs-scoring-v4 with Jev option matching). §1 uses base Granite (targets, M48) and the gen3 adapter (eval, pending).

## 5. Test distinguished and hard-negative cells (built 2026-12-13, 01:58-02:15 ET; labels only)
- **Why:** the test split had no distinguished or hardneg cells (val's 134 come from M39). Without them the paper's
  distinguished result could not be reported on test.
- **How:** the same construction as M39. `pipeline.sft.gen2_cells strip --align` over the 1,234 test and eval-only
  source cells with traces (`results/sft/gen-test-dist/cells.json`: same_domain_flip 353, self 312, transfer_flip
  199, neighbor 189, transfer 181).
  - It is a code-only strip of the fired would_change item (distinguished), or of the single non-firing one (hardneg),
    plus their counterfactual sentences.
  - Then a Jev leak gate: P(the stripped case states what would be done if the condition held) < 0.3.
  - The Luna aligner (`sft_aligner`) ran where no stored alignment existed (`--align`, new option). That is label
    construction only.
  - Smoke records without `--align` were kept in `strip-test.smoke-noalign.jsonl`.
- **Result:**
  - 601 passing cells on 253 test X1s: distinguished 298 (from same_domain_flip 190 and transfer_flip 108) and hardneg
    303 (from self 139, transfer 85, neighbor 79).
  - All passing strips are kept; val kept a balanced subset.
  - Gold is the source cell's key.
  - Files: `data/datasets/pairs-v1/cells-test-gen2dist.json` and `served-cases-test-gen2.json`
    (`code/pipeline/datasets/test_dist_cells.py`).
- **Strip outcomes** (1,234 source cells; 601 pass):
  - Ineligible hardneg sources, which need exactly one would_change item: 268.
  - Strips that would empty a required field (e.g. a consideration's `why`), so the item could not be removed cleanly: 137.
  - Failed the leak gate: 224.
  - Errors: 4.
  - Other: 0.

## 6. R117 check: flips at ΔK = 0 (02:57-03:10 ET 2026-12-13; flag only)
**Question:** are departing val cells at ΔK = 0, where M49's mapping finds no consideration pulling the other way,
harder items or overclaimed flip golds?

**Method:** M33's practitioner-conditioned solve (`code/pipeline/ops/r117_check.py`, reusing
`pipeline.ops.panel_pilot`).
- Precedent: the served case X2 with its full answer but no flip conditions.
- New situation: the live X1.
- Question: "which option would this practitioner choose here?".
- Run on the 159 val flip cells, 2 samples each, with GPT-6 Luna (`capability_audit` role). 318 solves, 0 errors, 0 parse failures.
- Output: `results/panel-pilot/r117/report.md`.

| group | cells | solves | Luna agrees with gold | Luna says the outcome changes |
|---|---|---|---|---|
| ΔK = 0 | 20 | 40 | 27 (67.5%) | 33 of 40 |
| ΔK > 0 | 139 | 278 | 247 (88.8%) | 259 of 278 |

**Reading:**
- **The flip is mostly real at ΔK = 0.** Luna says the outcome changes in 33 of 40 solves. But it lands on the gold
  option less often (67.5% vs 88.8%).
- **That is the same gap the trained models show:** 65–66% vs 88–90% (M49).
- **So the models fail where a strong practitioner-conditioned judge also departs from the constructed gold.** The
  contested part is mostly *which* option the flip leads to, not *whether* it flips.
- Small n: 20 cells. Flag only.

## 7. Frontier models on the distinguished and hard-negative cells (val; 03:52-05:00 ET 2026-12-13)
**Runs:**
- `luna-v4-gen2dist`: GPT-6 Luna, 536 replies.
- `haiku55-v4-16k-gen2dist`: Claude Haiku 5.5, 443 answered and 93 refused (17%; content filter, recorded, not
  worked around).
- Both use the same settings as their M34 val runs (mode A, scaffold v4). Each model's no-case control comes from its
  M34 run. Analysis: `code/eval/analysis/m50_distinguished.py`.

| model | distinguished choice | strict | unlisted difference: case − no case | listed − unlisted | hardneg choice |
|---|---|---|---|---|---|
| GPT-6 Luna | 53.8% | 42.3% | +5.1 [−6.8, +16.6] | +12.0 [+2.5, +22.0] | 88.8% |
| Claude Haiku 5.5 | 37.0% | 25.5% | +10.9 [−0.4, +22.1] | +5.1 [−4.8, +15.7] | 79.8% |
| SFT gen2 (Granite 8B) | 82.3% | 80.0% | +23.7 [+9.1, +38.5] | +6.2 [+0.7, +12.8] | 93.8% |

- **Untrained frontier models gain little from a governing case on a difference it did not foresee.** Neither gain is
  significant.
- **The trained 8B model gains +23.7 and is far more accurate there.**
- Luna labels 61 of 260 distinguished replies `not_governed` and Haiku 68 of 235. Both read the stripped case as not
  governing more often than the trained models do (gen2: 3).
