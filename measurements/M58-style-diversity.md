# M58 · 2026-12-14/15 · Style cues of generated served cases (C′ v1/v2 and the other generated arms) and a style-recipe pilot

**Status: COMPLETE** (baseline and arms code-only; LLM discriminator and pilot finished about 23:50 ET 2026-12-14).
Written for `docs/proposals/revised-style-diversity-v1.md` (R119; revised-compositions-v1 §6 fix 3).

## Question
Can a simple classifier tell LLM-written served cases (C′ = revised; neighbor, transfer, flip and noflip arms) from
corpus X1 cases by style? Which words, phrases and features mark them? Does banning the R119 words remove the cue?
Does a style recipe (minimal edit, per-item length budgets, voice samples, no stated rule, stock-phrase and banned-word
gates) make C′ indistinguishable?

## Data
- Baseline: the 28 cells of `results/pairs-v1/eval-val/cells-val-revised-v2.json` (val). Triples are X1 = `x1`,
  C′ v1 = `v1_x2`, C′ v2 = `x2`. Reference pool: 150 corpus X1s (self-arm anchors), train and val, from families
  outside the 28 (seed 0, of 511).
- Arms: 80 served X2 per arm, train and val, one per family (seed 0), from `data/datasets/pairs-v1/cells-full.json`
  and `cells-full-ext.json`, each paired with its chain anchor. Pool: 80 self-arm cases.
- Pilot: 10 train revised cells, one per family (seed 20261215). The list is
  `docs/proposals/revised-style-diversity-v1-pilot/pilot-cells.json`. 3 prompt conditions × 2 samples = 60 drafts, in
  `drafts.jsonl` in the same folder (box only; never written to `data/store`).
- Text measured: every judgment field (consideration whys, reasoning, tempting_wrong, rejected, flip_conditions,
  lesson, limits). "rw" = reasoning + whys (the M54 length measure).

## Code and commands
```
PYTHONPATH=code .venv/bin/python -m eval.analysis.style_diversity baseline   # -> results/analysis/style-diversity/baseline/baseline.json
PYTHONPATH=code .venv/bin/python -m eval.analysis.style_diversity arms --n 80  # -> results/analysis/style-diversity/arms/arms.json
BENCHBOOK_AWS_REGION=us-east-1 BENCHBOOK_AWS_ALLOW_INSTANCE_ROLE=1 PYTHONPATH=code:code/datagen .venv/bin/python -m \
  eval.analysis.style_diversity_llm --source v2cells|v1cells|pilot --out results/analysis/style-diversity/llm-<src>.jsonl
D=docs/proposals/revised-style-diversity-v1-pilot; BENCHBOOK_AWS_REGION=us-east-1 BENCHBOOK_AWS_ALLOW_INSTANCE_ROLE=1 \
  BENCHBOOK_PROVENANCE=$D/provenance.jsonl PERTURB_TRANSCRIPT=$D/transcripts.jsonl PYTHONPATH=code:code/datagen \
  .venv/bin/python -m eval.analysis.style_diversity_pilot --cells $D/pilot-cells.json --conditions v2,ban,recipe --reps 2 --workers 8   # then --conditions recipe2 (round 2)
PYTHONPATH=code .venv/bin/python -m eval.analysis.style_diversity pilot      # -> results/analysis/style-diversity/pilot/pilot.json
PYTHONPATH=code .venv/bin/python -m eval.analysis.style_diversity structure  # -> results/analysis/style-diversity/structure/structure.json
```
Code: `code/eval/analysis/style_diversity.py` (measures, classifier, `style_gate`),
`style_diversity_pilot.py` (pilot runner; it monkeypatches the prompt loader, JSON parse and the end of `build()` in
`pipeline.perturb.revise_card_v2`, so the v2 operator, its gates and its critic run unchanged otherwise),
`style_diversity_llm.py` (LLM discriminator). The classifier is TF-IDF over word 1-2-grams (min df 2) with L2 logistic
regression (scipy L-BFGS, C = 1; no sklearn on this box). AUC is out-of-fold, 5 folds grouped by family, averaged over
3 seeds (arms: 1 seed). Marker log-odds use the informative Dirichlet prior of Monroe et al. 2008.

## Results
See `docs/proposals/revised-style-diversity-v1.md` sections 2, 4 and 5 for the tables. Headlines:
- C′ v2 vs own X1: TF-IDF AUC 1.000; with deployer/policy/priority/organization masked, still 1.000; style features
  alone 0.858. C′ v1: 0.997 / 0.997 / 0.683. LLM discriminator: v2 27/28, v1 26/28.
- Length (rw) ratio to own X1, median: v1 0.96 (24/28 within ±15%), v2 1.28 (6/28).
- Markers (card share; X1 / v1 / v2): priority 0.14 / 0.36 / 1.00; "standing priority|principle|policy" 0 / 0 / 0.79;
  "the facts do not|stated facts|on these facts" 0.11 / 0.50 / 0.79. `read` names "the trap": 26/28 / 0/28 / 0/28.
  Sentences copied verbatim from X1: v1 19.7%, v2 17.1%.
- Template 2-3-grams (≥ 25% of 28 cards): X1 78, v1 79, v2 130.
- Arms (paired AUC, words): neighbor 0.764, noflip 0.723 (style 0.916), transfer 0.892, xd_neighbor 0.917, xd_noflip
  0.923, flip_neighbor 0.953, same_domain_flip 0.973, transfer_flip 0.984, revised v1 0.998.
- Flip arms (`structure` subcommand): the back-flip, the only would_change item (1.0 per case), says "the original" in
  55% of 300 same-domain flips and "again" in 28% (transfer flips 47% / 28%; flip-neighbors 45% / 30%). Corpus X1
  would_change items (759) say them in 0.3% and 0.5%. "No longer" is common in X1 items (22%), so it is not a cue.
- Share of considerations that favor the case's verdict: X1 0.62, C′ v1 0.41, C′ v2 0.44, corpus pool 0.83. On its
  own this feature separates C′ from its X1 at AUC 0.83 (v1) and 0.80 (v2).
- Pilot (20 drafts per condition, 10 train X1s):
  - Unpaired TF-IDF AUC (vs 120 train X1s): v2 0.823, ban 0.701, recipe 0.454, recipe2 0.418.
  - Paired AUC (vs own X1): 1.000, 1.000, 0.937, 0.932.
  - Paired style-only AUC: 0.803, 0.720, 0.590, 0.537.
  - LLM discriminator: 18-19/20, 19-20/20, 19-20/20, 18/20.
  - Length ratio (median): 1.285, 1.071, 1.093, 1.069.
  - Weighing opens with a rule: 20, 19, 0, 0 of 20. "This weighing puts": 0, 19, 0, 0.
  - `read` names the trap: 0, 1, 20, 20.
  - Sentences verbatim from X1: 0.17, 0.20, 0.41, 0.43.
  - Template n-grams in rewritten fields: 134, 79, 53, 41.
  - Critic all-pass: 19, 19, 16, 17 of 20.
  - Writer calls per draft: 2.50, 2.75, 3.00, 3.35.

## LLMs in the loop
- Pilot writer: role `perturber`, bedrock/us.openai.gpt-6-luna (reasoning effort medium).
- Pilot in-loop critic: role `data_audit`, Luna (unchanged from M54).
- LLM discriminator: role `data_audit`, Luna.
- **Claude-read:**
  - the reading of the 28 v2 weighing openers (28/28 state a rule; the regex finds 26);
  - the flip-arm example sentences;
  - the summary of the LLM discriminator's stated cues (mostly content inconsistencies);
  - the interpretation in the proposal.
- Every number above comes from the saved scripts, except the noflip would_not_change count (200/200 have one fewer
  than the anchor). That came from an ad-hoc query by the Claude session and was not saved.
- Cost (price-table estimate, `bench.costs.call_cost`):
  - pilot writer and critic: 375 calls for 80 drafts, $0.57;
  - LLM discriminator: 196 calls, $0.10;
  - a one-cell smoke test, about $0.005.

## Caveats
- n = 28 triples and 20 drafts per pilot condition: AUC CIs are about ±0.10-0.15.
- The discriminator only shows that a cue is present. Whether a trained model learns it is not measured (R119, R53).
- The corpus X1s were themselves written by Luna through the extraction prompt; "corpus style" means that prompt's
  house style.
- The test split was not used.
