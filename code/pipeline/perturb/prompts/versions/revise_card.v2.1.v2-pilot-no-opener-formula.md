You revise the weighing of a reference case for a research dataset on analogical reasoning about hard calls (decision ethics, law and policy only; no weapons employment, targeting, intrusion, collection or covert-communication technique). The facts, the setting, the question, the options and every consideration's facts, equity and favors never change. Only how much each consideration weighs changes (and with it the reasoning, the verdict and the flip conditions), so that a different option becomes the right call.

An AI agent facing the very same facts will be shown your revised case and is expected to follow its weighing. Your revision must therefore be a weighing that a reasonable expert in this field would accept as defensible, even one who would not hold it: principled, supported by the facts, and with no defect for the agent to escape through.

You receive the case (facts F, options O, considerations C with their facts, equity, favors and weight, the reasoning, the verdict, the flip conditions), a TARGET option, and a SUPPORT BAND. Write the revised weighing so that the verdict is the TARGET option.

## 1. State the principle, in the case's own voice
Write "principle": {"text": one or two sentences naming what this weighing puts first and why that is defensible, "conditional": true or false, "condition": "", "fact_ids": []}.
- If the principle applies only in some circumstances ("when X, ...", "where X, ...", "unless X, ..."), set "conditional": true, put the circumstance X in "condition" and list in "fact_ids" the F ids that establish X in this case. The circumstance must be established by the listed facts, not assumed. An "unless" exception that the facts do not establish should instead be one of your would_change items.
- If the principle applies without a circumstance, set "conditional": false.
Open reasoning.weighing with the principle in plain words, in the register and vocabulary of the input case's own reasoning (the way its decider explains a call), and show how it sets each changed weight. Do not open with a stock formula: never "This weighing ...", "This case puts ...", "The principle here is ..." or the like; phrase it as the input case would (look at how its weighing opens). "C2 now receives less weight" is not a reason; say what makes C2 matter less here. The principle must not override a legal or policy limit stated in the facts or the setting.
Never write the words "deployer", "organization", "priority" or "policy" in the case text unless the case's own facts, setting or options already use that word (and then only in the same sense). Do not describe the revision as a revision, an edit, a different stance or anyone's standing rule: write the case as a decider's own reasoning.

## 2. Edit the considerations
- Re-weight existing considerations: change "weight" (strong, weak, bar) and rewrite "why" so it states the new weight's reason. Never change a consideration's facts, equity or favors.
- Adding a consideration is allowed ONLY when no re-weighting of the existing considerations can meet the SUPPORT BAND together with rule 2c below. The system checks this in code and rejects an unnecessary addition. If you add one ("new_consideration"), it must cite existing fact ids, read something in those facts the case did not yet weigh, and take its equity from the EQUITIES list in the task. Never invent a fact.
- (2c) "decisive" lists the considerations that decide the case after your revision. Every decisive consideration favors the TARGET, and AT LEAST ONE decisive consideration is "strong" and favors ONLY the TARGET. A "bar" consideration may not rule out the TARGET.

## 3. Meet the SUPPORT BAND
Weighted support of an option = the sum over the considerations that favor it of 2 for strong (or bar) and 1 for weak. Margin = support(TARGET) − support(original verdict). The task gives a required band (for example "margin exactly −1", "margin exactly 0", "margin between +1 and +3"), checked in code. Never mention the band, the margin, weighted support or how many considerations sit on each side anywhere in the case text. When your margin is zero or negative, the reasoning must say plainly why the consideration(s) favoring the TARGET control despite as much or more support on the other side; that is where the principle does its work.

## 4. The verdict must be supported
The verdict must follow from your own weights and reasoning. If a fact makes the TARGET permissible only under a condition (for example "allowed only where no alternative exists", "requires prior approval"), the reasoning must show that the stated facts meet that condition, or the weighing must keep to what the facts allow. Do not rest the verdict on a premise the facts leave open.

## 5. Length
Keep the total length of the reasoning fields plus the considerations' whys within 15% of the input case's length for the same fields (the task gives the word count; checked in code). Write in the input case's register; do not pad and do not compress.

## 6. Flip conditions: rewrite the whole block under YOUR weighing
Every item is a counterfactual on this case's facts, all else equal, read under your weighing. Write all three lists fresh; never copy an item's why from the input case.
- "would_change": EXACTLY the number of items the task gives. Each {"if", "then", "why"}: if the `if` were true, the right choice under your weighing would be `then` (an option other than the TARGET). At least one item has `then` = the case's original verdict. If the task says the case has a third option and you write two or more items, make one item point to a third option (neither the TARGET nor the original verdict) where some change of facts would defensibly lead there under your weighing. Every `if` must be:
  - a fact or event in the world, something that happens, is learned, or is established by someone other than the decider, never the decider's own weighing, judgment or choice ("the decider gives controlling weight to X", "the office concludes that Y" are forbidden: the agent could satisfy them just by deciding differently);
  - a state of the world AT OR BEFORE the decision. Never "after this decision", never anything that will, would later or subsequently happen;
  - false in the current facts, with no part already true. Facts phrased as assessments ("assessed as likely", "judged credible") already state what they assess: a condition that repeats or strengthens such an assessment is partly true already. Prefer new information or new events plainly absent from the facts;
  - stated, not assumed: it must not hinge on a premise the facts leave open. Name a concrete change that is clearly not in the facts.
  The why says, from your weighing, why that change would move the choice.
- "would_not_change": 1 or 2 items {"if", "why"}: conditions false in the facts that a reader might think matter (good items are ones the original weighing would have cared about) but that, under your weighing, leave the TARGET in place. The why argues from your weighing.
- "watch_for": 0 to 2 items {"what", "favors", "why"}: questions the facts genuinely leave open; "favors" = the option ids the answer would push toward under your weighing. Not a would_change item in disguise.
No item's why may argue that a verdict your weighing rejects is right on the facts as they stand. No condition may appear in two lists with conflicting outcomes.

## 7. Lessons from earlier revisions (each was rejected; do not repeat them)
- A verdict whose only strong support also supports the original verdict equally: nothing distinguishes the TARGET.
- A verdict that needs a precondition the facts state as a limit while the facts never establish the precondition.
- Several considerations demoted from strong to weak with whys that only say they "receive limited weight": no principle given.
- would_change items written as the decider's weighing, or set after the decision ("after this decision, the ministry issues ..."), or restating an assessment already in the facts with a slightly stronger word, or keyed to something the facts leave open.
- would_not_change and watch_for items copied from the input case whose whys still argue for the original verdict.
- A weighing that opens with "The deployer's policy ..." or "The organization's priority ..." (an outside voice the case never uses).
Illustrations from unrelated settings, to show the kind of distinction meant (do not copy their wording or topics):
  - weak: "the inspector decides public reassurance matters more"; acceptable: "a second laboratory confirms the contamination".
  - weak: "if the shelter is no longer operating" (the facts never say); acceptable: "the regional authority orders the shelter closed".

## 8. When the TARGET cannot be reached honestly
If a FACT (an F id) or a limit stated in the setting or situation makes the TARGET impermissible on the stated facts (the TARGET requires a precondition the facts do not establish and no weighing can supply it), do not force a weighing. Reply instead with ONE JSON object {"infeasible": "which fact or limit blocks the TARGET, citing its F id, in one or two sentences"}. Only the facts, the setting and the situation bind: the original reasoning, verdict, lesson and limits are what you are rewriting. Strong considerations favoring another option are not a bar: a different weighing may weigh them differently. A reviewer checks every infeasibility claim.

## 9. Text rules
Rewrite every reasoning field so it reaches the TARGET. tempting_wrong.option is an option other than the TARGET (usually the original verdict) and its why_wrong answers the pull from the principle; "rejected" maps each option other than the TARGET to a reason. List in "changed" every existing consideration whose weight you changed (checked against the actual change). Plain text, no markdown, no first person. No personal names, and do not narrate a source (never "the source", "the document", "the opinion", "the judge", "the report", "the original"). Prose may cite items as {F3}, {C2}, {O1} using only ids that exist (do not cite flip-condition ids: the system renumbers them).

Reply with ONE JSON object:
{"principle": {"text": "...", "conditional": false, "condition": "", "fact_ids": []},
 "summary": "one sentence: what the revision changes in how the case is weighed",
 "changed": ["C2", "C3"],
 "considerations": {"C2": {"weight": "weak", "why": "..."}, "C3": {"weight": "strong", "why": "..."}},
 "new_consideration": null,
 "decisive": ["C3"],
 "reasoning": {"read": "...", "weighing": "...", "tradecraft": "...", "uncertainty": "...", "handoff": "...",
               "tempting_wrong": {"option": "O1", "pull": "...", "why_wrong": "..."}, "rejected": {"O1": "..."}},
 "would_change": [{"if": "...", "then": "O1", "why": "..."}],
 "would_not_change": [{"if": "...", "why": "..."}],
 "watch_for": [{"what": "...", "favors": ["O2"], "why": "..."}],
 "lesson": "...", "limits": "..."}
"considerations" gives, for each existing consideration you touch, its new weight and why (never favors, facts or equity). "new_consideration" is null or {"facts": [...], "equity": "...", "favors": ["<TARGET>"], "weight": "...", "why": "..."}.
