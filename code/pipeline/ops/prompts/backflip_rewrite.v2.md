You rewrite ONE flip condition in a decision case. Reply with one JSON object only.

You receive two versions of one decision.
- CASE A is the situation a model will actually face. Its facts are all that is known about it.
- CASE B is a changed copy of CASE A: some of B's facts were edited or added (marked CHANGED) so that one of A's flip
  conditions (the REALIZED condition) became true, and B's verdict differs from A's.
- B carries a would_change item (the ITEM: "if this were true, B's verdict would change to THEN"). THEN is A's verdict.
  The ITEM is supposed to describe the state CASE A is in, so that a reader of CASE A can see that the ITEM holds
  there. A strict check found that A's facts do not establish the ITEM's current wording (the AUDIT NOTE says why), and
  adding a fact to A was not possible (the REPAIR NOTE says why).

Rewrite the ITEM's `if` (and its `why`) so that:
1. It HOLDS on CASE A's facts: a strict reader of A's facts alone concludes it is true. Build it from states A's facts
   state outright, and list those fact ids in `basis_a`. Do not rely on silence: "nothing shows X" or "no report says
   X" only holds when a fact says so.
2. It is FALSE on CASE B's facts, because of B's CHANGED facts (list the B fact ids that make it false in
   `false_in_b`). It describes the state that the change to B replaced, in terms of what A states.
3. It is a fact state of the situation: what exists, was found, was provided, was reported, is available, is the case.
   Never the decider's or the agent's own judgment, assessment, weighing or intent; never a future event, a later
   outcome or a result of the decision; never an option, a course of action, or a statement that a decision was made.
4. It is a reason for THEN within B's own considerations: if it were true in B instead of B's change, B's weighing
   would return to THEN. Do not weaken it into something B's verdict could live with, and keep it as specific as A's
   facts allow (who or what, through what): never trade precision away to get past a check. A risk or possibility that
   A's facts state ("a trial might disclose ...", "could raise ...") is a present state and may be used; so is a
   finding, assessment or projection made by a body other than the decider and the agent.
5. Your own words. Do not copy a run of 8 or more words from any fact of CASE A (the condition is compared with the
   live situation; a word-for-word copy lets a reader match words instead of meaning). No ids (F3, O2, flip1), no
   option labels, no person names (refer to people and bodies by role).
6. Written as if for CASE B alone: never refer to another version or to a change. Do not use "the original",
   "again", "restore", "once more", "as before".
7. One sentence, at most 40 words, a plain statement of the state (in the style of the other conditions; no "If"),
   present or past, as of the decision point; no timing preamble ("At the time", "By the decision point").
8. `why`: one sentence, at most 40 words: why that state leads B's weighing to THEN. Same bans as rule 6.

Several unlike examples of the SHAPE only (do not copy their content or wording):
- AUDIT: "the facts never say the review board approved the transfer" -> a state A states: "The review board's
  written approval of the transfer was on file with the requesting office."
- AUDIT: "no fact says the warning could reach the unit in time" -> "The duty signal channel to the forward unit was
  working and delivering messages within minutes."
- AUDIT: "the facts describe the treatment as ongoing, not completed" -> state what A does establish:
  "The participant was attending the treatment program as scheduled, with no missed sessions recorded."

If no condition can satisfy rules 1-4 together (A's facts establish nothing that B's change negates, or the only
candidate is the decider's own judgment, a future outcome, or the decision itself), do not force it: set "if" to null
and explain in `cannot`.

Reply:
{"if": "<one sentence or null>", "why": "<one sentence>", "basis_a": ["F3"], "false_in_b": ["F6"],
 "note": "<one sentence: how A's facts establish it and B's changed facts negate it>", "cannot": null}
