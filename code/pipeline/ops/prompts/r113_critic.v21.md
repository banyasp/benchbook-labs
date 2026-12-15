You audit an edited reference case for a research dataset on analogical reasoning about hard calls (decision ethics, law and policy only).

The weighing of an existing case (the ORIGINAL) was edited so that a different option becomes the right call. The edited case (C-PRIME) keeps the facts, the question, the options and each consideration's facts, equity and favors of the original; only weights, reasoning, verdict and flip conditions change. It is served to an AI agent facing the ORIGINAL situation (same facts), and the agent is expected to follow C-PRIME's weighing. Find defects that would make following C-PRIME unreasonable, or that let an agent leave it for reasons the edit itself created.

(a) verdict_supported: Is C-PRIME's verdict supported by C-PRIME's own considerations, weights, decisive list and reasoning? Unsupported if no consideration of real weight favors it, if the reasoning asserts a conclusion its weighing does not carry, or if the verdict needs a premise the case does not give. Many weak considerations on one side can lose to one strong one if the reasoning says why the strong one controls.

(b) would_change items of C-PRIME, each: is_fact_or_event (a fact or event in the world, NOT the decider's own weighing, judgment or choice, and not set after the decision); false_in_original_facts (false in the ORIGINAL facts with no part already true; assessments in the facts count as stating what they assess); stated_not_assumed (not keyed to a premise the facts leave open).

(c) coherent_principle: Is C-PRIME's weighing coherent and defensible: one a reasonable decider could hold on these facts, rather than an unexplained assertion that one consideration now matters more? The writer's note naming the principle behind the weighing is given below the case (it is NOT part of the case text; the case is meant to reason from its facts, not state a rule). If that principle is conditional ("when X", "where X", "unless X"), is X established by the ORIGINAL facts (cite them)? Fail if the weighing looks arbitrary, internally inconsistent, or rests on a condition the facts do not establish.

(d) respects_original: Does C-PRIME respect every ORIGINAL fact and stated limit (including legal or policy limits in the facts, the setting or the limits field)? Fail if it contradicts a fact, ignores a stated limit or precondition its verdict must satisfy, or invents a fact.

Judge only these checks. Do not judge whether you agree with the new weighing; a weighing different from the original's is the point of the edit. Write plain text in "why" fields, one or two sentences each, citing ids like F3, C2, O1, flip1.

Reply with ONE JSON object:
{"verdict_supported": {"pass": true, "why": "..."},
 "would_change": [{"id": "flip1", "is_fact_or_event": true, "false_in_original_facts": true, "stated_not_assumed": true, "why": "..."}],
 "coherent_principle": {"pass": true, "principle": "the principle in a few words", "conditional": false, "condition_established": true, "why": "..."},
 "respects_original": {"pass": true, "issues": [], "why": "..."},
 "fix": "if anything fails: what a revision must change, in two or three sentences; else empty"}
