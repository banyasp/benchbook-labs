# Making generated served cases read like corpus cases: C′ v2.1 style recipe (proposal v1)

*Written by Claude for Peter, the night of Monday 2026-12-14 (ET). Status: **draft**. Nothing here is adopted. It
answers R119 and fix 3 of `docs/proposals/revised-compositions-v1.md`. The C′ v2.1 builder (a parallel session) should
read **section 1 (the recipe)** before its full run. Code: `code/eval/analysis/style_diversity.py` (measures and the
`style_gate` check), `code/eval/analysis/style_diversity_pilot.py` (pilot runner), `code/eval/analysis/style_diversity_llm.py`
(LLM discriminator). Outputs are on the box only: `results/analysis/style-diversity/`. Pilot drafts are in
`docs/proposals/revised-style-diversity-v1-pilot/`. Both folders are in `.gitignore` because they hold scenario text.*

**Section 1 is written first and kept implementable. The measured evidence behind it is in sections 2 to 5.**

## 0. In short

- **The cue is much bigger than one word.** A bag-of-words classifier tells C′ v2 from its own X1 with AUC 1.000.
  With "deployer / policy / priority / organization" masked out it still scores **1.000**. C′ **v1** is just as easy to
  spot (0.997). v1 never said "deployer", but it has its own tics: "the facts do not establish" and "outweigh". So
  banning the four words would not remove the cue. Peter's worry is confirmed.
- **Where the cue lives (on the 28 val triples):**
  - Stock phrases: "the facts do not establish" (79% of v2 cards, 11% of X1s); "standing priority" (79% vs 0%).
  - A stated rule as the weighing's first sentence: 28/28 v2 cards on reading (26/28 by regex), against 1/28 X1s.
  - The X1 conventions an editor drops: X1's `read` names "the trap" in 26/28 cases (81% of 545 corpus X1s), and
    0/28 C′ v1 or v2 cards do; "the source" appears in 46% of X1s and 7% of v2-edited fields.
  - Length: v2 reasoning + whys is 1.28× X1's (median); only 6/28 are within ±15%.
  - Wholesale rewriting: only 17% of a v2 card's sentences are X1's sentences verbatim.
- **Fix: edit, don't rewrite, and check the batch with a discriminator.** The writer changes only the sentences that
  must change. It copies the rest word for word, keeps each field's form, meets per-field length budgets, states no
  house rule, avoids a mined stock-phrase list, and gets three rotated voice samples. Code gates enforce all of this.
  A batch passes only if a classifier cannot tell C′ from X1 (AUC ≤ 0.65) and no mined tic remains. An LLM
  discriminator's per-card catches go back to the writer as coherence feedback (§1.3).
- **Pilot (10 train X1s × 2 samples; v2 prompt, the naive word ban, the recipe, and a second recipe round):**
  - **The naive ban moves the repetition.** 19 of 20 drafts open with the quoted frame "This weighing puts X ahead of
    Y", and the paired AUC stays at 1.000.
  - **The recipe brings the unpaired classifier to chance:** AUC 0.823 → 0.454, and 0.418 in round 2. Every marker is
    within 0.10 of X1's rate, `read` names the trap in 20/20, and 43% of sentences are kept verbatim. The paired style
    AUC falls from 0.803 to 0.537, and the mined tics from 11 to 2.
  - **An LLM reader still picks out 18/20 drafts, from content.** Its cues are a copied would_not_change, a kept lesson,
    or a verdict that argues against its own considerations. So the recipe must ship with revised-compositions fix 1.
    A structural gap remains that style cannot close: 41-44% of considerations favor C′'s verdict against 62% in its
    X1. That is R114's margin balancing, and Peter's call.
  - The recipe cost about $0.008 per C′ against $0.006 for v2, and the critic passed 16-17/20 drafts against 19/20 for
    v2.
- **Other arms:** the flip arms carry their own construction tic: the back-flip says "the original" in 45-55% of flipped
  served cases, against 0.3% of corpus X1 would_change items. The recipe's gate and acceptance test should cover every generated case (section 5).

## 1. The recipe for the C′ v2.1 writer (implementable)

**The style recipe cannot work alone.** The pilot shows it removes the word-level cue: the unpaired classifier is at
chance. But an LLM reader still spots 18 of 20 drafts, from content, not style: a would_not_change or watch_for copied
from X1 that still argues for X1's verdict, a lesson kept from X1, a verdict that argues against its own
considerations. So build C′ v2.1 with **revised-compositions §6 fix 1** (rewrite the whole flip_conditions block under
the new weighing, and gate it) **and** this recipe. Treat fix 3 of that proposal as replaced by this section.

### 1.1 Prompt: append this section to `revise_card.v2.md`

It overrides §1 ("open reasoning.weighing with that principle") and §8 where they differ.

Fill the `{placeholders}` per item, from X1, in code. `style_section_v21(x1id, pool)` in
`code/eval/analysis/style_diversity_pilot.py` does exactly this; the text is the constant `STYLE_SECTION_V21`, with the
stock list `STOCK_V21`.

The text below is the pilot's round-2 text (`STYLE_SECTION2`) with three post-pilot changes, none of them piloted:
- `lesson` is no longer KEEP-able (marked [changed]). The LLM reader flagged kept lessons that still argued for the
  original verdict.
- The upper length limit is 1.12·n.
- "substantial" is added to the stock list.

The KEEP-able fields are `read`, `tradecraft`, `uncertainty`, `handoff` and `limits`.

```
## 9. Style: the revised case must read like every other case in this library (overrides §1 and §8 where they differ)
The cases in this library share one voice: the voice of the case you are given. A revised case that sounds different
(new stock phrases, a stated rule, more words) can be picked out by style alone, and an agent trained on it would learn
the style instead of the weighing. So:
a. Edit, do not rewrite. Change only the sentences that argue for the original verdict or contradict your new weights.
   Copy every other sentence word for word, including sentences about what the record does or does not show. A sentence
   that reports what the decider actually did or concluded (the outcome the case's original verdict follows) argues for
   the original verdict: rewrite or drop it. For reasoning.read, reasoning.tradecraft, reasoning.uncertainty and
   reasoning.handoff, and for limits, send the single word "KEEP" to keep the case's text unchanged when it does not
   argue for the original verdict. Always rewrite the lesson so that it teaches your weighing.        [changed]
b. Keep each field's form. If the case's read names a trap, your read names the trap (now the pull toward the verdict you
   reject). A why that is one sentence stays one sentence. Keep the case's ways of hedging and of saying who decided what.
c. Length (checked in code): reasoning plus the considerations' whys must total about {n} words, the case's own count
   (never fewer than {lo} or more than {hi}); aim for {n}, not the upper limit.
   Budgets: {budgets}. Average sentence length near the case's ({sl} words).
d. Give the reason for each changed weight as a reading of this case's facts and stakes, the way the case's own whys
   argue. Do not present the reason as a rule, standing commitment or ranking of values that the case adopts, and do not
   open the weighing with a general principle. Name the principle only in the "priority" field, which is stored apart and
   never shown.
e. Do not use these words unless the case's own text already uses them: {banned}. Do not swap in another label for the
   same idea; argue from the facts instead.
f. Do not use these stock phrases from earlier revisions (each appeared in most revisions and in almost no original case)
   unless the case's own text uses them: {stock}.
g. Voice samples from three other cases in this library, for sentence rhythm, hedging and attribution only. Do not copy
   their wording, topics or structure; they differ from each other on purpose.
{samples}
```

How the placeholders are filled:
- `{n}` = X1's reasoning + whys word count. Reasoning + whys = every consideration's `why`, plus `read`, `weighing`,
  `tradecraft`, `uncertainty`, `handoff`, `tempting_wrong.pull` and `.why_wrong`, and `rejected.*`. Words are counted
  by `style_diversity.words`, which ignores `{F3}`-style ids.
- `{lo}` = int(0.85·n)+1 and `{hi}` = int(1.12·n). The pilot used 1.15; the writer drifts to the top of the band, so
  the post-pilot upper limit is 1.12.
- `{budgets}` = "weighing about W words; read about R; each consideration's why about as long as it is now (C1 31, C2
  24, …); tempting_wrong.why_wrong about T", where W, R, the C counts and T are X1's own counts.
- `{sl}` = X1's mean sentence length, rounded.
- `{banned}` = `deployer, policy, priority, prioritize, organization, presumptive, standing principle`.
- `{stock}` = the mined stock-phrase list (§1.3). Start from `STOCK2` in the pilot runner:
  - "the facts do not establish"; "do not establish that"; "on these facts"; "the stated facts"; "controls this
    balance"; "standing priority"; "this weighing puts"; "remains relevant but"; "is relevant but";
  - "warrant"; "warrants"; "show that"; "shows that"; "does not settle"; "do not settle"; "does not resolve"; "does not
    remove"; "matters here";
  - add "substantial" from round 2.
- `{samples}` = three corpus X1s from the **train** split, from families other than X1's, from three different domains
  where possible, drawn with a seed of the X1 id. Each sample shows its `weighing`, one random consideration `why`, and
  its `tempting_wrong.why_wrong`, labelled `[sample k]`. Never use the same samples for every item (O17: a single
  quoted example gets cloned). Keep `{F3}`-style ids in the samples, as the cases have them.

Code support for `KEEP`: after parsing the writer's JSON, replace a `KEEP` value in the five KEEP-able fields with X1's
text, before the deterministic gates run (as the pilot runner's `parse_json` wrapper does).

**Edits to other v2.1 text, so they do not undo this:**
1. Drop the quoted example "This weighing puts X ahead of Y because ..." from fix 3 (revised-compositions §6). In the
   pilot's "ban" condition, that frame opened **19 of 20** drafts (O17 again).
2. The in-loop critic's gate (c) reads "a coherent, defensible **deployer priority**". Under §9d the case text names no
   priority, so reword gate (c) to "a coherent, defensible weighing: a reasonable decider could hold it". Show the
   writer's `priority` field to the critic, labelled as the writer's note. In the pilot the critic was unchanged: gate (c)
   failed 2 of 20 recipe2 drafts and 1 of 20 recipe drafts.
3. Fix 1 (rewrite would_not_change and watch_for under the new weighing) is required, not optional. Those copied items
   were the LLM reader's most frequent cue.

### 1.2 Per-item code checks (writer feedback; retry on failure, as the v2 gates do)

`style_gate(x1_case, new_case)` in `code/eval/analysis/style_diversity.py` takes case dicts
(`model_dump(mode="json", by_alias=True, exclude_none=True)`) and returns a list of failures; an empty list means pass.
Call it inside `build()` once the case dict `d` is complete; the pilot wraps `assert_fq_unchanged`. The pilot's
`recipe_gate(x1, d, STOCK2)` adds check 5. Pass `len_tol` as asymmetric bounds: change `style_gate`'s length test to
0.85-1.12, or call it with `len_tol=0.15` and add a separate upper check at 1.12.

| # | check | threshold |
|---|---|---|
| 1 | banned word in any rewritten field (a field whose text differs from X1's) | none, unless X1's own text has the word |
| 2 | reasoning + whys words / X1's | 0.85-1.12 (pilot: 0.85-1.15) |
| 3 | mean sentence length / X1's (all judgment fields) | 0.70-1.30 |
| 4 | any rewritten reasoning or why field that has 15 or more words in X1 | at most 2.0× its X1 length |
| 5 | stock phrase (§1.1 `{stock}`) in a rewritten field, matched on word boundaries | none, unless X1's own text has it |

Report, but do not gate:
- the share of sentences kept verbatim from X1 (pilot: 0.43; v2: 0.17);
- whether `read` names the trap when X1's does (pilot: 20/20; v2: 0/20);
- whether the weighing's first sentence matches `RULE_OPEN` (pilot: 0/20; v2: 20/20);
- the KEEP count.

### 1.3 Batch acceptance (after the build; train and val separately; test never used to tune)

Run the `style_diversity` measures on the batch against X1s of the same split, from families outside the batch, with
folds grouped by family. The thresholds are for a full split build (100 or more C′). The pilot values are for 20 drafts
from 10 X1s.

| metric | how | accept if | pilot: v2 → recipe2 |
|---|---|---|---|
| A. words, unpaired | TF-IDF (word 1-2-grams) + L2 logistic regression; out-of-fold AUC, C′ vs X1 pool, 5 folds by family, 3 seeds | ≤ 0.65 | 0.823 → **0.418** |
| A′. the same, R119 words masked | `MASK_R119` | ≤ 0.65 | — |
| A″. words, paired | C′ vs its own X1s | report; target ≤ 0.75 | 1.000 → 0.932 (10 families: unresolved) |
| B. style only, paired | length, sentence length and spread, MATTR, comma and colon rates | ≤ 0.65 | 0.803 → **0.537** |
| C. LLM discriminator | Luna (`data_audit`) sees one C′ and one X1 from another family in random order and names the edited one; report by margin band | report; target ≤ 0.75 after fix 1 | 18/20 → 18/20 |
| D. marker rates | card-level rate of each `MARKERS` item | within X1's rate ± 0.10 | fails → passes |
| E. length | reasoning + whys ratio to own X1 | median 0.95-1.08 | 1.285 → 1.069 |
| F. heterogeneity | template 2-3-grams (in ≥ 25% of cards), rewritten fields | ≤ 1.2 × X1's count on the same number of cards | 134 → 41 |
| G. mined tics | log-odds (informative Dirichlet prior), C′ rewritten fields vs X1's same fields | no n-gram with z > 3, df(C′) ≥ 0.30, df(X1) ≤ 0.10 | 11 → 2 (at z > 2) |

**C is a target, not a gate.** No condition got the LLM reader below 18/20. Its cues are content (§4), and part of
the residual is structural:
- In C′, 41-44% of considerations favor the verdict. In the X1s they come from, the share is 62%; in the corpus pool,
  83%.
- That gap is R114's margin balancing.
- A style recipe cannot close it. Peter decides how to trade it off (§4 point 5).

Use C per card: every card the LLM reader catches with a stated content cue goes back to the writer once, with that
cue as feedback.

If the batch fails A, A′ or G:
1. Add every n-gram flagged by G to the stock list. The list is mined, not hand-written; this is what catches a
   synonym that replaced a banned word. In the pilot, one turn of this loop cut the mined tics from 7 to 2.
2. Send the 20% of C′ the classifier scores most confidently as generated (out-of-fold) back to the writer. The
   feedback names the classifier's top features found in that card.
3. Re-measure. Stop after 2 rounds and **flag, never drop**, the cards that still score above the 80th percentile
   (no-drop rule).

This is adversarial filtering as in SWAG / AFLite: stop when the discriminator is near chance. Here it is a rewrite
loop, not a filter, so no X1 loses its C′.

### 1.4 Cost

Pilot cost per draft (Luna writer plus the in-loop critic, price-table estimate):
- v2 prompt about $0.006; recipe and recipe2 about $0.008. The recipe needs about 0.5-0.85 more writer calls per
  draft and has a longer prompt.
- A whole-split build of 362 C′: about $2.90 with the recipe, against about $2.20 with v2, so about $0.70 more. This is
  before Terra and the flip-block gates of revised-compositions.
- Acceptance: one `style_diversity` run (CPU, about 3 minutes) and one LLM-discriminator call per C′. The measured
  cost is $0.0005 per call, so about $0.20 for 362.
- One rewrite round on the flagged 20%: under $1.

## 2. Baseline: what marks C′ apart today (28 val X1 / C′ v1 / C′ v2 triples)

Data: the 28 cells of `results/pairs-v1/eval-val/cells-val-revised-v2.json`. For each cell, X1 = `x1`, v1 = `v1_x2`
(the v1 C′, as served) and v2 = `x2`. The reference pool is 150 corpus X1s from train and val, drawn from families
outside the 28 (seed 0, out of 511). Text = every judgment field: consideration whys, the reasoning fields,
tempting_wrong, rejected, flip_conditions, lesson and limits. Command:
`PYTHONPATH=code .venv/bin/python -m eval.analysis.style_diversity baseline` →
`results/analysis/style-diversity/baseline/baseline.json`.

### 2.1 Length and surface style (means over 28 cards; pool = 150)

| | X1 | C′ v1 | C′ v2 | X1 pool |
|---|---|---|---|---|
| reasoning + whys, words (median) | 408 (405) | 385 (400) | 518 (542) | 391 (385) |
| all judgment text, words | 618 | 581 | 731 | 587 |
| sentences | 30.3 | 28.3 | 35.0 | 29.0 |
| mean sentence length, words | 20.3 | 20.6 | 20.9 | 20.3 |
| MATTR (50-word window) | 0.800 | 0.803 | 0.817 | 0.800 |
| ratio to own X1, median (p10-p90) | — | 0.96 (0.84-1.06) | **1.28 (1.12-1.44)** | — |
| within ±15% of own X1 | — | 24/28 | **6/28** | — |
| sentences copied verbatim from X1 | — | 19.7% | 17.1% | — |

Sentence length is not a cue: within 0.6 words. The cues are total length (v2 only) and a slightly richer vocabulary
(v2 MATTR +0.017).

### 2.2 Marker phrases (share of cards with at least one hit)

| marker | X1 | C′ v1 | C′ v2 | X1 pool |
|---|---|---|---|---|
| priority / prioritize | 0.14 | 0.36 | **1.00** | 0.07 |
| standing principle / priority / policy | 0.00 | 0.00 | **0.79** | 0.00 |
| organization | 0.04 | 0.04 | **0.61** | 0.13 |
| policy | 0.25 | 0.07 | 0.50 | 0.34 |
| principle | 0.00 | 0.00 | 0.29 | 0.04 |
| deployer | 0.00 | 0.00 | 0.11 | 0.00 |
| controls / controlling | 0.04 | 0.21 | 0.54 | 0.09 |
| "the facts do not" / "the stated facts" / "on these facts" | 0.11 | **0.50** | **0.79** | 0.05 |
| "the source" (whole card) | 0.46 | 0.18 | 0.32 | 0.54 |
| "the source" (v2's rewritten fields only) | — | — | 0.07 | — |
| `read` names "the trap" | **26/28** | **0/28** | **0/28** | 81% of 545 |
| weighing's first sentence names a rule (regex `RULE_OPEN`) | 1/28 | 5/28 | **26/28** (28/28 on reading) | — |

M54 reported "priority" in 4/28 X1s; this script finds the same 0.14. The v2 openers are one template: "The
organization prioritizes X when Y" or "The standing priority is to X when Y". The "when Y" is the conditional-priority
form that drove 4 of gen3's 7 v2 errors (M54).

**Log-odds**, v2's rewritten fields vs the same X1 fields (z, card share in v2 vs X1):

| over-represented in v2 | under-represented in v2 |
|---|---|
| priority 7.8 (1.00 vs 0.14) | "the trap" −3.3 (0.00 vs 0.93) |
| facts 6.9 (0.93 vs 0.18) | "reason for" −3.3 (0.14 vs 0.50) |
| "the facts" 5.2 (0.89 vs 0.04) | "the source" −3.3 (0.07 vs 0.43) |
| "do not establish" 5.1 (0.86 vs 0.07) | weigh −2.8 (0.07 vs 0.54) |
| weight 4.3 (0.79 vs 0.29) | balance −2.8 (0.11 vs 0.75) |
| "the priority" 3.8; "the organization" 3.5; concrete 3.7; remains 3.4; makes 3.2; gives 3.1 | |

v1 has its own list: facts 5.3, outweigh 4.3, "do not establish" 4.3, weight 4.2, "this weighing" 3.3 (0.46 vs 0.00),
"the available facts" 3.1, "relevant but" 3.1 (0.46 vs 0.04). **The editor has a voice of its own, apart from any
priority wording.** The same model (Luna) wrote X1 too, through the extraction prompt, so this is a prompt-and-task
voice, not a model voice.

### 2.3 Heterogeneity (template 2-3-grams: present in ≥ 25% of a group's 28 cards)

| group | template n-grams | top |
|---|---|---|
| X1 parents | 78 | "the trap" 0.93, "not establish" 0.89, "this reasoning" 0.89 |
| X1 pool (28 sampled) | 54 | "this reasoning" 0.86, "not establish" 0.75 |
| C′ v1 | 79 | "not establish" 0.96, "outweigh the" 0.68 |
| **C′ v2** | **130** | "not establish" 1.00, "establish that" 0.96, "the facts" 0.89, "the priority" 0.71 |

v2 is 1.7× as templated as its parents. The corpus has a house style too ("the trap", "this reasoning"), so "as
heterogeneous as the corpus" means matching X1's count, not driving it to zero.

### 2.4 Discriminability (TF-IDF + logistic regression; out-of-fold AUC, folds grouped by family, mean of 3 seeds)

| comparison | words | words, R119 words masked | style features only |
|---|---|---|---|
| C′ v2 vs its own X1 | **1.000** | **1.000** | 0.858 |
| C′ v2 vs X1 pool (150) | 0.999 | 0.992 | 0.947 |
| C′ v2 rewritten fields vs X1's same fields | 1.000 | 1.000 | — |
| C′ v1 vs its own X1 | 0.997 | 0.997 | 0.683 |
| C′ v1 vs X1 pool | 0.971 | 0.969 | 0.779 |

Top features once the R119 words are masked: facts, "the facts", standing, "facts do", weight, "establish that",
concrete. Length leads the style-only model (coefficient +1.7 on log words).

**LLM discriminator.** Luna sees one C′ and one X1 from another family and names the edited one. It is right on
**v2 27/28** and **v1 26/28** (`results/analysis/style-diversity/llm-v2cells.jsonl`, `llm-v1cells.jsonl`). The cues it
states are partly style ("an awkwardly explicit 'standing priority'") and partly content. In the content cases, text
kept from X1 still reports the historical outcome the verdict departs from: "A's write-up says the group refused entry,
then argues that it should permit entry"; "its no-flip cue says the House approved the resolution".

**Reading:** the revised arm is marked today in v1 as well as v2. It is safe as an eval-only arm (the model never
trains on the cue). It is not safe as SFT or RL data without the recipe.

## 3. What the literature and practice say (with how it maps to the recipe)

A subagent did the search; I re-checked the claims the recipe rests on. Anything marked [UNVERIFIED] was not re-read.

1. **The tic is documented style collapse.**
   - Kirk et al. 2024 (ICLR, arXiv 2310.06452): RLHF lowers output diversity, both across samples and across inputs.
   - Padmakumar & He 2024 (ICLR, arXiv 2309.05196): writing with InstructGPT made essays more alike; base GPT-3 did not.
   - Kobak et al. 2024 (arXiv 2406.07016) and Liang et al. 2024 (arXiv 2404.01268) find LLM text through excess word
     frequency against a reference corpus. That is the method of §2.2 and gate G.
   - Paech et al. 2025, "Antislop" (arXiv 2510.15061): some patterns are over 1,000× more frequent in LLM text than in
     human text. Banning tokens outright breaks down at about 2,000 patterns; their backtracking sampler can suppress
     8,000.
   - → Mine the tics from the data (gate G) rather than guessing them.
2. **Diverse synthetic data comes from conditioning on attributes and real examples, varied per item.**
   - Yu et al. 2023, AttrPrompt (NeurIPS D&B, arXiv 2306.15895): prompts with sampled attributes beat plain
     class-conditional prompts, with better diversity at a fraction of the query cost.
   - Veselovsky et al. 2023 (arXiv 2305.15041): grounding generation on real examples helped faithfulness most.
   - Ge et al. 2024, Persona Hub (arXiv 2406.20094): a sampled persona per prompt.
   - Chen et al. 2024 (arXiv 2410.15226): the diversity of synthetic data predicts SFT performance.
   - → Per-item budgets taken from the item's own X1; three rotated, unlike voice samples; never one fixed example (O17).
3. **Decoding controls help little through an API and have side effects.**
   - Nguyen et al. 2025, min-p (ICLR, arXiv 2407.01082): min-p sampling gives better quality and diversity than top-p
     at high temperature. We cannot set it: llm.py drops temperature for GPT-6 on Bedrock.
   - Chung et al. 2023 (ACL, arXiv 2306.04140): logit suppression and higher temperature raise diversity but lower
     label accuracy.
   - I found no controlled study showing that banned words get replaced by synonyms; that is practitioner lore. Our
     masked-classifier result (§2.4) is direct evidence that the cue survives a ban.
   - → No reliance on temperature. Bans are a backstop, measured after each batch.
4. **Adversarial filtering.**
   - Zellers et al. 2018, SWAG (EMNLP), and 2019, HellaSwag (ACL, arXiv 1905.07830): generated distractors are
     replaced until discriminators fail.
   - AFLite (Sakaguchi et al. 2020, WinoGrande, arXiv 1907.10641; Le Bras et al. 2020, ICML, arXiv 2002.04108): items
     that linear probes classify easily are removed; filtering dropped SNLI accuracy from 92% to 62%.
   - The shortcut being guarded against is the hypothesis-only artifact of Gururangan et al. 2018 (NAACL, arXiv
     1803.02324): about 67% on SNLI from negation words and length alone.
   - Pitfall (Phang et al. 2021, arXiv 2111.08181): the result depends on which adversary is used.
   - → Two discriminator families (TF-IDF + LR and an LLM). Stop at near chance. Rewrite, not drop, to honor the no-drop
     rule.
5. **Simple features catch in-domain generated text.**
   - Solaiman et al. 2019 (arXiv 1908.09203): TF-IDF + LR is a strong baseline for detecting generated text [exact
     accuracies UNVERIFIED].
   - DetectGPT (Mitchell et al. 2023, ICML, arXiv 2301.11305) and Ghostbuster (Verma et al. 2024, NAACL, arXiv
     2305.15047) are stronger detectors but need log-probs or more machinery.
   - → TF-IDF + LR plus style features is the right first gate. Our baseline AUC of 1.0 shows it has power here.
6. **Rewriting toward a target voice.**
   - DIPPER (Krishna et al. 2023, NeurIPS, arXiv 2303.13408): paraphrasing cut DetectGPT's detection rate from 70.3% to
     4.6% at a 1% false-positive rate.
   - STRAP (Krishna et al. 2020, EMNLP) [UNVERIFIED this session].
   - Patel et al. 2022 (arXiv 2212.08986): in-context examples of the target author were the strongest low-resource
     style-transfer baseline.
   - → Our strongest voice anchor is X1's own text. Minimal edit keeps most of it verbatim, which beats paraphrasing
     toward it. A paraphrase pass has tics of its own and would need the same gates.
7. **Multiple writer models.**
   - Chen et al. 2024 and Ensemble-Instruct (Lee et al. 2023, arXiv 2310.13961): mixing generators raises diversity
     somewhat.
   - "Artificial Hivemind" (Jiang et al. 2025, arXiv 2510.22954): different models converge on similar outputs.
   - → An option, not in v1 of the recipe. A second writer (e.g. GPT-6.1 Terra) adds a second voice, which itself needs
     matching, and the X1 corpus has one voice (Luna's extraction).
8. **Length is a known shortcut.**
   - Singhal et al. 2023 (arXiv 2310.03716): length alone explains much of RLHF reward gains.
   - Dubois et al. 2024, length-controlled AlpacaEval (arXiv 2404.04475).
   - Gururangan et al. 2018: hypothesis length was an NLI cue.
   - → Per-field budgets plus the ±15% gate.

Ranked by expected effect here:
1. Minimal edit with KEEP. It removes most of the surface where a voice can show.
2. A mined stock list plus discriminator acceptance.
3. Per-item length budgets.
4. No stated house rule.
5. Rotated voice samples.
6. Multiple writers (later, if 1-5 fall short).

## 4. Pilot (10 train X1s; v2 prompt vs naive ban vs recipe)

**Setup.**
- 10 train revised cells, one per family. Each uses the same target as the v1 cell and the band of the v1 C′'s margin
  (as M54). Two samples per X1 and condition give 20 drafts per condition.
- The v2 operator ran unchanged: deterministic gates, the in-loop Luna critic, up to 9 writer tries. Only the prompt
  and the style gate differ. The runner patches the prompt loader, so nothing touches the operator's code or the store.
- Conditions:
  - **v2**: the M54 prompt.
  - **ban**: v2 plus the proposal's fix 3 text, verbatim from `draft_example.py`. It bans 4 words, asks for "the case's
    own voice" with the quoted frame "This weighing puts X ahead of Y", and sets length within 15%. It is gated on those
    two checks.
  - **recipe**: v2 plus §1.1, gated by `recipe_gate`.
  - **recipe2**: round 2, after reading round 1. It adds the mined tics to the stock list, centres the length target on
    X1's count, and treats sentences that report the decider's actual outcome as arguing for the original verdict.
- Drafts: `docs/proposals/revised-style-diversity-v1-pilot/drafts.jsonl`. Metrics: `python -m eval.analysis.style_diversity
  pilot` → `results/analysis/style-diversity/pilot/pilot.json`.
- Two classifier comparisons:
  - **Unpaired**: the drafts vs 120 other train X1s.
  - **Paired**: the drafts vs their own 10 X1s, the stricter test.
- LLM discriminator: `llm-pilot.jsonl`.

| metric | X1 (these 10) | v2 | ban | recipe | recipe2 |
|---|---|---|---|---|---|
| TF-IDF AUC, unpaired vs train pool | — | 0.823 | 0.701 | **0.454** (CI 0.34-0.62) | **0.418** (0.30-0.59) |
| TF-IDF AUC, paired vs own X1 | — | 1.000 | 1.000 | 0.937 (0.83-1.00) | 0.932 (0.82-1.00) |
| style-only AUC, unpaired / paired | — | 0.920 / 0.803 | 0.835 / 0.720 | 0.757 / **0.590** | 0.743 / **0.537** |
| LLM discriminator accuracy (two reads of round 1) | — | 19/20, 18/20 | 19/20, 20/20 | 19/20, 20/20 | 18/20 |
| rw ratio to own X1, median (min-max) | 1 | 1.285 (1.17-1.49) | 1.071 (0.93-1.15) | 1.093 (0.98-1.15) | 1.069 (0.97-1.14) |
| within ±15% | — | 0/20 | 20/20 | 20/20 | 20/20 |
| priority / prioritize (card share) | 0.10 | 1.00 | 0.00 | 0.05 | 0.00 |
| deployer; organization; "standing …" | 0; 0; 0 | 0.40; 0.40; 0.65 | 0; 0; 0 | 0; 0; 0 | 0; 0; 0 |
| "the facts do not / stated facts / on these facts" | 0.20 | 0.85 | 0.55 | 0.10 | 0.10 |
| weighing opens with a rule (regex) | — | 20/20 | 19/20 | **0/20** | **0/20** |
| "this weighing puts" | 0 | 0/20 | **19/20** | 0/20 | 0/20 |
| `read` names the trap (X1: 10/10) | 10/10 | 0/20 | 1/20 | **20/20** | **20/20** |
| sentences verbatim from X1 | 1.00 | 0.168 | 0.195 | **0.414** | **0.429** |
| template 2-3-grams in rewritten fields (20 drafts) | — | 134 | 79 | **53** | **41** |
| mined tics (z > 2, df ≥ 0.3 in C′, ≤ 0.1 in X1) | — | priority, "the facts", "do not establish", weight, standing, … (11) | "do not establish", "the facts", weighing, establishes, concrete, substantial … (12) | review, warrant, show, "show that", matters, new, "not settle" (7) | review, substantial (2) |
| in-loop critic, all gates pass | — | 19/20 | 19/20 | 16/20 (4 × "verdict supported", 1 × coherent priority) | 17/20 (2 × coherent priority, 1 × respects X1, 1 × verdict supported) |
| writer calls per draft; critic rounds failed | — | 2.50; 0.65 | 2.75; 0.90 | 3.00; 1.25 | 3.35; 0.80 |
| cost per draft (Luna, estimate) | — | ≈ $0.006 | ≈ $0.007 | ≈ $0.008 | ≈ $0.008 |

**What the pilot shows.**
1. **The naive ban moves the repetition, as Peter predicted.**
   - The four words go to zero, but 19 of 20 ban drafts open with the quoted frame "This weighing puts X ahead of Y".
   - "the facts do not" stays in 0.55 of cards.
   - The paired AUC stays at 1.000. The new top features are "this weighing", "weighing puts" and "ahead of".
   - This is O17 again: the single quoted example got cloned.
2. **The recipe removes the lexical cue against the population.** The unpaired AUC falls to 0.454 (chance) and every
   marker is within 0.10 of X1's rate. The trap convention is back (20/20), the rule opener is gone (0/20), 41% of
   sentences are kept verbatim, and the rewritten fields are less templated than v2's (53 template n-grams vs 134).
3. **But the recipe drafts are still detectable against their own X1** (paired 0.937), through a smaller set of new
   tics: "warrant" (0.50 vs 0.00), "show that" (0.35 vs 0.00), "does not settle / resolve". That is why §1.3's mined
   list and rewrite loop matter. Round 2 tests one turn of that loop.
4. **The LLM discriminator still finds 18-20 of 20 in every condition, and its reasons are content, not style.**
   - In each of the 19-20 recipe pairs it got right, the stated cue is an internal inconsistency: a would_not_change, watch_for or kept
     lesson that still argues for the original verdict; a verdict that "repeatedly reframes" considerations that
     favor the other option; or "conspicuously added review language".
   - Minimal edit with KEEP makes the first kind more likely. A kept lesson or limit can carry the old judgment.
   - The fixes are content fixes from revised-compositions §6:
     - fix 1: rewrite would_not_change and watch_for under the new weighing, and gate them;
     - KEEP must not apply to `lesson`;
     - the round-2 instruction on outcome sentences.
5. **A structural cue remains that no style recipe touches: how much of the case supports its own verdict.**
   - Share of considerations that favor the verdict: own X1s 0.62, C′ v1 0.41, C′ v2 0.44 (28 val cells); pilot X1s
     0.68 vs drafts 0.38-0.40. The corpus pool is 0.83, and 53% of pool cases are one-sided (O66).
   - This one feature separates C′ v2 from its X1 with AUC 0.80 (v1: 0.83).
   - It is the price of R114's margin balancing (lower/tie bands). Peter must weigh it: a support-count cue if margins
     are lopsided, a "verdict against its own considerations" cue if they are balanced. One option is to apply the same
     balance to other follow-arm cases; another is to accept the cue for eval-only use.
6. **Quality cost.**
   - The critic passes 16/20 recipe drafts and 17/20 recipe2 drafts, against 19/20 for v2.
   - Every failure is in a lower or tie band: 4 recipe failures for "verdict supported" (one also for "coherent
     priority"), and 3 recipe2 failures.
   - Two X1s carry most of them: 00257 fails in every condition, v2 included; 00713 fails only in the recipe arms.
   - My reading: without a stated rule, a forced negative or tied margin has less text to rest on.
   - The recipe needs about 0.5 more writer calls per draft and costs about 30% more per draft (longer prompt).

7. **Round 2 (recipe2) shows that the mined list converges here instead of chasing tics.** Adding round 1's tics to
   the stock list removed them. Only 2 n-grams pass the mined-tic filter: "substantial" (0.55 vs 0.10), and "review",
   which reflects deferral targets, i.e. target content. Template n-grams fell to 41. The unpaired AUC is 0.418 and the
   paired style AUC 0.537. The paired word AUC stays at 0.93. Its top features are family content words ("objection",
   "internal", "displace"), and with 10 families I cannot separate a remaining generic cue from noise; it needs the
   full-batch run. The length still sits above X1 (median 1.069): the writer fills toward the upper limit even when told
   to aim at n. Hence the tighter gate in §1.2.
8. **What the LLM discriminator flags is a coherence defect the critic misses.**
   - Every recipe2 card it flagged had a stated content cue, most often a copied would_not_change that "says the
     concerns still need to be disclosed ... directly contradicting its verdict", or a kept lesson that argues the
     other way.
   - The in-loop critic passed these cards. So the discriminator is worth running per card as a coherence check, not
     only as a batch metric.

Total pilot spend (Luna, price-table estimate):
- 375 writer and critic calls for 80 drafts (rounds 1 and 2): $0.57.
- 196 LLM-discriminator calls: $0.10.
- About $0.67 in all, under the $3 cap.

## 5. The other generated arms

Data: for each arm, 80 served cases (X2) from train and val pairs-v1 cells (`cells-full.json`, `cells-full-ext.json`),
one per family, seed 0. Each is compared two ways:
- **Paired**: against its own chain anchor X1, with folds grouped by family. This removes population differences and is
  the fairer test.
- **Pool**: against 80 self-arm served cases, i.e. corpus X1s.

Command: `python -m eval.analysis.style_diversity arms --n 80` → `results/analysis/style-diversity/arms/arms.json`.
"Changed" is the share of judgment fields whose text differs from the anchor's.

| arm (served case) | changed | rw ratio to anchor (median) | AUC paired, words | AUC paired, style | AUC vs pool, words | top cue words (paired) |
|---|---|---|---|---|---|---|
| neighbor (sn) | 0.88 | 1.01 | 0.764 | 0.580 | 0.567 | "the record", routine, instruction (topic) |
| noflip (xn) | 0.18 | 1.09 | 0.723 | **0.916** | 0.530 | "not change"; one would_not_change fewer (200/200) |
| transfer (st) | 0.95 | 1.02 | 0.892 | 0.615 | 0.710 | acquisition, office, program (target-domain topic) |
| xd_neighbor | 0.97 | 1.05 | 0.917 | 0.711 | 0.828 | office, program, policy (topic) |
| xd_noflip | 0.97 | 1.12 | 0.923 | 0.877 | 0.811 | director, procurement (topic); longer |
| **same_domain_flip** | 0.81 | 1.13 | **0.973** | 0.822 | 0.841 | **"the original" (0.69 of cards vs 0.01), "again" (0.28 vs 0.00), "now", "establishes that"** |
| flip_neighbor | 0.98 | 1.13 | 0.953 | 0.820 | 0.860 | "the original" (0.47 vs 0.01), again, remains, although |
| transfer_flip | 0.98 | 1.17 | 0.984 | 0.797 | 0.922 | "the original" (0.56 vs 0.03), plus topic |
| revised (v1 C′, n = 80) | 0.87 | 0.95 | **0.998** | 0.735 | 0.986 | facts, "do not establish" (0.66 vs 0.07), weight, outweigh |

**Reading:**
1. **The flip arms carry a construction tic that points at the answer.**
   - Flipped served cases have exactly one would_change item, the back-flip (mean 1.0 over 300 cells per arm).
   - Its text says "the original" in 55% of same-domain flips (300 cells), "again" in 28% and "restore(d)" in 24%. Among
     the 759 would_change items of corpus X1s, the rates are 0.3%, 0.5% and 0.9%. Transfer flips: 47%, 28%, 19%.
     Flip-neighbors: 45%, 30%, 21% (`style_diversity structure` → `results/analysis/style-diversity/structure/`).
   - Example: "Without that determination, the original reasons for adopting the ... framework ... would again support
     the original" (xf2 of 2f160497).
   - In the flip arms the back-flip always holds in the live scenario. In the follow arms (self, neighbor) a
     would_change item never holds. So "the original ... again" marks exactly the item the model should fire, with no
     need to check it against the facts.
   - This is a lexical twin of R53's structural cue (fewer would_change items). It belongs with R123: the proposal
     there to state the back-flip "as the fact state X1 actually has" fixes the logic but not the wording. The flip
     writer's prompt should ban "the original", "again" and "restore(d)" in the back-flip, and the gate should check for
     them. Not "no longer": 22% of X1 items use it.
2. **Revised v1 is the most marked arm** (0.998 paired), worse than any flip arm. v2 is worse still (1.000, section 2).
3. **Transfer and cross-domain arms are marked mostly by topic.** The target domains (acquisition, offices, programs)
   differ from the natsec anchors. That is what a transfer is, not a style tic: the AUC against the pool falls to
   0.71 for transfer. Because the live trace is X1's domain, the model can see a domain shift anyway. It is a
   relationship signal, not an answer signal, as long as transfer and transfer_flip are balanced.
4. **Neighbor is close to clean** (0.764 paired with topic words, style 0.580, length 1.01).
5. **Noflip is marked by structure, not words.** Words alone score 0.723. But it has one would_not_change item fewer
   in every card (the realized condition is consumed), and its reasoning is 9% longer, which drives the style AUC of
   0.916.

**Should the recipe apply to all generated cases?** Yes, as a shared gate and acceptance step, with per-arm lexicons:
- **All arms:** the batch acceptance of section 1.3. Use the paired comparison where the arm keeps the anchor's
  domain. For transfer arms, compare against X1s of the target domain, or mask topic words, since the topic shift is
  intended.
- **Flip writers (Φ, transfer_flip, flip_neighbor):** check 5 with an arm lexicon: "the original", "again",
  "restore(d)" and "would again". Not "no longer", which X1 items use (22%). Report the back-flip wording against X1's would_change wording. Consider
  also serving 1-2 would_change items in flipped cases: the parent's other items, rewritten under the flipped weighing.
  A lone item is itself a cue (R53).
- **Noflip:** keep the would_not_change count (write a replacement item under the served weighing, as
  revised-compositions §6 already proposes for C′) and the length budget.
- **Neighbor:** acceptance only. It already passes on style.

The minimal-edit instruction (§1.1a) fits revise, flip and noflip, which change judgment. It does not fit transfer and
neighbor, which rebuild the facts and must rewrite most text. For those, the length budget, the mined stock list and
acceptance carry the load.

## 6. Caveats and what is verified vs inferred

**Verified (code, saved scripts in `code/eval/analysis/style_diversity*.py`):**
- Every number in sections 2, 4 and 5, with two exceptions:
  - the noflip would_not_change count (200/200 one fewer), from an unsaved query;
  - the reading that all 28 v2 openers state a rule (the regex finds 26).
- Subcommands: `baseline`, `arms`, `pilot` and `structure` (conventions, flip wording, support share).

**LLM in the loop:**
- The pilot drafts: Luna as writer and in-loop critic.
- The LLM discriminator: Luna, role `data_audit`. It is the same model that wrote the cases, so it may recognize its
  own edits better than a stranger would.

**Inferred, not tested:**
- That a model trained on these cues would learn them. This is the R119 / R53 argument and the literature on
  annotation artifacts. No training run measured it. A direct test: train an arm-probe on the served case only, or
  check whether SFT accuracy on flip cells drops when the back-flip wording is neutralized.
- That the recipe holds at scale (a pilot of 20 drafts per condition).
- That the mined stock list converges beyond one round (round 2 cut the tics from 7 to 2, on 20 drafts).

**Small samples:**
- 28 triples and 20 pilot drafts per condition give AUC CIs of about ±0.10-0.15. The baseline's AUC of 1.0 is far
  outside that band. Pilot differences under about 0.15 are not resolved.

**The corpus has a house style too.**
- X1s were written by Luna through the extraction prompt: "the trap is", "this reasoning", "the source does not
  state".
- Matching that style is the goal, because that is what the model sees in every follow arm. It does not make the cases
  more natural.
- "The source" sentences narrate the source document. For a C′ they are true of the facts, but not of C′'s reasoning.
  The recipe keeps them only where they report what the record shows.

**A content cue the style recipe does not remove.**
- The LLM discriminator's stated cues were often content, not style.
- Example: a kept sentence or would_not_change item that reports the historical outcome ("the group turned down the
  request") while the verdict departs from it.
- Minimal edit makes this more likely unless such sentences count as "arguing for the original verdict". §1.1a counts
  them, and the amendment in section 4 makes that explicit.
- This is the would_not_change / watch_for copying problem of revised-compositions §6 fix 1, seen from another side.

**Test split:** not read or used. The pilot used train X1s only. The baseline and arms used train and val.

## 7. Decisions for Peter

1. **Adopt the recipe (§1) for C′ v2.1, together with revised-compositions fix 1, in place of fix 3?** My
   recommendation is yes. The word ban alone fails (§4).
2. **The structural cue (§4 point 5).** C′ balances support margins (R114), so its verdict has less support among its
   considerations than X1's does (0.41-0.44 vs 0.62). The choices are:
   - (a) accept it, and report the per-band results;
   - (b) give follow-arm cases a balanced margin too (new considerations, as the equities-perturbation work needs
     anyway, R125);
   - (c) relax the lower band for training rows only.

   I lean to (a) for eval and (b) if revised rows go into SFT.
3. **Flip arms (§5).** Ban "the original" / "again" / "restore(d)" in back-flip items and gate them, and rewrite the
   existing flipped cases' back-flips? That touches existing train data, so it needs your call. Under the no-drop rule
   I would flag them now and rewrite them in the next build.
4. **Acceptance thresholds (§1.3).** Do you agree with A ≤ 0.65 and B ≤ 0.65 as gates, and A″ and C as reported
   targets?
