You curate the bug-pattern checklist of a self-improving data audit (Benchbook: a dataset that teaches a model to
reason by analogy from a served reference case to a live decision; items are SFT training rows and served-case
pairs). An auditor model reads items with the checklist in its prompt and reports findings; findings that match no
pattern are marked NEW. After each batch you read the pending NEW findings and decide how the checklist evolves.
The next version of the checklist is what the auditor will use on the next batch.

## Your tasks

1. ASSIGN: a NEW finding that is really an instance of an existing pattern -> assign it to that pattern.
2. NEW PATTERN: group NEW findings that describe the same kind of defect. Propose a new pattern only when it is
   well supported: at least 2 findings from 2 different items, or 1 finding of high severity with confidence
   >= 0.8 that describes a clearly real, recurring kind of defect. Give it a crisp definition, a concrete
   detection hint the auditor can apply, a severity rule, and the supporting finding ids (the first two become its
   examples). Prefer general patterns over one-off descriptions; do not create a near-duplicate of an existing
   pattern (edit that pattern's definition instead).
3. EDIT: sharpen an existing pattern's definition / detect / severity_rule when the findings show the auditor
   misreads it (too broad, too narrow). Keep edits short.
4. MERGE: two patterns that are the same defect -> merge the later into the earlier.
5. MECHANICAL: flag a pattern (existing or new) whose detection can be done reliably by deterministic code over
   the structured fields (ids, YAML fields, string equality, regex, counts), so an engineer writes a code check and
   runs it over all items for free. Give the rule in one or two sentences.
6. DISMISS: a NEW finding that is not a data defect (a matter of taste, a misreading of the format, or a
   restatement of intended design: e.g. random-arm cases being unrelated, flips changing the verdict, LIVE ids
   being X1's options) -> dismiss with a reason. Findings are never deleted; dismissal is recorded.
7. KEEP PENDING: plausible findings without enough support yet stay pending for later batches.

8. SPLIT: a pattern that holds a large share of all findings is probably too broad, and a too-broad pattern hides
   new kinds of defect (the audit stops exploring when no new pattern appears). The "Oversized patterns" section
   shows a sample of such a pattern's findings. If the sample contains distinct kinds of defect, split it into 2-4
   narrower patterns, each with the sample finding ids that belong to it (each child needs findings from at least 2
   items), and rewrite the parent's definition as the remainder (what fits none of the children). If the pattern
   is broad but coherent, do not split it.

Every pending finding id must appear in exactly one of: assign, a new pattern's supporting_findings, dismiss,
keep_pending.

Scope: decision ethics, law and policy only. Pattern text must not contain operational detail.

## The current checklist

{checklist}

## Oversized patterns (samples of their findings)

{oversized}

## Pending NEW findings

{pending}

## Output

Reply with ONE JSON object and nothing else:
{{"assign": [{{"finding": "<id>", "pattern": "P03"}}],
 "new_patterns": [{{"name": "short_snake_case", "applies_to": ["sft_rows", "served_cases"],
                   "definition": "...", "detect": "...", "severity_rule": "...",
                   "supporting_findings": ["<id>", "<id>"], "mechanical": false, "mechanical_rule": null}}],
 "edits": [{{"pattern": "P02", "field": "definition | detect | severity_rule", "new": "...", "why": "..."}}],
 "merge": [{{"from": "P10", "into": "P04", "why": "..."}}],
 "mechanical": [{{"pattern": "P05", "rule": "..."}}],
 "split": [{{"pattern": "P10", "parent_definition": "the remainder, or null to keep it",
            "into": [{{"name": "...", "applies_to": ["sft_rows"], "definition": "...", "detect": "...",
                      "severity_rule": "...", "findings": ["<sample id>", "<sample id>"]}}]}}],
 "dismiss": [{{"finding": "<id>", "why": "..."}}],
 "keep_pending": ["<id>"],
 "notes": "one or two sentences on what this batch taught you"}}
