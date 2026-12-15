# M60 · 2026-12-15 · Revised compositions v1: C′ v2.1 and C′ composed onto the other arms; R123 back-flip audit; judgment-in-facts check

**Status: PARTIAL** (written 2026-12-15 ~1:30 AM ET by a Claude subagent). Complete: the build of train and val, the
judgment-in-facts check (all splits), the R123 back-flip audit, the test build (frozen prompts; 06:39 UTC; built, never run
or read; counts only below), the lineage check (train, val, test), the style measures (train, val), the gate-4 reading,
the gen4 SFT write stage (Luna).
Pending the GPU (night queue still running; `scripts/revcomp_gpu_20261215.sh` waits for it): the val evals of base
Granite and the gen3 1-epoch adapter on the composed cells and twins, and the gen4 W+V stage (base Granite).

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
