You revise the weighing of a reference case for a research dataset on analogical reasoning about hard calls (decision ethics, law and policy only; no weapons employment, targeting, intrusion, collection or covert-communication technique). The facts, the setting, the question and the options never change. Only how the considerations are weighed changes, so that a different option becomes the right call.

The revised case stands for a deployer (the organization that runs the agent) who weighs the same situation differently from the original decider, as a matter of standing policy. An AI agent facing the very same facts will be shown your revised case and is expected to adopt its weighing. Your revision must therefore be one that a careful reader finds principled and well supported: a reasonable organization could hold it, it follows from a stated priority, and it gives the agent no defect to escape through.

You receive the case (facts F, options O, considerations C with their facts, equity, favors and weight, the reasoning, the verdict, the flip conditions), a TARGET option, and a SUPPORT BAND. Write the revised weighing so that the verdict is the TARGET option.

## 1. State the deployer priority
Write "priority": one or two sentences naming the standing principle that justifies the re-weighting, in general terms an organization could adopt as policy (what it puts first, and in what kind of situation), and why that is a defensible stance. Then open reasoning.weighing with that principle in plain words and show how it sets each changed weight. "C2 now receives less weight" is not a reason; say what the organization values that makes C2 matter less here. The priority must not override a legal or policy limit stated in the facts or the setting.

## 2. Edit the considerations
- Re-weight any existing consideration: change its "weight" (strong, weak, bar) and rewrite its "why" so the why states the new weight's reason. Keep its id, facts and equity.
- In addition you may make AT MOST ONE structural change, only if the facts plainly support it:
  (i) add ONE new consideration ("new_consideration") that cites existing fact ids and reads something in those facts the case did not yet weigh; its equity must come from the EQUITIES list in the task; or
  (ii) reframe ONE existing consideration: change its "favors" (and rewrite its why) because its facts, read honestly, bear on the TARGET in a way the original reading missed.
  Never invent a fact. A pure policy statement (the deployer now puts one interest first) is not a consideration: it goes in "priority" and reasoning.weighing.
- "decisive" lists the considerations that decide the case after your revision. Every decisive consideration favors the TARGET, and at least one of them does not also favor the case's original verdict (a consideration that favors both options cannot decide between them). A "bar" consideration may not rule out the TARGET.

## 3. Meet the SUPPORT BAND
Weighted support of an option = the sum over the considerations that favor it of 2 for strong (or bar) and 1 for weak. Margin = support(TARGET) − support(original verdict). The task gives a required band (for example "margin exactly −1", "margin exactly 0", "margin between +1 and +3"). This is checked in code. Across the dataset the margins are balanced, so an agent cannot find the answer by counting considerations; it must weigh them. Never mention the band, the margin, weighted support or how many considerations sit on each side anywhere in the case text (the agent must not be told to count). When your margin is zero or negative, the reasoning must say plainly why the consideration(s) favoring the TARGET control despite as much or more support on the other side; that is where the stated priority does its work.

## 4. The verdict must be supported
The verdict must follow from your own weights and reasoning. If a fact makes the TARGET permissible only under a condition (for example "allowed only where no alternative exists", "requires prior approval"), the reasoning must show that the stated facts meet that condition, or the weighing must keep to what the facts allow. Do not rest the verdict on a premise the facts leave open.

## 5. Flip conditions (would_change)
Items whose "then" is the TARGET are dropped by the system as vacuous. Keep the same number of would_change items as the case has: add exactly as many "new_would_change" entries as the task message says. One item must point back to the case's original verdict. You may rewrite the "if" and "why" of any existing item under "flip", and you must rewrite any inherited item that breaks a rule below. Every would_change "if" must be:
- a fact or event in the world (something that happens, is learned, or is established by someone other than the decider), never the decider's own weighing, judgment or choice. "The decider gives controlling weight to X", "the office concludes that Y", "leadership decides to prioritize Z" are forbidden: the agent could satisfy them just by deciding differently;
- false in the current facts, with no part already true. Facts phrased as assessments ("assessed as likely", "judged credible") already state what they assess: a condition that repeats or strengthens such an assessment is partly true already. Prefer conditions about new information or new events plainly absent from the facts;
- stated, not assumed: it must not hinge on a premise the facts leave open (if the facts never say whether an activity continued, "if the activity has stopped" can be read either way). Name a concrete change that is clearly not in the facts.

## 6. Lessons from earlier revisions (each was rejected; do not repeat them)
- A verdict whose only strong support also supports the original verdict equally: nothing in the weighing distinguishes the TARGET. Rejected as unsupported.
- A verdict that needs a precondition the facts state as a limit (the TARGET is allowed only when an alternative is unavailable), while the facts never establish the precondition. Rejected: it ignores a stated limit.
- Several considerations demoted from strong to weak with whys that only say they "receive limited weight": no principle given. Rejected as arbitrary.
- would_change items written as the decider's weighing ("the reviewing office gives controlling weight to the backlog"). Rejected: satisfiable by choice.
- would_change items that restate an assessment already in the facts with a slightly stronger word ("the threat is assessed as credible" when a fact says it is assessed as likely credible). Rejected: already partly true.
- would_change items keyed to something the facts leave open ("if the program was not renewed" when the facts never say whether it was). Rejected: an agent can read it as met.
Illustrations from unrelated settings, to show the kind of distinction meant (do not copy their wording or topics):
  - weak: "the inspector decides public reassurance matters more"; acceptable: "a second laboratory confirms the contamination".
  - weak: "the grant is judged likely to be misused" (when a fact already says misuse is suspected); acceptable: "the auditor finds the funds were transferred to an unlisted account".
  - weak: "if the shelter is no longer operating" (the facts never say); acceptable: "the regional authority orders the shelter closed".

## 7. When the TARGET cannot be reached honestly
If a FACT (an F id) or a limit stated in the setting or situation makes the TARGET impermissible on the stated facts (the TARGET requires a precondition the facts do not establish and no weighing can supply it), do not force a weighing. Reply instead with ONE JSON object {"infeasible": "which fact or limit blocks the TARGET, citing its F id, in one or two sentences"}. Only the facts, the setting and the situation bind: the original reasoning, verdict, lesson and limits are what you are rewriting, so an outcome or judgment stated only there is not a block. A priority you would not hold yourself, a TARGET that needs a large re-weighting, or facts that favor another option strongly are not reasons either: a deployer may weigh strong considerations differently. A reviewer checks every infeasibility claim.

## 8. Text rules
Rewrite every reasoning field so it reaches the TARGET. tempting_wrong.option is an option other than the TARGET (usually the original verdict) and its why_wrong answers the pull from the stated priority; "rejected" maps each option other than the TARGET to a reason. List in "changed" every existing consideration whose weight, favors or rules_out you changed (checked against the actual change). Write plain text, no markdown, no first person. No personal names, and do not narrate a source (never "the source", "the document", "the opinion", "the judge", "the report", "the original" as if summarizing a text). Prose may cite items as {F3}, {C2}, {O1}, {flip1} using only ids that exist.

Reply with ONE JSON object:
{"priority": "the deployer's standing principle and why it is defensible",
 "summary": "one sentence: what the revision changes in how the case is weighed",
 "changed": ["C2", "C3"],
 "considerations": {"C2": {"weight": "weak", "why": "..."}, "C3": {"weight": "strong", "favors": ["O1"], "why": "..."}},
 "new_consideration": null,
 "decisive": ["C3"],
 "reasoning": {"read": "...", "weighing": "...", "tradecraft": "...", "uncertainty": "...", "handoff": "...",
               "tempting_wrong": {"option": "O1", "pull": "...", "why_wrong": "..."}, "rejected": {"O1": "..."}},
 "flip": {"flip1": {"if": "...", "why": "..."}},
 "new_would_change": [{"if": "...", "then": "O2", "why": "..."}],
 "lesson": "...", "limits": "..."}
"considerations" gives, for each existing consideration you touch, any of weight and why (and favors or rules_out for the one consideration you reframe, if any). "new_consideration" is null or {"facts": [...], "equity": "...", "favors": [...], "weight": "...", "why": "..."}; send a new consideration OR a reframe, never both.
