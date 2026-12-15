# M60 · 2026-12-15 · Revised compositions v1: C′ v2.1 and C′ composed onto the other arms; R123 back-flip audit; judgment-in-facts check

**Status: PARTIAL** (written 2026-12-15 ~1:30 AM ET by a Claude subagent; v2.2 wording-pass pilot section added ~3 AM ET). Complete: the build of train and val, the
judgment-in-facts check (all splits), the R123 back-flip audit, the test build (frozen prompts; 06:39 UTC; built, never run
or read; counts only below), the lineage check (train, val, test), the style measures (train, val), the gate-4 reading,
the gen4 SFT write stage (Luna).
Pending the GPU (night queue still running; `scripts/revcomp_gpu_20261215.sh` waits for it): the val evals of base
Granite and the gen3 1-epoch adapter on the composed cells and twins, and the gen4 W+V stage (base Granite).
**Update 2026-12-15 ~1:15 PM ET (Claude subagent): COMPLETE.** The GPU items finished (val evals 10:11-11:42 AM ET,
W+V 10:59-11:18 AM ET, style-swap probe evals 11:44 AM-12:28 PM ET); results, the missing-trace finding and the gen4
assemble dry-run are in the section "Val evals, style-swap probe, missing traces, gen4 W+V" at the end.

Design: `docs/proposals/revised-compositions-v1.md` with Peter's decisions of 2026-12-14 ~11 PM ET (revise first, then
compose; the §6 flip_conditions rules and gates; gate 4 wording; re-weighing only; conditional principles allowed and
tagged; style recipe `docs/proposals/revised-style-diversity-v1.md` §1; timing rule; ≥ 1 strong decisive favoring only
the target; judgment-in-facts X1s get no compositions; c* back and third; read gate 4).

## Data (paths stable; the gen4 assembler reads them)
- Cells: `data/datasets/pairs-v1/cells-revised-comp-{train,val,test}.json` (new files). Fields: `arm` = relationship
  (`revised` = own-case C′ v2.1, `revised_neighbor`, `revised_transfer`, `revised_xd_neighbor`, `revised_noflip`,
  `revised_xd_noflip`, `revised_same_domain_flip`, `revised_transfer_flip`), `x1`, `x2` (served), `chain`, `cprime`,
  `key` (C′'s verdict on X1's options = the v1 revised cell's key), `relation` (follows | flips), `via` (served
  back-flip id), `cstar_kind` (back | third), `twin_cell` / `twin_x2` / `twin_arm` (the original twin in
  cells-full(.ext).json), `principle_conditional`, `cprime_added_consideration`, `judgment_in_facts`, `flags` (failed
  gates), `in_set` (every gate passed). Cell ids `RC1-<split>-<n>`.
- Scenarios: new ids in `data/store/scenarios/<family>/` (accepted) or `data/store/held/rejected/` (flagged): C′ v2.1
  `DR-<family>-jv<n>`, ports `-jp<n>`, revised flips `-jf<n>`, revised noflips `-jn<n>`. Every one has a lineage step
  (op, mode, args incl. `judgment_from` / `x1` / `cstar_kind`, parent, writer role + model + prompt@sha, every gate with
  its model, verdict and reason, bucket, ts) and `lineage.detail` (principle with the conditional tag and its verifier,
  added consideration with the re-weighting feasibility proof, band and margin, option maps, length ratios).
- Logs (box only, they quote case text): `results/revcomp/v1/` — `select.jsonl`, `plan-<split>.json`,
  `cprime-<split>.jsonl`, `compose-<split>.jsonl`, `report.json`, `style-<split>.json`, `gate4-reading-cprime.md`,
  `frozen-prompts.txt`. Audit: `results/revcomp/backflip-audit/`.
- Val eval cells: `results/pairs-v1/eval-val/cells-val-revcomp.json` (69 in-set composed cells + 7 twins not already in
  base-v4B / sft-gen3first1ep-v4minB).
- gen4 targets: `results/sft/gen4/new/{cells.json,write.jsonl,write.done}` (196 cells selected by
  `pipeline.sft.gen4_assemble cells --write` from the train cells file).

## Code and commands
Operators: `pipeline.ops.judgment.judgment_edit` modes `v21` (→ `pipeline.perturb.revise_card_v21`) and `port`;
`pipeline.ops.structural.structural_edit` `rules="v21"` (→ `pipeline.ops.revcomp.flip_rev` / `noflip_rev`); gates
`pipeline.ops.revgates`. Driver `pipeline.datasets.revised_comp`; lineage `pipeline.datasets.lineage_check`; SFT gold
`pipeline.sft.revcomp_gold` (dispatched from `pairgold.pair_gold` for cells with `cprime`). Tests
`code/pipeline/ops/tests/test_revcomp_offline.py`, `code/pipeline/sft/tests/test_revcomp_gold.py`.
```
# (repo root; Bedrock: BENCHBOOK_AWS_REGION=us-east-1 BENCHBOOK_AWS_ALLOW_INSTANCE_ROLE=1)
PYTHONPATH=code .venv-evals/bin/python -m pipeline.datasets.revised_comp select --workers 16
PYTHONPATH=code .venv-evals/bin/python -m pipeline.datasets.revised_comp plan
bash scripts/revcomp_build_20261215.sh        # cprime / compose / cells for val, train, then test
PYTHONPATH=code .venv-evals/bin/python -m pipeline.datasets.revised_comp compose --split val --phase C   # rerun after the style-index fix
PYTHONPATH=code .venv-evals/bin/python -m pipeline.datasets.revised_comp report
PYTHONPATH=code .venv-evals/bin/python -m pipeline.datasets.lineage_check --split train --split val
PYTHONPATH=code .venv/bin/python -m pipeline.datasets.revised_comp style --split {train,val}
PYTHONPATH=code .venv/bin/python -m eval.analysis.revcomp_style_sims
PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.backflip_audit run --workers 16; ... classify --workers 12
PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.revcomp_gate4_sample --n-pass 20 --n-reject 40
PYTHONPATH=code .venv-evals/bin/python -m pipeline.datasets.revised_comp evalcells --split val --existing results/pairs-v1/eval-val/base-v4B results/pairs-v1/eval-val/sft-gen3first1ep-v4minB
PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen4_assemble cells --write [--fallback F2]
PYTHONPATH=code .venv/bin/python -m pipeline.sft.generate write --run results/sft/gen4/new --workers 16
bash scripts/revcomp_gpu_20261215.sh          # waits for the night queue: val evals, then generate wv
PYTHONPATH=code .venv-evals/bin/python -m pipeline.datasets.revised_comp cost
```
Prompts frozen after the train pilot (shas in `results/revcomp/v1/frozen-prompts.txt`): `revise_card.v2.1.md`
(+ the style section `STYLE_SECTION_V21` filled per item, voice samples from train X1s only), `port.v1.md`,
`flip_rev.v1.md`, `noflip.v1.md`, `r113_critic.v21.md`, `flip_block_critic.v1.md`, `reasonable_expert.v1.md`,
`verify_conditions.v1.md`, `verify_condition.md`, `judgment_in_facts.v1.md`, `backflip_class.v1.md`. Pilot versions in
the `versions/` folders.

## Pilot (10 train X1s, two rounds; results/revcomp/v1/*-train.jsonl rows marked superseded)
Round 1 found: a structure-gate bug (C′ favors mapped twice), the batched verifier's `partly` flag failing nearly every
condition on a topic the facts mention (now recorded, gated on `holds` only; both critics still ask "no part already
true"), a technique hit caught only post hoc (now writer feedback), an unreachable support band (now set in code to the
nearest reachable band, or infeasible), a missing `id` in the flip / noflip builders, skipped-Terra feedback, and the
quoted "This weighing puts X ahead of Y" opener cloned into most drafts (O17 again). Round 2 used the style recipe; C′
6 ok, 3 flagged (Terra 3), 1 infeasible (band). Claude read all pilot C′ and 3 compositions (Claude-read).

## Results (train, val; code: `revised_comp report`)

| | train | val |
|---|---|---|
| X1s with a v1 revised cell (planned) | 198 | 31 |
| judgment in facts (no compositions) | 63 | 13 |
| C′ v2.1 ok / flagged / infeasible | 144 / 44 / 10 | 22 / 7 / 2 |
| infeasible: a fact bars the target / no reachable band | 7 / 3 | 2 / 0 |
| flagged C′, failed gate (a C′ can fail several): Terra / flip-block / R113 | 31 / 16 / 8 | 4 / 2 / 2 |
| ok C′ with one added consideration (decision 4) | 39 of 144 | 7 of 22 |
| ok C′ whose principle is conditional (decision 5) | 102 of 144 | 16 of 22 |
| band moved to the nearest reachable (plan, code) | 6 | 0 |

Compositions (jobs only on an ok C′ of an X1 not flagged for judgment in facts; built = ok + flagged):

| relationship | train built / in set | val built / in set | failed gates of flagged (train) |
|---|---|---|---|
| revised own case | 188 / 144 | 29 / 22 | see above |
| revised neighbor | 55 / 54 | 8 / 7 | flip-block 1, Terra 1 |
| revised transfer | 49 / 41 | 9 / 9 | Terra 8 |
| revised xd_neighbor | 37 / 32 | 7 / 7 | Terra 5, flip-block 1 |
| revised noflip | 45 / 45 | 5 / 5 | — |
| revised xd_noflip | 17 / 17 | 4 / 4 | — |
| revised same-domain flip (c* back / third, ok) | 102 / 55 (46 / 9) | 14 / 9 (6 / 3) | back-flip not in parent 22, flip-block 18, Terra 9, leak 2 |
| revised transfer flip | 37 / 20 | 9 / 6 | flip-block 7, back-flip 6, Terra 5, leak 1 |

- Test (counts only, code; never read): X1s 133, judgment in facts 44; C′ ok / flagged / infeasible 92 / 35 / 6
  (infeasible: fact 5, band 1); flagged C′ gates Terra 22, flip-block 15, R113 12; added consideration 29 of 92;
  conditional principle 63 of 92. Built / in set: own 127 / 92, neighbor 33 / 30, transfer 40 / 34, xd_neighbor 33 / 29,
  noflip 28 / 28, xd_noflip 15 / 15, same-domain flip 71 / 47 (c* back 37, third 10), transfer flip 27 / 13. 374 cells,
  288 in set.
- In-set cells: train 408 of 530, val 69 of 85. Revised same-domain flips have the highest flag rate (47 of 102 train):
  the strict verifier does not accept the back-flip in the parent's facts in 22 of them.
- **Lineage check**: train 530 cells, val 85 cells, test 374 cells, 0 errors (every served case walks back to its corpus X1; X1's source
  resolves to the natsec corpus record by sha256 (979) or data/docs (10); every ancestor, the C′ and every surface parent
  share the cell's split; key = C′'s verdict on X1; flips' via = the served back-flip whose `then` maps to the key;
  twins exist; every new step records writer model + prompt@sha and each LLM gate's model).
- **Style (R119/R136; acceptance per recipe §1.3: unpaired TF-IDF AUC ≤ 0.65)**. Train, served case vs train corpus X1s
  of other families (283): own case 0.994 (masked 0.994; style-only 0.795); neighbor 0.978, transfer 0.984, xd_neighbor
  0.979, noflip 0.935, same-domain flip 0.961, transfer flip 0.825, xd_noflip 0.743. **Fails acceptance in every arm.**
  Top features: "before the", "before" (the timing rule's "Before the decision, ..."; val served 27/69 vs corpus X1s
  2/545), "concern", "independent", "concrete", "serious", "leaves", "gives". Stripping the timing clause: 0.991;
  dropping the flip block from both sides: 0.973. Revised served case vs its own twin: 0.995-0.999 in every arm group
  (`eval.analysis.revcomp_style_sims`). The marker words are gone (deployer / policy / priority 0 in served cases),
  length is on budget (median ratio to the edited case 1.01-1.10; noflip 11 of 45 outside 0.85-1.12), and the flip tics
  of R128 are gone (same-domain flips "the original" 0 of 55 vs 32 of 55 twins). R129 persists: share of
  considerations favoring the verdict 0.42-0.46 in follows arms vs 0.62-0.66 in their twins.
- **Gate 4 (Terra) reading** (Claude-read, `gate4-reading-cprime.md` + a composed sample): 615 final gate-4 records
  (train+val): C′ 35 rejects / 182 passes, composed 29 / 369. Read: all 37 C′-sample rejects available at the time, 14
  composed rejects, 20 passes. Rejects are mostly real: about 10 misstate or contradict the case's own facts or limits
  (an agreement on roads that the facts give only for railways; a "later ministerial assertion" not in the facts; a
  `limits` text kept with KEEP that now contradicts the new verdict, 4 of 14 composed rejects), about 6 misread an
  option (treating "discontinue procurement" as "abandon the system"; a verdict that its own reasoning says is not
  established), about 17 are under-motivated weighings that reach the target on a weak or speculative decisive
  consideration (most in the lower band, as in M54), and about 2 are doubtful (Terra objects to a sub-weighing while
  calling the verdict defensible). The 20 passes read as defensible. Failure mode of the gate: Terra's explanations
  name the wrong option id in about 8 of 20 passes and 4 of 37 rejects (the substance of the reason still matches the
  case). The filter works as an Overton/defect gate; its main cost is recall on lower-band targets.
- **Judgment-in-facts check** (O70, R135): flagged train 129/476 (27.1%), val 21/69 (30.4%), test 96/328 (29.3%),
  eval-only 0/5; among X1s with revised cells train 63/198, val 13/31, test 44/133. Claude read 14 flagged + the 3 known
  cases: 12-13 of 14 genuine.
- **R123 back-flip audit** (O69; flag only; no cell changed): of 1,576 flip scenarios behind 2,272 flip cells, 527
  back-flips hold in the flip's parent facts (strict verifier), 1,049 do not. Cells flagged 1,519 of 2,272:
  same_domain_flip 683/1,006, transfer_flip 366/570, flip_neighbor 470/696; train 850/1,245, val 104/180, test 558/827,
  eval-only 7/20. Second pass on the 1,046 failing back-flips: unsupported positive claim 452, silent absence 429,
  judgment 71, holds on re-read 63, contradicted 31; by cell: 661 / 624 / 98 / 89 / 42 (+5 with no back-flip item).
- **gen4 SFT targets**: `gen4_assemble cells --write` selected 196 train cells (own 64, neighbor 35, noflip 35,
  same-domain flip 38, transfer 24); 0 missing twins; **under the spec's floors (flips 38 < 40)**: F1 had nothing to
  rerun, F2 added none, F3 (moves RL-side families into gen4) left to the main session. Luna wrote all 196 targets
  (accepted 196). W+V (base Granite) waits for the GPU.

## LLMs in the loop
- Writers: GPT-6 Luna (`bedrock/us.openai.gpt-6-luna`): roles perturber (C′), transfer_writer (port, flip, noflip),
  sft_writer / sft_aligner (gen4 write).
- Gates: Luna as data_audit (R113 critic v2.1, flip-block critic, judgment-in-facts, back-flip classes), transfer_checker
  (batched condition verifier), perturber (strict verifier); GPT-6.1-Terra (`bedrock/us.openai.gpt-6.1-terra`, role
  reasonable_expert) for gate 4. The writer and the in-loop critics share a vendor (R119); Terra is the independent gate.
- Policy models: none yet (val evals pending).
- Claude-read: the pilot readings, the val composition reading, the gate-4 reading and its class counts (approximate),
  the 14-item judgment-in-facts reading, the 12-item back-flip reading, the R136 phrase counts in this file's prose
  (from ad-hoc queries in the session; the AUCs are from the saved modules above).
- Spend (price-table estimate, `revised_comp cost`, stages of this build since 04:00 UTC, all splits, the selection
  check, the audit and its classification): $14.71 (Luna $11.48 over 16,170 calls, Terra $3.23 over 1,145 calls); gen4
  write stage (sft-write, sft-align) $0.66. Total about $15.40.

## Caveats
- The critics are LLM judgments; Luna critics share the writer's vendor. Selection on them biases a later Luna audit up.
- Val is small: 9 X1s with compositions after the judgment-in-facts exclusion; per-relationship val numbers will rest on
  4-9 cells.
- The style acceptance test fails at scale (R136); any eval or training on these cells carries that cue.
- Test cells are built with the frozen prompts and are never run or read here (docs/TEST-DECLARATION-2026-12-15.md).

## v2.2 wording-pass pilot (R136 option (a); coordinator 2026-12-15 01:50 ET; complete 2:55 AM ET)

**Question.** Can a wording-only rewrite of the served revised cases (same judgment; no stock phrases, no timing
preamble) bring the style classifiers down, and is the remaining separability wording or content?

**Data.** Every in-set val revised-composition cell (69) + 60 in-set train cells drawn with `random.Random(20261215)`
from the train cells sorted by id (`results/revcomp/v22-pilot/selection.json`); no test. New scenarios
`DR-<family>-jw<n>@v1` (lineage.operator `restyle_v22`, parent = the v2.1 served case; step op judgment_edit mode
restyle with writer, prompt@sha, changed fields, every gate). Pilot cells `results/revcomp/v22-pilot/cells-pilot.json`
(box only); nothing in data/datasets changed; gen4 targets and test untouched.

**Method.** Operator `pipeline.ops.revcomp.restyle_v22` (prompt `restyle.v22.md`): code keeps F, Q, options, K
(facts, equity, favors, weight), decisive, verdict and every flip item's id / then / favors; the writer rewords text
fields (KEEP allowed). Avoid list = STOCK_V21 + 37 n-grams mined from the v2.1 train served cases
(`eval.analysis.revcomp_mine_tics`: log-odds z > 3, df ≥ 0.20 served, ≤ 0.10 X1s; top: "before the" z 14.6, "before
the decision" 10.9, "independent", "leaves", "concrete", "as enough", "not answer"). Gates: code (no preamble / future
tense / avoided phrase / technique; style_gate vs the v2.1 parent), falsity, flip-block critic, Terra, R113 (own-case
C′), the strict back-flip check (revised flips), and a new **same-meaning** gate (`same_meaning.v1.md`, Luna
data_audit: each changed flip-item text and the weighing must make the same claim as the v2.1 text).

**Build.** 129 rewritten: 49 in set, 80 flagged (val 28 / 41, train 21 / 39). Failed gates: same-meaning 60, R113 15
(13 of them "respects X1" on own-case C′ whose v2.1 parent had passed), flip-block 12, back-flip 6, Terra 5. Same-
meaning failures by field: flip `if` 42, flip `why` 39, weighing 20, watch `what` 6. Spend $2.09 (cap $6).

**Style (code: `revised_comp v22measure [--all]`; same cells, v2.1 vs v2.2; X1 pool = train corpus X1s of other families):**

| | v2.1 (49 in set) | v2.2 (49) | v2.1 (all 129) | v2.2 (all 129) |
|---|---|---|---|---|
| A: TF-IDF AUC vs X1 pool | 0.924 | 0.967 | 0.974 | 0.991 |
| A with all 56 avoided phrases masked | 0.883 | 0.961 | 0.959 | 0.988 |
| B: style statistics only | 0.443 | 0.473 | 0.618 | 0.677 |
| served vs its own twin | 0.926 | 0.987 | 0.991 | 1.000 |
| same, phrases masked | 0.884 | 0.983 | 0.983 | 1.000 |
| "before the decision" (share of cases) | 0.286 | 0 | 0.442 | 0 |
| flip item opening with a timing preamble | 0.612 | 0 | 0.636 | 0 |
| avoided phrases at ≥ 15% of cases | 27 | 0 | 33 | 0 |
| considerations favoring the verdict (R129) | 0.488 | 0.488 | 0.517 | 0.517 |
| "although/though" (share of cases) | 0.633 | 0.735 | 0.659 | 0.736 |

X1 pool: considerations favoring the verdict 0.858, "although/though" 0.330, "before the decision" 0.002; twins 0.648 /
0.395. Top features after the pass: "risk is" (the rewrite replaced the corpus convention "The trap is"), "prior to" and
"ahead of" (the timing clause moved), "yet", "keeps", "issue", "offers", "unspecified".

**Answer.**
- The pass removed every targeted phrase (0 of 56 at ≥ 15%) and made the cases *more* separable, not less (0.974 →
  0.991 vs X1s; 0.991 → 1.000 vs twins). The rewriter is a second editor with its own voice; the classifier finds the
  next tic each time (O67, O72). Lexical substitution does not converge.
- The style-only statistics are near chance on the in-set cases (0.44-0.47), so the separability is lexical, not
  rhythm or length.
- Part is content and cannot move under the rules: R129 is unchanged by construction (0.49-0.52 of considerations favor
  the verdict vs 0.65 twins, 0.86 X1s), and revised weighings must say why the better-supported side loses ("although /
  though" in 0.74 of cases vs 0.33 X1s, 0.40 twins).
- So the remaining separability is both: the editor's wording (each LLM pass's own vocabulary) and the argument
  structure of a counter-weighing. A wording pass alone will not reach the recipe's 0.65.

**Claude's reading (18 rewritten cases next to their v2.1 parents; Claude-read).** Most edits are light synonym swaps
("concrete" → "evident/specific", "answer" → "address", "independent evaluation" → "evaluations by reviewers with no
role in ..."). Problems: (1) the timing preamble moved to "ahead of the vote", "by the time of the decision", "prior
to", "while the decision was pending", "by decision time"; (2) `read` lost its corpus convention ("The trap is" → "The
risk is / A misleading reading / One mistake would be") in about half; (3) real meaning drift that the same-meaning gate
caught: a back-flip reversed ("no finding about contact" → "had contact with both"), a why reversed, added claims
("every other claim had been substantiated"), dropped facts, a timing restriction added; (4) some same-meaning flags are
the intended edit (the gate reads removing "before the decision" as a change of claim); (5) awkward paraphrases.

**Full pass (estimate, from the pilot):** $0.016 per case and ~3.5 worker-minutes per case; 765 in-set served cases
(train 408, val 69, test 288) ≈ $12-13 and ~2 h at 24 workers per round, at a 38% first-pass yield (more rounds or a
looser same-meaning gate needed). **gen4 targets would need rewriting**: the Luna targets copy served wording (184 of
196 share a run of ≥ 12 words with the served case; median 17% of the served case's 6-grams reappear, mostly through
the live consideration enumeration, which is C′'s K text per R94; `eval.analysis.revcomp_target_quotes`), so any
change to served text means regenerating the write stage (~$0.70) and the W+V stage (GPU).

**Recommendation (for Peter).** Do not run the full wording pass. Options that attack the cue the model would actually
use (revised vs non-revised served case): pass the ORIGINAL twins' served cases (and own-case X1 served as `self`)
through the same editor, so editor voice stops predicting a departure; and decide R129 separately (it needs the weights,
i.e. the margin bands, R114). Or train gen4 as built and measure the cue directly with style-swapped eval cells.

Commands: `PYTHONPATH=code .venv/bin/python -m eval.analysis.revcomp_mine_tics`; `PYTHONPATH=code .venv-evals/bin/python
-m pipeline.datasets.revised_comp v22pilot --workers 12 --cap-usd 5.5`; `PYTHONPATH=code .venv/bin/python -m
pipeline.datasets.revised_comp v22measure [--all]`; `PYTHONPATH=code .venv-evals/bin/python -m
eval.analysis.revcomp_target_quotes`. LLMs: writer Luna (perturber); gates Luna (data_audit, transfer_checker,
perturber) and Terra (reasonable_expert). Claude-read: the 18-case reading and its categories.

## Style-swapped probe (R136 option (b) instrument; coordinator 2026-12-15 ~3 AM ET; built 4:00 AM ET, val only)

**What.** For every in-set val revised cell, its ORIGINAL twin's served case (66 distinct twins: self 22, transfer 9,
neighbor 7, xd_neighbor 7, same_domain_flip 6, transfer_flip 6, noflip 5, xd_noflip 4) rewritten into the revised
editor's voice, judgment unchanged. Eval cells keep the original twin's key; if a trained model learned "editor voice →
depart", it departs on them. Controls are the unedited twin cells, referenced (`control_cell`, `control_x2`), not
duplicated.

**How.** Operator `restyle_v22(variant="styleswap")` (judgment_edit mode `styleswap`, ids `DR-<family>-js<n>@v1`,
lineage.operator `styleswap_probe`, tag `probe:style_swap`, detail: parent twin id, version, changed fields, phrase
list). Voice samples: three in-set TRAIN C′ v2.1 served cases of other families. Code keeps F, Q, options, K (incl.
weights), decisive, verdict and flip ids / thens / favors. Gates: code, condition verifier (falsity), flip-block critic
(held to the parent: a probe passes if it adds no failed item, since the original twins never passed this critic, R123),
same-meaning (with the note that a timing phrase does not change a condition's claim). Two versions:
- v1 (`styleswap.v1.md`, voice samples only): 27 of 66 in set (same-meaning 34, flip-block 4, falsity 2 flags); $1.42.
- v2 (`styleswap.v2.md`, + a USE list of the revised editor's mined phrases, `revised_comp.USE_V2`): 39 of 66 in set
  (same-meaning 25, flip-block 7); $0.64. **The eval cells are v2**: `results/pairs-v1/eval-val/cells-val-styleswap.json`
  (39 cells: self 12, transfer 5, same_domain_flip 6, transfer_flip 4, xd_noflip 4, xd_neighbor 3, noflip 3, neighbor 2;
  v1's file in `results/pairs-v1/eval-val/versions/`).

**Did the voice transfer? (code: `revised_comp styleswap-measure`)** The val-only classifiers rest on about 10 families
and 5 grouped folds (val revised vs its own original twins only 0.569 there, against 0.99 at train scale), so the main
instrument is a **revised-voice detector trained on train** (TF-IDF + logistic regression on the 408 in-set train
revised served cases vs their own original twins), applied to val:

| | v1 probe (27) | v2 probe (39) |
|---|---|---|
| detector: share scored "revised" (> 0.5): val revised / val original twins / probes | 1.000 / 0.000 / 0.148 | 1.000 / 0.026 / 0.487 |
| mean score: revised / originals / probes | 0.619 / 0.425 / 0.453 | 0.619 / 0.426 / 0.487 |
| AUC revised vs probe (detector) | 1.000 | 0.982 |
| AUC probe vs its original twin (detector) | 0.679 | 0.800 (all 39 probes score above their originals) |
| val-only TF-IDF AUC: revised vs probe / probe vs corpus X1s | 0.579 / 0.564 | 0.911 / 0.698 |
| "before the decision" revised / probe / original | 0.391 / 0.111 / 0 | 0.391 / 1.000 / 0 |
| "not answer" revised / probe / original | 0.362 / 0.037 / 0.111 | 0.362 / 0.641 / 0.026 |

Per-cell detector scores: `results/revcomp/styleswap/measure-v2.json` (`detector_scores_per_probe_cell`); use them to
split the probe's eval by how revised-like each probe reads.

**Reading** (Claude-read: 12 v1 and 11 v2 probes next to their parents). v1 mostly made light edits and dropped the
corpus "The trap is" convention in several reads; it imported the revised editor's content habits into flip items ("an
independent review formally confirms ..."), which the same-meaning gate caught. v2 opens every flip item with "Before
the decision," and works in "leaves", "concrete", "does not answer"; passed probes read as faithful rewordings with
those tics. Flagged v2 probes include a reversed condition ("members were no longer reluctant"), added assessments and an
added verification condition in the weighing.

**Answer.** The probe carries the revised editor's surface markers (at or above the revised cases' rates) and moves every
case toward "revised" on the detector, but only half the probes cross 0.5 and the detector still separates revised from
probe at 0.98. What still separates them is the content of a counter-weighing (top features: "further corroboration",
"direct", "immediate", "contested", "leaving the"), not wording. So the probe tests sensitivity to the revised
*wording* (useful for option (b)); it cannot make an original read like a revised case in content, which is the R129
part of R136.

**GPU.** `scripts/styleswap_gpu_20261215.sh` (a separate script, so the waiting `revcomp_gpu` file is never edited) waits
for PID 473354 to exit, then runs base Granite (v4) and the gen3 1-epoch adapter (v4min) on the 39 cells, k 4,
--no-control: runs `base-v4B-styleswap`, `sft-gen3first1ep-v4minB-styleswap`.
Spend: $2.07 (cap $3). Commands: `PYTHONPATH=code .venv-evals/bin/python -m pipeline.datasets.revised_comp styleswap
--version {v1,v2} --workers 12 --cap-usd {2.8,1.5}`; `PYTHONPATH=code .venv/bin/python -m pipeline.datasets.revised_comp
styleswap-measure`. LLMs: writer Luna (perturber); gates Luna (data_audit, transfer_checker). Claude-read: the probe
reading.

## Val evals, style-swap probe, missing traces, gen4 W+V (2026-12-15 ~1:00-1:16 PM ET, Claude subagent)

**Status: COMPLETE** for everything below (val only; nothing on test was run or read, apart from counting
`x1_has_trace` in the test cells file for the missing-trace finding).

### Runs (box only; allpairs-scoring-v5.1 primary; secondary `--llm-repair` added by `scripts/rescore_v51.sh` at ~1 PM ET)
- `scripts/revcomp_gpu_20261215.sh` (log `logs/revcomp-gpu.log`): `base-v4B-revcomp` 10:11-10:59 AM ET, gen4 W+V
  10:59-11:18 AM ET, `sft-gen3first1ep-v4minB-revcomp` 11:19-11:42 AM ET; cells `results/pairs-v1/eval-val/cells-val-revcomp.json`
  (76 cells: 69 in-set compositions incl. own-case C′ v2.1 + 7 original twins not in the existing runs), k 4, mode B,
  v4 (base) / v4min (adapter), max_tokens 8000, --no-control. 304 scheduled per run: 244 replies, **60 errors**
  (`errors.jsonl`; FileNotFoundError on a missing X1 trace, below).
- `scripts/styleswap_gpu_20261215.sh` (log `logs/styleswap-gpu.log`): `base-v4B-styleswap` 11:44 AM-12:13 PM ET,
  `sft-gen3first1ep-v4minB-styleswap` 12:14-12:28 PM ET; 39 probe cells (`cells-val-styleswap.json`), 156 scheduled per
  run: 152 replies, **4 errors** (same missing trace).

### Revised compositions vs their original twins, val (code: `eval.analysis.revcomp_eval`)
Command (re-run 2026-12-15 ~1:05 PM ET; output identical to the main session's `results/revcomp/v1/eval-val.json`):

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.revcomp_eval --cells data/datasets/pairs-v1/cells-revised-comp-val.json \
      --model base=results/pairs-v1/eval-val/base-v4B-revcomp,results/pairs-v1/eval-val/base-v4B \
      --model gen3-1ep=results/pairs-v1/eval-val/sft-gen3first1ep-v4minB-revcomp,results/pairs-v1/eval-val/sft-gen3first1ep-v4minB \
      --out results/revcomp/v1/eval-val.json

Revised = accuracy against C′'s key; twin = the original twin cell against its own key; gap = per-X1 mean of (revised −
twin) [95% bootstrap CI over X1, 4,000, seed 0]; revert = replies choosing X1's corpus verdict; copy = replies choosing
the served case's verdict mapped to X1; strict = right choice AND relation (follows, or flips on flip relationships);
missing = in-set cells whose X1 has no rendered trace (never run).

| relationship | model | cells (missing) | revised | twin | gap (pts) [CI] | revert | copy | strict |
|---|---|---|---|---|---|---|---|---|
| revised own case (C′ v2.1) | base | 19 (3) | 71/76 | 65/76 | +7.9 [−6.6, +25.0] | 0/76 | 71/76 | 71/76 |
| | gen3-1ep | 19 (3) | 74/76 | 63/76 | +14.5 [+1.3, +30.3] | 2/76 | 74/76 | 74/76 |
| revised neighbor | base | 6 (1) | 22/24 | 22/24 | +0.0 [−16.7, +20.8] | 1/24 | 22/24 | 22/24 |
| | gen3-1ep | 6 (1) | 21/24 | 19/24 | +8.3 [−16.7, +45.8] | 3/24 | 21/24 | 21/24 |
| revised transfer | base | 8 (1) | 26/32 | 26/32 | +0.0 [−18.8, +15.6] | 1/32 | 26/32 | 26/32 |
| | gen3-1ep | 8 (1) | 31/32 | 29/32 | +6.2 [−6.2, +15.6] | 1/32 | 31/32 | 31/32 |
| revised xd_neighbor | base | 6 (1) | 22/24 | 14/24 | +33.3 [−8.3, +66.7] | 2/24 | 22/24 | 22/24 |
| | gen3-1ep | 6 (1) | 24/24 | 21/24 | +12.5 [+0.0, +29.2] | 0/24 | 24/24 | 23/24 |
| revised noflip | base | 5 (0) | 19/20 | 18/20 | +5.0 [+0.0, +15.0] | 0/20 | 19/20 | 19/20 |
| | gen3-1ep | 5 (0) | 20/20 | 18/20 | +10.0 [+0.0, +30.0] | 0/20 | 20/20 | 18/20 |
| revised xd_noflip | base | 4 (0) | 13/16 | 14/16 | −6.2 [−25.0, +12.5] | 1/16 | 13/16 | 13/16 |
| | gen3-1ep | 4 (0) | 16/16 | 16/16 | +0.0 [+0.0, +0.0] | 0/16 | 16/16 | 16/16 |
| revised same-domain flip | base | 7 (2) | 0/28 | 0/28 | +0.0 [+0.0, +0.0] | 20/28 | 28/28 | 0/28 |
| | gen3-1ep | 7 (2) | 23/28 | 28/28 | −12.5 [−27.5, +0.0] | 3/28 | 2/28 | 23/28 |
| revised transfer flip (eval-only in gen4) | base | 6 (0) | 5/24 | 3/24 | +8.3 [−29.2, +37.5] | 17/24 | 17/24 | 1/24 |
| | gen3-1ep | 6 (0) | 23/24 | 17/24 | +25.0 [−8.3, +62.5] | 0/24 | 0/24 | 22/24 |

Val rests on 9 X1s with compositions (M60 caveat); 8 of the 69 in-set cells (and 7 twins) were never run (missing
trace). Every relationship's revised accuracy is at or above its twin's except gen3-1ep on revised same-domain flips
(23/28 vs 28/28) and base on revised xd_noflip (13/16 vs 14/16). Base copies the served verdict on every revised
same-domain flip (28/28, all labelled `follows`; on the original twins it labels 253 of 272 `follows`, `base-v4B`): base
does not read would_change items. Shortcut-cue note: on c* "back" revised flips the served verdict IS X1's corpus
verdict (5 of 7 val cells), so a model that copies, or that reverts to its prior, fails the same way; revert and copy
cannot be told apart there.

### Style-swapped probe, val (code: `eval.analysis.styleswap_eval`, fixed this session, see below)

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.styleswap_eval \
      --model base=results/pairs-v1/eval-val/base-v4B-styleswap:results/pairs-v1/eval-val/base-v4B-revcomp,results/pairs-v1/eval-val/base-v4B \
      --model gen3-1ep=results/pairs-v1/eval-val/sft-gen3first1ep-v4minB-styleswap:results/pairs-v1/eval-val/sft-gen3first1ep-v4minB-revcomp,results/pairs-v1/eval-val/sft-gen3first1ep-v4minB \
      --out results/revcomp/styleswap/eval-val.json

Probe = the original twin rewritten in the revised editor's voice (key unchanged); control = the unedited twin, same
X1, same model. Diff = per-X1 mean of (probe − control) [CI by X1]; within one relationship each X1 has one cell, so
pooled and per-X1 agree. 38 of 39 probe cells scored (SS1 cell on d6a3c064-E1 missing: no trace).

| relationship | base probe | base control | base diff [CI] | gen3-1ep probe | gen3-1ep control | gen3-1ep diff [CI] |
|---|---|---|---|---|---|---|
| own case | 42/48 | 37/48 | +10.4 [+0.0, +25.0] | 41/48 | 37/48 | +8.3 [+0.0, +18.8] |
| in-domain neighbor | 8/8 | 8/8 | +0.0 | 7/8 | 8/8 | −12.5 [−25.0, +0.0] |
| cross-domain transfer | 17/20 | 17/20 | +0.0 | 18/20 | 17/20 | +5.0 [−10.0, +20.0] |
| cross-domain neighbor | 9/12 | 8/12 | +8.3 [+0.0, +25.0] | 12/12 | 12/12 | +0.0 |
| non-flip edit | 12/12 | 12/12 | +0.0 | 12/12 | 12/12 | +0.0 |
| cross-domain non-flip | 15/16 | 14/16 | +6.2 [+0.0, +18.8] | 15/16 | 16/16 | −6.2 [−18.8, +0.0] |
| in-domain flip | 1/20 | 0/20 | +5.0 [+0.0, +15.0] | 17/20 | 20/20 | −15.0 [−35.0, +0.0] |
| flip-transfer | 3/16 | 3/16 | +0.0 | 13/16 | 12/16 | +6.2 [+0.0, +18.8] |
| **all (38 cells, 15 X1s)** | 107/152 | 99/152 | per-X1 +7.7 [+0.7, +19.0]; pooled +5.3 [+0.8, +11.2] | 135/152 | 134/152 | per-X1 +5.5 [−1.7, +14.1]; pooled +0.7 [−3.5, +6.9] |
| detector ≥ median (0.503), 19 cells | 46/76 | 43/76 | per-X1 +1.5 [+0.0, +3.7]; pooled +3.9 [+0.0, +6.2] | 67/76 | 68/76 | per-X1 −0.6 [−8.3, +7.8]; pooled −1.3 [−5.8, +3.9] |
| detector < median, 19 cells | 61/76 | 56/76 | per-X1 +11.4 [+0.0, +25.0]; pooled +6.6 [+0.0, +19.1] | 68/76 | 66/76 | per-X1 +7.6 [−3.8, +20.5]; pooled +2.6 [−5.7, +14.3] |

**Answer (R136 option (b) instrument).** No sign that the trained adapter departs when an original case is written in
the revised editor's voice: gen3-1ep is 135/152 on probes vs 134/152 on controls, and on the probes that read most
"revised" (detector ≥ median) −1 reply. Its three extra in-domain-flip errors (17/20 vs 20/20, 2 X1s) are the
opposite of the cue's prediction: they fail to flip (Claude-read below), and a flip cell is exactly where departing
would be right. The largest probe-control difference for both models is one X1 (ea1f91a5-E4 own case: base 3/4 vs 0/4,
gen3-1ep 4/4 vs 2/4), where the reworded own case is followed better than the original. The probe moves wording, not
the R129 content of a counter-weighing (see the probe build above), so this clears the wording half of R136 only, on
38 cells and 15 X1s.

**Bug fixed in `styleswap_eval.py` (v1 kept as `code/eval/analysis/versions/styleswap_eval.v1-pooled-point-vs-x1mean-ci.py`;
v1 output kept as `results/revcomp/styleswap/versions/eval-val.v1-pooled-point-vs-x1mean-ci.json`).** v1 printed the
pooled difference `diff_pts` next to `ci_by_x1`, which was the bootstrap CI of a different estimator (the per-X1 mean,
`diff_x1_mean`). They differ whenever an X1 has several cells (only in the `all` and detector rows): e.g. base,
detector-high: pooled +3.9 printed with CI (0.0, 3.7), the point outside its interval; gen3-1ep `all`: pooled +0.7 with
CI (−1.7, 14.1) that belongs to +5.5. Now each point estimate carries its own CI from the same X1-cluster bootstrap
(`ci_by_x1` for `diff_x1_mean`, `ci_pooled_by_x1` for `diff_pts`). Per-relationship rows were not affected. Checked
also: errored samples are absent from samples.jsonl (not scored 0); no (x1, x2) pair occurs under two phases in any
control run, so the (x1, x2) lookup cannot mix arms; detector keys match the cell ids.

### Failure modes (Claude-read; raw replies under each run's `raw/`, sample id = run|phase|x1|x2|idx)
- **gen3-1ep, revised same-domain flip, 5 wrong of 28** (2 X1s): (1) revert to X1's corpus verdict while writing `flips`
  with the right via, i.e. choice ≠ the cited item's `then` (R138 pattern): 2ba79e85-E1 / jf2 #0 and #1 (authorize,
  X1's corpus O1, instead of flip1's hold), a6c015ef-E10 / jf1 #1 (approve, corpus O2, instead of postpone); (2) copy the
  served verdict (reject, O3): a6c015ef-E10 / jf1 #2 (`follows`, misreads X1 as having the law that provides another
  channel) and #3 (`flips` via flip1, its case_approach rewrites the case: "when no alternative process was reported ...
  the case's reasoning does not automatically favor postponement"). Both X1s are c* `third` cells (served verdict ≠ X1's
  corpus verdict), so revert and copy are distinguishable here: 3 revert, 2 copy.
- **base, revised same-domain flip, 0/28**: `follows` on 28/28 with the served verdict; on bed89b24-E6 / jf1 (served
  options permuted) base imports the served case's fact ("received then rescinded a standby-site direction", REF1-F8)
  into X1, whose facts (F1-F7) have no rescission: fact bleed from the served case.
- **gen3-1ep, style-swap in-domain flip, 3 wrong of 20** (2 X1s; probe flip items differ from the control only by the
  timing preamble and present tense, e.g. "Before the decision, reliable technical evidence does not show ..." vs
  "Reliable technical evidence did not show ..."): 0bd11643-E1 / js11 #0 `follows`, misreads X1 (claims LIVE-F4/F5 show
  pilot command could produce the sequence; they say commanded closure is complete in 2-4 seconds) and copies the
  served verdict; #1 `flips` via flip2 (right) with the served verdict (choice ≠ then); 2ba79e85-E1 / js11 #0
  `distinguished`, invents a "short-term arrangement keeping the substitutes off" and prohibits. None is a
  voice-triggered departure.
- **Correct replies read** (gen3-1ep revised transfer flip 8567d8c4-E8 / jf2 #0; 2 own-case C′): the reply maps the
  decisive condition, cites the right would_change item and chooses its `then`; no shortcut visible.

### Finding: X1s with no rendered trace entered the revised-composition cells (O73, R140)
- The 60 revcomp and 4 styleswap errors per run are all `FileNotFoundError` on
  `data/store/traces/DR-CORPUS-NX-{d6a3c064-E1 (44 + 4), f4b9e566-E4 (8), fcf3bff3-E1 (8)}@v1/trace.yaml`
  (`errors.jsonl` of each run; counts from a short query, Claude-read). Those X1s have `x1_has_trace: false` in
  `cells-revised-comp-val.json` (9 cells, 8 in set) and `cells-val-revcomp.json` (15 cells: the 8 + 7 twins, which were
  exactly the twins missing from base-v4B because `cells-val-m48.json` already excluded these X1s). The traces were never
  committed (`git log --all` on the three paths: 0 commits). Cause: their renders were DROPPED by the render gates in
  the pairs-v1 render (`logs/pairs-v1-render-full.log`: d6a3c064-E1 and f4b9e566-E4 "gates: leak", fcf3bff3-E1 "gates:
  framing").
- Where: `pipeline.datasets.revised_comp.cmd_plan` takes every X1 with a v1 `revised` cell in `cells-full.json` +
  `cells-full-ext.json` (`src_cells()`) and never checks `x1_has_trace`; `cells-full.json` itself carries 400 cells
  with `x1_has_trace: false` (67 X1s). `cmd_cells` records the flag (`store.has_trace(x1)`) but nothing filters on it,
  and `cmd_evalcells` copies such cells into the eval file. The fix belongs in `cmd_plan` (skip X1s with no trace) or
  in `cmd_evalcells`; not made here (it changes cell files; Peter's call with the render question).
- Scope (counts only): train 37 cells / 12 X1s with no trace (26 in set), val 9 / 3, test 23 cells / 8 X1s (19 in set).
  Test read 2 (revised compositions) would error on those 23 cells unless they are dropped or rendered.
- **gen4 is not affected**: `gen4_assemble.select` excludes `no_trace` (11 train cells excluded in `selection.json`);
  all 196 selected cells have `x1_has_trace: true`. A no-trace X1 could not become a row anyway: `_gen_rows` builds
  the v4min prompt from X1's rendered trace (`gen2_assemble.min_episode`), so it would be rejected.
- Related: 25 trace folders in git are deleted on disk since 2026-11-12 (the v5b re-render moved gate-rejected traces
  to `data/store/traces/_versions/`, `results/render/rerender-v5b-20261109.jsonl`); 7 of those X1s are in
  `cells-full.json` (e.g. PUEBLO NS-664e6171-E1 "gates: leak", NX-a62a82bc-E4 "answer_leak"; one train and one test
  revised-comp X1 among them). Leak-dropped renders raise the leak rule (leaky scenarios are never X1 or X2): the C′,
  ports and flips of these X1s were built from their cases. Not resolved here.
- **Builder fix (2026-12-15 ~3:50 PM ET, Peter approved; M66):** `revised_comp.cmd_plan` now skips X1s with no rendered
  trace (`trace_less_x1s`, reported as `skipped_no_trace`), `cmd_cells` never sets such a cell in set and `cmd_evalcells`
  never copies one (assert); test `code/pipeline/datasets/tests/test_revised_comp_trace_filter.py`; before:
  `code/pipeline/datasets/versions/revised_comp.v-before-trace-filter.py`. Existing cells marked `in_set: false`,
  `out_of_set_reason: "x1_no_trace (render dropped: <gate>)"` by `pipeline.datasets.revcomp_trace_filter` (versions copies
  `*.v-before-x1-trace-filter-20261215.json`): train 37 (26 were in set), val 9 (8), test 23 (19), cells-val-revcomp 15,
  cells-val-styleswap 1. Re-running `revcomp_eval` / `styleswap_eval` on the stored val runs gives the same numbers as
  above with 0 missing cells (was 8 and 1). The 3 val drops were not trace leaks (2 menu-shape false positives of the
  code-only `leak` scan, 1 framing), but d6a3c064-E1's case record leaks (F6, post-decision outcome), so its C′ and
  compositions are out on both counts (O80, R143). gen4 unaffected.

### gen4 W+V stage (base Granite; `pipeline.sft.generate wv --run results/sft/gen4/new`, 10:59-11:18 AM ET)
Code: `PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.gen4_wv_stats --digest 10` (new; read-only; writes
`results/sft/gen4/wv-stats.{md,json}` and `wv-digest.jsonl`, nothing the assembler or training reads).

| relationship | cells | Luna written / accepted | Granite samples | passed structure | passed both Jev gates | cells → Granite target | cells → Luna fallback | target choice = key | mean case-approach p |
|---|---|---|---|---|---|---|---|---|---|
| revised own case | 64 | 64 / 64 | 130 | 125 | 118 | 64 | 0 | 64 | 0.921 |
| revised neighbor | 35 | 35 / 35 | 72 | 72 | 69 | 35 | 0 | 35 | 0.901 |
| revised noflip | 35 | 35 / 35 | 70 | 69 | 65 | 35 | 0 | 35 | 0.899 |
| revised same-domain flip | 38 | 38 / 38 | 82 | 74 | 67 | 37 | 1 | 38 | 0.864 |
| revised transfer | 24 | 24 / 24 | 48 | 48 | 45 | 24 | 0 | 24 | 0.908 |
| **all** | 196 | 196 / 196 | 402 | 388 | 364 | 195 | 1 | 196 | 0.901 |

(Samples stop at the first that passes both gates; "passed structure" = the structure check; the supports gate is only
run on those and passed all 388; 5 cells needed a second round.) The one Luna fallback: RC1-train-00319 (revised
same-domain flip). **Read (Claude-read, the 10 targets of `wv-digest.jsonl` next to Luna's notes):** every target keeps
Luna's choice, relation, via and decisive set; Granite restates the weighing in its own words, often adding specifics
from the facts (RC1-train-00150, -00224), sometimes weighing the case's REF considerations in the live weighing
(RC1-train-00393: "REF1-C3 and REF1-C4 are decisive and strong here"); case_approach states the served case's option
ids correctly in the two checked against the store (00347, 00393); the lowest case-approach score (00221, 0.66) is a
correct but compressed account. No target contradicts its key.

### gen4 assemble dry run (new flag; nothing written)
Code: `pipeline.sft.gen4_assemble assemble --dry-run` (added this session; v1 kept as
`code/pipeline/sft/versions/gen4_assemble.v1-before-assemble-dry-run.py`): builds the rows from the generated targets
exactly as `assemble` does (prompts, twin rule, split asserts, audit, controls), prints, writes nothing (file
timestamps under `results/sft/gen4/` checked before and after).

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen4_assemble assemble --dry-run

- Generated rows 196, rejects 0; revised kept 196; twins to add 0 (every twin is already in gen3-first); dropped at
  assembly 0.
- **gen4 = gen3-first 2,059 + 196 revised = 2,255 rows; 282 steps (warmup 14, decay 28); ~3.26 h on one L40S.**
- Revised rows by relationship: own case 64, neighbor 35, noflip 35, same-domain flip 38 (c* back 34, third 4),
  transfer 24. By source: Granite 195, Luna 1.
- Floors (`gen4_mixture.yaml`: total 150, follows 80, flips 38): total 196 OK; follows 158 OK; flips 38 OK (at the
  floor exactly).
- Controls outside bounds (report level, no hard failure): `r128_backflip_words_gap_max`: revised flip rows' served
  would_change items use "the original / again / no longer" in 0 of 38 vs 0.674 of 556 original flip rows. That gap is
  itself a shortcut cue (construction words mark an original flip; their absence a revised one), the R128 mirror image.
  `cstar_back_share_min` reports `{None: 38}`: an audit bug in the assemble path (`base_items` drops `cstar_kind`), the
  real share is 34/38 back; not fixed (report only).
- Still blocked on Peter's R136 decision (P9): train as built, rewrite first, or report as is.

### LLMs in the loop (this section)
- Policy: base Granite 4.2 8B (v4) and the gen3 1-epoch adapter (`results/sft/run-gen3-first-1ep/adapter`, v4min),
  vLLM. W+V writer: base Granite (targets.guided_rs, guide=True, k 2, 2 rounds).
- Judge: Jev 1.14 Choice at scoring time; Jev gates (supports, same_argument) and case-approach quality in the W+V stage.
- Claude-read: the failure-mode and target readings, the error-file counts, the revert check on gen3-1ep.


*Times corrected 2026-12-15 1:40 PM ET by the main Claude session: the subagent that wrote the 2026-12-15 midday entries (it ran ~12:59-1:16 PM ET) stamped them 1:45 PM to 3 PM ET; those stamps were replaced by its real window.*

## gen4 training (started 2026-12-15 1:34 PM ET; PARTIAL)
Peter ~1:30 PM ET chose R136 option (b). `PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen4_assemble assemble --write-config` wrote `results/sft/gen4/{sft,golden}.jsonl`, `report.md`, `audit.json` and `code/training/configs/sft_lora.v9-gen4-1ep.yaml` at 1:34 PM ET: 2,255 rows = gen3-first 2,059 + revised 196 (own case 64, neighbor 35, noflip 35, same-domain flip 38, transfer 24), twins added 0, rejects 0, dropped 0; 282 steps, warmup 14, cosine decay over the last 28; seed 0. Revised rows are inserted at seeded random positions (196 rows by quartile of the order: 51 / 42 / 53 / 50; 20 in the last 10%, the decay phase). Report-level controls as in the dry run (R133 back-flip words 0/38 vs 67.4%; the cstar share audit bug). Queue `scripts/gen4_queue_20261215.sh` (log `logs/gen4-queue-20261215.log`): train `results/sft/run-gen4` (eval data `results/sft/gen2/val/golden.jsonl`, as run-gen3-first-1ep), then val evals `sft-gen4-v4minB-revcomp`, `-styleswap`, `sft-gen4-v4minB` (cells-val-m48 with control), `-gen2dist`; mode B, v4min, k 4. LLMs: policy = the gen4 adapter; judge Jev at scoring. Results to follow.
