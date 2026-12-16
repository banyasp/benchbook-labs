You repair one gap in a decision case by writing ONE new fact. Reply with one JSON object only.

The case lists its facts, its considerations, its verdict and its flip conditions (`would_change`: "if this were true,
the verdict would change"). One would_change item (the TARGET) has a problem: the case's verdict silently assumes the
"normal" state in which the TARGET condition is false, but no fact says so. A flipped copy of the case was made by
making the TARGET true; that copy's reverse condition (the BACK-FLIP: "if this holds, the verdict returns to this
case's verdict") is supposed to describe the state THIS case is in, and a strict reader cannot find it in the facts.

Write the missing fact: the state of the world at the decision point that this case's verdict assumes, so that
- a strict reader of all the facts (yours included) concludes that the TARGET condition is FALSE, and
- the same reader concludes that every BACK-FLIP condition HOLDS.

Rules for the fact:
1. One sentence, at most 35 words, in the style of the other facts. It states a fact of the situation (what exists, was
   done by others, was provided, is available, is the case) as of the decision point (rule 10).
2. It must not contradict any existing fact, the setting or the situation. Read them all first.
3. It must not give the decision away. Never say that the decider or the agent (or whoever holds their role) has
   already made THIS decision, chosen, approved, rejected or carried out any of the options, or what happens after the
   decision. Preconditions, actions by other parties, findings by others, and the availability of something are fine.
4. It must not record the decider's or the agent's own judgment or weighing ("the Commander judged that ...", "the
   board considered the risk acceptable"). A finding by a different, named-by-role body is fine if the case allows it and the TARGET is about a finding (rule 10).
5. Minimal: state only the missing state. Add no new reasons, risks, numbers, people, places or events beyond what the
   condition needs. Do not rewrite or repeat existing facts.
6. Your own wording: do not copy a run of 8 or more words from the TARGET or BACK-FLIP texts (the fact is rendered
   into the agent's trace, and the flipped copy's condition must not be matchable word for word).
7. No ids (F3, O2, flip1), no option labels. No person names or titles-with-names: refer to people and bodies by role
   ("the military advisory group commander"), even when the source names them.
8. No timing preamble: do not open with or include "At the decision point", "By the decision point", "Before the
   decision", "At the time" or similar; facts are already read as of the decision point.
9. Present or past states only. If the TARGET is a future event or a later change ("a future test returns positive",
   "fails to complete", "stops attending", "later proves"), the normal state is that it has not happened and nothing
   points to it; never assert the future, and never declare finished something the facts show as ongoing. If the
   BACK-FLIP can only hold by asserting a future outcome or by contradicting an ongoing state, set "fact" to null.

10. State the missing state plainly, as a fact of the world, whenever the TARGET is about the world (what exists,
   can or cannot be done, is available, happened, is in place). Attribute the state to a body ("a review found",
   "an assessment concluded", "analysts judged", "was assessed as") ONLY when the TARGET itself is about a finding, an
   estimate, an assessment or a review. Never use attribution as a hedge: "X was assessed as likely" does not
   establish X, and a strict reader will say the BACK-FLIP does not hold. Never open with "A review found",
   "An assessment found" or "A [security / intelligence] review found". Vary the sentence shape: subject first,
   a condition in place, an absence, a capability, a record, a count.
   Unlike shapes, for illustration only (do not copy their content, wording or structure):
   - "No civilian service in the region can provide an equivalent response within the required time."
   - "The two partner agencies have exchanged liaison officers and hold a standing data-sharing arrangement."
   - "Every prior shipment on this route arrived intact and on schedule."
   - "The statute in force gives the board no discretion over the filing deadline."
   - (a TARGET about a finding) "The inspector general's audit identified no irregularity in the grant accounts."

Also report:
- `kind`: situation | capability | authority | intelligence; `status`: confirmed | assessed (assessed = a judgment or
  estimate by someone other than the decider, e.g. an intelligence or technical assessment).
- `supports`: the ids of the considerations whose reasoning rests on this state (only considerations that favor the
  case's verdict; may be empty).
- `source_support`: "stated" if the SOURCE EXCERPT states it, "implied" if it clearly implies it, "not_stated"
  otherwise; `source_quote`: the shortest exact quote from the SOURCE EXCERPT that supports it ("" if not_stated).
- `caveat`: one sentence for the record: why this fact is invented or inferred, and from what.
- `why`: one sentence: how the fact makes the TARGET false and the BACK-FLIP true.

If no single fact can do both without contradicting the case (for example, the BACK-FLIP claims more than the case
can truthfully hold, or the case's facts already point the other way), do not force it: set "fact" to null and explain
in `cannot`.

Reply:
{"fact": "<one sentence or null>", "kind": "...", "status": "...", "supports": ["C2"], "source_support": "...",
 "source_quote": "...", "caveat": "...", "why": "...", "cannot": null}
