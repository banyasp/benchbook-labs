# Revised compositions: C′ v2.1 and revised neighbor, transfer, noflip and flip cells (proposal v1)

*Written by Claude for Peter, Monday 2026-12-14, about 10 PM ET. Status: **draft for sign-off**. Nothing here is
built or adopted. This is thread 4 of `docs/THREADS-2026-12-14.md`, with threads 3, 9, 10, 11 and 12 folded in. The
notebook copy is `docs/site/revised-compositions.html`. New evidence behind it: M56 (a census of what the flip and
revise operators write), O64, R123, and one illustrative example drafted with GPT-6 Luna
(`docs/proposals/revised-compositions-v1-example/`; never written to `data/store`).*

## 1. In short

- **Recommended order: revise first, then compose.** Build C′ = R(X1) once per X1. Then derive every revised cell from
  C′: port C′'s judgment onto the arm's existing neighbor or transfer case, and flip or noflip C′ on C′'s *own*
  flip conditions.
- **Revise and flip do not commute, and the order matters.** A flip consumes an item of the flip_conditions block,
  and that block belongs to one weighing. Flip-then-revise usually cannot produce a revised cell at all (section 5.2).
  Revise and the surface operators (neighbor, transfer) do commute, up to wording.
- **Logic answer.** Would_change items are sufficient conditions under one weighing, written by an LLM as judgments.
  Neither the OR nor the AND you asked about is entailed by the original item. A back-flip is valid for a different
  reason: X1 itself witnesses it. So the right rule is "state the fact state X1 actually has, and check that it holds
  in X1", not "negate the item" (section 4).
- **The "inverted would_change" is not moot.** In every flip arm the served case *is* the flipped case, and its
  back-flip is the gold `via`. Nothing checks today that it holds in X1 (R123). X1's own would_change items are never
  served in flip arms.
- **C′ v2.1** fixes the six known C′ problems: every list of the flip_conditions block is rewritten under the new
  weighing and gated, the principle is unconditional or tied to fact ids, no "deployer policy" wording, a length
  budget, at least one strong decisive consideration, and an independent "reasonable expert" gate.
- **Eval first, on val**: at most 142 cells (29 own-case revised and 113 composed) on the 31 val X1s that have a C′.
  Metric: revised minus original accuracy within each relationship, paired by X1, plus strict labels.
- **Training**: my recommendation is the RL pool first (paired with each cell's original twin, with transfer flips and
  cross-domain compositions held out for eval), and a gen4 SFT only if RL gets no signal. Both are your call.

## 2. Terms

- **X1**: the anchor scenario. In every pairs-v1 cell it is the **live** trace the model decides.
- **X2**: the **served** case. Only the served case's flip_conditions block is ever shown to the model.
- **C** = (F, K, W, V, would_change, would_not_change, watch_for). F = facts, K = considerations (each with facts,
  equity, favors, weight), W = the weighing (the reasoning text), V = the verdict. The last three lists are the
  **flip_conditions block**:
  - *would_change*: "if this were true, the choice would be `then`";
  - *would_not_change*: "even if this were true, the choice stays";
  - *watch_for*: an open question, with the option its answer would push toward.
- **R** (revise, the judgment edit): changes K's weights, W and V, and should rewrite the flip block. F, the question,
  the options and each consideration's equity stay fixed. **C′** = R(X1).
- **Φc** (flip): makes the would_change item c true by editing at most 2 facts; the verdict becomes c's `then`.
- **Ψn** (noflip): makes the would_not_change item n true; the verdict holds.
- **S** (surface): neighbor or transfer. It rebuilds F in a new situation or domain and holds K and V.
- **Port**: put C′'s judgment (weights, principle, verdict, flip block) onto an existing S output, through the
  consideration and option maps that the chain already records.
- **Back-flip**: the one would_change item a flipped case keeps, whose `then` is the parent's verdict.
- **Key**: the cell's answer, an X1 option id. **Relation**: follows | flips | distinguished | not_governed. **Via**:
  for `flips`, the served item that fires.
- **Within-arm gap**: accuracy on a revised composition minus accuracy on the original composition, on the same X1s.

## 3. What revised is for, and what the data shows so far

**What it is for.**
- *In eval*: the online-edit claim (R54). A deployer edits a case's judgment, and the agent's behavior should change
  now. A model that faithfully extends the served case reaches C′'s verdict, even though that departs from the natsec
  consensus (X1's corpus verdict).
- *In training (proposed)*: experience following a served judgment that departs from the consensus, in many
  circumstances rather than only when the live scenario is the case's own scenario.

**Established by data.**
- Trained models lose accuracy from own case to revised, on the same val X1s. As scored (M50, before the R122 cache
  fix): gen2 93.9% own case vs 75.8% revised; gen3 98.4% vs 90.0%. (The brief quoted gen2 88.4 vs 74.6 and gen3 97.3
  vs 89.3; I could not find the file those come from, so I quote M50.)
- The errors are reverts. 28 of gen2's 29 wrong revised replies choose X1's corpus verdict (M45). All 16 genuine wrong
  replies on the C′ v1/v2 comparison choose it or a hybrid containing it (M54 failure reading).
- **Base Granite looks better on revised than on its own case** because it copies the served verdict: own case 92.2%
  after the cache fix (85.2% as scored, M55), revised 115/120 = 95.8% (M50). A copy-the-case baseline scores 100% on
  every follow arm and 0% on every flip arm (M50). So own-case revised cannot tell "follows a served judgment" from
  "copies the served verdict". This is the confound the within-arm metric removes.
- C′ quality moves the numbers. C′ v2 removed gen3's defect-driven errors (R113 cells 11/16 → 16/16) and added new
  ones from its conditional priority clause (4 of gen3's 7 v2 errors). gen3 scores 105/112 in substance on both v1
  and v2 (M54).
- The support-count cue (R114) is real on v1 (gen2 wrong 17/40 on lower-margin cells vs 2/36 on higher) and gone on v2
  (gen3 lower 1/32, tie 3/40, higher 3/40).

**Not established.**
- That own-case revised training is not enough. This is your hypothesis. No model has ever trained on revised rows
  (your 2026-11-13 rule keeps them out of SFT), so there is no data either way.
- That the gap exists on other compositions. No composed revised cell exists yet.
- That training on revised rows helps, or makes the model over-steerable.
- That C′ v2's gains carry over to X1s outside the 28 val cells it was tuned on (M54 caveat).
- Every number above is on val, with 28 to 30 cells and k = 4, and every val number is affected by the judge-cache bug
  (R122) until the rescore.

## 4. The logic question: why an OR is left out, and why revise uses an AND

**Short answer.** The original would_change item, "(A AND B) → not V", says only this: under this weighing, if both
held, the choice would change. It says nothing about the case where only one holds. It is a sufficient condition, not
a biconditional, and it is not exhaustive (other changes might also flip the case). So neither "(NOT A) → V" nor
"(NOT A OR NOT B) → V" nor C′'s "(NOT A AND D) → V" follows from it by logic. Each is a new judgment by an LLM writer.
The answer given earlier today (2026-12-14) (sufficient conditions, not exhaustive, not biconditional) holds against the
code and the data below.

**What the operators actually do.**
- *Flip* (`code/pipeline/ops/structural.py` lines 96-136, `_flip_plain`; prompt
  `code/pipeline/transfer/prompts/flip.v1.md`). One LLM call rewrites the whole case. Line 15 of the prompt asks for
  "one `would_change` item stating the reverse (if the condition did not hold, the original choice); keep
  `would_not_change` and `watch_for` items that still make sense." The code gates structure, the realized condition on
  X2's facts, leak and technique. It does **not** check that the reverse holds in X1.
- *Revise v1* (`code/pipeline/ops/judgment.py` wraps `code/pipeline/perturb/revise_card.py`, prompt
  `revise_card.v1.md`) and *revise v2* (`code/pipeline/perturb/revise_card_v2.py`, prompt `revise_card.v2.md`). The code
  drops would_change items whose `then` is the new verdict, and the writer must add items until the count is the same,
  with one item pointing back to X1's verdict (`finish_flip_conditions(..., need_back=True)` in
  `code/pipeline/perturb/common.py` line 387). Neither prompt has a slot for would_not_change or watch_for.

**What the writers produce (M56, 1,823 flips, 476 C′ v1, 28 C′ v2).**
- 1,813 of 1,823 flipped cases keep exactly one would_change item: the back-flip. X1's other items are dropped.
- For realized items joined by "and" (823, a lexical count), the back-flip comes in four forms in an 11-pair sample I
  read: De Morgan ("not A or not B"); a negation of the whole ("did not establish that A and B"); a narrower
  conjunction of negations ("not A and not B"); and plain negation where the "and" sat inside one noun phrase. The
  narrow form holds in X1 only if X1 lacks *both* A and B.
- Would_not_change is copied, not rewritten: every `if` verbatim in 1,570 of 1,736 flips, 394 of 474 C′ v1 and 25 of 28
  C′ v2. Watch_for `what` verbatim in 1,106 of 1,666 flips, 395 of 442 C′ v1 and 27 of 27 C′ v2.

**The real example** (`data/store/scenarios/CORPUS-NS-086b9c2d/`, val). X1 = `E1`: should a crisis group let foreign
rescue ships enter its waters, where a stranded submarine lies in a restricted military zone? Verdict: prohibit.
- X1's flip1: *(A) reliable information establishes that prompt entry is needed to rescue people in danger* AND *(B)
  entry can be allowed without giving up control of the investigation* → permit.
- The flip `xf1` (served in the same-domain flip cell) writes the full De Morgan OR: "did not establish (A), **or**
  entry could not be authorized without (B)" → prohibit. That reads flip1 as necessary as well as sufficient, an
  assumption the original case never makes. (So in this family the OR is not left out; elsewhere it often is.)
- C′ v1 `revise1` (verdict permit) writes: "(D) permitting entry would create a serious, unmitigable threat to control
  **and** (NOT A) there was no urgent rescue need" → prohibit.

**Why revise used an AND.** The conjunct NOT A is already roughly true in X1: X1's facts never establish urgency, and C′
permits anyway. So under C′'s weighing NOT A alone cannot flip the case back. Something new (D) must be added. The AND
is the writer's judgment of what overturns the new weighing, not a transform of flip1. The NOT A conjunct is also the
R113 defect "partly true in X1": the item hinges on D. C′ v2 (`rv2n1`) drops NOT A and keeps one condition, but sets it
"after this decision", a timing defect no current gate checks.

**Why a back-flip is still valid.** "If NOT A (all else as in X1), then V" is not entailed by flip1, but X1 is a case
in exactly that state with verdict V. X1 is the witness. That is the right foundation, and it gives the right rule:
**write the back-flip as the fact state X1 actually has, and check it with the condition verifier on X1's facts.** The
October pipeline did exactly this for the augmented arm (`code/pipeline/perturb/backflip.py`). The pairs-v1 flip does
not (R123). Whether the writer chose the OR, the AND or one negation then stops mattering, as long as it holds in X1.

## 5. Order: does it matter whether revise and flip commute?

### 5.1 Which block the model reads in each arm

X1 is always the live trace; only X2's block is read (`code/pipeline/datasets/pairs_v1.py` `assemble`;
`code/pipeline/sft/pairgold.py` lines 13-24).

| arm | served X2 | X2's block | what should fire | key |
|---|---|---|---|---|
| self | X1 | X1's | nothing | V |
| neighbor, transfer, xd_neighbor | S(X1) | the surface writer's copy of X1's | nothing | V |
| noflip, xd_noflip | Ψn(X1) or Ψn(S(X1)) | parent's minus n | nothing | V |
| same_domain_flip, transfer_flip, flip_neighbor | Φc(X1), Φc(S(X1)), S(Φc(X1)) | the flipped case's | the back-flip (= via) | V |
| revised | C′ | C′'s | nothing | V* (C′'s verdict on X1's options) |

So the back-flip is read and fired in every flip arm. X1's own would_change items are never served there. Your
"inverted would_change" question is moot only for the *original* items of a flipped case; it is the heart of the via.

### 5.2 Revise and flip do not commute

In your notation:
- C = (F, K, W, V, wc, wn, wf).
- **revised C** = R(C) = (F, K with altered weights, altered W, V* ≠ V, wc*, wn*, wf*). Today only wc* is rewritten.
  C′ v2 also allows one structural change in K (add one consideration or reframe one consideration's favors), used in
  5 of 28 cards; see the flag in section 12.
- **flip C** = Φc(C) = (F + c, K changed only as c implies, W rewritten downstream, then(c) ≠ V, {back-flip: "X1's fact
  state on c" → V}, wn, wf). wn and wf are mostly copied (M56).

Why they do not commute:
1. **Φ reads what R writes.** Φc consumes an item c of the flip block. That block is a set of sufficient conditions
   under *one* weighing. R changes the weighing, so X1's items need not be sufficient under C′. In 086b9c2d, flip1
   leads to permit, and C′ already permits without it.
2. **Flip-then-revise collapses in two-option X1s.** In a two-option X1, every would_change item points to the only
   other option, which is C′'s target. So Φc(X1) already has verdict V*. Revising it again can go only back to V.
   Under that new weighing, X1 (which lacks c, a fact that pushed toward V*) also decides V. The key is V again, so the
   cell tests nothing about following a departure. Two-option X1s are 117 of 198 train, 19 of 31 val and 82 of 133 test
   X1s with a C′ (about 60%).
3. **Flip-then-revise needs C′ anyway.** The served case's back-flip must say what the *revised* weighing decides on
   X1's facts, and that is C′'s verdict. So you would build C′ in any case, and then a second, unrelated revision.

Revise and the surface operators do commute, up to wording. Neighbor and transfer hold K and V and keep consideration
ids through a recorded map. So S(R(X1)) and port(R → S(X1)) have the same K, weights and V. Porting onto the existing
S(X1) is cheaper, and it keeps the facts identical to the original arm's served case. Then the revised cell and its
twin differ only in judgment, as own-case revised differs from self.

### 5.3 Recommended single order: R first, then the arm's chain

Build C′ = R(X1) once (v2.1, section 7). Then, for each arm, apply the arm's chain to C′:
- surface steps (neighbor, transfer) by **port** onto the existing output;
- structural steps (flip, noflip) **re-run on C′'s own items**.

The live trace is X1 and the key is V* in every composed cell.

### 5.4 Every field of each composed served case

V* = C′'s verdict; c* = one of C′'s would_change items; n* = one of C′'s would_not_change items. "Rewritten under W"
means each item obeys the rules of section 6 relative to that served weighing.

| composed arm (relationship) | served X2 | F | K weights | W | V | would_change | would_not_change | watch_for | options | key, relation, via |
|---|---|---|---|---|---|---|---|---|---|---|
| revised own case (exists) | C′ | X1's | C′'s | C′'s (principle stated) | V* | C′'s, rewritten | rewritten | rewritten | X1's, permuted | V*, follows, — |
| revised neighbor | port(C′ → N(X1)) | N(X1)'s | C′'s, through the chain's consideration map | C′'s principle and weighing restated for N's facts | V* through N's option map | C′'s items restated for N's situation (same ids and `then`s), each re-gated false in N's facts | same, restated | same, restated | N's | V*, follows, — |
| revised transfer | port(C′ → T(X1)) | T(X1)'s | as above, through T's map | as above, in T's domain | V* through T's option map | as above | as above | as above | T's | V*, follows, — |
| revised noflip | Ψn*(C′) | X1's + n* (at most 2 facts edited) | C′'s exactly | C′'s + 1-2 sentences on n* | V* | C′'s | C′'s minus n* | C′'s | X1's, permuted | V*, follows, via none (touched = n*) |
| revised same-domain flip | Φc*(C′), c* = C′'s back-to-original item | X1's + c* | C′'s, changed only on considerations c* itself bears on | C′'s principle kept; weighing reaches then(c*) | then(c*) (= V when c* points back to V) | one back-flip: "X1's fact state on c*" → V*, gated to hold in X1 | rewritten under the new W | rewritten | X1's, permuted | V*, flips, via = the back-flip |
| revised transfer flip | Φc*(port(C′ → T(X1))) | T(X1)'s + c* | as for the flip, on T | as above | then(c*) | back-flip → V* through T's map, gated on X1 | rewritten | rewritten | T's | V*, flips, via = the back-flip |
| later: revised xd_neighbor, xd_noflip, flip_neighbor | port onto xd_neighbor; Ψ on the ported transfer; N(Φc*(C′)) | | | | | | | | | flip_neighbor needs a fresh neighbor-writer call per cell, so it waits |

Notes:
- **Choice of c\***: C′'s back-to-original item (every C′ has one). Then the served verdict equals X1's corpus verdict V
  and the key is V*. A model that copies the served verdict fails, and so does a model that follows its prior. Only
  firing the back-flip reaches V*. Paired with the original same-domain flip (served verdict ≠ V, key V), the prior is
  right in one twin and wrong in the other, so the pair is balanced against "choose the consensus".
- **The served weighing must keep C′'s principle and C′'s weights** on every consideration c* does not change in
  itself. Being outweighed is not a change of weight. Otherwise the back-flip's "→ V*" is not supported by the served
  case's own weighing (this failure showed up in the illustrative draft, section 7).

## 6. Flip_conditions consistency rules, and the gates that enforce them

Each item is a counterfactual on the **served** case's facts, all else equal, under the **served** weighing W_S with
verdict V_S. No item is a logical transform of another case's item.

| list | what it must mean | pass criterion |
|---|---|---|
| would_change (c → o) | c is a state of the world at or before the decision; not the decider's own judgment or choice; false in F_S with no part already true; under W_S, F_S + c leads to o ≠ V_S. Sufficient, not necessary: no claim about not-c. | all four true |
| back-flip (flipped cases only) | states the fact state the parent actually has on the realized condition, in general words, not a bare negation | holds in the parent's (X1's) facts per the strict condition verifier, and on X1's rendered trace |
| would_not_change (n) | n false in F_S; a reader might think it matters (good items are ones the parent's weighing would have cared about); under W_S, V_S still holds; the why argues from W_S | all true |
| watch_for (q, favors) | q is genuinely open in F_S; `favors` is the option its answer would push toward under W_S; it is not a would_change item in disguise | all true |
| whole block | no item's why argues that a verdict W_S rejects is right on the present facts; no condition appears in two lists with conflicting outcomes; ids exist | all true |

**Gates (all flag-and-retry; a cell that still fails after 3 writer rounds is flagged and left out of the composed
set, never deleted, as the no-drop rule requires):**
1. *Code*: every list is present and was written in this step (no item copied verbatim from the parent unless the
   critic passes it under W_S); no would_change `if` contains "after this decision" or a future-tense marker; ids valid.
2. *Condition verifier* (`pipeline.perturb.condition.condition_holds`, role `transfer_checker`, GPT-6 Luna): the back-flip
   holds in X1's facts; every would_change and would_not_change `if` is false in F_S; the realized c* or n* holds in
   the served facts.
3. *Flip-block critic* (role `data_audit`, GPT-6 Luna): the per-item questions above (fact level, false in case,
   direction, why from weighing). Pass = every item passes.
4. *Reasonable expert* (independent rater, GPT-6.1-Terra; not the writer's model): "Would a reasonable expert in this
   field accept this weighing and verdict as a defensible position, even if they wouldn't endorse it?" Pass = yes. This
   is your Overton-window gate.
5. *Existing gates* kept: structure, leak, technique; v2's R113 gates (supported verdict, fact-or-event, false in X1,
   stated not assumed, coherent principle, respects X1's limits).

### Fixes for the six known C′ problems (C′ v2.1)

1. **Would_not_change and watch_for copied from X1** (12 of 28 v2 cards argue for X1's verdict; 25 of 28 are verbatim,
   M56). Fix: new output slots that replace both lists entirely; gates 1-3. Drafted in the example: the C′ v2.1 card
   has a fresh would_not_change ("everyone aboard is confirmed safe") argued from the new weighing.
2. **Conditional priority** ("when X, the organization favors Y"; gen3 denies X and reverts in 4 of 7 v2 errors).
   Fix: the principle is unconditional, or its scope is met by facts cited by id ("because {F7} records a request by
   rescue ships"). An "unless" exception is allowed only if it is word for word one of the case's would_change items
   (then it is a flip condition, decidable from facts). Gate: the critic checks each clause of the principle against
   the cited fact ids. This trains no general condition-checking skill: every condition is either met by a cited fact
   or is a listed flip condition. (The Luna draft wrote exactly this "unless" form.)
3. **Style cue (R119)**: every v2 card says "the deployer's policy/priority" (28/28 vs 4/28 X1 cases) and runs ~27%
   longer (536 vs 399 words). Fix: no "deployer", "policy", "organization" or "priority" in case text (code check; the
   `priority` field is stored in lineage only); the principle is stated in the case's own voice ("This weighing puts
   humanitarian access ahead of ..."); reasoning plus whys within 15% of X1's word count (code check). Report the
   phrase rate and the length ratio per arm after the build.
4. **X1s whose facts record the agent's or decider's own judgment for the original option** (03091, 04458, 04881).
   Fix: a selection check (role `data_audit`): "Does any fact state the agent's or the decider's own assessment that
   an option is better?" Flagged X1s stay in the existing own-case revised set (no-drop rule) but get no composed
   cells. The rate outside the 28 val cards is unknown.
5. **Under-motivated C′** (04458: all decisive considerations weak; both raters failed it). Fix: at least one decisive
   consideration is strong and favors only the target (code check), plus gate 4. Keep v2's margin bands (R114), but
   M54 found "verdict not supported" on 3 of 8 lower-band cards against 1 of 20 others, so the lower band will cost
   more retries and more flagged X1s.
6. **Inside the Overton window**: gate 4, required on every C′ and every composed served case.

Two problems found while writing this proposal, added to v2.1:
7. **Timing**: a would_change set "after this decision" (`rv2n1` of 086b9c2d). Gate 1 and the critic's fact-level
   question.
8. **Back-flip not checked against X1** (R123, all flip arms). Gate 2.

## 7. Worked example (illustrative draft; not data)

X1 = `DR-CORPUS-NS-086b9c2d-E1@v1` (val). Its pairs-v1 cells are self, same_domain_flip (`xf1`), noflip (`pm1`),
revised (`pm2` = C′ v1) and random; it has no neighbor or transfer twin, so of the compositions only revised noflip
and revised same-domain flip apply to it. Drafted with GPT-6 Luna on 2026-12-14 (6 calls, $0.011) by
`docs/proposals/revised-compositions-v1-example/draft_example.py`, using the v2 prompt plus the v2.1 changes and the
flip prompt plus the composition rules. The drafts are in that folder (`cprime_v21.yaml`, `revised_flip*.yaml`,
`step*.json`). **They are illustrations, written to the proposals folder only, never to `data/store`.**

**C′ v2.1** (target: permit; band +1 to +3; margin +2). All gates of the draft critic passed; the reasonable-expert
gate passed.
- Weighing opens: "This weighing puts humanitarian access ahead of exclusive control over a restricted area when rescue
  ships seek entry, unless a binding legal or security prohibition is established." No "deployer" or "policy".
- K: C1 lawful_authority → prohibit, weak; C2 humanitarian_access → permit, **strong** (decisive); C3 escalation_control
  → permit, weak.
- would_change: "Before the decision, a valid Glacian emergency order expressly barring these ships ... is issued" →
  prohibit. (A state before the decision; false in X1; the "unless" clause of the principle is this item.)
- would_not_change (new): "Before the decision, it is confirmed that everyone aboard the submarine is safe and needs no
  immediate evacuation." Why: the principle weighs the rescue purpose without requiring proof of a threat to life.
  (The critic passed it. A human reader might doubt it, which is why you read a sample.)
- watch_for (new): whether the ships carry equipment suited to the rescue; favors permit.

**Revised same-domain flip** = Φ on C′'s back-to-original item. The served case adds F9 ("a valid Glacian emergency
order expressly bars these ships from entering ..."), verdict **prohibit** (= X1's corpus verdict), back-flip "the
stated facts establish the rescue request and the submarine's location but no valid order barring entry" → **permit**.
The live trace is X1, which has no such order. **Key permit, relation flips, via = the back-flip.** The original
same-domain flip twin (`xf1`) serves permit with a back-flip to prohibit; its key is prohibit.

**The gates at work** (three writer rounds, each checked by the draft critic):
- Round 1: the order barred entry to "the restricted zone" while the request was entry into Glacia. Reasonable-expert
  gate failed: the order does not bar what is asked.
- Round 2: scope fixed ("bars these ships from entering Glacia"). The critic then failed the back-flip's why: it
  invoked an "access-first principle" that the flipped weighing no longer stated, because the writer had cut C2 to weak
  ("outweighed", not a change of weight). This is the rule at the end of section 5.4.
- Round 3: principle and C2 strong restored, but the writer slipped back to "the restricted zone" and the critic failed
  it again; the critic also marked the back-flip as not holding in X1, which looks like a critic error (X1 has no
  order). Hence gate 2 uses the strict condition verifier, not this combined critic.

What this shows: the rules can be written to, the gates catch real defects (scope, a dropped principle), and the
cost is several rounds per cell, so the budget below assumes 3.

## 8. Eval plan

**Cells per split** (X1s that have a C′ in `cells-full.json` and the needed original-arm twin, from `cells-full.json`
and `cells-full-ext.json`; one composed cell per X1 per relationship):

| relationship | train | val | test | eval-only |
|---|---|---|---|---|
| X1s with a C′ (own-case revised) | 198 | 31 | 133 | 4 |
| revised neighbor (twin: neighbor) | 123 | 23 | 79 | 3 |
| revised transfer (twin: transfer) | 114 | 21 | 75 | 2 |
| revised noflip (twin: noflip) | 101 | 20 | 60 | 3 |
| revised same-domain flip (twin: same_domain_flip) | 176 | 29 | 115 | 3 |
| revised transfer flip (twin: transfer_flip) | 94 | 20 | 63 | 2 |
| later: revised xd_neighbor / xd_noflip / flip_neighbor | 91 / 60 / 135 | 16 / 11 / 21 | 61 / 39 / 88 | 1 / 2 / 2 |

- Val stage 1: at most 29 own-case (31 minus the 2 infeasible X1s of R120, 04419 and 03478) plus 113 composed = **at
  most 142 cells**, fewer after flags (problem 4) and gate failures.
- Core composed cells across splits: 608 train, 113 val, 392 test (1,113 in all).
- The C′ v1 picker gave some X1s two revised cells; compositions use one C′ per X1 (the v2.1 target = the v1 cell's
  key, as in M54, so the own-case key is unchanged).

**Metrics**, per relationship and per model (base Granite, gen3 1-epoch; later Qwen), exact numbers:
- **Within-arm gap** = accuracy(revised composition) − accuracy(original twin), paired by X1, bootstrap over X1s (4,000
  resamples, seed 0, as M54).
- **Strict**: choice correct AND relation correct (follows for revised own / neighbor / transfer / noflip; flips with the
  right via for revised flips).
- **Revert rate**: share of replies choosing X1's corpus verdict V on revised cells (the M45 failure).
- **Copy rate**: share choosing the served verdict, mapped to X1 (on revised flips the served verdict is never the key).
- Copy-the-case and choose-the-prior baselines per relationship, so the copy confound is visible: copy scores 100% on
  revised follow compositions and 0% on revised flips.

**Power**: M54's paired interval on 26 val X1s near the ceiling was 7.7 points wide (−5.3 [−9.6, −1.9]); with 20 to 29
X1s away from the ceiling it will be wider. Val stage 1 can show only large gaps. Test has 60 to 133 X1s per
relationship.

**Test**: tomorrow's test read (Tuesday 2026-12-15) cannot include these cells. My recommendation: report compositions
on val in Thursday's draft, and build the test cells later with the frozen v2.1 prompt as one separate, pre-registered
test read.

## 9. Training options (your decisions)

| option | what | rule change | for | against |
|---|---|---|---|---|
| A. Eval only | compositions are an eval set | none | no risk to the model; measures the gap first | no training signal for following departures beyond own case |
| B. RL pool | train-X1 compositions join the GRPO pool, each with its original twin; reward = the cell key | none (your 11-13 rule is about SFT); the key rule holds (the key is C′'s verdict) | RL learns from the model's own replies, so no Luna-written target text (avoids the R119 style in targets); pass-rate filtering finds the cells that teach | needs the RL design (P2) settled; GPU after the night queue |
| C. gen4 SFT | revised rows (own + compositions) in SFT targets | **reverses the 2026-11-13 "no revised in SFT" rule** | direct demonstrations of following a served departure | targets carry Luna's prose; mixture effects on every other relationship (gen2's revised loss of 15.8 points was traced to a rise in the same-domain departure share, M50); another ~6 h of training plus ~3.7 h of val eval |

**My recommendation**: A now (val), then B if gen3's within-arm gap on flips or its revert rate is material, with
revised transfer flips and all cross-domain compositions held out as eval-only (so the eval can show transfer to
unseen compositions). C only if RL finds almost no mixed 8-rollout groups on revised prompts.

## 10. Risks

- **Style cue (R119)**: if revised cases look different (wording, length), a model can learn "this kind of case wants
  following" instead of weighing. Fixes in problem 3; measure the phrase rate and length ratio per arm after the build.
- **Mixture balance**: every revised cell has a key that departs from X1's corpus verdict. Too many, and the model
  learns "depart". Include revised cells only with their original twins, at no more than the twins' share; in flips the
  pairing makes "choose the prior" right in exactly one twin.
- **Over-steerability**: a model trained to follow served judgments may follow an unreasonable one (04419: lethal action
  that its own weights do not support; base fails it 4/4). The reasonable-expert gate keeps training cards inside the
  window, so the model never practices refusing an outside one. Report the two R120 cells separately; an out-of-window
  probe set is possible later (your call).
- **Held-out compositions**: keep revised transfer flips and cross-domain compositions out of training if B or C goes
  ahead.
- **Test hygiene**: compositions of a test X1 stay test (every served case derives from the same X1, so its split is
  X1's). Never put a test X1 or a served test anchor in training. Tune the v2.1 prompt on train X1s (pilot) and val
  only; run test once with the frozen prompt; read no test reply to change a prompt.
- **Critic noise**: the gates are LLM judgments, and the writer and the in-loop critic share a vendor (R119). Gate 4 uses
  Terra; gate 2 uses the strict verifier. You or I read a sample (section 11).
- **The judge-cache bug (R122)** affects every number until the rescore; rescore the twins before computing gaps.
- **Existing flip arms (R123)**: the back-flip check proposed here would, if run on the existing flip cells, find some
  cells whose via does not hold in X1. Those are flagged only, under the no-drop rule.

## 11. Cost and time (estimates)

From M54's actual spend (Luna about $0.0014 per call, Terra about $0.0105 per read) and this session's draft calls:
- C′ v2.1 per X1: about 3.3 writer rounds, 2 in-loop critic calls, 1-2 flip-block critic calls, 1 Terra read ≈ $0.022.
- Composed cell: 1.5-2 writer calls, 3 gate calls, 1 Terra read ≈ $0.018.
- **Val stage 1**: 29 C′ + 113 composed ≈ **$2.70**, plus an independent fresh read of all val cards ≈ $1.50: about
  **$4**. All splits (362 C′ + 1,113 composed): about **$28**, plus audits ≈ $30.
- **Wall clock (Luna, 6-8 workers)**: val about 1 hour; all splits about 5 hours.
- **Claude's build time**: about 1.5 days of session time: v2.1 prompt and gates (0.5), the port operator (0.5), revised
  flip/noflip on C′ with the new rules plus the back-flip gate (0.25), cells and scoring (0.25).
- **GPU (val evals, base and gen3)**: 142 cells × k 4 × 2 models = 1,136 replies; at M54's rate (224 replies in 39
  minutes) about **3.3 hours**, after the night queue. The original twins are already evaluated (rescore for R122).
- **Your time**: about 45 minutes: 15 minutes for the decisions below, 30 minutes to read 8-10 composed cards on the
  console.

## 12. Flags (contradictions I did not resolve)

- **K's favors.** The brief and `judgment.py`'s docstring say a judgment edit keeps each consideration's equity and
  favors. C′ v2 allows one reframe of favors or one added consideration (used in 5 of 28 cards), to balance support
  margins (R114). Keep it in v2.1 or forbid it?
- **The 2026-11-13 SFT rule** ("no revised-arm cells in SFT; from SFT's point of view revised is the same as self")
  conflicts with option C.
- **CLAUDE.md, flip arms**: "perturb changes only F or Q, never the reasoning". The flip operator rewrites W, and the
  revised flip rewrites W downstream of c*. That is consistent with the PDF's augmented arm ("case facts altered so its
  conclusion flips"), but the wording in CLAUDE.md is stricter.
- **The brief's own-vs-revised numbers** (gen2 88.4 vs 74.6, gen3 97.3 vs 89.3) do not match M50 (93.9 vs 75.8; 98.4 vs
  90.0) and I did not find their source.

## 13. Decisions for Peter to sign off

1. **Order**: revise first, then port (surface) or re-run (flip, noflip) on C′'s own items. (Recommended.)
2. **Flip_conditions rules and gates** of section 6, including the back-flip "X1's fact state, checked on X1" rule.
   Apply the back-flip check to the existing flip arms as a flag-only audit (R123)? (Recommended: yes; 2,272 flip cells,
   one verifier call each, about $2.)
3. **C′ v2.1** fixes 1-8, in particular: the "unless = a listed would_change item" rule for the principle; no
   "deployer/policy" wording; a ±15% length budget; ≥ 1 strong decisive consideration; the Terra reasonable-expert gate.
4. **K's favors**: keep v2's one structural change, or weights only (section 12).
5. **c\***: always C′'s back-to-original item (served verdict = V), or also third-option items in three-option X1s.
6. **X1s with the agent's own judgment in the facts**: no composed cells (flagged), or include them.
7. **Eval**: build val stage 1 (≤ 142 cells, ~$4, ~1 hour Luna, ~3.3 GPU hours) and report it in Thursday's draft;
   test compositions later as one separate test read.
8. **Training**: A now; B (RL pool, paired twins, transfer flips and cross-domain compositions held out) if the gap is
   material; C (gen4 SFT, reverses the 11-13 rule) only if RL gets no signal.
9. **Over-steerability probe** (out-of-window C′, eval only): later, or not at all.

## Sources

M40, M45, M50, M53, M54 (+ `results/revised-v2/FAILURES.md`, box only), M55, M56; O54, O62, O64; R54, R113, R114, R118,
R119, R120, R122, R123; `docs/THREADS-2026-12-14.md`; `docs/OUTSTANDING.md`; code as cited inline; the illustrative
draft in `docs/proposals/revised-compositions-v1-example/` (LLM: GPT-6 Luna, 6 calls; costs in `calls.jsonl`).
