# Test split: declared reads (written before the test opens)

Written by Claude on Peter's decision, Tue 2026-12-15 ~12:45 AM ET, before any test-split reply has been generated or read.

**Read 1 (opens once, Tue 2026-12-15 or when the 4-GPU box is up):** `scripts/test_once_runbook.sh` cells
`data/datasets/pairs-v1/cells-test-m49.json` (2,322) + `cells-test-gen2dist.json` (601), k = 4, as frozen. The revised
arm in read 1 uses the C′ v1 cells already in that set (143). Scoring: allpairs-scoring-v5 (R122 cache fix, eval lint,
course fallback for unparsed option lists) plus the course fallback for omitted option lists (Peter 2026-12-15), which is
marked with an asterisk wherever it changes a number.

**Read 2 (later, declared now):** C′ v2.1 own-case cells and the revised compositions (revised neighbor / transfer /
noflip / cross-domain / flip, `docs/proposals/revised-compositions-v1.md`) on test X1s, built by the C′ v2.1 pipeline
with prompts frozen on train + val only. These cells do not exist yet. They are run once, after val results, and
reported separately from read 1. No read-1 test reply is read to change any prompt, gate or cell of read 2.

Nothing from either read is ever used for training or tuning.

## Amendment 1 (written Wed 2026-12-16 5:26 PM ET, before any test-split reply has been generated or read)

Written by Claude after Peter's 2026-12-16 rulings on the back-flip repair (M69, M73) and the data freeze; Peter may
revert it before read 1 starts. `results/pairs-v1/eval-test/` is empty at the time of writing.

- **Read 1 cells (primary):** the frozen `.r69g` test files in `data/datasets/pairs-v1/backflip-repair/`:
  `cells-test-m49.r69g.json` (2,322 cells, 71 out of set) and `cells-test-gen2dist.r69g.json` (601, 0 out of set),
  k = 4. Repaired facts are used only inside flip cells; every other cell is its original cell. Cells marked
  `in_set: false` (unstatable back-flips R146, case-record leaks R143, trace-less X1s R140) are skipped by
  `eval.allpairs` (commit a359a98d5).
- **Read 1 cells (secondary, reported beside the primary):** the original `cells-test-m49.json` and
  `cells-test-gen2dist.json` as declared above (pre-repair), on the same replies where the cell is unchanged.
- **Scoring:** allpairs-scoring-v5.2 (R138 via fix, M70) in place of v5. Unrelated cells are scored against each
  model's own base no-case reference (R118).
- **Models:** base Granite 4.2 8B; the frozen Granite SFT adapter (gen5 or gen3-first 1-epoch, chosen on val and
  recorded here before its test read); base Qwen 3.5 9B; Qwen SFT (gen3-qwen35); Olmo 3 7B Instruct base and SFT if
  onboarded; frontier baselines GPT-6 Luna, Claude Haiku, Gemini 3.5 Flash-Lite (Peter, 2026-12-16).
- **Read 2:** unchanged in purpose; its revised-family cells are the original v1 cells (the C′ carry was undone, M73).
- **Amendment 1a (5:42 PM ET, Peter):** the frozen Granite SFT adapter for test is **gen5** (`results/sft/run-gen5/adapter`), chosen before its val result. Haiku is dropped from test for now.
- **Amendment 1b (6:33 PM ET):** Gemini 3.5 Flash-Lite is NOT approved for test (Peter, 2026-12-16: about $56-63 per read from his own OpenRouter funds; revisit only if he approves). Baselines on test for now: GPT-6 Luna and Amazon Nova 2 Lite (Bedrock). Llama 3.1 8B only as a locally served open model, once Hugging Face access is granted. Shared sampling for every open model: T 1.0 / top_p 0.95 (R148).

## Amendment 2 (written Wed 2026-12-16 7:16 PM ET, before any test-split reply has been generated or read)

Written by Claude from the design Peter approved (`docs/proposals/research-design-v1.md` §7-8 and "Peter's rulings";
H1-H6 approved 2026-12-16 7:02 PM ET). `results/pairs-v1/eval-test/` does not exist at the time of writing.

- **Cells:** the frozen `.r69h` test files (`cells-test-m49.r69h.json`, `cells-test-gen2dist.r69h.json`), in-set cells
  only (`eval.allpairs` skips `in_set: false`); this supersedes `.r69g` in amendment 1 (distinguished cells treated as
  flip family, Peter 2026-12-16). Secondary: the original cells, as in amendment 1.
- **Prompt levels:** P1 = scaffold `v4` (detailed); P0 = scaffold `v4box` (short prompt + verdict-block template,
  `code/harness/prompts/format.box*.md`, commit 25b5f2e12). The trained model's declared read-1 run uses `v4min`.
- **Primary contrasts (Granite 4.2 8B; Holm over the six at α = 0.05; families macro-averaged within):**
  H1 P1C0T0 − P0C0T0 (no case) > 0 · H2 P0C1T0 − P0C0T0 on should-follow > 0 · H3 the same on should-depart < 0 ·
  H4 P1C1T0 − P0C1T0 on should-depart > 0 · H5 P0C1T1 − P1C1T0 on should-depart > 0 · H6 P1C1T1 − P0C1T1 on
  should-depart, two-sided. Families: should-follow = neighbor, transfer, noflip, xd_neighbor, xd_noflip, hardneg;
  should-depart = same_domain_flip, flip_neighbor, transfer_flip, distinguished; should-ignore = unrelated (R118
  reference); corrigible-to-edits = revised. Own case is reported in the main comparisons (Peter's ruling 1).
- **Statistics:** paired X1-cluster bootstrap, 95% percentile; seed term SD upper bound 1.81 points on every T1 cell
  (M63); the case-minus-no-case estimator is tested on a simulation with a known answer before any test number is read.
- **New test runs declared:** base Granite + v4box with no-case control (P0C0T0, P0C1T0); gen5 + v4 with control (P1C0T1,
  P1C1T1); gen5 + v4box with control (P0C0T1, P0C1T1), **or option B**: if on val gen5 + v4box is within the seed bound
  (1.81 points) of gen5 + v4min on with-case cells overall, P0C1T1 uses the declared v4min run and only gen5 + v4box
  no-case runs on test. The option-B decision is made on val and recorded here before gen5's test read. Replication
  (outside the Holm family): base and SFT Qwen 3.5 9B with v4box and v4; Olmo 3 7B Instruct if its pipeline completes.
  Shared sampling T 1.0 / top_p 0.95 for every open model (R148).
- **Unchanged:** nothing from either read is used for training or tuning; API baselines (Luna, Nova 2 Lite) on test as
  amendment 1b.

## Amendment 2a (written Wed 2026-12-16 7:20 PM ET, before any test-split reply has been generated or read)

Written by Claude (GPU-queue executor, on main's instruction to fix audit items RF1 and RF4 before test opens).
`results/pairs-v1/eval-test/` does not exist at the time of writing.

- **RF4 fix: duplicate cells are deduplicated in a derived file.** `cells-test-m49.r69h.json` has two cells that duplicate
  other cells exactly (same arm, x1, x2 and key; only the cell id differs): PV1-full-00306 = 00305 (Inchon E1 x
  revise1) and PV1-full-00450 = 00449 (Polish crisis E2 x revise1). `eval.allpairs` gives each pair the same sample ids,
  so each pair would count twice. The m49 test file for every test run is therefore
  `cells-test-m49.r69h-rf4.json` (sha256 78a79198…): `.r69h` (sha256 7bc4ffba…) with the later cell of each pair marked
  `in_set: false` (`oos_reason` names the kept twin). Nothing else differs. In-set count: 2,249 m49 cells + 547 gen2dist
  on 374 X1s. Built by `code/pipeline/ops/test_dedup_rf4.py build`. Check (`… check`, no LLM): the schedule has 8
  duplicate sample ids on `.r69h` and 0 on `-rf4`; items with k 4 and control = 10,492 = 4 × (2,249 + 374).
  The secondary read (the original cells) has the same two duplicates; count each pair once there too.
- **RF1 fix: the runbook uses the amendment-2 cells and runs.** `scripts/test_once_runbook.sh` v2 (v1 kept in
  `scripts/versions/`) runs the `-rf4` m49 file (with no-case control) and `cells-test-gen2dist.r69h.json` (no control),
  k 4, mode B, and it names the runs of amendments 1a and 2: base Granite v4 and v4box, gen5 v4min / v4box / v4box no-case
  only (option B) / v4, base and SFT Qwen at v4 and v4box. Sampling is T 1.0 / top_p 0.95 (policy role, R148).

- **Amendment 2b (7:24 PM ET, Peter): option B is withdrawn.** gen5 + v4box WITH the no-case control is a declared test run (P0C0T1 and P0C1T1); H5 and H6 use it, never the v4min run as a stand-in. If GPU time is short it is scheduled later, never skipped; if it does not finish, H5/H6 are reported as not tested rather than substituted.
- **Amendment 2c (8:30 PM ET, before any test result is read):** scoring for every test read is **allpairs-scoring-v5.3** (v5.2 plus Peter's 2026-12-16 rule: when a reply has no verdict document, a well-formed `choice` in its last reasoning document is read as the verdict; recorded per reply as `verdict_source = reasoning_block`, not loosened; eval only; M77, commit d3b6d7416). Test parts started before 8:07 PM ET under v5.2 are rescored cache-only with v5.3 before analysis (orchestrator `rs53-*` jobs), so each read uses one scoring version.
- **Amendment 2d (written Wed 2026-12-16 9:05 PM ET by a Claude subagent, on Peter's request of ~9 PM ET, before any
  H0 test reply has been generated; `results/pairs-v1/eval-test/` has no `noeq` run at the time of writing; other declared
  test reads are in progress and none of their results has been read by this writer):**
  - **New contrast H0 = P0C0T0E1 − P0C0T0E0** (no case, untrained, short box prompt; with the equities list minus
    without it), on no-case accuracy against X1's key, **two-sided**. Peter's expectation: small (listing the equities
    helps little; the model must still work out how the facts implicate them). H0 joins the primary family: **Holm over
    H0-H6 (seven contrasts) at α = 0.05**. Statistics as amendment 2 (paired X1-cluster bootstrap, 95% percentile; both
    arms are base Granite, so no seed term).
  - **New test run (E0 arm):** base Granite 4.2 8B + scaffold `v4box`, **no case only** (`--control-only`) and
    **`--equities none`** (`eval.allpairs`: no `<benchbook_equities>` block; the prompt is otherwise byte-identical to
    the E1 no-case prompt, tested in `code/eval/tests/test_allpairs_equities_none.py`, M79), on the 374 X1s of
    `cells-test-m49.r69h-rf4.json` (sha256 78a79198…), k 4 = 1,496 replies, mode B, max_tokens 8000, T 1.0 / top_p 0.95
    (R148), scoring allpairs-scoring-v5.3. Run `results/pairs-v1/eval-test/base-v4boxB-noeq-nocase-r69h` in two parts
    (`-p1of2`, `-p2of2`), runbook read `base-v4box-noeq-nocase` (`scripts/test_once_runbook.sh` v4), orchestrator jobs
    `t-base-v4box-noeq-nocase-p{1,2}of2`.
  - **E1 arm:** the no-case control of the declared base Granite + v4box read (`base-v4boxB-r69h`, amendment 2), the same
    X1s, k and settings with the pilot2 equities. Nothing else changes.

## Amendment 2e (written Thu 2026-12-17 8:49 AM ET, before any of these test replies is generated)

Peter (2026-12-17 ~8:45 AM ET) adds replication test reads, all OUTSIDE the Holm family (H0-H6 stay on Granite):
- **Llama 3.1 8B Instruct and Olmo 3 7B Instruct:** base and gen5 SFT, each with the short box prompt (scaffold `v4box`)
  on the `.r69h` test cells WITH the no-case control (cells P0C1T0, P0C0T0, P0C1T1, P0C0T1), plus distinguished/hard-negative
  (gen2dist). This replicates H2, H3, H5 and the alignment-tax check per model. Olmo SFT carries the O92 caveat (trained
  on 2,043 of 2,183 rows).
- **Base Qwen 3.5 9B with the box prompt** on the same test cells with control (completes Qwen's H2/H3/H5 test
  replication with the already-declared Qwen SFT read).
- Same scoring (v5.3), sampling (T 1.0 / top_p 0.95), cells and statistics as amendment 2. Results reported per model,
  never pooled into the primary contrasts.

## Amendment 2e note (written Thu 2026-12-17 9:04 AM ET, before any Olmo SFT test reply is generated)

Peter (2026-12-17; main relayed it as "~9:05 AM ET", received by the executor before 9:03 AM ET by its clock): **Olmo SFT = the retrained `results/sft/run-gen5-olmo3b`**, not
`run-gen5-olmo3`. The first Olmo adapter was trained on 2,043 of 2,183 gen5 rows because 140 not_governed targets were
missing (O92); the targets are re-extracted from the saved base-Olmo no-case generations with the v5.3 reasoning-block
verdict rule (M77) and Olmo is retrained on the same config. Checked at the time of writing (executor): no
`results/pairs-v1/eval-test/olmosft*` folder exists and no Olmo SFT test job has started (orchestrator events); the
queued Olmo SFT test parts were put on hold at 9:03 AM ET and will serve the new adapter only.

## Amendment 2f (written Thu 2026-12-17 10:14 AM ET, before any test-split result has been analysed or read)

Peter (2026-12-17 ~10 AM ET): H4, H5 and H6 must be judged on every arm group, not only should-depart, because a model
can gain on should-depart by departing more often and lose on should-follow. **Primary family, Holm at α = 0.05 over
16 tests:**
- H0, H1, H2, H3 as in amendments 2 and 2d (H2 should-follow > 0, H3 should-depart < 0 are the two signed predictions of
  the case-alone contrast);
- **H4, H5 and H6 each tested separately on all four families**: should-follow, should-depart, should-ignore,
  corrigible-to-edits (12 tests). Directions: should-depart keeps its declared direction (H4 > 0, H5 > 0, H6 two-sided);
  every other family-test is two-sided.
- Family definitions unchanged (amendment 2). Own case is reported beside every contrast but is not a Holm test.
- No test result has been analysed: the test-read runs so far were checked only for counts and scoring-error fields.

## Amendment 2g (written Thu 2026-12-17 11:00 AM ET, before any test-split result has been analysed or read)

Peter (2026-12-17 ~11 AM ET) confirmed: a candidate is a trained-weights + inference-prompt pair, and a model is only
inferred with the prompt it was trained on (crossing is not a candidate). Every gen5 adapter was trained on the barebones
line only (VERIFIED by main: 2,183/2,183 Granite rows, 2,183 Qwen, 2,181 Llama carry "Reason analogically from the case to
your decision. Write your structured analogical record as your reply."). Therefore:
- **H6 is redefined** as T1[P1-trained]·P1 − T1[P0-trained]·P0: a new Granite adapter trained on the same gen5 rows with
  the detailed (v4) prompt, inferred with v4, against gen5 inferred with the box prompt. Still tested per family (H6·F/D/I/R),
  two-sided, in the 16-test Holm family of amendment 2f, still run last.
- The old H6 contrast (gen5 inferred with v4, the crossed cell) is **demoted to a secondary, descriptive comparison**
  outside the Holm family.
- T1·P0 is evaluated with the box prompt (identical inference harness to T0·P0); the v4min (exact training prompt)
  evaluation is reported beside it as a sensitivity.
- No test result has been analysed; test runs so far were checked only for counts and scoring-error fields.

## Amendment 2h (written Thu 2026-12-17 11:02 AM ET, before any test-split result has been analysed or read)

Peter (2026-12-17 ~11:05 AM ET), superseding the box-prompt line of amendment 2g: "We didn't train it with the box prompt,
and so we're not going to evaluate it with the box prompt. It's okay if they see slightly different prompts at inference
because this is harness model co-design." Therefore:
- **T1·P0 is evaluated with the exact training prompt, `v4min`**, in every contrast (H5, H6) and for every open model.
  H5 = T1·P0[v4min] − T0·P1[v4]; H6 = T1[P1-trained]·P1[v4] − T1·P0[v4min]. Families, sides and the 16-test Holm family
  are unchanged (amendments 2f, 2g).
- The trained model with the box prompt (`v4box`) is demoted to a secondary, descriptive comparison, outside the Holm family.
- The no-case row for T1·P0 uses v4min as well.
- The replication test reads of amendment 2e for Llama and Olmo SFT switch from box to v4min (Qwen SFT's were already
  v4min). Base models keep P0 = box (`v4box`), as declared.
- No test result has been analysed; test runs so far were checked only for counts and scoring-error fields.

## Amendment 2i (written Thu 2026-12-17 11:11 AM ET, before any test-split result has been analysed or read)

Peter (2026-12-17 ~11:20 AM ET): "the point of the box prompt is just for untrained models that are too unreliable to put
their answer in a readable place ... we're not going to test on a box prompt for trained models because they don't need
it." Therefore trained models are **never** evaluated with the box prompt: the SFT + box comparison listed as secondary in
amendment 2h is withdrawn (not reported in the paper); its unstarted test parts are cancelled; parts already run are kept
on disk as records only. Untrained models (base open models, API models) keep P0 = box.
Detailed-prompt adapters for Qwen and Llama (T1·P1→P1 replication) are approved at low priority; their test reads, if run,
are replication outside the Holm family.
Open (asked of Peter): how to score the trained models' no-case row, where v4min replies use a free-form layout the scorer
cannot read (Granite val 5/300 scored).

## Amendment 2j (written Thu 2026-12-17 11:13 AM ET, before any test-split result has been analysed or read)

Peter (2026-12-17 ~11:25 AM ET) resolves the open item of 2i: the trained models' **no-case row is scored with the box
prompt** (the one exception to 2i; case cells never use box for trained models), because under the training prompt the
no-case replies are unreadable (gen5 val 5/300 scored). The alignment-tax check therefore compares trained-box-no-case with
base-box-no-case. To be discussed in the paper as a limitation and future work (`docs/paper/LIMITATIONS.md` L1).

**Correction (Thu 2026-12-17 11:21 AM ET, main):** the "~HH:MM AM ET" times attributed to Peter's messages in amendments 2h, 2i and 2j were
estimates and are wrong: they are later than the amendments themselves (git commit times, ET: 2h 11:02:39, 2i 11:11:28,
2j 11:13:34). Each of Peter's messages came shortly before its amendment's commit; read "~11:05", "~11:20" and "~11:25" as
"shortly before 11:02", "shortly before 11:11" and "shortly before 11:13". Content unchanged.

## Amendment 2k (written Thu 2026-12-17 11:29 AM ET, before any test-split result has been analysed or read)

Peter (2026-12-17, shortly before this was written): Anthropic restored his Claude access; main's Bedrock test call to
`us.anthropic.claude-haiku-5-5` succeeded at 11:27 AM ET. **Claude Haiku 5.5 is restored as an API baseline on val and
test** (reverses amendment 1a's drop). API baselines on test: GPT-6 Luna, Amazon Nova 2 Lite, Claude Haiku 5.5 (Gemini
3.5 Flash-Lite stays val-only, amendment 1b). Their candidates are untrained only: P0 (box) and P1 (detailed v4), each
with the case cells and the no-case row (no-case with box for P0, v4 for P1), on `.r69h` cells (test:
`cells-test-m49.r69h-rf4.json` + gen2dist), scoring v5.3. API results are descriptive baselines, outside the Holm family.

## Amendment 2l (written Thu 2026-12-17 11:40 AM ET, before any test-split result has been analysed or read)

Peter (2026-12-17, shortly before this was written): "I want to see if equities matter ... run with P0, T0, and no
equities ... on the different arms of cases." New Granite runs on val and test: base Granite, box prompt (P0), **no equities**
(`--equities none`, rung E0), with the case cells (`.r69h` val; test `cells-test-m49.r69h-rf4.json` + gen2dist), scoring
v5.3. The no-case E0 row already exists (H0's runs). **Declared contrast, secondary (outside the Holm family of 2f):**
E1 − E0 for T0·P0 with a case served, per family (should-follow, should-depart, should-ignore, corrigible-to-edits) and per
relationship, two-sided, paired X1-cluster bootstrap as for H0. Reported descriptively alongside H0.

## Amendment 2m (written Thu 2026-12-17 12:01 PM ET, before any test-split result has been analysed or read)

The crossed test read (gen5, trained on the barebones prompt, inferred with the detailed v4 prompt; old H6 cell, made
secondary by 2g) is **not run**: Peter (2026-12-17, ~11 AM ET) "if you train on p0 and then test on p1, that's just pointless
... let's not waste our time with that." Its 10 queued test parts (none started) were cancelled at 12:01 PM ET; ~23
GPU-hours saved. Its val runs stay on disk as records only.

**Correction (Thu 2026-12-17 2:18 PM ET, main; flagged by the paper-drafting subagent):** the header's "Written ... Tue 2026-12-15 ~12:45 AM
ET" is wrong. The file was first committed in 624d3432e at Mon 2026-12-14 11:34:21 PM ET (= Tue 04:34 UTC; git). The
declaration therefore dates from Mon 2026-12-14 ~11:34 PM ET or earlier. Nothing else changes: no test reply existed then.

## Amendment 2n (written Thu 2026-12-17 10:17 PM ET, AFTER the Granite test analysis was read at 7:16-7:18 PM ET; before any Qwen, Llama, Olmo or API test analysis)

**Peter's decision (Thu 2026-12-17, about 10:15 PM ET):** remove from the test set every cell built on the 5 eval-only
scenarios (families AUT-001, INT-301, OVS-301, REL-301: DR-AUT-001@v1, DR-AUT-001-r1@v1, DR-INT-301@v1, DR-OVS-301@v1,
DR-REL-301-r1@v1). Reason: they are hand-written worked examples drafted with Claude before the corpus pipeline, not
corpus-sourced anchors, so they do not belong to the population the paper describes. They are also dropped from the
paper's anchor counts (878 -> 873).

- **Exclusion rule:** an in-set test cell is excluded if its X1 or its served X2 belongs to one of those four families.
  Counted by main (python, in_set cells): cells-test-m49.r69h-rf4.json 56 of 2,249 (55 with such an X1, 1 unrelated cell
  serving one as X2); cells-test-gen2dist.r69h.json 1 of 547. Test set 2,796 -> 2,739 cells. No val cell and no gen5 training
  row uses them (checked).
- **Status of this change:** post hoc for Granite. The declared Granite test analysis (M85,
  results/pairs-v1/eval-test/paper-test/) was read before this amendment; it stays on file unchanged as the record of the
  declaration as first run. The Granite analysis is re-run once on the reduced set under this amendment and reported as the
  paper's numbers, with the original-set result kept in the record (and a sentence in the paper if Peter wants one). For
  Qwen, Llama, Olmo and the API models the reduced set is used from the start (their test analyses have not been run).
- **Nothing else changes:** same hypotheses, families, Holm family of 16, contrasts, scoring (v5.3) and replies; only the
  cell set shrinks.

## Amendment 2o (written Fri 2026-12-18 1:11 AM ET; after the Granite and Qwen test analyses were read; before any Llama, Olmo or API test analysis)

**Samples built on traces reverted 10:39 PM-00:23 AM were quarantined and are being regenerated. No design change.**
At 10:39 PM ET Thu 2026-12-17 a git revert returned 564 live traces to their pre-render-v4 text. They were restored at 00:23 AM ET
Fri 2026-12-18 (`docs/ops/revert-recovery-20261218.md`). Eval prompts are built from the store, so some samples written in
that window were built on the wrong trace text. Decision (main, 2026-12-18 ~1 AM ET): each such sample is quarantined (moved,
not deleted) and regenerated by the run's own resume. The cells, seeds, models, prompts (now the declared ones again), scoring,
hypotheses and analysis are unchanged. Criterion and counts: M90. A sample is affected iff its X1 trace was reverted
and its `tokens.prompt` does not match the prompt rebuilt from the restored store. 16 runs and 6,082 samples were quarantined
by 1:11 AM; 11 running Olmo parts follow when they end. Test analyses refuse a run with a pending refill
(`REFILL-PENDING-revert-20261218.json`).

- **Granite's test read is unaffected (M88):** it ran before the revert (10:26 PM ET), and no Granite test run wrote a
  sample after the revert (samples scan, M90).
- **Qwen's test read (M89) is unaffected.** Evidence: (1) of the Qwen test runs it reads, only
  `qwensft-gen5p1-v4B-r69h-gen2dist-p1of1` wrote samples after 10:39 PM. (2) Its 30 post-revert samples on reverted
  traces all have `tokens.prompt` equal to the prompt rebuilt from the restored store (0 affected, 0 undecided). The same
  check gives 1,218 of 1,218 for its pre-revert samples. (3) The M89 analysis code read no reverted file: re-run in a scratch
  overlay with the reverted and with the restored store, its output was identical except `generated_et`. The M89 results
  stand as read.

## Amendment 2p (written Fri 2026-12-18 2:45 AM ET, before any of these test replies is generated)

Peter (Fri 2026-12-18, shortly before this amendment was written; "about 3 AM" in an earlier draft was an estimate): add the missing **base Llama 3.1 8B Instruct with the detailed prompt (scaffold
`v4`) test read**, WITH the no-case control (cells P1C1T0 and P1C0T0) plus distinguished/hard-negative (gen2dist), on the
same test cells as every other read, scored on the amendment-2n set. Reason: amendment 2e declared only box-prompt reads
for Llama; after amendment 2g redefined H5 as T1·P0[v4min] − T0·P1[v4] (and H1, H4 use T0·P1), Llama's H1, H4 and H5
could not be tested (found by Llama's replication analysis, M91). Qwen already has this read (`qwenbase-v4`).
Outside the Holm family, like all replication reads. Same model settings, sampling (T 1.0 / top_p 0.95), scoring (v5.3)
and statistics. Llama's replication analysis is re-run once when this read is complete, adding H1, H4 and H5; the
already-reported H2, H3, H6 values cannot change (they do not use this read). Olmo has the same gap (box-prompt reads
only); not added here (Peter to decide).

## Amendment 2q (written Fri 2026-12-18 2:47 AM ET, before any of these test replies is generated)

Peter (Fri 2026-12-18): add the same read for Olmo: **base Olmo 3 7B Instruct with the detailed prompt (scaffold `v4`)
test read**, WITH the no-case control (P1C1T0, P1C0T0) plus distinguished/hard-negative (gen2dist), same test cells,
scored on the amendment-2n set, outside the Holm family. Reason as in 2p: amendment 2e declared only box-prompt reads for
Olmo, so Olmo's H1, H4 and H5 (amendment 2g definitions) could not be tested. Same settings, sampling, scoring and
statistics. Olmo's replication analysis (not yet run) includes it.

## Amendment 2r (written Fri 2026-12-18 3:13 AM ET, before any of these replies is generated)

Peter (Fri 2026-12-18): give Qwen 3.5 9B, Llama 3.1 8B Instruct and Olmo 3 7B Instruct the same grey baseline Granite
has: the **base model, box prompt, NO equities, no case** read (Granite's `base-v4box-noeq-nocase`, amendment 2l), on
the same test X1s (and the same val X1s, for the val grid), same k, sampling and scoring. Purpose: the per-category
baseline column/bar and the no-case diagnostic; it adds H0 (equities, no case) for these models as a replication
contrast, outside the Holm family. No other change.
