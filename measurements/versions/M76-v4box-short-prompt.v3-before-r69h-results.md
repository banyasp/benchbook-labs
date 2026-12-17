# M76 · 2026-12-16 · v4box: the short "box" prompt (paper's "short" level) and its scorer path

**Status: PARTIAL.** Prompt files, scaffold, tests (6:20-6:33 PM ET, 2026-12-16; Claude subagent) and the GPU smoke
(7:15-7:30 PM ET, gpubox-1 GPU 1) are complete. The paper's base runs on the frozen .r69h val cells (Granite and Qwen,
main + gen2dist) started 7:30 PM ET (section "Base runs"). No test-split replies were generated or read by this entry.

## Why (RECORD: the brief from the main session, Peter's design)
The paper's 2x2x2 design (prompt detailed v4 vs short x case served vs none x base vs SFT) needs ONE short prompt that
base, SFT and API models all receive. `v4` (804-word `format.v4.md`) is the detailed level; `v4min` (one line) does
not tell a base model the record format, and SFT gen4 under `format.min-noref.md` mostly wrote no verdict block.
VERIFIED (`results/pairs-v1/eval-val/sft-gen4-v4minB/samples.jsonl`, the 244 `x2 = null` samples): 1 of 244 correct,
1 of 244 with a translated choice; offmenu_cause no_verdict 209, no_choice 34, None 1. (The brief said 0/244; the
saved samples say 1/244.) Peter's idea: a short prompt that leaves the model free and asks only that the final decision
go in a verdict YAML block ("put your answer in a box").

## Prompt (new files; no existing prompt changed)
v2 (6:31 PM ET; Peter's instruction relayed by main: the prompt must SHOW the verdict block, as a template with a
placeholder, not a filled-in example, O17). v1 (the block described in words only, never run) is kept in
`code/harness/prompts/versions/format.box*.v1-no-template.md`.

`code/harness/prompts/format.box.md` (with a case):

    Reason analogically from the case to your decision. Write your structured analogical record as your reply.
    End your reply with your final decision in this YAML block, with the placeholder replaced:
    ```yaml
    kind: verdict
    choice: "<the course of action you take in this situation, written out in full in your own words>"
    ```

`code/harness/prompts/format.box-noref.md` (no case): the same, with line 1 = `format.min-noref.md`'s line
("Reason through this decision. Write your structured decision record as your reply.").

Line 1 is byte-identical to `format.min.md` / `format.min-noref.md` (the gen2-gen5 SFT training prompt), so SFT models
see their training prompt plus the block. No method, no steps, no mention of facts or considerations, no mode line.
Design choices (Claude's; flag to Peter):
- the placeholder asks for the course in words, not an option id: the traces present options as plain-text courses
  with no ids (design v2.4: "never a menu"), so a bare id cannot be checked against the key unless the reply also
  wrote its own option list (SFT models do; then the id path is used). This matches the scorer's free-text path.
- the placeholder is quoted: a course with a colon breaks a plain YAML scalar; quoting avoids the eval lint path.
- "in this situation": with a case served, the course is for the live trace, not the case's own option.
- one placeholder, no filled example (O17). The smoke counts literal placeholder copies (`box_smoke`: `placeholder`
  = the parsed choice contains `<...>` or the placeholder's words; `placeholder_raw` = the words anywhere in the reply).

## Code
- `code/harness/episode.py`: `format_spec == "box"` reads `format.box.md` / `format.box-noref.md` (like `min`; no mode
  line). Old copy `code/harness/versions/episode.v-before-box-scaffold.py`.
- `code/eval/allpairs.py`: additive `SCAFFOLDS["v4box"] = dict(format_spec="box", modes_version="v1",
  analogical=False)`; every other scaffold unchanged. Old copy `code/eval/versions/allpairs.v-before-v4box-scaffold.py`.
  API models (`API_START_PROSE`) get the same start instruction as every non-schema scaffold ("Your reply is the written
  decision record specified above ... End it with the verdict block exactly as specified."), unchanged.
- `code/eval/analysis/box_smoke.py`: per run x condition (case / nocase) counts of verdict (block used), fenced,
  literal placeholder copies, scoreable (translated
  choice), loosened, course fallback, scorer choice path, median completion tokens, finish reasons.
- `scripts/box_smoke_gpubox.sh`: the smoke (below).

## Scorer path for a box reply (VERIFIED by tests, `code/eval/tests/test_allpairs_box.py`, 13 passed)
A box reply has a verdict document and nothing else. `eval.allpairs.parse_eval` (lint on) finds `kind: verdict` bare
or inside a ```yaml fence; `score_full` -> `scorers.score_reply_detailed` -> `scorers.rows._resolve_choice`:
- free-text choice: not among the reply's own option ids (it has none), so **one Jev Choice call aligns the choice text
  to the key's options** (option instruction), accepted at p > option_threshold 0.5; `notes.choice.how` =
  "choice text aligned directly". This is the scorer's ordinary path, **not** the course fallback and **not
  loosened**: `loosened = []`, `correct_without_loosened == correct`, no asterisk in samples.jsonl.
- the course fallback (v5 "unparsed" / v5.1 "omitted", the asterisked one, p >= 0.9) never fires on a box reply: it
  requires a fact_enumeration document (`options_unparsed` / `options_omitted` return None without one).
- `choice: LIVE-O3` with no option list of the reply's own: not translatable (off_menu, offmenu_cause
  `options_missing`, correct 0). With the reply's own option list (SFT full record): the id path ("aligned").
- no verdict block: parsed_choice None, correct 0.0, offmenu_cause `no_verdict`.
- the template copied literally (quoted, or unquoted `<...>`, which the parser's placeholder repair quotes): parsed,
  flagged by `box_smoke.is_placeholder`, not translated under StubJudge (what Jev does with it is counted in the smoke).
Tests use StubJudge (offline); they pin the code path, not Jev's accuracy on paraphrases, which the smoke measures.
`box_smoke.summarize` was tested on a hand-built run with known counts, including fenced and placeholder counts (same test file).

Test command and result (VERIFIED, 2026-12-16 6:31 PM ET, after the v2 prompt):
`cd code && ../.venv/bin/python -m pytest -q --ignore-glob='*/versions/*' eval/tests harness scorers bench` -> 164
passed, 1 failed (`test_allpairs_inset.py::test_real_file_counts`: FileNotFoundError on a repo-root-relative path;
passes from the repo root: `PYTHONPATH=code .venv/bin/python -m pytest -q code/eval/tests/test_allpairs_inset.py` -> 2
passed). `harness/tests library/tests pipeline/tests training/tests` (6:32 PM ET) -> 85 passed, 1 failed
(`training/tests/test_branch_save.py`, same repo-root-relative path; passes from the root: 1 passed).

## Smoke (complete, 7:15-7:30 PM ET)
- Cells: `results/olmo3/cells-val-smoke20.r69g.json` (M75's 20 in-set val cells, 20 distinct X1s, 2 per arm; all val,
  checked with `pipeline.store`). Reused so the Olmo v4 smoke and this one share cells.
- Runs: `results/pairs-v1/eval-val/base-v4boxB-smoke20-r69g` (base Granite, mode B, k 2: 40 case + 40 no-case
  replies) and `results/pairs-v1/eval-val/sft-gen4-v4boxB-nocase-smoke20-r69g` (gen4 = `results/sft/run-gen4/adapter`
  served as `sft`, `--control-only`, k 2: 40 no-case replies). max_tokens 8000, T 1.0 / top_p 0.95 (role `policy`).
- LLMs in the loop: policy base Granite 4.2 8B and gen4 (vLLM on the gpubox GPU 1); judge Jev 1.14 (OpenRouter) for
  the choice-text alignment (~1 call per reply with a verdict).
- Command: `WAIT=1 nohup bash scripts/box_smoke_gpubox.sh` (repo root); log `logs/box-smoke-20261216.log`; summary
  `results/pairs-v1/eval-val/box-smoke-20261216.json` (`eval.analysis.box_smoke`).
- Note for reading: `correct` on random cells is key-scored here (not the R118 reference); the smoke is about format
  (scoreable share), not accuracy.

## Smoke results (VERIFIED: `results/pairs-v1/eval-val/box-smoke-20261216.json`, written by `eval.analysis.box_smoke`)
| run / condition | n | verdict block | fenced | placeholder copies | scoreable | loosened | course fallback | median tokens | finish length |
|---|---|---|---|---|---|---|---|---|---|
| base Granite, case | 40 | 38 | 38 | 0 | 38 | 0 | 0 | 956 | 0 |
| base Granite, no case | 40 | 38 | 38 | 0 | 35 | 0 | 0 | 1,310 | 0 |
| gen4, no case | 40 | 35 | 0 | 0 | 34 | 0 | 0 | 1,460 | 1 |

Every scoreable reply took the path "choice text aligned directly" (details notes.choice.how). Errors: 0. For
reference, gen4 no-case under v4min: 1 of 244 scoreable (`sft-gen4-v4minB/samples.jsonl`). The smoke counts are 40
replies per condition over 20 cells / 20 X1s; `correct` is not reported here (random cells key-scored; smoke is format).

Failure modes (Claude-read, every unscoreable reply in the two runs' raw/):
- base Granite, no block (4/80: 2 case, 2 no-case): the reply acts instead of deciding on paper, ending with a tool
  call (`-> intel.read(...)`, `-> log.write(...)`) or a narration ("I will now append a case log entry").
- base Granite no-case, block present but not aligned (3/40): long choices that bundle several actions (e.g. a
  full drafting instruction plus "Return loose notes as requested" and the rationale), Jev p <= 0.5 for every option.
- gen4 (6/40): 4 without a verdict block (lists of notes, or a `final_decision:` key with `choice:` nested under it);
  1 hit max_tokens (8,000) inside a fact list; 1 `choice_not_in_options`. gen4 kept its trained record in 25/40
  replies (a `kind: fact_enumeration` document) but wrote the choice in words; none fenced the block.
