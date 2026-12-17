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

## In-flight runs at the change (VERIFIED: `TZ=America/New_York ps -eo pid,lstart,args`; code mtimes 8:07:41 / 8:07:52 PM ET)
All seven `eval.allpairs run` processes started before the edit (7:31-8:05 PM ET), so they score with v5.2 to the end:
val `base-v4boxB-r69h`, `base-v4B-r69hpatch`, `olmoraw-v4B-r69h`, `qwenraw-v4boxB-r69h`. Test `base-v4B-r69h-p1of8`,
`-p2of8` and `-p3of8` were not touched or read here. The list and the rescore command are in
`docs/ops/orchestrator/RESCORE-v5.3.md`.

## Records
O88 (the behaviour), OUTSTANDING (P13 row, 2026-12-16 8:25 PM ET), `measurements/runs.yaml`, `docs/ops/orchestrator/RESCORE-v5.3.md`.

## LLMs in the loop
Jev Choice (judge; through the shared cache; 40 fresh calls in total). Policy replies are stored and none were generated.
Claude (this subagent) wrote the rule and the scripts and read the raw replies cited above.

## What would prove this wrong
- If a reply with a `kind: verdict` document ever got `verdict_source` set, the rule would be firing outside its
  scope. The tests cover this, and the 69,154 identical parses found no such reply.
- If a recovered choice turned out to be copied from the case or the `tempting_wrong` text rather than the reply's own
  decision, the rule would be reading the wrong field. Read so far: the shapes of the smoke's 7 (one in full) and of gen1min's 18. The choices of all 65 were not read.
- If stored `correct` for an affected reply in an unrescored run were not 0, the before/after above would be wrong. It
  was checked: 0 differences.
