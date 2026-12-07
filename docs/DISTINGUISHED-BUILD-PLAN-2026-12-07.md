# Building the `distinguished` partition, with trustworthy answers: plan (2026-12-07)

*Written by Claude for Peter, who made this today's top priority. It synthesizes literature review 26
(`context/research/26-building-distinguished-cases-2026-12-07.md`), today's measurements (M33, P0, the LOO leak check)
and the side-effect evidence (O35, R103). It supersedes `docs/DISTINGUISHED-ARM-OPTIONS-2026-12-07.md`, which is kept.
Nothing below has been generated yet. The decisions are Peter's.*

## What we now know (evidence, not opinion)

1. **Why it matters.** After SFT, the model treats a conclusion as an exceptionless rule twice as often as base on
   defeasible inference (δ-NLI: 19.8% vs 10.7% of replies; accuracy −4.8, z −4.35; O35). Training has 0
   distinguished rows (M30).
2. **The existing add_fact gold does not survive** (M33 P0). For all 5 non-test pilot jobs labelled distinguished:
   - the blind labeller already departs from the case's choice *without* the new fact (baseline disagreement);
   - the precedent-conditioned labeller says 4 of 5 do not change the outcome.
   Untargeted new facts essentially never change the outcome.
3. **A precedent-conditioned labeller is much better than a blind one** where the answer is known (M33, GPT-6 Luna):
   - blind on edited scenarios: 74.7%;
   - conditioned on the precedent with its would_change list hidden: 84.7% on flips, 94.7% on non-flips;
   - its "does the outcome change?" flag: 95% on flips, 5% on non-flips;
   - which option instead: 89% when it says the outcome changes.
   These are upper bounds: flips are designed to be decisive.
4. **Errors are correlated across models.** Two models that are both wrong pick the same wrong answer ~60% of the
   time (Kim et al. 2025, review 26 §2.1). A panel's precision must be *measured* on known gold, not assumed from
   independence. The local panel (Qwen 3.5, Gemma 4, Ministral 3, Olmo 3, Granite) is queued on M33's known-gold
   items today.
5. **The local panel works, and its errors are correlated** (M33, 15:45Z).
   - Qwen3.5-9B and Gemma-4-12B, local and free, match Luna as conditioned labellers.
   - Unanimous Qwen + Gemma: 91.5% precision at 86% coverage on conditioned flips, 97.9% on non-flips.
   - Adding Luna: 92.0% / 97.8%.
   - Whenever two solvers are both wrong they choose the *same* wrong option (15/15, 15/15, 11/11), so more members
     add little.
6. **The "known" gold is itself contested in 7-14% of flips.**
   - All three solvers reject the constructed answer on 10/150 conditioned and 21/150 blind flips.
   - The constructed answers come from extractor-written would_change `then` clauses.
   - In the cases read, the panel's alternative is defensible, and often the constructed answer is the softer,
     hand-up move.
   - So measured precision is a lower bound, and the 95% bar may be partly unreachable because of the reference.
   - It also bears on the 790 flip SFT rows.
7. **Leave-one-out flips are not free.** In 538 of 542 train flip cells, the case's lesson or reasoning restates the
   condition we would remove (median 92% word overlap). A LOO row needs the case's lesson rewritten, plus a leak gate.

## The plan: three sources, one gold rule

| Source | What it is | Gold | Role |
|---|---|---|---|
| **G1 · LOO flips** | A flip pair whose served case has the realized would_change item removed, its lesson / reasoning rewritten so nothing implies it, and the list length kept | By construction (the item's `then`) | Cheapest reliable gold. Teaches "look beyond the list". Control: the same rewritten case served with the original trace → follows |
| **G2 · targeted add_fact v2** | A new fact *aimed* at a change: which of the case's considerations it bears on, toward which option, of which type (new stakeholder, changed authority, new constraint, magnitude past a threshold, changed purpose …). Paired hard negatives: facts aimed to strengthen the case's side, or to be irrelevant, or to stop just short | **Panel rule** (below) | The real thing: differences nobody listed. Also yields "attempted distinction, rejected" follows rows, which teach not to over-distinguish |
| **G3 · natural pairs** | Real later decisions that distinguish earlier ones (e.g. NSPE Board of Ethical Review opinions; review 26 verified 97-6 distinguishing 79-5 and 91-9) | Source-endorsed | Eval only (outside our domain; licence questions, R26) |

**Gold rule for G2** (review 26 §6, adapted). A row is `distinguished` only if all of these hold; anything else is
dropped or goes to Peter's queue:
1. Without the new fact (T′), the panel reproduces the case's choice (≥ 5/6 samples, 3 families × 2).
2. With the new fact (T), the panel moves to the same other option (≥ 5/6), and every family says the outcome
   changes.
3. The new fact is not covered by any listed would_change or would_not_change item (novelty gate; if it is covered,
   the row is a flip).
4. The fact appears among the decisive reasons of ≥ 2 families (mechanism check).

`follows` (hard negative): the case's choice on both T′ and T.

**Calibration before trusting the rule:**
- Run the exact panel and rule on M33's known-gold items: S3 flips (should change, to the `then`) and S3c non-flips
  (should not change).
- Accept the rule if the joint false-change rate is ≤ 2% and choice accuracy is ≥ 95% on unanimous changes.

**Peter's audit:** 40 rows (20 distinguished, 20 follows) on full-context review sheets, ~70 minutes. Go if ≥ 36/40
agree.

**SFT targets** (existing writer → Granite rewrite → Jev gates):
- relation `distinguished`, no `via`;
- the reasoning names the new difference, says which of the case's considerations it bears on, says that none of the
  case's listed conditions covers it, and says why, by the case's own weighing, it moves the choice;
- `tempting_wrong` = following the case;
- a new gate: the reasoning must not claim a listed item fired.
- Hard negatives mirror this: they name the difference and say why the case's weighing absorbs it.

## Sequence and cost

| Step | What | Cost | Needs |
|---|---|---|---|
| P1 | Panel calibration on M33 known gold: Luna, Qwen, Gemma done (≈ 92% unanimous precision on flips); Ministral, Olmo running | GPU only | — |
| P1b | **Audit of the existing flip golds** (new, from M33): local panel on all ~1,100 train flip cells (conditioned + blind); flag those the panel unanimously contests (expect ~7-14%) for Peter's review sheets | GPU only (~2 h) | Peter's review of the flagged rows; decides whether contested flips stay in SFT |
| P2 | G1 LOO: rewrite 300 served cases + leak gate; 100 controls | Bedrock ≈ $5–10 (writer) | Peter's OK (generates training data) |
| P3 | G2 targeted add_fact v2: 300 jobs (150 aimed at a change, 50 pro-same, 50 irrelevant, 50 just-short), panel-labelled | Bedrock ≈ $40–80 (estimate) + GPU panel | Peter's OK; the intent-generation prompt reviewed by Peter first |
| P4 | Peter's audit, 40 rows | ~70 min of Peter | — |
| P5 | SFT ablation: gen1 vs gen1 + ~8% distinguished + matched follows | ~2 × 4 h GPU + eval | Success: distinguished recall +20, false-distinguished ≤ 5%, flips not hurt, δ-NLI rigid-rule rate ≤ 15% and accuracy +2 |
| P6 | Natural-pair eval set (NSPE) | Claude-read extraction | — |

P2 does not depend on P3. If the panel cannot reach the precision bar, G1 alone still gives a distinguished arm with
construction gold.

## Decisions for Peter

1. Approve P2 (LOO rewrite, ≈ $10) and P3 (targeted add_fact v2, ≈ $40–80)? Or P2 first?
2. The panel: local families only (free; quality measured today), or add Luna / another API model (more accurate,
   correlated errors)?
3. The gold bar. Unanimous local panels reach ~92% against a reference that is itself contested in 7-14% of cases.
   Keep ≥ 95%, or measure the bar against your audit instead (36/40)? Should items where the panel unanimously
   contests the reference go to your review instead of being dropped?
6. Run P1b (the audit of existing flip golds) now? It is GPU only.
4. Difference types to stratify (review 26 §3.3); any that are out of scope?
5. Share of the mix (review 24 suggests ~8% distinguished plus an equal or larger number of unlisted-difference
   follows rows).
