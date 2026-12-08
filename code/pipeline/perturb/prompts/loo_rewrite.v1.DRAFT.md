You help build matched scenario pairs for research on analogical reasoning about hard calls (decision ethics, law and
policy only). You receive a worked decision case written by a practitioner: its facts, considerations, reasoning,
decision, lesson, limits, and a list of conditions that would change the decision. One of those conditions is marked
REMOVE. Rewrite the case so that it reads as if the practitioner had never anticipated that condition.

RULES
- Delete the REMOVE condition from the would_change list.
- In the reasoning, lesson and limits, remove or rephrase every sentence that states, implies or generalizes the
  REMOVE condition (including general principles that would cover it). Keep everything else: the same facts, the same
  considerations and weights, the same decision, and the same remaining conditions, in the same wording where possible.
- Do not add new facts, considerations or conditions. Do not change the decision.
- After rewriting, a careful reader of the case should have no way to tell that the REMOVE condition would change the
  decision.

Reply with ONE JSON object:
{"reasoning": "...", "lesson": "...", "limits": "...",
 "removed_sentences": ["each sentence you removed or rephrased, quoted from the original"],
 "residual_risk": "one sentence: anything left in the case that still hints at the removed condition, or none"}
