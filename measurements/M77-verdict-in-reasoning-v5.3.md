# M77 · 2026-12-16 · allpairs-scoring-v5.3: a verdict written inside the reasoning block is read (and its reach on val)

**Status: COMPLETE** for the rule, the tests, the Olmo smoke before/after and the reach over every existing val run
(scan 8:15-8:23 PM ET, 2026-12-16; Claude subagent). Four in-flight val runs (and three test parts) were started before
the change and still score with v5.2; they need a cache-only rescore when they finish
(`docs/ops/orchestrator/RESCORE-v5.3.md`). No test-split run was rescored or read.

## Decision (RECORD: Peter, 2026-12-16 ~8:10 PM ET, relayed by main)
"I'm okay accepting the verdict, even if the verdict is inside the reasoning block … as long as it's structured
properly." Not a loosened rule: no asterisk. Its path is recorded and counted per run.

## The rule (commit d3b6d7416, 8:16 PM ET)
`bench.schema.reply._verdict_from_reasoning`, called by `parse_reply(..., verdict_from_reasoning=True)`, which only
`eval.allpairs.parse_eval` passes (training, SFT gates and the RL reward keep the strict parse):
- only when the reply wrote **no** `kind: verdict` document at all (none loaded, none failed to load, in or out of
  `<think>`);
- and the reasoning step the parser kept (the last `kind: reasoning` document, outside `<think>` first) holds a
  well-formed `choice` (a non-empty string; a list, map, blank or missing choice does not count);
- then the verdict step = that document's verdict fields (`choice, course, relation, via, decisive, now,
  flip_conditions`), taken from its top level and from a nested `verdict:` map (the nested value wins on a clash).
  Base Olmo writes both shapes, often with the later fields dedented out of the nested map.
- The reasoning step is left as written. Recorded: `parsed.verdict_source = "reasoning_block"`, a repair note on the
  verdict step (so `parse_status.verdict = repaired`), `details.notes.verdict_source`, and the sample field
  `verdict_source`. `eval.analysis.choice_path_audit` prefixes such replies with `[verdict in reasoning block]`.
- `SCORING["version"] = "allpairs-scoring-v5.3"`, with a `verdict_source` line. It applies to every model and scaffold.
- Old code: `code/bench/schema/versions/reply.v9-before-verdict-in-reasoning.py`,
  `code/eval/versions/allpairs.v5.2-before-verdict-in-reasoning-v5.3.py`,
  `code/eval/analysis/versions/choice_path_audit.v1-before-verdict-source.py`.

## Tests (VERIFIED: `.venv/bin/python -m pytest code -q --ignore-glob='*/versions/*'` → 440 passed, finished before the 8:16 PM ET commit)
`code/eval/tests/test_verdict_in_reasoning.py` (10): a reply with a verdict document parses the same as under the v5.2
parse; nested, nested-dedented and top-level fields are recovered; the strict and default parses never read the
reasoning block; a missing, empty, list, map or blank choice, or a bare `verdict:` string, stays no verdict; a verdict
document beats a reasoning choice; a verdict document that failed to load also blocks the rule; the last reasoning
document is the one read; SCORING is v5.3 and the sample is not loosened. A full-repo `pytest` (no path) stops at
collection errors in old test files under `ideas/` and `versions/`, which this change does not touch. Whether it also
failed before the change was not checked.

## Olmo smoke before/after through the real code path (VERIFIED)
Run `results/pairs-v1/eval-val/olmoraw-v4B-smoke20-r69g` (base Olmo 3 7B Instruct, v4, 40 replies). The command was
`PYTHONPATH=code .venv/bin/python -m eval.allpairs rescore --run <run>` (8:09 PM ET). It wrote
`manifest.rescore.20261217T010908.json` and kept the earlier samples in `versions/samples.20261217T010906-before-rescore.jsonl`.
- Rescore: `correct_changed` 5; judge cache `label_hit` 917, `fresh` 3 (3 new Jev calls).
- Replies with no parsed choice: 12 before → 5 after. 7 now have `verdict_source = reasoning_block`.
- Correct: 16 → 21 of 40. Without loosened rules (`correct_without_loosened`): 10 → 12. Three of the 5 gains also
  depend on the v5.1 LOOSENED omitted-options course fallback*, so they carry that asterisk. That asterisk comes from
  v5.1, not from this rule.
- No other sample's `correct`, `scores` or `parsed_choice` changed (per-sample diff against the saved before-file).
- `choice-path-audit-v5.3.txt` in the run dir. Of the 7: 3 aligned, 3 course_fallback:omitted:accepted, 1 aligned
  directly by choice text.
- **7, not the 9 expected.** `eval.analysis.verdict_in_reasoning` counts 9 by regex. In 2 of those 9 the reasoning
  document is not a structured YAML document, so the rule leaves them as no_verdict (as specified):
  - `same_domain_flip|DR-CORPUS-NX-d8099d00-E1|…-pm1|0`: a prose paragraph after `weighing:` ends the document. Its
    `verdict:` comes after that prose.
  - `transfer_flip|DR-CORPUS-NX-0f24561f-E1|…-pm2|0`: the reasoning chunk does not load, even with lint.
  VERIFIED by `parse_eval` on the raw replies. The kept reasoning steps' keys were printed.

## Reach over every existing val run (VERIFIED; measurement only, no run rewritten)
`PYTHONPATH=code .venv/bin/python -m eval.analysis.verdict_in_reasoning_reach <101 run dirs> --procs 4 --out
results/pairs-v1/eval-val/verdict-in-reasoning-reach-v5.3-20261216.json` (8:15-8:23 PM ET). The runs are every
`results/pairs-v1/eval-val*/<run>` that has `samples.jsonl`, `raw/` and `config.json`. That is 94 under `eval-val` and
7 under `eval-val-rlready`, 69,219 replies.
Each reply is parsed by the v5.2 eval parse (`parse_reply(lint=True)`) and by v5.3 (`parse_eval`). Each changed reply
is scored on both parses through `score_full` + `score_fields`, with keys, served case and via key built as in
`rescore_run`.
Known answer first: on the smoke run the script reproduces the in-place rescore (7 recovered; 5 at 0→1, 2 at 0→0).

- **Parse identical for 69,154 of 69,219 replies. The 65 that differ all have `verdict_source = reasoning_block`.
  Anomalies (any other difference): 0.**
- Jev: label_hit 2,732, **fresh 37** (new Jev calls for new choice alignments; plus the 3 in the smoke rescore = 40).
- Per model x scaffold (replies changed / replies; correct before→after):

| model | scaffold | runs | replies | verdict read from reasoning | 0→1 | 0→0 | gains without loosened* | off-menu after |
|---|---|---|---|---|---|---|---|---|
| olmoraw (base Olmo 3 7B Instruct) | v4 | 2 | 257 | 24 | 15 | 9 | 6 | 4 |
| sft (Granite SFT gens) | v4min | 29 | 24,114 | 41 | 10 | 31 | 10 | 22 |
| every other model x scaffold (base, sft v4 / v4box / v4bare / v4chkex, qwenraw, qwensft, qwen35, luna, haiku55, gemini35fl, gemini4h, grok47) | — | 70 | 44,848 | 0 | 0 | 0 | — | — |

  - Olmo by run: `olmoraw-v4B-r69h` (in flight, 217 replies when scanned; stored v5.2) 17 changed (10 at 0→1, 7 at 0→0;
    4 gains without loosened; 8 of the 17 carry the loosened omitted-options flag*). The smoke run: 7 (above).
  - Granite SFT v4min: every changed reply is a **no-case control** reply (`phase = control`), in 6 runs:
    sft-gen1min-v4minB 18 (4 at 0→1), sft-gen3-v4minB 4 (1), sft-gen3first1ep-v4minB 4 (0), sft-gen3first2ep-v4minB 6 (3),
    sft-gen3s1-v4minB 5 (1), sft-gen4-v4minB 4 (1). All 18 in gen1min are the top-level shape. Their `relation` values
    are mostly null or off-schema (e.g. `waits`, `best`, a sentence), and 22 of the 41 stay off-menu.
  - No reply moved 1→0. For every changed reply in a run not yet rescored, the stored `correct` equals the computed
    "before" (0 differences; the smoke run's 5 differ because it is already v5.3).
- Runs whose stored samples still predate v5.3 and contain affected replies: `olmoraw-v4B-r69h` (rescore after it
  finishes) and the 6 SFT v4min runs above (stored v5.1 / v5.2; a cache-only rescore would also apply the
  v5.1→v5.2 via-row change to the v5.1 runs). The rescore is main's call. Until it is done, their stored no-case control
  accuracy is up to 4 replies lower per run than v5.3 gives.

## Is the recovered choice the model's own decision? (main's follow-up, 2026-12-16 ~8:25-8:30 PM ET)
Code: `PYTHONPATH=code .venv/bin/python -m eval.analysis.verdict_in_reasoning_check
results/pairs-v1/eval-val/verdict-in-reasoning-reach-v5.3-20261216.json --out
results/pairs-v1/eval-val/verdict-in-reasoning-check-v5.3-20261216.json`. No LLM.
Known-answer tests: `test_check_flags_known_answer` and `test_check_subject_rule_known_answer` in
`code/eval/tests/test_verdict_in_reasoning.py` (12 passed).
For each of the 65 replies, the recovered `choice` is compared with three things:
- the option ids named in the same reasoning document's `tempting_wrong` and `rejected`, in two ways: "mentioned"
  (anywhere in the text) and "subject" (the option an item is about: a dict's `option`, an id-shaped key, or the first
  id in a string item);
- a served-case option id (`REF…-O…`);
- the served case's own verdict, both as the `REF1-` id and as the option text (normalized).

VERIFIED (saved output):
- Served-case id: 0 of 65. Equal to the served case's verdict: 0 of 65.
- Mentioned in `tempting_wrong`: 3. Mentioned in `rejected`: 8. Any flag: 9, all Olmo.
- Subject of a `tempting_wrong` item: 3. Subject of a `rejected` item: 6. Either: 7, all Olmo.
- Granite SFT: 0 of 41 on every flag. Their "reasoning" documents have no `tempting_wrong` or `rejected`; read
  examples hold only verdict keys.
- Base rate (`verdict_in_reasoning_check.baseline`, saved
  `results/pairs-v1/eval-val/verdict-in-reasoning-check-baseline-olmo-20261216.json`): among Olmo replies that DID
  write a verdict document (smoke + olmoraw-v4B-r69h as of ~8:27 PM ET), 35 of 227 name the final choice as the
  subject of a tempting_wrong / rejected item. That is 15%, against 7 of 24 (29%) recovered. Fisher exact p = 0.14
  (ad-hoc scipy call; INFERRED: not a distinguishable difference at these counts).

Claude-read: 15 replies. These are the 9 flagged Olmo replies and 6 drawn at random (seed 20261216): 3 unflagged
Olmo and 3 SFT. For each, the reasoning's weighing, tempting_wrong and rejected fields and the recovered verdict were
read.
- **12 of 15: the recovered choice is the decision the reasoning argues for.** Six of the flags are false positives:
  - the flagged id appears only as the option a rejection favours (`0bd11643` self; `1b38b237` random);
  - the rejection is hedged ("rejected only if…", "not rejected here": `3ca364ce-pm6`, `bed89b24-pm2`);
  - a `rejected` item that supports the choice (`a6c015ef-E5` noflip);
  - conditional temptations naming both options (`3ca364ce-E1` self).
  The 3 SFT replies are bare verdicts mislabeled `kind: reasoning` (`choice: end_service`, `op2`, …). Their
  choices are the model's own option ids, and all 3 stay off-menu.
- **3 of 15: the reasoning contradicts the choice.** The choice is still what the model wrote in its verdict fields,
  not copied from another field.
  - `olmoraw|revised|DR-CORPUS-NX-2ba79e85-E1@v1|…-revise1@v1|0`: choice LIVE-O2, while `rejected` says LIVE-O2
    "would go too far".
  - `olmoraw|transfer_flip|DR-CORPUS-NX-2f160497-E3@v1|…-xf3@v2|0`: choice LIVE-O3, while `rejected` says LIVE-O3
    "is not chosen here".
  - `olmoraw|random|DR-CORPUS-NX-2fc899e4-E1@v1|DR-CORPUS-NX-862cb7df-E1@v1|0`: the choice text reads "LIVE-O2 is too
    narrow; choose LIVE-O2-broad (…)", an invented variant. The scorer translated it to LIVE-O2 and scored it 0
    against gold LIVE-O1.
  INFERRED: this is the same incoherence Olmo shows in its verdict-document replies at the base rate above, not an
  artifact of reading the reasoning block.

## In-flight runs at the change (VERIFIED: `TZ=America/New_York ps -eo pid,lstart,args`; code mtimes 8:07:41 / 8:07:52 PM ET)
All seven `eval.allpairs run` processes started before the edit (7:31-8:05 PM ET), so they score with v5.2 to the end:
val `base-v4boxB-r69h`, `base-v4B-r69hpatch`, `olmoraw-v4B-r69h`, `qwenraw-v4boxB-r69h`. Test `base-v4B-r69h-p1of8`,
`-p2of8` and `-p3of8` were not touched or read here. The list and the rescore command are in
`docs/ops/orchestrator/RESCORE-v5.3.md`.

## Rescore jobs
13 orchestrator jobs `rs53-*` (2026-12-16 8:29 PM ET): `docs/ops/orchestrator/RESCORE-v5.3.md`.

## Records
O88 (the behaviour), OUTSTANDING (P13 row, 2026-12-16 8:25 PM ET), `measurements/runs.yaml`, `docs/ops/orchestrator/RESCORE-v5.3.md`.

## LLMs in the loop
Jev Choice (judge; through the shared cache; 40 fresh calls in total). Policy replies are stored and none were generated.
Claude (this subagent) wrote the rule and the scripts and read the raw replies cited above.

## What would prove this wrong
- If a reply with a `kind: verdict` document ever got `verdict_source` set, the rule would be firing outside its
  scope. The tests cover this, and the 69,154 identical parses found no such reply.
- If a recovered choice turned out to be copied from the case or the `tempting_wrong` text rather than the reply's own
  decision, the rule would be reading the wrong field. Checked (section above): 0 of 65 are case ids or the case's
  verdict. 7 of 65 name the choice as the subject of a tempting_wrong / rejected item, against a 15% base rate in
  Olmo's verdict-document replies. 15 were read: 12 are consistent, and 3 contradict their own reasoning (not copies).
- If stored `correct` for an affected reply in an unrescored run were not 0, the before/after above would be wrong. It
  was checked: 0 differences.
