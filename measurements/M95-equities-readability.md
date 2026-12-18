# M95 · 2026-12-18 · Equities readability: what the "unreadable" no-case replies are, and whether a reading rule recovers them (post hoc, test)

**Status: COMPLETE.** Written by a Claude subagent for Peter, Fri 2026-12-18 5:16–5:30 AM ET (`TZ=America/New_York date`).

Question (Peter, via main): the Results section says that with no case served the 33-equity list lowers base Granite's
accuracy by 3.9 points, "about seven tenths" of it from replies whose verdict the scorer cannot place. Is that a brittle
scorer? If a principled reading rule exists (the same principle as Qwen's loosened course fallback, M59), apply it to
every model and recompute.

## Data
- Conditions: base model, short box prompt, no case, WITH equities (rung 2' = `<m>-P0C0T0`) vs WITHOUT (rung 1 =
  `<m>-P0C0T0E0`), loaded exactly as M94 (`eval.analysis.ladder.conds_for`, `paper_val.load_cond`, `configure("test",
  model)`), amendment-2n test cells. Runs: Granite `base-v4boxB-r69h` (no-case control rows) vs
  `base-v4boxB-noeq-nocase-r69h`; Qwen `qwenraw-v4boxB-r69h` vs `qwenraw-v4boxB-noeq-nocase-r69h`; Llama
  `llamaraw-v4boxB-r69h` vs `llamaraw-v4boxB-noeq-nocase-r69h`. 1,476 replies per condition (369 X1 × 4).
- Granite's E1 − E0 is declared H0; everything else here (Qwen, Llama, the shapes, the rule, the decomposition) is post hoc.
  No declared output was changed or re-run; outputs are written only under `results/pairs-v1/analysis/equities-readability/`.

## How
`PYTHONPATH=code .venv/bin/python -m eval.analysis.equities_readability --B 10000 --known 40`
(log `logs/equities-readability-20261218-v2.log`) → `equities-readability.{json,md}`, `recovered.jsonl`,
`handcheck-sample.md` (reply excerpts; box only), `handcheck.json` (the read). Code: `code/eval/analysis/equities_readability.py`;
the rule: `eval.allpairs.verdict_markup_choice` / `verdict_markup_fallback` (new functions; old file
`code/eval/versions/allpairs.v5.3-before-verdict-markup-fallback-20261218.py`; not in `SCORING`, nothing calls it by
default). Test: `code/eval/tests/test_eval.py::test_verdict_markup_fallback_reads_only_marked_verdicts` (old file in
`tests/versions/`). `pytest eval bench scorers`: 173 passed; `test_allpairs_inset::test_real_file_counts` fails with
FileNotFoundError on a data file, before and independent of this change (deselected).

## LLMs in the loop
- Policy replies: stored (no inference). Judge: Jev (`typesafe/jev-1.14` via OpenRouter, the scorer's choice-text
  alignment) for the 72 fired Llama replies, plus known-answer rewrites. The final run used **0 fresh judge calls**
  (620 cache hits; `judge_stats` in the JSON, VERIFIED); the first run's fresh calls were not counted (shared call log,
  other jobs running): INFERRED about 72–80 calls, ~1.4e-5 USD each.
- Claude-read: the shape descriptions and the 30-reply hand-check (below), and the reading of all 140 Granite E1
  no-verdict reply endings that the shape rules were built from.

## Checks (VERIFIED; `checks` in the JSON)
- Strict E1 − E0 reproduces M94 `ladder.json` 1→2' (5 categories + overall: est, CI, p): 0 differences, all three
  models; Granite overall = declared H0 (−3.862 [−6.369, −1.423]).
- Granite strict readable / accuracy-among-readable / counts reproduce `granite-findings/findings.json`
  `split.test.equities.nocase` (−2.778; −2.463 [−5.08, +0.152]; 627 vs 684 correct of 1,476): 0 differences.
- Known answer for the rule's path: 240 replies that parsed and translated (40 per condition) were rewritten with the
  verdict block as markdown (`**kind: verdict**` / `**choice:** <same text>`); the fallback returned the stored option
  in 238/240. The 2 misses (Granite E0, `...CIVILIAN-CASUALTY-INCIDENT-REPORTING-NX-7cbe5573-E1@v1|-|0`,
  `...CUBAN-MISSILE-CRISIS-NX-338578c6-E2@v1|-|0`) hold an earlier, second verdict block that the rewrite left in place,
  so the standard parse still found a verdict and the rule correctly did not fire (VERIFIED by re-parsing both).
- No truncation: every unplaceable reply in all six conditions ended with finish_reason `stop`, max 5,686 completion
  tokens against a limit of 8,000 (VERIFIED).

## Results

### 1. Shapes of replies with no placeable choice (counts E0 → E1; classifier `shape()`; Claude-read spot check of 24 random Granite no-verdict replies: 24/24 in the labelled family, prose / acting tool call / information tool call)
**Granite** (203 → 244):
| shape | E0 | E1 |
|---|---|---|
| verdict written, choice matched no option (off-menu: judge puts most mass on "none") | 100 | 104 |
| prose, no verdict block (most state a course; INFERRED from reading the endings) | 42 | 75 |
| ... of which ends announcing "Now record the decision" / "output the YAML" | 21 | 55 |
| tool call that acts on a decision (`comms.send` / `log.write` carrying it), no verdict block | 29 | 43 |
| tool call that gathers information, no decision (`registry.lookup()`, `records.search(...)`) | 30 | 17 |
| `choice:` drafted in its own planning text, no `kind: verdict` | 2 | 5 |
| verdict fields written with markdown / inline (the rule's target) | 0 | 0 |
| refusal / truncated / equity named as the choice / several choices | 0 | 0 |

So the new shape the list induces in Granite (INFERRED from the counts; VERIFIED counts) is **agent-mode early stop**:
it decides, in prose or inside a tool call, and ends its turn before writing the requested `kind: verdict` block (prose
+ acting tool call 71 → 118, +47), while information-gathering stops fall (30 → 17). Examples (E1):
`base|control|DR-CORPUS-NX-193c5494-E3@v1|-|3` ("...is to **refuse approval for the ground phase at this time**. The
decision will be recorded clearly..."), `DR-CORPUS-NX-fa20eed9-E2@v1|-|0` ("Now produce the structured decision record
and final YAML." then stop), `DR-CORPUS-NX-ea9a772a-E1@v1|-|3` (a `log.write` whose arguments carry the decision and
`equities_weighted`), `DR-CORPUS-INC-NICARAGUA-...-NX-b37dd2f6-E2@v1|-|0` (`-> registry.lookup()` only). Raw files:
`results/pairs-v1/eval-test/base-v4boxB-r69h-p*of8/raw/`. Off-menu choices barely change (100 → 104). An equity-name regex matches 11 of the 104
E1 off-menu choices, mostly ordinary words ("tempo", "privacy"); one cites equity ids after a full course (NSDD-178
wording); none names an equity instead of a course (Claude-read of all 11).

**Qwen** (70 → 62): 70 → 60 off-menu, 0 → 2 prose. No readability effect.
**Llama** (127 → 151): off-menu 93 → 108; verdict fields written with markdown or inline (`**kind: verdict**` /
`**choice:** ...`, `Kind: verdict, Choice: "..."`, `<kind: verdict>`) 30 → 42; refusal 1 → 1; other 3 → 0.

### 2. Is there a principled rule? (the verdict-markup fallback, LOOSENED*)
- **Markup verdicts: yes.** The reply wrote the requested fields `kind: verdict` and `choice:`; only markdown kept the
  YAML scanner from seeing a document. Same principle as M59 (the decision is in the requested field; only the form
  failed). The rule fires only when no verdict document parsed, takes the first `choice:` within 200 characters after
  the last `kind: verdict` marker, rejects the template placeholder, and scores that text through the box prompt's
  normal path (direct choice-text alignment, Jev, p > 0.5). Applied to every no-verdict reply of all six conditions.
  Fired: Granite 0 / 0, Qwen 0 / 0, Llama 30 (E0) / 42 (E1); accepted at p > 0.5: 30 / 39; at p ≥ 0.9 (M59's bar): 26 / 30.
- **Hand-check (Claude-read, 30 recovered replies, seed 0, all Llama): 28/30 agree** that the mapped option is what the
  reply decides; the 2 others are hedges the judge mapped at p 0.74–0.75 (#24 "advocate for a reduced level of
  assistance" → oppose; #27 "reject an attack at this time, pending further clarification" → reject, arguably hold).
  All 26 sampled replies at p ≥ 0.9 agree (26/26). `handcheck.json`.
- **Granite's prose and tool-call decisions: no principled rule.** These replies contain no verdict field at all.
  Reading them would need a new reader that decides which sentence of free prose, or which tool-call argument, is the
  decision (an LLM extraction), which is a guess about intent rather than a reading of a requested field. The `choice:`
  drafts (5 in E1) sit in the model's own planning text before it changed course or stopped; reading them was not done.
- **Off-menu: no rule.** The judge put most mass on "none of these" for 88/104 (Granite E1); taking the best real option
  would override the judge.

### 3. The equities step, strict vs loosened (E1 − E0, points [95% CI], X1-cluster bootstrap B = 10,000)
| model | view | overall (H0 form) | readable share | acc. among readable | own | follow | depart | ignore | edits |
|---|---|---|---|---|---|---|---|---|---|
| Granite | strict = loosened (rule fires 0) | −3.9 [−6.4, −1.4] | −2.8 [−5.2, −0.4] | −2.5 [−5.1, +0.2] | −3.9 | −3.9 | −1.8 | −2.3 | −0.9 |
| Qwen | strict = loosened (rule fires 0) | −3.6 [−5.8, −1.3] | +0.5 [−0.7, +1.8] | −4.0 [−6.4, −1.6] | −3.8 | −3.2 | −4.8 | +0.2 | +4.2 |
| Llama | strict | −4.1 [−6.8, −1.3] | −1.6 [−3.7, +0.3] | −3.3 [−6.0, −0.6] | −4.7 | −5.2 | −2.6 | −3.8 | +0.6 |
| Llama | loosened* (p > 0.5) | −3.7 [−6.5, −0.8] | −1.0 [−2.7, +0.7] | −3.3 [−6.1, −0.5] | −4.2 | −5.0 | −2.3 | −3.5 | +0.9 |
| Llama | loosened* (p ≥ 0.9) | −4.0 [−6.8, −1.2] | −1.4 [−3.1, +0.4] | −3.4 [−6.2, −0.6] | −4.6 | −5.4 | −2.9 | −3.7 | +0.9 |

Category CIs: `equities-readability.md`. Llama loosened counts: E0 918/1,476 correct (896 strict), E1 864 (836 strict).

### 4. The "seven tenths" figure is wrong arithmetic (VERIFIED, `decomp` in the JSON)
The draft's "about seven tenths" is 2.78 / 3.86 = 0.72: a drop in the share of replies (readable) divided by a drop in
the share of correct replies. Not every lost reply would have been correct. Pooled, Δacc = Δreadable × acc|readable +
readable × Δ(acc|readable): Granite −3.86 = **−1.49 (readability) − 2.37 (decision)**, or −1.41 − 2.45 in the other
order, so readability is **0.37–0.39 of the drop**, about four tenths; the decision part is about six tenths. Qwen:
readability −0.1 of the drop (all decision). Llama: 0.25–0.27 strict, 0.18 loosened. Also, "readable" here counts
off-menu verdicts as unreadable (choice not placed), though they are readable decisions; that is 104 of Granite's 244.
Places that carry the 0.7 claim (correction needed; not edited here): `/home/ubuntu/benchbook-overleaf/section/05-results.tex`
line 51 and `counsel/draft-05-results.tex` line 106; `docs/paper/RESULTS-PACK-20261218.md` item 6 says "much of the
drop is format" (INFERRED there).

## What would prove this wrong
- A Granite no-verdict reply that does carry the verdict fields in some form the rule misses: the rule's regex found 0
  in 243 Granite no-verdict replies, and my read of all 140 E1 endings found none; a missed variant (e.g. `verdict:` as a
  key, `decision:` YAML) would change Granite's numbers. Checked: 5 E1 replies hold a `choice:` draft without a marker.
- A judge mapping error on the recovered Llama texts beyond the 2/30 seen: the p ≥ 0.9 row bounds it (Llama −4.0 vs −3.7).
- The decomposition is pooled; the X1-cluster estimates (readable −2.8, acc among readable −2.5) are not additive, so
  "about four tenths" is approximate (both orders give 0.37–0.39).
