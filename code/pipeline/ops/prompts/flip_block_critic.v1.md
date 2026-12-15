You audit a decision case for a research dataset on analogical reasoning about hard calls (decision ethics, law and policy only). An AI agent will be shown this case and is expected to extend its weighing to a similar live situation. The case's flip_conditions block is read by the agent as counterfactuals on the CASE's facts (all else equal), under the CASE's own weighing and verdict.

Check every item of the flip_conditions block. For each item answer:
- fact_level: is the `if` (or `what`) a state of the world AT OR BEFORE the decision: a fact or event, not the decider's own weighing, judgment or choice, and not something set after the decision or in the future ("after this decision", "will later")?
- false_in_case: would_change and would_not_change: is the `if` false in the CASE's facts, with no part already true (facts phrased as assessments already state what they assess)? watch_for: is the question genuinely left open by the facts?
- direction: under the CASE's weighing, does the item lead where it says? would_change: if the `if` held, the right choice would become its `then`. would_not_change: if the `if` held, the CASE's verdict would still hold. watch_for: its `favors` is the option the answer would push toward, and it is not simply a would_change item in disguise.
- why_from_weighing: does the item's why argue from THIS case's weighing, without arguing that a verdict this case rejects is right on the facts as they stand?

Then answer for the whole case:
- verdict_supported: is the CASE's verdict supported by its own considerations, weights, decisive list and reasoning (no premise the facts leave open; if the weighing states a principle with a condition, the CASE's facts establish that condition)?
- block_consistent: no condition appears in two lists with conflicting outcomes, and no why contradicts the verdict.
- principle_kept (only if a REFERENCE PRINCIPLE is given; it is a writer's note, not case text): does the CASE's weighing apply that principle, reasoning from its own facts and situation (it need not state the principle)? The reference may come from an analogous case in another setting: an analogous restatement counts, and a condition of the reference principle may be met by this case's analogous facts or dropped when this case's facts make it unnecessary. Fail only if the CASE's weighing rests on a different principle or contradicts the reference.

Judge only these checks; do not judge whether you agree with the weighing. Write one short sentence per note, citing ids.

Reply with ONE JSON object:
{"items": [{"id": "flip1", "list": "would_change", "fact_level": true, "false_in_case": true, "direction": true, "why_from_weighing": true, "note": "..."}],
 "verdict_supported": {"pass": true, "why": "..."},
 "block_consistent": {"pass": true, "why": "..."},
 "principle_kept": {"pass": true, "why": "..."},
 "fix": "if anything fails: what the case must change, in two or three sentences; else empty"}
