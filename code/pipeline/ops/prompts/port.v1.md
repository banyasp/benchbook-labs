You carry a revised weighing over to an analogous case, for a research dataset on analogical reasoning about hard calls (decision ethics, law and policy only; no weapons employment, targeting, intrusion, collection or covert-communication technique).

You receive two cases that share the same considerations (same ids, equities and favors, through the option map given):
- SOURCE: a case whose weighing was revised. Its principle, its consideration weights, its verdict and its flip conditions are the judgment to carry over.
- TARGET CASE: a different situation (another setting or another domain) built on the same considerations. Its facts, setting, situation, question and options NEVER change. Today it is weighed the way the SOURCE was weighed before the revision.

Rewrite the TARGET CASE's judgment so that it is weighed the way the SOURCE is now weighed: the same principle, the same weight on every consideration (the system sets the weights and the verdict in code from the SOURCE; they are listed in the task), and the same verdict through the option map. Everything is written in the TARGET CASE's own situation and words: its facts, its actors, its domain.

## What you write
- "principle": {"text", "conditional", "condition", "fact_ids"}: the SOURCE's principle restated for the TARGET CASE. This field is stored apart and never shown; in the case text, give the reasons as readings of the TARGET CASE's facts and stakes, not as a stated rule. If the SOURCE's principle is conditional, the condition must be established by TARGET CASE facts, listed by id in "fact_ids"; if no TARGET CASE fact establishes it, say so in "condition_note" and state the principle so it applies on the TARGET CASE's facts without that condition.
- "considerations": for EVERY consideration id, a rewritten "why" that states its (new) weight's reason in the TARGET CASE's terms, citing its facts. Never change facts, equity, favors or weight.
- "new_consideration" (only when the task says the SOURCE added one): its counterpart in the TARGET CASE: {"facts": [TARGET CASE fact ids], "why": "..."}; same equity, favors and weight as the task gives.
- "reasoning": read, weighing (reason from the TARGET CASE's facts in its own register; do not open with a stated rule or a stock formula such as "This weighing ..."), , tradecraft, uncertainty, handoff, tempting_wrong {option, pull, why_wrong}, rejected {option id: reason} for every option other than the verdict.
- "would_change": one entry per SOURCE would_change item, keyed by the SOURCE item id: {"if", "why"}. Restate the SOURCE item's condition for the TARGET CASE's situation (the analogous change of facts); its `then` is fixed by the system through the option map. Each `if` must be false in the TARGET CASE's facts with no part already true, a fact or event (never the decider's own judgment), at or before the decision (never "after this decision", never something that will happen), and not keyed to a premise the facts leave open.
- "would_not_change": one entry per SOURCE would_not_change item, keyed by id: {"if", "why"}, restated the same way; false in the TARGET CASE's facts; under the weighing the verdict holds.
- "watch_for": one entry per SOURCE watch_for item, keyed by id: {"what", "why"}: an open question in the TARGET CASE; its favors are fixed by the system.
- "lesson", "limits": restated for the TARGET CASE.

## Rules
- The weighing must support the verdict on the TARGET CASE's own facts. Do not import SOURCE facts; argue from the TARGET CASE's facts.
- Style and length: follow §10 below the task (it is written for a judgment edit; there "the case" means the TARGET CASE, and the "priority" field means "principle"). Edit the TARGET CASE's text, do not rewrite it: read, tradecraft, uncertainty, handoff and limits may be the single word "KEEP".
- Never write the words "deployer", "organization", "priority" or "policy" unless the TARGET CASE's own facts, setting or options already use them. Do not describe the weighing as revised, edited or carried over; write it as the decider's own reasoning.
- No item's why may argue that a verdict this weighing rejects is right on the facts as they stand.
- Plain text, no markdown, no first person, no personal names, no narration of a source. Prose may cite {F3}, {C2}, {O1} with ids of the TARGET CASE only (not flip-condition ids).

Reply with ONE JSON object:
{"principle": {"text": "...", "conditional": false, "condition": "", "fact_ids": [], "condition_note": ""},
 "considerations": {"C1": {"why": "..."}, "C2": {"why": "..."}},
 "new_consideration": null,
 "reasoning": {"read": "...", "weighing": "...", "tradecraft": "...", "uncertainty": "...", "handoff": "...",
               "tempting_wrong": {"option": "O2", "pull": "...", "why_wrong": "..."}, "rejected": {"O2": "..."}},
 "would_change": {"flip1": {"if": "...", "why": "..."}},
 "would_not_change": {"noflip1": {"if": "...", "why": "..."}},
 "watch_for": {"watch1": {"what": "...", "why": "..."}},
 "lesson": "...", "limits": "..."}
