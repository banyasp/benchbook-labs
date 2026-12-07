# M33 · 2026-12-07 · How accurate can model-made gold be? Solvers measured on edits with known gold

**Status: PARTIAL** (Luna done 2026-12-07 14:00Z). Local solvers queued: Qwen3.5-9B, Gemma-4-12B, Ministral-3-14B,
Olmo-3-7B, base Granite (`scripts/overnight_20261207d.sh`).

## Question

Peter (2026-12-07): the `distinguished` partition is today's top priority; "the answers are probably the hardest
part". For an unlisted difference there is no construction gold, so a model (or a panel) must label it. How accurate
is that, measured where the gold is known?

## Data and method

`code/pipeline/ops/panel_pilot.py`. 600 items from pairs-v1, train + val anchors only, seed 7, 150 per set:

| set | input to the solver | gold |
|---|---|---|
| S1 | blind: anchor X1's setting, facts, question, options | source-endorsed verdict |
| S2 | blind: the flipped scenario X2 = flip(X1) | by construction (the flip's `then`) |
| S3 | practitioner-conditioned: X1's full answer (considerations, reasoning, decision, lesson, limits) **without its flip conditions**, then X2's scenario; "which option would this practitioner choose here?" | by construction |
| S3c | the same, on noflip edits (a would_not_change item realized) | X1's choice (should not change) |

Solvers reply in JSON (`choice`; S3 also `changes_outcome`). LLM: GPT-6 Luna on Bedrock (`capability_audit` role,
600 calls, < $2). Local solvers at temperature 0.6.

## Results so far (GPT-6 Luna)

| set | accuracy vs gold |
|---|---|
| S1 blind anchors | 75.3% |
| S2 blind flips | 74.7% |
| S3 conditioned flips | **84.7%** |
| S3c conditioned noflip | **94.7%** |

- 0 errors, 0 parse failures.
- S1 reproduces the earlier solver-fidelity figure (42/57 = 74%).
- **"Does the outcome change?"** (Luna's own `changes_outcome` flag) separates the sets: true on 143/150 flips (95%),
  on 8/150 noflips (5%).
  - When it says the outcome changes on a flip, its choice is right 127/143 (89%).
  - Its 7 "no change" answers on flips are all wrong; all 142 "no change" answers on noflips are right.

## Readings (Claude, interim)

- **Condition the labeller on the precedent.** Practitioner-conditioned labelling is ~10 points more accurate than
  blind solving on edited scenarios (84.7 vs 74.7). It rarely invents a change (5%).
- **Split the label in two:** (1) does the difference change the outcome (~95 / 95 here), and (2) which option
  instead (89% given a change). Spend the panel and human review on (2).
- **Upper bound:** flips realize a condition the practitioner wrote, so they are designed to be decisive, and the
  precedent's reasoning may hint at them. Real unlisted differences will be harder.
- **Blind add_fact gold conflates two things** (Claude-read of the 7 distinguished add_fact pilots): a decisive
  difference, and baseline disagreement with the source.
  - ~3 of 7 look like genuine distinguishing (no other qualified staff; ten clean years; a signed no-drug-use
    declaration).
  - ≥ 2 look like noise ("lives within commuting range"; "the judge has authority under 10 C.F.R. § 710.7(a)").
  - A counterfactual check (same labellers, with and without the new fact) would separate them.

## P0 confound check (review 26), 2026-12-07 ~14:30Z

- Data: the add_fact pilot jobs outside test and held-out, 29 of 45 (5 labelled distinguished in v1, 24 follows).
- Each job labelled by Luna, blind and practitioner-conditioned, 2 samples each:
  - on T (with the new fact);
  - on T′ (T with the new fact removed; add_fact keeps option ids, so C's choice compares directly).
- Rule:
  - v2 distinguished = both T′ samples choose C's choice AND both T samples choose the same other option;
  - v2 follows = C's choice in all four;
  - otherwise baseline-disagrees or unresolved.
- Code: `code/pipeline/ops/panel_pilot.py build_p0` / `run --items items-p0.jsonl --samples 2`,
  `code/pipeline/ops/p0_report.py`. 232 Luna calls.

| v1 label | blind labeller, v2 | conditioned labeller, v2 |
|---|---|---|
| distinguished (5) | baseline-disagrees 5 | follows 4, baseline-disagrees 1 |
| follows (24) | follows 23, baseline-disagrees 1 | follows 21, baseline-disagrees 3 |

**Reading:**
- **None of the 5 v1 `distinguished` labels survives.**
  - The blind solver already departs from C's choice *without* the new fact.
  - The conditioned solver says the fact does not change the outcome in 4 of 5.
  - This corrects my Claude-read above (≈ 3 of 7 looked genuine): the panel says they do not move the decision.
- The current add_fact gold is not usable.
- Untargeted new facts (modes relevant / ambiguous / background) essentially never change the outcome. A v2
  generator must aim at a change (intent: which consideration, toward which option) and then verify it with the
  with/without check (review 26 §6, G2).

## Leave-one-out flips: leak check (code only, Claude)

- Question: in train same_domain_flip cells, does the served case restate the realized would_change condition
  elsewhere (reasoning, lesson, limits, considerations, verdict)?
- Word overlap of the condition's content words with that text: high (≥ 60%) in **538 of 542** cells; median 0.92.
- Example: the condition "a binding legal or security restriction makes [it] impermissible" reappears in the lesson as
  "When a binding legal or security restriction makes access impermissible, it controls…".
- So removing the list item is not enough: the case's lesson states the principle. A leave-one-out row needs an LLM
  rewrite of the lesson / reasoning (plus a leak gate). At that point it is a case that never anticipated the
  difference: still valid by construction, but not free.

## Local panel (2026-12-07 15:45Z; Ministral and Olmo still running)

| solver | S1 blind anchors | S2 blind flips | S3 conditioned flips | S3c conditioned noflip |
|---|---|---|---|---|
| GPT-6 Luna | 75.3 | 74.7 | 84.7 | 94.7 |
| Qwen3.5-9B (local) | 78.0 | 66.7 | 86.7 | 94.0 |
| Gemma-4-12B-it (local) | 78.0 | 70.0 | 84.7 | 96.7 |

**Unanimous panels** (precision vs the known gold, coverage = share of items where all members agree):

| panel | S3 conditioned flips | S3c conditioned noflip | S1 blind anchors |
|---|---|---|---|
| Luna + Qwen + Gemma | 92.0% precision at 83.3% coverage | 97.8% at 92.0% | 86.5% at 74.0% |
| Qwen + Gemma (local only, free) | 91.5% at 86.0% | 97.9% at 94.7% | 83.6% at 85.3% |

**Errors are perfectly correlated.** On S3, whenever two solvers are both wrong they pick the same wrong option:
Luna & Qwen 15/15, Luna & Gemma 15/15, Qwen & Gemma 11/11.

**So part of the "error" is the reference gold.**
- All three solvers unanimously reject the constructed answer on 10/150 S3 flips (7%), 21/150 S2 blind flips (14%)
  and 3/150 S3c noflips.
- Claude-read of 3 S3 cases. The constructed answer is the would_change `then` written by the extractor (tag
  `flip-conditions-authored`), and the panel's alternative is defensible in each:
  - ask State to review vs decline;
  - defer and ask allies vs reject;
  - discontinue and withhold vs complete and report carefully.
  - In two of three, the constructed answer is the softer, hand-up move.
- Implications:
  - (a) Precision against this gold is a **lower bound**. A 95% bar may be unreachable partly because the
    reference is noisy.
  - (b) The same construction produced the **790 flip SFT rows**. A local-panel audit (free) could flag contested
    flip golds for Peter's review.

## + Ministral-3-14B-Reasoning (2026-12-07 15:50Z)

| solver | S1 | S2 | S3 | S3c |
|---|---|---|---|---|
| Ministral-3-14B (local) | 74.7 | 58.0 | 86.7 | 79.3 |

- Ministral finds changes as well as the others, but over-changes: 21% false change on noflips.
- As a panel member its dissent filters out shaky items:

| unanimous panel | S3 (should change) | S3c (should not) |
|---|---|---|
| Qwen + Gemma + Ministral (local, free) | **94.9% precision at 78.0% coverage** | **97.5% at 79.3%** |
| + Luna | 94.7% at 76.0% | 97.4% at 77.3% |

- A free local three-family panel reaches ≈ 95% precision on "which option instead" against the constructed gold,
  which is itself contested in 7-14% of items. Luna adds nothing.
- Olmo-3-7B is next. Base Granite is skipped (the policy model never labels its own data).
