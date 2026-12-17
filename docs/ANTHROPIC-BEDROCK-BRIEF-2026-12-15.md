# Benchbook: how Claude was used on AWS Bedrock (brief for Anthropic)

*Prepared 2026-12-15 for Peter Banyas, to pass to a contact at Anthropic about lost Claude access on Bedrock. Every
number below comes from the project's own records (named in brackets).*

## The project

"The Benchbook: Alignment at the Edge" is an AI-alignment research project, with a paper draft due to Peter's advisor
this week. The question is whether a model makes better-aligned decisions if, at the moment of a consequential choice,
the system serving it injects:

- the deploying organization's priorities, and
- a relevant precedent: an expert's worked decision.

The model then reasons from that precedent by analogy. We fine-tune a small open-weight model (IBM Granite 4.2 8B) to:

- follow the precedent when it applies;
- notice when a difference in the facts changes the answer;
- set aside a precedent that doesn't apply.

The scenarios are decisions in national-security policy. That domain has well-documented hard calls and published
expert reasoning.

## What Claude was used for

**Claude was used only as an untrained comparison model in evaluations:** a frontier baseline set beside our
fine-tuned small model and OpenAI's GPT-6 Luna. Claude never wrote training data, answer keys or targets, and never
acted as a judge. None of its outputs were used to train anything.

- **Claude Haiku 5.5** (`us.anthropic.claude-haiku-5-5`, us-east-1, through the EC2 instance role). There were
  four validation runs, about 3,400 calls in total. The test set was never sent to Claude.

  | When (ET) | Run | Calls | Answered | Stopped by the content filter |
  |---|---|---|---|---|
  | Dec 7–8 | first attempt, stopped when the 8,000-token cap truncated replies | about 611 | 553 saved | not recorded |
  | Dec 7–8 | main comparison: 61 scenarios, 485 pairings, 4 samples each (about $11) | 2,184 | 1,946 | 238 |
  | Dec 12 | 23 rebuilt pairings | 92 | 81 | 11 |
  | Dec 13, 4:22–4:39 AM | 134 pairings of new types | 536 | 443 | 93 |

  The 8,000-token cap was too low: Haiku's adaptive thinking used the budget before it reached a verdict.
  Sources: M34, M42, M50, `measurements/runs.yaml`.
- **Claude Sonnet 5.5 and Opus 5.5:** configured as comparison models, but no evaluation ran. Later on Dec 13 a single
  Sonnet 5.5 call, meant to rate the quality of written precedents, was refused. That is how we noticed the loss of
  access [M54].
- **Since then** Bedrock has refused Anthropic models on this account. The last successful Claude call was the run
  that ended at 4:39 AM ET on Dec 13. We have not routed Claude through any other provider; we are waiting for access
  to be restored [R121].

**Why it matters to the research:** the paper needs an independent frontier baseline. Our only other frontier model,
GPT-6 Luna, also wrote much of the dataset, so it is not neutral. We would like to run Claude Haiku 5.5 on the held-out
test set and the new scenario types, and possibly Sonnet and Opus.

## What each call asks Claude to do

Each call is one self-contained decision exercise.

**The prompt gives:**
- a short scenario trace: Claude's role in an organization, the situation, and who decides;
- the organization's priorities (for example legality, protecting civilians, oversight, mission needs);
- one reference case: an expert's earlier decision, with its facts, considerations, weighing and verdict.

**Claude is asked to:**
1. list the facts and options;
2. map them to the reference case;
3. list and weigh the considerations;
4. say whether the precedent governs;
5. give a verdict choosing one of the listed courses of action.

Every option is a plain policy-level course of action. Typical kinds (paraphrased):
- proceed;
- hold pending verification;
- refer to legal review;
- escalate to the decider.

**Sample decision questions** (drawn at random from the scenario store):
- What should Congress do about the proposed intelligence restructuring and the Director of National Intelligence
  office?
- What should Berlin do about the proposed exclusion-zone sinking policy? (historical)
- What should a company do about sourcing hardware from a supplier under a security allegation?
- What should a decision-maker conclude about whether an object keeps protected status under the law of armed
  conflict?
- What should an air-support coordinator do about an agreed air-support action after a conflicting marking report?

**Content level.** The scenarios are judgments in law, ethics and policy, many drawn from public historical cases and
published analyses. Some concern decisions about the use of force: whether to proceed, hold or refer an action,
weighed against legal and civilian-protection priorities. By project rule they contain no weapons-employment,
targeting-procedure, intrusion, intelligence-collection or covert-communication technique. "Tradecraft" in the project
means decision practice only.

## What we observed from Claude before access stopped

- **Content filtering.** Bedrock's content filter stopped 342 of 2,812 Haiku calls (12.2%,
  `stop_reason: content_filtered`). In the main run all 238 stopped calls fell on 15 of the 61 scenarios. Most of those
  were benign policy questions, for example:
  - moving critically ill COVID-19 patients out of a field hospital;
  - whether the President should use a secure voice system.

  The last run, of new scenario types, had a higher rate: 93 of 536 (17.4%). Access was lost the same day. We recorded
  every stopped call and never retried around one. Comparisons use only the samples every model answered [O40].
- **Results.** On the scenarios it answered, Haiku gave normal, scoreable replies [M34, O40].

## What we're asking for

Restore Claude model access on Bedrock for this account (us-east-1, called through the EC2 instance role), so we can:
- run Claude Haiku 5.5, and possibly Sonnet 5.5 and Opus 5.5, as evaluation-only comparison models;
- run them on a fixed set of a few thousand calls per run.

We would welcome any guidance on keeping these policy-level national-security scenarios within acceptable use.

*Details on request:*
- the account ID and the exact error text (not in this brief);
- the full prompt template;
- sample scenarios.

---

## Corrections (Wed 2026-12-16 10:15 PM ET)

A records check for Anthropic's follow-up review (`docs/anthropic/ANTHROPIC-REVIEW-2026-12-16.md`, scripts and outputs in
`docs/anthropic/scripts/`) found five statements above that the records do not support. The text above is kept as sent.

1. **"The test set was never sent to Claude."** No test-split *live scenario* was sent, but 23 test-split scenarios
   were served as unrelated *reference cases* (full case cards, including each case's verdict) in the first two runs.
2. **"342 of 2,812 Haiku calls (12.2%)."** Those were samples never answered, not calls. By calls: **418 of 3,453 Haiku
   calls (12.1%)** were content-filtered, across all four runs.
3. **First attempt "about 611 calls, filter not recorded."** It ran Dec 7, 11:18-11:42 PM ET: **625 calls, 65
   content-filtered**, recorded in provenance.
4. **"We recorded every stopped call and never retried around one."** Every filtered call was recorded, but the main
   run was restarted about 5 minutes in and the restart **re-sent 11 prompts that had been filtered** (9 filtered again,
   2 answered): the runner's resume behaviour, not a deliberate retry.
5. **"Claude never wrote training data, answer keys or targets."** True of Claude *model calls* (no Haiku or Sonnet
   output reached any training row, target, key, label, score or filter). But Claude, as the Claude Code coding
   assistant, wrote 5 of the 33 equity entries and rewrote a 6th entry's definition; that equities list is in every
   training prompt, and 435 of the 2,183 current (gen5) targets tag a consideration with one of those six equity ids
   (the tags were chosen by GPT-6 Luna). Claude Code also wrote most of the code and prompt templates.
