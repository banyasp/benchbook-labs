# M73 · 2026-12-16 · Back-flip repair on val and test, v3 fact wording, out-of-set ruling, C′ carry

**Status: COMPLETE; carry undone; data frozen; repair scoped to flip cells; distinguished treated as flip family (Peter, 2026-12-16 evening).** (3:14 PM to 6:31 PM ET, 2026-12-16; Claude subagent.) The final cell set is `.r69h` (last section); `.r69f` and `.r69g` are kept as the record. Follows M69 (train, route (i)). Covers:
- route (i) on val and test, as M69 ran it on train;
- the v3 fact-wording redo on all three splits (main's instruction, ~3:40 PM ET, after Peter's question; O86);
- Peter's out-of-set ruling (~4 PM ET, relayed by main), which replaces route (ii);
- the revised-arm C′ carry;
- the new cell files.

Test model RESULTS were not read; test DATA was repaired. No OpenRouter call, no GPU. Every LLM call went to GPT-6 Luna on Bedrock (`bedrock/us.openai.gpt-6-luna`).

## LLMs in the loop
- **Fact writer:** role `perturber`. Prompt `code/pipeline/ops/prompts/state_fact.v2.md` until about 3:40 PM ET (val; test anchors; 50 of 52 test transfer parents), then `state_fact.v3.md`, which adds rule 10: no attribution as a hedge.
- **Critic, strict verifier, falsity gate, answer-leak checker, matcher, renderer + framing gate, classifier:** as in M69.
- **C′ carry critic:** role `data_audit`, `state_fact_critic.v2.md`, through `pipeline.ops.backflip_repair.carried_check`, plus the falsity gate (`transfer_checker`).
- **Route (ii)** (withdrawn, see below): writer role `perturber`, `backflip_rewrite.v1/v2.md`; critic role `data_audit`, `backflip_rewrite_critic.v1/v2.md`.
- **Claude-read:**
  - the route (ii) pilot reading (8 units, two prompt rounds) and its 9 train passes;
  - the reading of the C′ carry failures (critic reasons);
  - the choice of the "about a finding" word list. A first, wider list matched subject words such as "intelligence" and "report" (for example "a grave threat to intelligence holdings"), so it was narrowed.

## Code and commands
- **Code:**
  - `code/pipeline/ops/backflip_repair.py`:
    - `--split` for val / test;
    - the next free version on every new write;
    - a `--redo` mode with `redo-plan`;
    - the v3 code check (rule 10);
    - `cur_flips`.
  - `backflip_repair_cells.py`:
    - `SPLIT_FILES` per split;
    - complete eval files;
    - `--tag r69 | r69b`;
    - `mark` (writes `.r69m`), `unrepaired_units`, `mark_cell`.
  - `cprime_carry.py` (new).
  - `backflip_rewrite.py` (route (ii); kept, not wired into any cells).
  - `code/eval/analysis/backflip_repair_report.py`: `--split`, `wording_check`, redo counts.
  - `code/eval/analysis/backflip_oos_count.py` (new).
  - `code/pipeline/ops/revcomp.py` `option_map_chain`: also accepts an X1@vN made by state_fact_add (see below).
  - Old copies are in `versions/` next to each file.
- **Commands** (repo root, `PYTHONPATH=code .venv/bin/python -m`; provenance files `results/backflip-repair/provenance-{valtest,train-v3,route2,carry}-20261216.jsonl`):
  - `pipeline.ops.backflip_repair repair --split val|test --kind anchor|transfer`;
  - `... redo-plan --split S`, then `... repair --split S --kind all --redo`;
  - `... rebase`, `render` (then `--retry-trace-fail`), `pipeline.ops.backflip_repair_cells derive --split S`, `pipeline.ops.backflip_repair audit --split S --kind all`
    (as a chain: the session scratchpad `chain.sh`; the steps and log names are the ones listed);
  - `pipeline.ops.cprime_carry run --split S`;
  - `pipeline.ops.backflip_repair cells --split S --tag r69` (val) and `--tag r69b` (all splits);
  - `pipeline.ops.backflip_repair_cells mark --split train|val`;
  - `eval.analysis.backflip_oos_count --era r69|current`;
  - `eval.analysis.backflip_repair_report --split S`.
- **Outputs** (box only):
  - `results/backflip-repair/`: `report.{train,val,test}.json`, `wording-check.json`, `oos-count.{r69,current}.json`, `redo-plan-*.json`, `log-*`, `cprime-carry/`, `route2/`, `audit-after-{val,test}.jsonl`;
  - new scenario versions in `data/store/scenarios/`;
  - traces in `data/store/traces/<id>@vN/`;
  - cells in `data/datasets/pairs-v1/backflip-repair/`.

## Route (i), val and test (`report.val.json`, `report.test.json`)
Rows of `report.{val,test}.json`; repaired counts include the v3 redo.

| | val anchors | val transfer | test anchors | test transfer |
|---|---|---|---|---|
| parents / conditions | 22 / 24 | 15 / 15 | 100 / 112 | 52 / 57 |
| conditions repaired / cannot / fail | 17 / 5 / 2 | 11 / 1 / 3 | 79 / 22 / 11 | 44 / 10 / 3 |
| parents with a new version | 15 | 11 | 71 | 40 |

- **Flips rebased:** val 37, test 173. No facts were carried.
- **Re-render (X1 anchors):**
  - val: 15 of 15 ok; back-flip holds on the trace text 17/17.
  - test: 67 of 71 ok; 4 rejected (framing 2, answer_leak 1, leak 1: POLISH-CRISIS NX-2db78145-E6, NS-8a97e9ba-E58, NS-eec7d155-E1, NX-1d6e9def-E1), and their cells keep the v1 X1. Back-flip holds on the trace 72, does not hold 2 (flagged, kept).
- **Derived served cases (Peter's rule):** val 69 (repaired 27, unchanged 28, failed 14); test 262 (repaired 108, unchanged 118, failed 36; 17 clashes flagged).
- **Audit rerun** (strict verifier on the rebased flips vs the parent's current facts): val 29 of 34 hold; test 143 of 173 hold.
  Of the flagged units: val 26 of 28 hold, test 118 of 127 hold.
- **transfer_flip back-flip on the live X1 trace:** val v1 3 of 15, v2 2 of 5; test v1 1 of 54, v2 13 of 26 (R146: a repaired transfer case does not establish it in the live X1).
- **Train after the v3 redo** (`report.train.json`): back-flip holds on the trace 114, does not 5; audit 222 of 268 checks hold; flagged units 188 of 200 hold.

## v3 fact wording (O86; `wording-check.json`)
- **Redo set:** an added fact with assessment-like wording whose condition (TARGET + back-flips) has no finding word.
  - Results: train 15 parents (14 saved, 16 facts changed); val 3 (3 saved, 3 facts); test 11 (10 saved, 13 facts).
  - The 2 that saved nothing (train NX-75fa568b-E1, test NX-bd6720c1-E2) keep their gated v2 version.
  - The new versions are @v3. Their flips were rebased (@v3), re-rendered and re-derived.
- **Assessment-like share, first written (v2) → current, against the existing v1 facts of the same parents:**

  | split | first written (v2) | current | existing v1 facts | ratio | gate (1.5x) |
  |---|---|---|---|---|---|
  | train | 67/193 | 53/193 | 184/1,270 | 1.90 | FAIL |
  | val | 9/28 | 6/28 | 24/197 | 1.76 | FAIL |
  | test | 39/122 | 27/123 | 109/833 | 1.68 | FAIL |

  The gate fails by design (main chose option (a)). Of the 67 train facts, 45 have an assessment-like word in their own condition.
- **Option (b), a v4 pass:** not built as a prompt; the redo machinery (`redo-plan`, `--redo`) is ready.

## Route (ii): run, then withdrawn
- **What ran** before Peter's ruling (`route2/rewrite.jsonl`):
  - pilot: 8 train units, prompt v1 then v2;
  - train: 51 units (9 pass, 41 cannot, 1 fail);
  - val: 11 units (3 pass, 8 cannot).
- **Withdrawn:** all 25 versions route (ii) wrote (12 flips, 13 served descendants). Status rejected; the files stay (`withdrawn.jsonl`). No cell uses them.

## Out of set (Peter, 2026-12-16 ~4 PM ET; `oos-count.current.json`)
- **Unrepaired units:** train 51 (cannot 40, fail 11); val 11 (6, 5); test 46 (32, 14).
- **Out-of-set flip cells (`in_set: false`)**, per split x file x arm:

  | split | cells-full same_domain_flip | cells-full transfer_flip | full-ext flip_neighbor | eval files |
  |---|---|---|---|---|
  | train | 40 | 11 | 28 | gen3-m49: 39 + 10 |
  | val | 7 | 4 | 6 | m48: 5 + 4 + 4; styleswap transfer_flip 1 |
  | test | 33 | 13 | 23 | m49: 32 + 13 + 22 |

  - All splits together: same_domain_flip 80, transfer_flip 28, flip_neighbor 57.
  - Main's ad hoc count was 80 / 27 / 57. The +1 transfer_flip is test NX-fcd48023-pm10, which was repaired only after main's count and came back "cannot" (INFERRED: the totals differ by exactly that unit's cells).
  - No revised_*flip composition contains an unrepaired flip.
- **Distinguished cells built on these flips:** val 5, test 26. In every one, the stripped condition is exactly the unrepaired back-flip, so their gold assumes a state X1 does not establish. Flagged (`flag_backflip_unrepaired`), not removed.
- **allpairs.py does not read `in_set`** (VERIFIED: grep finds no match in `code/eval/*.py`). Eval consumers must filter.

## C′ carry (`cprime-carry/carry.jsonl`)
- **What it does:** copies X1@vN's added fact into C′ with the same id and text, then gates on the critic and the falsity gate.
- **Results:** train 52/91 pass, val 8/13, test 32/60.
  - The failures are the critic's `verdict_follows` / `extra`: the carried normal-state fact weighs against C′'s own verdict.
  - Those revised cells keep v1 and are flagged. This needs Peter: the live X1 now argues against the revised key.
- **revcomp.py fix:** pairgold's revcomp builder rejected every X1@vN, because `option_map_chain` required the served case's lineage to start at the exact X1 id.
  - VERIFIED, before/after through `backflip_repair_cells.gold_check`: val revcomp cells went from 15 "lineage does not start at X1@vN" errors to 6 ok + 10 aligner + 1 kept v1.
- **Pre-existing pairgold KeyError** on held-bucket revcomp flips (jf*): 23 train cells, old and new alike. Not caused here.

## Cells (`data/datasets/pairs-v1/backflip-repair/`; `.r69` untouched)
- **`.r69`, val:** complete eval files `cells-val-{m48,revcomp,styleswap,gen2dist,followsarms}.r69.json`, plus changed-only `cells-{full,full-ext,lookalike}-val.r69.json`. Revised family keeps v1.
- **`.r69m`, train and val:** `.r69` plus the out-of-set marks; changed-only files also gain the marked cells.
- **`.r69b`, all splits:** current versions (v3 wording) + out-of-set marks + C′ carry, gated by pairgold (a swap that breaks it keeps v1).
  - Train changed cells, r69 → r69b: full 761 → 890; full-ext 254 → 277; revised-comp 34 → 98 (C′ carry); lookalike 175 → 177; gen3-m49 814 → 849.
  - Val and test: `summary.r69b.{val,test}.json`.
- **Side effect in train `.r69b`:** the render step re-attempted the 4 X1@v2 traces M69 left rejected. 3 now pass every gate (NS-94d2ba03-E55, 4ec53ab6-E2, NX-ee92ac69-E1), so their cells use X1@v2 in `.r69b`. NX-7ec7d268-E2 is still rejected.
- **gen5** builds on `.r69` train cells. They are not changed.

## Two bugs found and fixed the same day (the first was found by the gen5 subagent)
- **Five train X1@v2 traces went missing** (NX-4289b5bc-E1, OHA-25-0123, NX-837189d2-E1, NX-75fa568b-E1, NX-c7a4d358-E1).
  - Cause: `render --retry-trace-fail` moved the live trace of an X1 that M69 had already retried once, then skipped it as already retried.
  - VERIFIED before/after through the real selection rule: the old rule picks exactly those 5, the fixed rule picks 0.
  - The traces were moved back (same ids; `render-moved.jsonl`). After the fix, 0 of the X1s in all 20 `.r69b` files lacks a trace.
  - This bug was in M69's code but only fires on a second retry run.
- **gen3-m49 distinguished rows got no flag.** G2D/G2H ids are not in cells-full, so their chain could not be found.
  - Fix: the lookup now falls back to `results/sft/gen2/new/cells.json`.
  - Result: 20 train rows are flagged, each stripping exactly an unrepaired back-flip. The gen5 subagent counts 12 on gen4's G2D rows, a different row set.
- **Known limitation of `.r69b`** (agreed with the gen5 subagent): cells with an inline served case (gen2dist, m49 G2D/G2H) keep the v1 strip and swap only X1. For self-sourced hard negatives, x2 is also X1@vN while the card stays X1@v1's strip. gen5 re-strips those 25 rows itself (M72).
- **Test `.r69b`** (`summary.r69b.test.json`):

  | file | cells | changed | out of set | other |
  |---|---|---|---|---|
  | cells-test-m49 | 2,322 | 680 | 67 | |
  | cells-test-random-m48 | 333 | 128 | | |
  | cells-test-gen2dist | 601 | 123 | | 26 distinguished flagged |
  | full (changed-only) | 573 | | 46 | |
  | full-ext (changed-only) | 158 | | 23 | |
  | revised-comp (changed-only) | 92 | | | 33 kept v1 |

## Spend
Bedrock list-price estimate from the provenance files (no Cost Explorer access): $2.224 in all. By file:
- val / test route (i) + redo + chains: $1.674
- train v3 redo + chain: $0.237
- C′ carry: $0.181
- route (ii): $0.132

That is far under the $150/day cap. GPT-6 Luna only.

## What would prove this wrong
- The out-of-set count rests on `unrepaired_units`. If a cell's `via` is the unrepaired back-flip but its chain does not contain the audited flip id (for example a revised composition built from another copy), it is missed.
  - Check: rerun the R123 audit over every flip-arm cell's actual served via, not the chain.
- The carry failures rest on one critic draw each. A second draw could pass many of them.
- The "45 of 67" uses a word list on condition text, not a reading of each condition.

## Carry undone; data frozen for gen5 and the paper (Peter, 2026-12-16 evening, relayed by main)
- **`.r69f`** = `.r69b`, with every revised-family cell ("revised" in the arm) put back to its v1 source cell: old X1 and C′@v1.
  - Main's ruling for M69's own r69 rows in revised-comp-train: 29 had X1@v2 and 4 a derive-made C′@v2. They also go to the source cell, so they differ from their `.r69m` rows.
  - Every `in_set:false` of `.r69b` is kept: the back-flip marks, the main session's R145 POW and R143 case-record-leak marks, and M66's source marks.
  - `.r69b` is untouched.
  - Code: `pipeline/ops/backflip_freeze.py` (`build`, `withdraw-carry`).
  - Output: `data/datasets/pairs-v1/backflip-repair/*.r69f.json`, `mapping-*.r69f.jsonl`, `summary.r69f.json`.
- **Check** (VERIFIED, over the saved `.r69f` files): 335 revised-family cells in all splits.
  - 0 with X1 not @v1, 0 with C′ not @v1, 0 with any chain element or x2 not @v1, 0 referencing a carry version.
  - The build also asserts that no out-of-set mark of `.r69b` is lost.
- **The carry's 92 C′ versions are withdrawn:** status rejected, tags superseded + repair:withdrawn, files kept; listed in `results/backflip-repair/withdrawn.jsonl`. VERIFIED: 92 of 92 load with status rejected.
- **Per file** (cells / revised-family cells reverted / out of set). In changed-only files, a reverted cell identical to its source and in set is not listed, so it falls back to the source cell:

  | split | file | cells | reverted | out of set |
  |---|---|---|---|---|
  | train | full | 861 | 29 | 60 |
  | train | full-ext | 277 | 0 | 29 |
  | train | revised-comp | 36 | 98 | 36 |
  | train | lookalike | 177 | 0 | 0 |
  | train | gen3-m49 | 866 | 0 | 50 |
  | val | full | 122 | 4 | 11 |
  | val | full-ext | 34 | 0 | 6 |
  | val | lookalike | 23 | 0 | 0 |
  | val | revised-comp | 4 | 20 | 4 |
  | val | m48 | 485 | 4 | 16 |
  | val | revcomp | 76 | 16 | 15 |
  | val | styleswap | 39 | 0 | 2 |
  | val | gen2dist | 134 | 0 | 3 |
  | val | followsarms | 212 | 4 | 1 |
  | test | full | 558 | 15 | 46 |
  | test | full-ext | 158 | 0 | 23 |
  | test | revised-comp | 27 | 92 | 27 |
  | test | m49 | 2,322 | 13 | 71 |
  | test | random-m48 | 333 | 0 | 1 |
  | test | gen2dist | 601 | 0 | 0 |

- **After this, no further data changes.** The C′ carry results above stay as the record of what was tried.

## Repair scoped to flip cells (Peter, 2026-12-16 evening, relayed by main): `.r69g`
- **Peter's reasoning:** the arms were derived from the original case in order. Pushing a repaired base case into cells derived for other purposes risks the integrity of the data. A scenario may therefore exist in two forms: repaired inside flip cells, original everywhere else.
- **`.r69g`** = `.r69f`, except:
  - flip cells (same_domain_flip, transfer_flip, flip_neighbor and their styleswap counterparts) keep their `.r69f` version exactly;
  - every other cell reverts to its v1 source cell (original X1, served case, chain, inline case). That covers self, neighbor, transfer, noflip, xd_*, random, lookalike, distinguished, hardneg, all revised-family cells and styleswap non-flip cells;
  - every out-of-set mark of `.r69f` is re-applied to whichever version the cell now has (back-flip, R145 POW, R143 leaks, M66).
  - Code: `pipeline.ops.backflip_freeze build-g`.
  - Outputs: `*.r69g.json`, `mapping-*.r69g.jsonl`, `summary.r69g.json`; built 5:15 PM ET.
- **Checks** (VERIFIED twice: the build's own assertions, then a separate script over the saved files):
  - flip cells are identical to `.r69f` in all 20 files;
  - 0 non-flip cells reference an id that is not @v1;
  - 0 out-of-set marks lost.
- **The self-sourced hard negatives (x2 == X1) whose X1 is not v1:** 36 in `.r69f` (20 in train gen3-m49, the rest in val / test gen2dist), 0 in `.r69g`. The inline-strip mismatch is gone.
- **Per file** (cells / reverted / out of set / flip cells). In changed-only files, a reverted cell identical to its source and in set is not listed, so it falls back to the source cell. That is why the train lookalike file is empty.

  | split | file | cells | reverted | out of set | flip cells |
  |---|---|---|---|---|---|
  | train | cells-full-train | 349 | 517 | 60 | 344 |
  | train | cells-full-ext-train | 143 | 135 | 29 | 142 |
  | train | cells-revised-comp-train-train | 36 | 0 | 36 | 0 |
  | train | cells-lookalike-train | 0 | 177 | 0 | 0 |
  | train | cells-gen3-m49-train | 310 | 577 | 50 | 289 |
  | val | cells-full-val | 48 | 74 | 11 | 48 |
  | val | cells-full-ext-val | 19 | 15 | 6 | 19 |
  | val | cells-lookalike-val | 0 | 23 | 0 | 0 |
  | val | cells-revised-comp-val-val | 4 | 0 | 4 | 0 |
  | val | cells-val-m48 | 485 | 80 | 16 | 159 |
  | val | cells-val-revcomp | 76 | 0 | 15 | 1 |
  | val | cells-val-styleswap | 39 | 10 | 2 | 10 |
  | val | cells-val-gen2dist | 134 | 38 | 3 | 0 |
  | val | cells-val-followsarms | 212 | 45 | 1 | 0 |
  | test | cells-full-test | 232 | 326 | 46 | 232 |
  | test | cells-full-ext-test | 94 | 64 | 23 | 94 |
  | test | cells-revised-comp-test-test | 27 | 0 | 27 | 0 |
  | test | cells-test-m49 | 2,322 | 362 | 71 | 795 |
  | test | cells-test-random-m48 | 333 | 128 | 1 | 0 |
  | test | cells-test-gen2dist | 601 | 123 | 0 | 0 |

## Distinguished treated as flip family (Peter, 2026-12-16 ~6:30 PM ET, relayed by main): `.r69h`
- **Ruling:** distinguished cells are built from flip cells by stripping the via item, and the departure turns on the back-flip fact, so that fact must be stated in the live X1. Codebase audit RF2.
- **`.r69h`** = `.r69g`, except for distinguished cells whose stripped condition is a flagged back-flip (M69 `units.json`, repaired or not):
  - repaired in X1 itself → their `.r69f` version (X1@vN, inline strip exactly as `.r69f`);
  - repaired only in a transfer parent, not repaired, or repaired but `.r69f` kept X1@v1 (re-render rejected) → `in_set: false`, reason "distinguished: decisive fact not stated in X1 (Peter 2026-12-16)". This replaces the earlier flag-only treatment.
  - Existing marks stay. Code: `pipeline.ops.backflip_freeze build-h`. Outputs: `*.r69h.json`, `mapping-*.r69h.jsonl`, `summary.r69h.json`.
- **Matching rule:** `pipeline.sft.gen5_assemble.cmd_unrepaired`'s rule. When the served case is the flip itself, it uses the stripped ids; val/test gen2dist cells carry none, so for those it falls back to the strip-condition text.
  - VERIFIED: in all 9 val and 43 test cells matched this way, the item missing from the inline served case is exactly the unit's back item.
  - RF2's eval count (val 5+2, test 22+6; a subagent's, not re-derived there) missed these cells (INFERRED: it matches the count without them).
- **Checks** (VERIFIED: the build's assertions, then a separate script over the 20 saved files): every non-distinguished cell identical to `.r69g`; 0 out-of-set marks lost.
- **Per file** (cells / moved to X1@vN / newly out of set / out of set in total); the other 17 files are identical to `.r69g`:

  | split | file | cells | moved to v2 | newly out of set | out of set |
  |---|---|---|---|---|---|
  | train | cells-gen3-m49-train | 382 | 44 | 48 | 98 |
  | val | cells-val-gen2dist | 134 | 11 | 9 | 12 |
  | test | cells-test-gen2dist | 601 | 33 | 54 | 54 |

- **Categories:**
  - cells-gen3-m49-train: not affected 208; repaired in X1 -> .r69f (X1@vN) 44; repaired only in a transfer parent 28; not repaired 20
  - cells-val-gen2dist: not affected 45; repaired in X1 -> .r69f (X1@vN) 11; not repaired 5; repaired only in a transfer parent 4
  - cells-test-gen2dist: not affected 211; repaired in X1 -> .r69f (X1@vN) 33; not repaired 26; repaired in X1 but .r69f kept X1@v1 (re-render rejected) 4; repaired only in a transfer parent 24

- **Train scope:** the train count is over gen3-m49's distinguished rows (300). RF2's 53 is over gen5's 194 distinguished rows, a different row set; gen5 applies the ruling to its own rows.
