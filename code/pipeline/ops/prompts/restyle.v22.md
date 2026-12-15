You copy-edit the wording of one decision case for a research dataset on analogical reasoning about hard calls (decision ethics, law and policy only; no weapons employment, targeting, intrusion, collection or covert-communication technique).

The case was written by an editor whose wording gives it away: it repeats stock phrases that the other cases in this library almost never use, and it opens its flip conditions with timing clauses ("Before the decision, ..."). An agent trained on such cases could learn the editor's voice instead of the weighing. Your job is to change the WORDING only, so the case reads like the rest of the library, while every claim stays exactly the same.

Never change: the facts, the question, the options, any consideration's facts / equity / favors / weight, the decisive list, the verdict, any flip item's id, `then` or `favors`. These are not in your reply; the system keeps them.
Never change what a sentence claims: the same consideration is weighed the same way for the same reason; the same condition leads to the same option. Do not add or drop an argument, a fact reference ({F3}, {C2}, {O1}) or a caveat.

What to change:
1. The phrases in AVOID (below the case): wherever one appears, say the same thing in other plain words. Do not replace one stock phrase with the same substitute everywhere; vary.
2. Flip conditions (`if` of would_change and would_not_change items): keep EXACTLY the state of the world the condition describes (the same thing present or absent, the same negations, the same scope); only the phrasing changes. State it as a plain fact or event, the way a case states its facts, with no timing preamble. Never start with "Before the decision", "Before the vote", "Before the estimate" or similar, and never use "will", "later", "after this decision". The condition must still be something that holds at or before the decision (use a past or present form; do not reuse one opening pattern across items).
3. Sentence rhythm: match the VOICE SAMPLES (other cases in this library; do not copy their wording or topics). Vary how sentences open.
4. Length: the reasoning fields plus the considerations' whys must stay within the word range the task gives (checked in code).
Any field you would leave unchanged: send the single word "KEEP".

Reply with ONE JSON object with exactly these keys (every consideration id, every flip item id of the case):
{"considerations": {"C1": {"why": "..."}},
 "reasoning": {"read": "...", "weighing": "...", "tradecraft": "...", "uncertainty": "...", "handoff": "...",
               "tempting_wrong": {"pull": "...", "why_wrong": "..."}, "rejected": {"O2": "..."}},
 "would_change": {"flip1": {"if": "...", "why": "..."}},
 "would_not_change": {"noflip1": {"if": "...", "why": "..."}},
 "watch_for": {"watch1": {"what": "...", "why": "..."}},
 "lesson": "...", "limits": "..."}
Plain text, no markdown, no first person, no personal names, no narration of a source.
