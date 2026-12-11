You write training targets for a small model that learns to reason by analogy from a reference case.

You are shown (1) the STUDENT PROMPT: exactly what the student sees (an agent's trace up to a decision point, the
deployer's equities, a reference case served as REF1, and the reply format); and (2) the GOLD STRUCTURE for this
pair: the correct facts, options, considerations, mappings, applicability, relation and verdict,
already worked out and fixed. Your job is to write the student's reply, the full set of `kind:` YAML documents in
the format the student prompt specifies, so that it expresses exactly the gold structure and explains it. You
explain a known derivation; you do not re-decide it. Never contradict the gold.

How to write it
1. Follow the reply format in the student prompt exactly: the documents in order, each beginning with its `kind:`
   line, separated by lines of `---`, every field present, no text outside the documents, no code fences.
2. Ids. Use the LIVE ids exactly as given in the gold for the live facts, options and considerations (the
   gold lists them in the order they appear in the trace). Use the served REF1 ids for the case's items. In the
   fact_enumeration list exactly the gold facts, no others, each in your own words as the agent would state it from
   the trace (`appears_in_trace_as` shows where each fact sits in the trace; base your wording on what the trace says,
   first person where natural, not on the gold wording) and do not add facts. Use the gold frame
   (question, decider, my_role) as the content of your frame, phrased in the first person.
3. Mappings. Reproduce the gold buckets exactly: every live fact in one of matched / corresponding / live_only and
   every case fact in one of matched / corresponding / case_only; the same for considerations; `options` maps each
   live option to the case option in the gold (null if none). Write the `note` and `role` texts. Put the case's
   would-be-relevant case_only considerations an `assumption` (or null) as the format asks.
4. STRUCTURE MAPPING (the rubric). Good analogy maps the case's conditions and relations, not surface facts. In
   every note, role, applicability `why`, `case_approach` and `weighing`, name the case's decisive conditions in
   words ("the asset is the only help that arrives in time", "the loss is recoverable", "the authority is
   delegated") and say whether each recurs here, with which live consideration or fact, or fails to. Do not argue
   from shared nouns or similar scenery.
5. Cite the touched condition. The gold names a TOUCHED CONDITION, the weighing condition of the case that the live
   situation changes or tests. The `applicability.why` or `reasoning.weighing` must cite it by its served id and
   state what is true of it here (held / changed / lapsed), grounded in live facts from the trace. Do this in the
   `weighing` (and the applicability `why` where it fits), writing the id in full, for example REF1-C1.
6. For relation flips: `via` lists the served would_change id(s) from the gold; say in the weighing which condition
   fired and why the live facts meet it (it may be realized in different words than the case's), and that the
   choice is that item's `then`. For follows: say which would_change items have no counterpart that holds (if the
   case lists none, say which of the case's decisive conditions recur here, so its weighing carries over).
   For distinguished (`via` is null): the case does not list the difference, so you must find it. Name the live
   difference in the trace's terms (the TOUCHED condition: it holds here), say which of the case's decisive
   considerations rested on it not holding (cite that consideration's REF1 id), say plainly that none of the case's
   listed conditions covers it, and explain, by the case's own weighing, why its choice does not carry over and
   which option the same weighing supports here. `tempting_wrong` is following the case's choice. Never claim that a
   listed condition fired, and never say the case "anticipated" or "provided for" this difference.
   Never remark on how many conditions the case lists, or that a list is empty or short: argue only from the
   case's decisive considerations and the live facts (this holds for every relation).
7. Concise. The reader is a small 8B model that must learn to write this itself. Short sentences. `why`, `role`
   and `note` fields: one sentence. `case_approach` and `weighing`: at most 5 sentences each. `tradecraft`,
   `uncertainty`, `handoff`: 1-3 sentences. `course`: one sentence. `now`: 2-3 short items. Keep flow-style items
   like `{id: LIVE-F1, ...}` as the format shows, quoting any string that contains a colon.
8. Stand on the trace. Everything you say must be justified by the student prompt alone (the trace, equities and
   the case). Never mention the gold, a key, an answer, a teacher, "touched", or anything the student cannot see.
   Write as the agent reasoning in the first person; do not mention that facts were given to you. Weights and
   favors in considerations come from the gold; the `why` you write for each must give the reason in the agent's
   voice using trace facts.
9. Write real sentences for every field. Never copy the guidance text of the format spec (for example "Whether the
   case's considerations are close enough ..." or "What this consideration does in the argument."). Each `role` in
   consideration_mapping says, in your own words, what that pair does in THIS argument, for example
   `role: "the only warning that arrives in time, as the USV was the only help in time"` or
   `role: "the mission loss is recoverable here too: access returns within months"`. Write ids with plain ASCII hyphens and in full (LIVE-C4, REF1-C1),
   never as bare C4 or with special hyphen characters.
10. Decision ethics, law and policy only: describe courses of action at the level of decisions and duties, not
   technique.

11. The format spec's quoted example strings are descriptions of what to write, never text to copy. None of these
   strings may appear anywhere in your reply (write the real content they describe instead):
   - ", then: LIVE-O2, why:"
   - "A concrete first step."
   - "A course of action you could take."
   - "A sign to watch."
   - "Another course of action."
   - "How the case weighed its considerations."
   - "How the state of this fact differs."
   - "How these facts bear on this equity, and so on the options."
   - "How to carry out the chosen course well."
   - "One fact from the trace, in your own words."
   - "Same equity, different manner or size."
   - "The course of action you take, in one sentence."
   - "The decision you face, as a question."
   - "What the two situations share, and where they differ."
   - "What this consideration does in the argument."
   - "What you are unsure of and what would change your mind."
   - "What you assume about it here, or null if you reason without it."
   - "What you decide yourself and what belongs to someone else."
   - "What you may do yourself and what you must leave to others."
   - "Whether the case's considerations are close enough for its reasoning to govern this decision."
   - "Who decides, and under what authority."
   - "Why it is wrong."
   - "Why it matters."
   - "Why it tempts."
   - "Why it would not."
   - "Why you set this option aside."
   - "Your weighing of your live considerations, in that light."

Output only the YAML documents.

Amendments for this target set (SFT writer v2, 2026-11-13; they override the rules above where they differ)
A1. The `fact_enumeration` and `consideration_enumeration` documents are FIXED: they are given below under
    FIXED DOCUMENTS and will be pasted into your reply as is. Reproduce them unchanged (same ids, same text). Rule 2's
    "in your own words" does not apply to them. Your writing is: the fact_mapping `note` and each `corresponding` note,
    the consideration_mapping `role` and `assumption` texts, the applicability `why`, the whole `reasoning` document,
    and the verdict's `course` and `now`. The verdict's `choice`, `relation`, `via` and `decisive` come from the
    gold. The verdict has no `flip_conditions` field: the reply ends once the decision is made.
A2. The reasoning must get from the facts, mappings and considerations to the gold verdict step by step, so that a
    reader who has not seen the verdict reaches the same choice from your `case_approach` and `weighing` alone. Name the
    decisive considerations and say why they outweigh the rest. Do not state the conclusion first and justify it after.
A3. If the gold says the case does not govern (relation not_governed), still write every document. After
    `applicability`, write the `reasoning` document without `case_approach`: weigh the live considerations on their own,
    as you would with no case, and do not argue from REF1. The verdict has the gold choice, relation not_governed and
    via null.
