# Codebase audit, 2026-12-16

*Claude (lead auditor plus three read-only subagents), Wed 2026-12-16, 5:38 PM to 6:20 PM ET (`TZ=America/New_York date`).
HEAD when this was written: `5ec4ea400`. Peter asked for three things: red flags, git hygiene, and an intelligibility map
with a cleanup plan. Nothing in the repo was changed except this file.*

**Labels.**
- **VERIFIED (lead):** I re-derived it myself. The command and its saved output are named.
- **SUBAGENT-VERIFIED:** a subagent says it ran the check. I did not re-derive it, so treat it as a subagent claim that
  is not yet verified.
- **RECORD:** read in a named record.
- **INFERRED:** reasoned from code or from other facts, not run.

Scratch outputs live under
`/tmp/claude-1000/-home-ubuntu-benchbook-labs/2d7d1900-9171-4809-b325-41b0de4e6e6f/scratchpad/` (written `$S` below).
They are ephemeral: a reboot clears them. The two lead re-derivation scripts are reproduced in the appendix so they can be
re-run.

Known issues R130-R147 and O77-O87 are not re-reported unless a finding here is worse than the record.

---

## 1. Red flags, ranked

### RF1 · HIGH · The test runbook still points at the pre-amendment test cells

**What is wrong.**
- `scripts/test_once_runbook.sh:15` sets `C1=data/datasets/pairs-v1/cells-test-m49.json` and
  `C2=…/cells-test-gen2dist.json`. Its header (line 5) still says "allpairs-scoring-v4".
- Test declaration amendment 1 (`docs/TEST-DECLARATION-2026-12-15.md:23-24`) makes the frozen `.r69g` files primary:
  `backflip-repair/cells-test-m49.r69g.json`, which has 71 cells out of set.
- The original files are only the secondary read, "on the same replies where the cell is unchanged" (lines 28-29).

**Evidence.**
- VERIFIED (lead): the runbook lines and the declaration lines above.
- VERIFIED (lead): last commit times. Runbook: Sun 2026-12-13 4:48 AM ET (`eaf3c9186`). Declaration: Wed 2026-12-16
  5:42 PM ET (`66e2dec8f`).
- VERIFIED (lead, `$S/verify/cells_checks.out`): `cells-test-m49.json` has 0 cells with `in_set`; `cells-test-m49.r69g.json`
  has 71 out of set (same_domain_flip 32, flip_neighbor 22, transfer_flip 13, plus one each of self, noflip, neighbor and
  random).

**Consequence (INFERRED from the code).**
- Run as written, test read 1 would score the 71 excluded cells.
- It would generate no replies for the repaired flip cells, so the primary read could not be computed without a second
  test pass. Test opens only once.

**Caveat.** This may simply be an edit that is planned for test-open time. Ask before treating it as a bug.

**Fix (Peter's call; not done).** Point C1 and C2 at the `.r69g` files, or run both sets. Update the scoring version in
the header.

### RF2 · HIGH · 53 gen5 distinguished rows strip a back-flip that M69 found unsupported, and serve the unrepaired X1@v1

**What is wrong.**
- `gen5_assemble.cmd_unrepaired` (`code/pipeline/sft/gen5_assemble.py:334-374`) drops a distinguished row when the
  condition its served case was stripped of is an unrepaired back-flip. Its own docstring gives the reason: "the gold
  asserts it holds in X1, which X1's facts do not establish".
- The same condition is just as unstated in X1@v1 when the back-flip was repaired. Under `.r69g`, only flip cells get the
  repaired X1 (M73 §"Repair scoped to flip cells", RECORD).
- So distinguished rows whose stripped condition is a repaired back-flip still train on X1@v1, without the repair fact.

**Evidence (VERIFIED, lead).** An independent script (`$S/verify/dist_check.py`, appendix A; output
`$S/verify/dist_check.out`) uses the same matching rule as `cmd_unrepaired`, over the gen5 cells and the M69
`units.json` / `repair.jsonl` (pre-cutoff). Of the 194 distinguished rows in `results/sft/gen5/golden.jsonl`:
- 141 strip no flagged back-flip;
- 31 strip a repaired (status `pass`) back-flip whose parent is X1 itself; X1 is served @v1 although an @v2 exists in the
  store;
- 11 strip a repaired back-flip of another parent, and X1 has a later version;
- 11 strip a repaired back-flip of another parent, and X1 has no later version.

That makes 53 rows (2.4% of 2,194), all served X1@v1. The subagent reached 53 by its own script (31 + 22), so the two
agree.

**Is it a bug or a ruling?** It is a side effect of Peter's `.r69g` scoping ruling (M73: repaired base case only inside
flip cells). That ruling is RECORD. What is not recorded anywhere I found (M72, M73, R146) is that distinguished rows
built on repaired back-flips now carry the same defect the 12 dropped rows had.

**Not re-derived.** The eval analogue: val 5 + 2 cells and test 22 + 6 `.r69g` distinguished cells, plus 1 test cell
whose back-flip was never repaired and that lacks `flag_backflip_unrepaired`. SUBAGENT-VERIFIED
(`$S/pipeline_audit/dist_unsupported_eval.out`).

**What would prove it wrong.** The M69 "unsupported" class was an LLM judgment. If the X1@v1 facts do establish these
conditions, the rows are fine. The strict verifier was not re-run, because that is an LLM call.

**Fix (Peter's call).** One of:
- drop the 53 rows;
- serve X1@v2 in these distinguished cells;
- keep them and record why.

gen5 is training on them now.

### RF3 · MEDIUM · gen5's main val evals run unmarked cells, so the runner's new `in_set` filter does nothing

**What is wrong.**
- `eval.allpairs.filter_in_set` (`code/eval/allpairs.py:769-773`) treats a missing `in_set` as in set.
- `scripts/gen5_queue_20261216.sh` passes `results/pairs-v1/eval-val/cells-val-m48.json`, which has 0 `in_set` fields.
  The marks exist only in `backflip-repair/cells-val-m48.r69g.json`: 16 out of set (same_domain_flip 6, transfer_flip 5,
  flip_neighbor 4, transfer 1). VERIFIED (lead, `$S/verify/cells_checks.out`).
- `eval/analysis/gen5_compare.py` has no `in_set` filter either. VERIFIED by grep.

**Effect on existing runs (SUBAGENT-VERIFIED, `$S/eval_audit/oos_effect.py`).** gen4 transfer_flip scores 139/172
(80.8%) on all cells and 120/152 (78.9%) in set. gen5-vs-gen4 is paired on the same cells, so the comparison moves less
than the absolute numbers.

**Design issue.** A filter that defaults to "in set" fails silently whenever the wrong cell file is passed. Making the
runner refuse a cell file with no `in_set` key at all would catch this. That is a code change, so it is Peter's call.

### RF4 · MEDIUM · Two duplicated test cells get the same sample ids, so their samples are counted twice

**What is wrong.**
- `cells-test-m49.json` and `cells-test-m49.r69g.json` each hold two identical revised cells:
  - (Inchon E1 x revise1);
  - (Polish crisis E2 x revise1).
- VERIFIED (lead, `$S/verify/cells_checks.out`: 2 duplicate (arm, x1, x2) keys in each file; 0 in val m48).
- `sid_of` (`code/eval/allpairs.py:499-500`) builds the id as model|phase|x1|x2|idx, with no cell id. VERIFIED by reading.

**Not re-derived (SUBAGENT-VERIFIED, `$S/eval_audit/dup_sid_sim.txt`).** The subagent ran the real `pairs_schedule` and
`run_items` with a stubbed generator: 8 duplicate ids and 16 records for 8 ids, with the same seed for each pair.

**Effect.** Two revised-arm cells would count double in test read 1. Fix: deduplicate the cells, or add the cell id to the
sid.

### RF5 · MEDIUM · The validation-loss set is stale and cannot see a third of gen5's training mix

The live run uses `--eval-data results/sft/gen2/val/golden.jsonl` (299 rows, file date 2026-12-11).

**What it is missing (VERIFIED, lead, `$S/verify/valloss.out`).**
- Arms present: self 61, neighbor 45, noflip 37, transfer 39, same_domain_flip 68, transfer_flip 43, random 3, nocase 3.
- 697 of gen5's 2,194 rows (31.8%) are in arms the set does not contain: distinguished, hardneg, lookalike, revised and the
  four revised compositions.
- It contains 3 no-case rows (banned from SFT since 2026-12-12) and 3 random rows written under the superseded answer-key
  rule. RECORD: CLAUDE.md.

**Not re-derived (SUBAGENT-VERIFIED).** 30 of its flip rows sit on cells that M69 re-versioned.

**Effect.** gen5's val-loss curve cannot show overfitting or regression on the arms that gen4 and gen5 changed. The set
does keep curves comparable across generations, which is presumably why it was kept.

### RF6 · MEDIUM · A run folder does not record which LoRA adapter produced it, and resume can mix adapters

**Not re-derived (SUBAGENT-VERIFIED by reading `sft-gen4-v4minB/config.json` and `harness/client.py:66`).**
- `config.json` stores `"model": "sft"` with no adapter path or hash.
- When `config.json` exists, `main()` reuses it and ignores `--cells` / `--model` / `--scaffold` (`allpairs.py:800-803`).
- Resume skips sample ids already present (line 641).

**Consequence (INFERRED).** Relaunching into an existing folder after the server switched adapters would mix two
adapters with nothing to show it.

### RF7 · LOW-MEDIUM (shortcut cue) · A gap in the served case's flip-item numbering marks the flip arms perfectly

**VERIFIED (lead, `$S/verify/gap_check.py` → `gap_check.out`; parser known-answer assert included).**
- In `results/sft/gen5/golden.jsonl` prompts, 147 rows have a served case whose `REF1-flipN` ids skip a number.
- All 147 are flip arms: same_domain_flip 90, transfer_flip 55, revised_same_domain_flip 2.
- No row of any other arm has a gap.

**Not re-derived (SUBAGENT-VERIFIED).**
- The same holds in val (43/43) and test (237/237) cells.
- gen4 val accuracy is much lower on gap cells than on no-gap cells: transfer_flip 0.568 vs 0.891, flip_neighbor 0.589
  vs 0.941. The errors are mostly "follows".
- The cause of that accuracy gap is confounded with X1 complexity, so it is UNVERIFIED.

**Status.** This is a new cue; it is not in R/O. The models apparently do not exploit it in the flip direction. Log it as
an O/R entry and split per-relationship flip results by gap.

### RF8 · LOW · The queue's last step will build the "changed cells" comparison from a killed run

**VERIFIED (lead).**
- The queue ends with `gen5_compare --changed r69b`.
- `results/pairs-v1/eval-val/sft-gen4-v4minB-r69bval/samples.jsonl` has 292 lines, and the folder has no manifest.
- `scripts/gen5_r69bval_evals_20261216.sh:11` now defaults to `SUF=r69g`, so gen5's runs will be named `…-r69gval`.

**Effect (INFERRED).** The r69b table will mix a partial gen4 run with a missing gen5 column. `gen5_compare.changed()`
has no completeness check.

### RF9 · LOW · Not_governed SFT target and eval reference are drawn differently

**Not re-derived (SUBAGENT-VERIFIED, by reading; `$S/pipeline_audit/ng_sample_agree.out`).**
- The target is the first base sample that passes (`gen3_ng.wv_stage`, lines 247-256; seeds from 100).
- The eval reference (`eval.nocase_ref.one_x1`) is the majority of 5 draws (seeds from 500).
- Base Granite's two first-round samples disagreed in 28 of 232 cases.

**Effect.** Some training targets will disagree with the reference the same cell is scored against. This is the R118
"same reference" rule in spirit, not in procedure. R144 proposes modal-of-5 for RL only.

### RF10 · LOW · Smaller items

| Item | Label |
|---|---|
| Base replies written as a YAML list (`- kind: verdict`) parse to no steps and score 0: base-v4B 20 of 1,940, gen2dist 12 of 536. The size of the bias is unknown. | SUBAGENT-VERIFIED |
| Under `.r69g` the M69 repair fact appears only in flip rows (162 rows). This extends O86's wording cue to a presence cue. | SUBAGENT-VERIFIED |
| `code/eval/analysis/m45_revised_errors/wts.py:2` is tracked in git and puts this session's `/tmp` scratchpad on `sys.path`. It breaks after a reboot or on another machine. | VERIFIED (lead, `head -3`) |
| TRL `SFTConfig.max_length` defaults to 1024. It is harmless only because `skip_prepare_dataset=True` (`sft_lora.py:40`). | SUBAGENT-VERIFIED |
| `grpo.py:131`: a scorer exception gives the rollout reward 0.0, visible only in `rollouts.jsonl`. This matters for RL, not gen5. | SUBAGENT (read) |
| `harness/pairs.py:89`: a bare `except: pass` around the scenario-family lookup. | VERIFIED (lead, grep) |
| wandb's recorded git commit for run-gen5 (`c167ab399`) predates the v10 config's commit. The config and data sha256 are logged, so the run can still be reconstructed. | SUBAGENT-VERIFIED |
| `generate.select` (line 72) and `gen2_cells` treat an id missing from the stale `eligibility.jsonl` (R134) as eligible. There is no current effect. | SUBAGENT (read) |

### Checked and clean

All SUBAGENT-VERIFIED unless marked.
- **gen5 split contamination:** 0 non-train ids among 6,041 X1, served, chain and lineage ids; 0 mixed-split families.
  A second, independent subagent script found the same.
- **Prompt leakage:** none. There are no DR- ids, `@v`, gold or key wording in 485 rebuilt val prompts. In training
  prompts, no LIVE, cell or gold ids appear, and none of the 62 flagged case-record leaks is touched.
- **Gold option position and length:** no cue, at unique-X1 level. z = 0.96 for last position, -0.38 for first, -0.57 for
  a simulated uniform pick; option length z = 0.41.
- **Prompts are identical in training and eval:** 90 of 90 sampled training prompts are byte-identical to the eval
  builder's.
- **Loss masking is on the completion only:** all 2,194 rows checked; the real `SFTTrainer` collation was checked on 24
  rows. No row is truncated (max 9,393 tokens, limit 16,000). `save_total_limit` is None. Nothing but metrics goes to
  wandb.
- **Judge cache:** it is keyed by model plus the rendered prompt. VERIFIED (lead, by reading `scorers/judge.py:331-341`).

---

## 2. Git hygiene

All numbers below are VERIFIED (lead). Saved outputs are in `$S/git/`.

### Size

| Measure | Value | Source |
|---|---|---|
| Files in HEAD | 42,319 | `head_tree.txt` |
| HEAD blob total | 1,169,214,908 bytes | `head_tree.txt` |
| Commits (since 2026-10-25) | 464 | |
| Reachable objects | 52,993 | `reach_total.txt` |
| Reachable history, uncompressed | 1,185,296,549 bytes | `reach_total.txt` |
| Reachable history, on disk | 413,561,845 bytes | `reach_total.txt` |
| Largest reachable blob | 15,542,997 bytes (`data/raw/0283b4…`) | |
| Blobs over 1 MB / over 50 MB | 87 / 0 | |
| Local `.git` / pack | 1.7 GB / 1.59 GiB | |

**HEAD by directory** (`head_by_dir.txt`):

| Directory | Bytes | Files |
|---|---|---|
| data/raw | 323.8 MB | 3,418 |
| data/corpus | 319.9 MB | 6,621 |
| data/store | 318.2 MB | 26,930 |
| results/pairs-v1 | 41.0 MB | |
| docs | 31.9 MB | |
| results/h3-pilot | 26.7 MB | |
| results/transfer | 26.7 MB | |
| results/eval-v1 | 26.0 MB | |
| data/docs | 10.7 MB | |
| context | 10.6 MB | |

**History on disk by directory** (`hist_by_dir.txt`): data/raw 195.4 MB, data/corpus 99.5 MB, data/store 57.4 MB,
docs 21.5 MB, context 7.5 MB. Raw corpus plus store is about 86% of reachable history.

**Local garbage.** 17,173 objects are not reachable from any ref. They take 1,317,975,123 bytes on disk (`unreach.txt`).
- They come from two reflog-only commits, `57f6391e0` (2026-11-09) and `f8fefb413` (2026-12-08), plus staged-then-unstaged
  blobs of up to 396 MB.
- They were never pushed: `origin/main == main`, and GitHub rejects files over 100 MB.

### What is tracked but should not be

1. **10,886 tracked files match `.gitignore`** (`git ls-files -ci --exclude-standard` → `tracked_but_ignored.txt`).
   - data/corpus 6,621, data/raw 3,418, results/eval-v1 584 (raw), data/docs 246, results/checkpoint2 15,
     results/sft/run1 2.
   - They were committed on 2026-10-25/28, before the 2026-11-09 "no data in git" rule. `.gitignore` does not untrack
     files that are already tracked.
   - So the raw corpus is on GitHub, against the rule.
2. **`results/provenance.jsonl` is a tracked time bomb.**
   - HEAD blob: 235,739 bytes. Working copy: 205,395,053 bytes and still growing (`datagen/llm.py` appends to it).
   - A `git commit -a` (or `git add results/`) would stage a file over GitHub's 100 MB limit and break every push.
   - Content: call metadata only (prompt sha256, model, usage; no prompt text). Checked on the last line.
   - The root-level `provenance.jsonl` (10,643 bytes) is untracked.
3. **data/store is half-tracked.**
   - 26,930 files are tracked; the last addition was 2026-11-09.
   - 1,681 are modified on disk and 18,688 are untracked: scenarios 12,838, traces 3,118, held 2,114.
   - The git copy is a stale snapshot. Anyone reading the store from GitHub (the Mac, claude.ai) sees the November store
     with old versions.
4. **50 tracked trace files (25 X1 ids) are deleted on firo's disk.**
   - 7 of the 25 are cells-full X1s with `x1_has_trace: false`, the gate-dropped renders of R140 (`$S/git/status.txt`
     and the inline check).
   - A fresh clone, or `git checkout -- .`, would bring back traces that firo's pipeline treats as dropped.
   - The eval runner reads `data/store/traces/<x1>/trace.yaml`, so a clone could score cells that error on firo.
   - Whether the gpubox gets the repo from an image of firo or from a clone was not checked.

### What is untracked but should not be

These are not ignored, so `git add .` would stage them.
- **406,823 untracked files in all**, plus 1,708 modified and 51 deleted (`status.txt`).
- **results/pairs-v1: 367,860 files.** Per-sample `raw/` 67,354 and `details/` 67,354; frozen `details-*` copies under
  `versions/` about 221k; `faith_v4/` 11,438.
  - The existing ignore rules cover `results/allpairs/*/raw/` but not `results/pairs-v1/eval-*/*/raw/`.
  - This also slows every `git status` (408k entries).
- results/transfer 17,440 (versions), results/allpairs 2,303, results/capability 199.

### What is untracked but should be tracked

Other agents are committing concurrently, so check again before acting.
- **Code:**
  - `code/eval/analysis/backflip_selfarm.py`, `flip_flag_split.py` (+ its `versions/` copy);
  - `code/training/bench_attn_backends.py`, `bench_qwen_kernels.py`;
  - configs `sft_lora.v5b-granite-bench10.yaml`, `sft_lora.v7b-qwen35-bench10.yaml`;
  - scripts `build_venv_qwen.sh`, `launch_gpubox.sh`, `gpubox_postlaunch.sh`, `qwen_kernels_gpubox.sh` (+ versions).
- **Records:** `measurements/M74-qwen-gdn-kernels.md` and three `measurements/versions/*` files; about 7 `docs/versions/*`
  files.
- **Eval `samples.jsonl` files.** 86 eval runs' `samples.jsonl` are untracked (256,411,865 bytes), against 6 tracked; the
  last was committed Thu 2026-12-10 11:06 PM ET.
  - CLAUDE.md says `samples.jsonl` is committed. The rows hold scores, not reply text (checked on
    `sft-gen4-v4minB`).
  - So either the rule has quietly lapsed or it needs amending for size. Peter's call.

### Secrets

- **Pattern scan: 0 hits.** 10 key patterns (OpenAI, OpenRouter, Anthropic, AWS key id and secret, GitHub, HF, wandb
  netrc, private-key block, Google) over all 40,330 reachable blobs (`secret_scan.py` → `secret_scan.out`).
- **Scanner known-answer test:** 7 of 7 synthetic keys detected, 0 hits on a negative string
  (`secret_scan_knownanswer.out`).
- **Filename scan:** the only hits are corpus titles containing "SECRET-SUPPORT". There is no `.env`, `.netrc`, `.pem` or
  `id_*` in the tracked files.
- **Working tree:** 0 key-pattern hits in `config/`, `code/`, `scripts/` and `.claude/skills/`.
- **Not scanned:** untracked `results/` and `logs/` content, and `~/.netrc` (outside the repo).
- **Virtual environments:** `.venv-evals/` and `.venv-qwen/` are ignored only by their own inner `.gitignore`
  (`git check-ignore -v`). They are safe today, but there is no repo-level rule.

---

## 3. Intelligibility map

### How the map was built

The import graph and reachability come from the training/map subagent (SUBAGENT-VERIFIED). The script parses
`import`/`from`, `sys.path.insert`, `importlib`/`runpy` strings, `python -m` / `-c` / heredocs in `.sh` files, and nested
`bash x.sh` calls. Its known-answer test passed 12 of 12 checks, including 2 negative ones.

The entry points are the gen5 path:
- `scripts/gen5_generate_20261216.sh`, `gen5_queue_20261216.sh`, `gen5_r69bval_evals_20261216.sh`,
  `test_once_runbook.sh`, `inference/serve.sh`;
- `pipeline.sft.gen5_assemble`, `eval.allpairs`, `eval.analysis.gen5_compare`, `training.sft_lora`;
- the console.

I spot-checked four couplings (VERIFIED, lead, grep):
- gen5 imports gen4 and gen2 assemble helpers;
- `ops.judgment` imports `revise_card_v2` and `revise_card_v21`;
- `pipeline.ops.revgates` imports `eval.analysis.style_diversity(_pilot)`;
- `reward_v2` / `observe_v2` are imported only by tests under `ideas/`.

### Live vs unreachable

Counts exclude `versions/` folders and tests.

| Package | Live / total modules | Live / total lines | Unreachable lines |
|---|---|---|---|
| bench | 11/11 | 1,874/1,874 | 0 |
| pipeline | 83/143 | 17,342/28,440 | 11,098 |
| eval (excluding analysis) | 7/27 | 1,929/5,509 | 3,580 |
| eval.analysis | 9/100 | 2,763/13,916 | 11,153 |
| scorers | 6/7 | 1,574/1,668 | 94 |
| harness | 5/6 | 590/651 | 61 |
| datagen | 2/5 | 449/1,762 | 1,313 |
| h3 | 0/11 | 0/594 | 594 |
| library | 3/9 | 246/1,058 | 812 |
| console | 6/6 | 2,033/2,033 | 0 |
| training | 5/18 | 640/2,276 | 1,636 |

There are also 58 test modules (5,856 lines) and 258 frozen copies in `versions/` folders (76,251 lines).

**"Unreachable" is not "dead".**
- The M69 repair code (`pipeline.ops.backflip_repair*`, `backflip_freeze`) produced the `.r69g` data gen5 trains on; it
  was run by hand.
- The ~91 M-numbered `eval.analysis` scripts are the producing code that measurement records cite. CLAUDE.md requires
  keeping them.

### Where the structure hurts (this is what invites insidious errors)

1. **The SFT assemblers form a chain, not a set of primitives.**
   - `gen5_assemble` (1,015 lines) imports `_split, audit, base_items, sizing, spec` from `gen4_assemble` (762) and
     `min_episode` from `gen2_assemble` (216).
   - Each generation re-implements selection, exclusion and cell mapping, and freezes the previous one's paths (e.g.
     `SRC_CELLS`, `CUTOFF`).
   - RF2 is the kind of error this produces: a rule (drop distinguished rows whose stripped condition is unstated)
     lives inside one generation's one-off command, not in a shared cell-eligibility primitive.
2. **Cell eligibility is spread out.** These flags live in different files, each read by some consumers and not others:
   `in_set`, `x1_has_trace`, `flag_backflip_unrepaired`, the leak flags (R143), M48 far / near, and eligibility.jsonl
   (stale, R134).
   - RF3 and R140 are both "the consumer didn't read the flag".
3. **Three revise-card implementations load together:** `pipeline/perturb/revise_card.py`, `_v2.py` and `_v21.py`, all
   through `ops.judgment`.
4. **Pipeline code imports analysis scripts:** `pipeline.ops.revcomp` / `revgates` import `eval.analysis.style_diversity*`
   and `revised_audit`. An edit to an "analysis" file can change data generation.
5. **Monkeypatched module globals in scripts.** `gen5_generate_20261216.sh` sets `g.GEN1 = …` from a `-c` snippet before
   `pipeline.sft.ground.main`. The behaviour is not visible from the module.
6. **Scripts:**
   - only 5 of 62 `.sh` files are on the live path;
   - about 30 are dated or one-off queue scripts (`overnight_2026120{4,7,8}*.sh`, `night_queue_*`,
     `grpo_*_pilot_chain.sh`, `randfix_eval{,2}.sh`).
7. **Superseded trees:**
   - `context/` (11 MB), including `context/reward/v2/reward_v2.py`, which is unused, superseded by `code/scorers`, and
     kept as a frozen reference by design;
   - `ideas/` (6.8 MB); one live reference: `datagen/bbcommon.py:16` names `ideas/schema-mvp-2026-09-30/code/mvp.py`, but
     only unreachable callers load it;
   - `examples-v21/`, `research_notes/`, `paper/`, root `versions/`;
   - the empty root `harness/` and `model/`;
   - `code/h3` (0 live), `code/library` (3/9 live).
   - The only other live reference into these trees is `pipeline/ingest/registry.py:14`, which reads
     `context/sources/source-catalog.csv` (SUBAGENT-VERIFIED, `$S/train_audit/topdir_refs.txt`).

---

## 4. Phased cleanup plan

### (a) Safe now: docs, `.gitignore`, records, tracking new code

None of these touches a file a live job reads.

| # | Action | Risk | How to verify nothing broke |
|---|---|---|---|
| a1 | Add ignore rules: `results/**/raw/`, `results/**/details*/`, `results/**/faith_v4/`, `.venv*/`, `/provenance.jsonl`. Optional: `docs/proposals/*-example/*.json*`. data/store waits for b3. | A pattern could hide a file that should be committed. Ignore rules never untrack files. | **Tested without editing `.gitignore`** (VERIFIED, lead): `git ls-files -o --exclude-standard` with these patterns passed as `--exclude` gives 406,825 → 20,457 untracked files (18,688 of them data/store; `$S/git/after_ignore.txt`), and 110 `samples.jsonl` files stay visible. After the real edit, repeat the check; also `git check-ignore results/pairs-v1/eval-val/sft-gen4-v4minB/samples.jsonl` must print nothing, and `git ls-files \| wc -l` must be unchanged. |
| a2 | Commit the untracked code, configs, scripts and records listed in §2, by path, after checking with their owners (other agents are mid-work) | Committing a file another agent is still editing | `git diff --cached --name-only` before commit; then run the import graph again: no new unresolved import. |
| a3 | Log RF2, RF3, RF4, RF5 and RF7 as R/O entries (with this file as the source); log the `samples.jsonl` rule lapse | None (records only; copy the register to `versions/` first) | |
| a4 | Fix `wts.py`'s `/tmp` `sys.path` (one line; an analysis script, not live) | None | Run the script once. |
| a5 | Put a warning in CLAUDE.md "Where things are": `results/provenance.jsonl` must never be staged; data/store's git copy is a Nov-9 snapshot | None | |
| a6 | **Before test read 1** (Peter decides): runbook cell paths (RF1); deduplicate or re-id the 2 test cells (RF4) | Changes test composition, so do it before test opens and record it in the declaration | `eval.allpairs` dry schedule: item count = 4 × (in-set cells − duplicates). |

### (b) After the final experiments: untrack, move, consolidate

| # | Action | Risk | How to verify |
|---|---|---|---|
| b1 | `git rm -r --cached data/raw data/corpus data/docs` plus the 584 `results/eval-v1/*/raw` and 15 `results/checkpoint2` files (everything in `git ls-files -ci --exclude-standard`) | **On the Mac's next `git pull` those files are deleted from its working copy.** Copy them aside on the Mac first, or rsync from firo afterwards. firo's files stay on disk. | `git ls-files -ci --exclude-standard \| wc -l` = 0; `du -sh data/raw data/corpus` on firo unchanged; the corpus loaders still run. |
| b2 | `git rm --cached results/provenance.jsonl`, then ignore it | Same Mac deletion (its copy is the 236 KB stale one) | Push succeeds; `datagen/llm.py` still appends. |
| b3 | Decide data/store: untrack it (consistent with "no data in git"), with a sha256 manifest per frozen dataset, or track it fully. Either way, settle the 50 deleted traces (b1-style `git rm --cached`, or restore) so a clone matches firo. | Untracking deletes the store on the Mac at pull. Claude.ai sessions lose GitHub access to scenarios. | A fresh clone plus manifest check; `eval.allpairs` schedule on a clone reports the same trace-less X1s as firo. |
| b4 | Local only: `git reflog expire --expire=now --all && git gc --prune=now` | Loses reflog recovery of the 2 dangling commits (`57f6391e0`, `f8fefb413`). Note the hashes before running. Run when no git process is active. | `git count-objects -vH` size-pack goes from 1.59 GiB to ~0.4 GiB; `git fsck` clean. |
| b5 | Consolidate the SFT assembly into primitives. One `pipeline/sft/cells_eligibility.py` (a single function that every builder and `eval.allpairs` call, applying `in_set`, trace, leak, back-flip and M48 flags). One `select → target → assemble` path with generation as config. Freeze gen2-gen5 assemblers as records. | Changing the code that produced recorded data | Known-answer: the new path reproduces `results/sft/gen5/golden.jsonl` row ids and sha256 exactly (and gen4's). Unit tests per flag. |
| b6 | Make `eval.allpairs` refuse cell files without `in_set`, and put the adapter path and sha256 into `config.json` (RF3, RF6) | Old cell files need a one-time mark | Rescore 60 saved gen4 samples: `correct` identical. A run on an unmarked file errors. |
| b7 | Merge `revise_card` v1/v2/v21 behind one entry point. Move `style_diversity` / `revised_audit` helpers that the pipeline imports into `pipeline/`. | Import breakage | Import graph: 0 unresolved; `pytest code/pipeline`. |
| b8 | Move about 53 unreachable `.sh` scripts to `scripts/archive/`, and `code/h3` plus the unused `code/library` and `training.sft_rl_split*` to `archive/`. Keep M-cited `eval.analysis` scripts in place. | A record cites a moved path | `grep -rn` of every moved path in `measurements/ docs/ results/`; leave a stub README at the old location. |

### (c) Optional: history rewrite. Recommendation: not worth it.

**What it would gain.**
- `git filter-repo` dropping data/raw, data/corpus and data/docs removes about 298 MB of the 414 MB of reachable history.
  Adding data/store makes it about 355 MB.
- The GitHub repo would shrink to roughly 60-120 MB (INFERRED from the per-directory disk sums).

**What it would break.**
- Every one of the 464 commit hashes changes.
- Records cite hashes: at least 21 distinct commit hashes appear in `measurements/` and `docs/*.md` (VERIFIED, lead), and
  code comments do too (e.g. `b1cff09b6` in `gen5_assemble.py`). wandb run metadata stores commits (`c167ab399`). All of
  these would point at nothing.
- The Mac copy must re-clone; any unpushed local work there must be saved first.
- The gpubox clone must re-clone.
- Peter's claude.ai sessions and any GitHub links to commits or blobs break.
- A force-push to `main` is required while other agents commit to it several times an hour.

**The case against.** b1 to b3 stop the growth without any of this. 414 MB is well within GitHub's limits.

**When it would be worth it.** Only if the corpus must be purged from GitHub (licensing or sensitivity). If done, keep
filter-repo's `commit-map` in the repo and add an old→new hash table next to `measurements/README.md`.

---

## What would prove this wrong

- **RF2** rests on M69's LLM classification that the stripped back-flips are unsupported by X1@v1's facts. The strict
  condition verifier was not re-run on those 31 + 22 fact sets, because that is an LLM call. If it finds the conditions
  established, RF2 drops to LOW.
- **RF1** is a bug only if the runbook is run unedited. Peter may intend to edit it at test-open time.
- **The git counts** are a snapshot at about 6 PM ET. Other agents were committing during the audit: HEAD moved from
  `70c0c9a1c` to `5ec4ea400`, and `measurements/M74-olmo3-onboarding.md` disappeared mid-audit. Re-run `git status`
  before acting on §2.
- **Not re-derived by me:** RF4's double count, RF6, RF9, RF10 items marked SUBAGENT, and every number in §3's table.

## Appendix A. Lead re-derivation script for RF2 (`$S/verify/dist_check.py`)

```python
# For each gen5 distinguished row: find train back-flip units (results/backflip-repair/units.json) whose flip case xf is
# in the cell's chain or is its x2; "depends" iff (x2 == xf and back_item in stripped) or
# norm(strip_cond) == norm(back_if)  (the cmd_unrepaired rule); tabulate the unit's latest pre-2026-12-16 repair.jsonl
# status, the X1 version, whether the parent P is X1, and whether a later X1 version exists in data/store/scenarios.
# Cells from results/sft/gen5/g2, gen3-ng, gen2/new, gen1, gen4/new cells.json (first hit wins, gen5 first).
# Output: 141 none; 31 pass/v1/P=X1/later; 11 pass/v1/P!=X1/later; 11 pass/v1/P!=X1/no later.
```

## Appendix B. RF7 gap check (`$S/verify/gap_check.py`)

```python
rx = re.compile(r'\bREF1-flip(\d+)\b'); ids = sorted({int(x) for x in rx.findall(row['prompt_text'])})
gap = bool(ids) and ids != list(range(1, max(ids) + 1))   # known-answer: 'REF1-flip1 … REF1-flip2' -> [1, 2], no gap
# gen5: gap rows 147 = same_domain_flip 90, transfer_flip 55, revised_same_domain_flip 2; every other arm 0.
```
