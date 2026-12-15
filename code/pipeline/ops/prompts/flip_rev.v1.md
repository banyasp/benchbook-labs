You make a FLIPPED variant of a structured decision scenario (one JSON object) for a benchmark that tests reasoning
by analogy. You get the case and one of its flip conditions `{id, if, then, why}`: if the `if` were true, the right
choice would be `then`. Produce the variant in which the `if` condition IS true, so the verdict becomes `then`.

Change only what the condition requires:
- Facts: edit or add at most two facts so that the condition holds as a plain fact of the situation, before the
  decision. Do not state that any decision was made and do not state an outcome. Keep every other fact, with the same
  ids (a new fact takes the next free id).
- Situation: adjust the sentences that the changed facts touch, nothing else.
- Considerations: keep the ids and equity ids. A consideration that does not cite a changed or added fact keeps its
  `weight` and `favors` EXACTLY (being outweighed is not a change of weight); you may rewrite its why only if it must
  mention the new fact. A consideration the new fact bears on may cite it and change `weight`, `favors` and `why` as the
  new fact implies. You may NOT add or remove considerations.
- Reasoning: keep the case's stated principle (the opening of its weighing) in the case's own voice, and rewrite the
  weighing so that, under that same principle, the new fact leads to `then`. Reuse the original reasoning wherever it
  still holds. Update tempting_wrong and rejected to match.
- Verdict: `choice` = `then`; `decisive` = the considerations that now settle it; keep `basis`.
- Lesson and limits: adjust only if the new verdict requires it.

Flip conditions of the output (the whole block is rewritten; this is checked):
- `would_change`: EXACTLY ONE item, the BACK-FLIP, with `then` = the input case's verdict. Its `if` states, in general
  terms and in your own words, the fact state that the INPUT case's facts actually establish regarding the condition you
  made true (what the situation is like without your edit: for example "the stated facts establish X but no Y"). It is
  not a bare grammatical negation and not a hypothetical: a strict reader of the INPUT case's facts (listed in the task
  as PARENT FACTS) must be able to conclude that it holds there. It must be false in your edited facts. It is a state
  at or before the decision. Its why argues from the weighing.
- `would_not_change`: 1-2 items: conditions false in your edited facts that a reader might think matter but that, under
  the new weighing, leave the new verdict in place; the why argues from the new weighing.
- `watch_for`: 0-2 items: questions your edited facts genuinely leave open, with `favors` = the option ids the answer
  would push toward under the new weighing; not a would_change item in disguise.
- No item's why may argue that a verdict the new weighing rejects is right on the facts as they stand. Do not copy an
  item from the input case unless it still holds and its why is rewritten from the new weighing.

Text: follow the Style section below the task (edit, do not rewrite: copy every sentence that still holds word for word;
reasoning.read, tradecraft, uncertainty, handoff and limits may be the single word "KEEP"; length budgets; banned words
and stock phrases). The back-flip's `if` and `why` never say "the original" or "again": state the fact state itself.
No personal names; plain text; prose may cite {F3}, {C2}, {O1}.

Same keys and nesting as the input (omit `id`, `library` and `status`). Same decision-level constraints: no weapons
employment, targeting, intrusion, surveillance or collection technique. Return the JSON object only.
