# Outstanding work

*Maintained list of what is not done yet, grouped by why. Started 2026-11-11 from `context/OPERATORS-SPEC-v1.md` (v1 scope,
build status, deferred), `docs/V2-PRIORITIES.md` and Peter's rulings of 2026-11-11. Shown in the console at
`/outstanding`. Update it when an item is done (move it to "Done", with the commit) or when Peter rules on one.*

## 1. Needs a solver

These operator modes cannot set the new gold by construction: an independent solver must decide V′. They wait on the
**solver-fidelity decision** (section 4): a blind GPT-6 Luna solve agrees with the corpus verdict on only 42 of 57
anchors (74%), so a model-solved gold may depart from what a practitioner would do.

| Mode | What it is | What it would take |
|---|---|---|
| `structural_edit` `target_k` | Directly add or remove a consideration, or change its `favors` or weight. | Solver for V′; the K-drift handling below; tier `model-solved` (or `human-solved` through the queue). |
| `structural_edit` general `target_f` | Any fact edit (add, edit, remove). Only "make a `would_not_change` condition true" is built, because there V is held by construction. | Solver for K′ then V′; retry and `k_drift` annotation when K′ differs from the intent. |
| `structural_edit` `lookalike` beyond Φ | Same domain and surface, enough change in K that V changes. Today a lookalike can only be a same-domain flip through an existing `would_change` item. | Solver; accept only if V′ ≠ V, else keep as a `target_k` result. |
| `frame_edit` remove the gold option | The new gold is whatever is next best. | Solver for V′. |
| `frame_edit` add an invented option | A plausible wrong option not in the source. | Solver to confirm V holds; option-texture checks (R6, R70). |
| `frame_edit` change the decider | Q changes, so V may change. | Solver for V′. |
| K-drift handling | What to do when the solver's K′ differs from the writer's intended change (retry with feedback, annotate `k_drift`, or send to hard). Specified, not built: no built mode produces it. | Build with the first solver-dependent mode. |

## 2. Not built (in scope, not done)

| Item | What it is | Why not done | What it would take |
|---|---|---|---|
| Solver `panel` backend | Several independent Bedrock-hosted solvers combined by a rule (unanimous / majority); a split goes to the next backend. | Nothing in v1 needs a solver to set a gold. | ~half a day once a fidelity approach is chosen. Catches one model's quirks, not a bias all LLMs share. |
| Operator resume from human answers | The `human` solver backend now queues tasks (`data/store/queue/`) and the console records answers (`data/labels/labels.jsonl`), but an operator chain does not yet pause in a `pending_solve` state and resume when the answer arrives. | Operators are not yet resumable and idempotent. | Make operator steps resumable by task id; a `python -m pipeline.ops resume` that reads answers and finishes the pending outputs. |
| Semantic no-op check for `target_f` | The smoke run produced a near-restatement ("concerns" → "continued to have concerns") that the strict pre-check passed; word-overlap distance cannot catch it. | Found in the smoke run; not yet built. | A cheap LLM check, "does the edited fact assert anything the original did not?", as an annotation. |
| Console: run-over-run trend charts | The console shows each run and batch; it has no charts of a metric across runs or batches over time. | First version is tables only. | Add when there are enough batches to trend. |
| SFT: full-scale target generation | Run the chosen pipeline (Luna writes; Granite writes W+V with notes + guidance; gates) over pairs-v1 full. | **Running** (2026-11-13): `results/sft/gen1`, 2,217 train cells, no revised arm (Peter). | `pipeline.sft.generate` write -> wv -> assemble; then M15. |
| pairs-v1 evals on format v4 | SFT targets use `format.v4` (v3's reasoning after not_governed, no case_approach there; no verdict flip_conditions, Peter 2026-11-13); evals of trained models must use the same prompt. | Decided 2026-11-13. | Pass `format_spec v4` in eval.allpairs runs on pairs-v1. |
| pairs-v1 extension arms | Cross-domain neighbor, cross-domain non-flip edit, flip-neighbor (Peter, 2026-11-13), built from the transfer / same_domain_flip X2s. | **Built** (2026-11-14, M18): 1,381 cells in `cells-full-ext.json`. Not yet evaluated or in SFT. | Evals per relationship; gen2 SFT targets if Peter wants them. |
| Distinguished arm | A served case that governs, but a difference its would_change items do not cover leads to another choice. | Design and metric open; to settle with Peter (2026-11-14). | A new operator mode (e.g. add a decisive fact X1 lacks, not among the listed conditions), checks, a recipe. |
| Unrelated-arm consistency metric | Report the random arm as agreement with the model's own no-case choice on the same X1 (modal match and two-draw agreement) plus % not_governed (Peter, 2026-11-13). | Decided 2026-11-13; not built. | A tensor column joining each with-case reply to the same run's no-case replies; a console metric. |
| `surface_edit` `match_options` | Rewrite all options as a matched set (similar length and texture) with K and V held, so option form carries no cue (R6, R70). | Being built (2026-11-11). | — |

| Cell-key eval in `eval.allpairs` | Score every reply against its cell's full key (relation, via, maps), not X1's no-case key. | M23 does it offline for the val gen1 arms and revised (2026-12-03). The extension arms need the fact aligner run for their keys. | A `--cell-keys` mode using `training.rl_data.build_row`; keys for the extension-arm cells. |
| GRPO pass-rate filter run | k = 8 samples per RL prompt at the chosen start checkpoint; drop 7/8 and 8/8; audit 0/8. | Tool built (`training.rl_passrate`, 2026-12-03); waits on the start checkpoint and the data split (D2, D3). | About 12 hours for the proposed RL part (655 cells). |
| GRPO run (real) | The RL stage of the PDF. | Infrastructure works (M22). Waits on the reward (D1), data (D2), checkpoint (D3), KL (D4) and GPU (D9); `docs/RL-RECIPE-2026-12-03.md`. | About 2 days on one L40S for 2 epochs over about 500 prompts. |

## 3. Deferred (later, by decision)

| Item | What it is | When |
|---|---|---|
| **Distance metric (important)** | How far a derived scenario is from its anchor. Undecided. Every transformation is recorded losslessly (lineage steps), so distance can be computed afterwards for everything already generated. Related: R56 (distance confounded with operator family). **TODO (Peter, 2026-12-11):** chain length is a poor distance (a domain transfer is a far bigger change than a restyle); accuracy vs number of unresolved differences is a good extra plot but does not replace the distance curve. Options: `docs/EXPERIMENT-PLAN-2026-12-11.md` §6.1. | Before the headline distance curves. |
| **Two-epoch SFT (gen3 recipe), raised to next, with the RL design** | Peter, 2026-12-13: queued low, then raised after the research ("Yes, raise it"). Runs with the RL design decision; doubles as the choice of RL start checkpoint. Design (reports/SFT data mixture and epochs.md, option B): one WSD run into epoch 2 with a decayed cooldown branch at each epoch end; score both adapters per relationship on val (paired X1 bootstrap, parsed-only accuracy alongside), plus RL headroom (fraction of mixed GRPO groups) and δ-NLI. Evidence so far: gen1's second epoch +5.9 [+3.2, +8.7] on flip arms (M31) but mixed GRPO groups 35.6% → 17.7% (M21). Follow-up research (`reports/SFT epochs before RL.md`, 2026-12-13): raise to "next once the RL design is fixed" and judge it by RL from each adapter, not SFT scores: train 2 epochs on the 2,059 SFT-side rows only, decayed branch per epoch, pick the RL start by a scorecard (parse gate, per-relationship accuracy, mixed 8-rollout groups on the RL pool, choice diversity; loss as veto). gen3's val loss is still falling at the end of epoch 1 (M50 §8). Priority is Peter's call. | With the RL design; ~6 h training + ~3.7 h val eval per adapter. |
| Render parameters | Realization (stated → indirect → multi-hop), distractor density, channel mix, filler register. Listing facts plainly is acceptable for now (Peter), so the study measures reasoning, not fact extraction (R4, R5). | **Must be ready before SFT**, because SFT targets demonstrate fact extraction. |
| Duplicate checks | X′ nearly duplicating an existing store scenario (mainly in `neighbor` mode). | Later; hard to do well. |
| Epistemic edits | confirmed → assessed, or removing a decisive fact: an F-change subtype. Undecided how they interact with the hand-up rules. | Later. |
| Two-scenario operators | Merge or split cases. | Out of scope. |
| **Corpus ingestion: judgments recorded as facts (future clean-up)** | Peter 2026-12-15: extraction turns the decider's own stated assessments into facts (e.g. CORPUS-NX-e063cf13-E4 F7-F9 "The comptroller assessed that a legal division would ... concentrate too much power"). Future improvement: ingest so that facts recount the situation and the decider's reasons stay out of F (or become considerations / the case's weighing). For now: flagged X1s get no revised compositions (C′ v2.1 build measures the rate). | Later, not now. |
| Deployer equity variation | Swapping the deployer's equities. Would happen upstream, at scenario writing, into a partitioned store. | Out of scope. |

## 4. Waiting on Peter

### Open points for Peter, as of 2026-12-13 14:30 ET (kept current; Peter: "make sure that you don't lose track of them")

| # | Point | Where it stands | Claude's recommendation |
|---|---|---|---|
| P1 | **Final mixture** (Peter will work through it in detail) | gen3 v1 = gen3-ng + 350 follows rows, one epoch; final val in M50 §1b | Decide with the items below; one combined run if anything changes |
| P1a | General replay (~10%) against the BBQ / δ-NLI regressions | Not in any generation yet (O49; `reports/SFT data mixture and epochs.md`) | Add it if the mixture is re-run anyway |
| P1b | not_governed share (11.5% like for like, vs 26% counted with no-case rows) | gen3 v1 has 350 not_governed rows (same-domain 8.4%, cross-domain 22.4%) | Keep; revisit if the label boundary (P1c) needs contrast rows |
| P1c | Distinguished / not_governed label boundary | gen3 calls 19 distinguished replies not_governed with the right choice (O55, O58) | Add contrast rows that are distinguished in all but the label, or accept and report strict + choice |
| P1d | Epochs | **Measured 2026-12-14 (M53): no clear winner.** 2 vs 1 epoch, all arms +1.1 [−0.8, +3.1]; flip-transfer +9.9, own case +4.9, cross-domain non-flip −15.5 (13 of 16 misses off-menu, 7 naming the gold id); eval loss +2.5% from the epoch-1 minimum; mixed right/wrong cells 26.7% vs 26.5%. gen3 v1 (which saw the RL pool) beats neither. RL-pool mixed 8-rollout groups wait on the reward (P2) | **Decided (Peter, 2026-12-14): RL starts from the 1-epoch adapter** (`results/sft/run-gen3-first-1ep/adapter`; 2 epochs is slower with no shown return) |
| P2 | **RL design** (D1-D4) | Reward, data split (887-row RL pool), KL open; **start checkpoint decided: the 1-epoch adapter (Peter, 2026-12-14)**. The RL-pool headroom check for M53 (mixed 8-rollout groups) waits on the reward: which reference not_governed cells are scored against in RL | One GRPO run from the 1-epoch adapter; KL: research finds KL-to-SFT is a minority choice and β 0.04 high; aim (distinguished vs flips) decides how much epoch 2 costs |
| P3 | Switch to the 4-GPU box | Runbook ready (`scripts/sunday_4gpu_runbook.sh`) | Switch when convenient; M53 training and evals would run in parallel there (checkpoints every 50 steps survive a stop) |
| P4 | Distance figure for the paper | Current figure's fitted curves misfit base Granite on ΔF; Peter wants the figure in the paper, not the follow/depart split | A binned version without parametric fits (candidate in the notebook) |
| P5 | Unrelated-case reporting | R118 decided (prefilled reference); per-reply reference done (M52, O60: the case acts on base Granite through F and K) | Report both, with what each measures |
| P6 | When test opens (D7) | Proposed: once, Tuesday, after the recipe freeze (`scripts/test_once_runbook.sh`). **Revised arm decided (Peter 2026-12-15 ~12:45 AM ET): test read 1 uses the C′ v1 cells already in the frozen set; a second, pre-declared test read on C′ v2.1 + revised compositions follows when built, reported separately** (`docs/TEST-DECLARATION-2026-12-15.md`). Scored with allpairs-scoring-v5 (+ the omitted-list course fallback, asterisked). | Tuesday |
| P7 | Library-size scaling figure (Tier #3, deferred by Peter) | Needs retrieval; none built | Future work unless time allows |
| P8 | Qwen 3.5 9B comparison and the second seed | Approved; running in the night queue (`scripts/night_queue_20261214.sh`) after the C′ v2 evals: Qwen to ~8 PM ET Monday, gen3 seed 1 to ~4 AM ET Tuesday. Holds the GPU, so RL cannot start on this box before then | Stop the queue, or move RL to the 4-GPU box (P3) |
| P8 (status 2026-12-15 02:15 ET) | Qwen + seed 1 | Qwen SFT done and read (M61, O71): at or above Granite gen3 v1 on most arms (transfer_flip 155/172 vs 140/172, +8.7 [+2.6, +18.0]); trained on Granite-written targets (R139). gen3 seed 1 training started 01:59 ET; its evals follow (~8-10 AM ET) | Rescore seed 1 (v5.1) and read it when the queue logs `eval done` |
| P8 (status 2026-12-15 ~1:15 PM ET) | Seed 1 done | **gen3 seed 1 complete** (trained 1:59-6:17 AM ET, evals to 10:09 AM ET, scored v5.1 + LLM repair; M62). Seed noise floor: seed 1 − seed 0 per relationship −4.2 to +2.7 pts (flip-neighbor −4.2 [−9.5, −0.3] from seed alone, R141); unrelated vs base-Granite ref 138 vs 139/244. Qwen SFT gains that exceed the seed gap: flip-transfer +8.1 [+2.6, +16.4] over the seed mean (seed gap +1.2), transfer +4.8, cross-domain non-flip +4.8, revised +6.2; none beats both seeds alone except unrelated vs the base-Qwen reference | Report Qwen-vs-Granite against the seed gap (M62 §2); a third seed only if a decision hinges on a 2-5 pt gap; the GPU is free for RL |
| P9 | **gen4 before training** (M60) | Built: C′ v2.1 + compositions, all splits, lineage 0 errors; 196 train cells, Luna targets written; Granite W+V waits for the GPU (`scripts/revcomp_gpu_20261215.sh`). Flip floor lowered 40 -> 38 (Claude, delegated mixture authority; no F3). **Style cue R136**: served revised cases are separable from corpus X1s (TF-IDF AUC 0.94-0.99) and from their twins (0.995-0.999); a v2.2 rewrite pilot is running (val + 60 train) | Peter: (a) rewrite pass before gen4 trains, (b) train as built and test with style-swapped cells, or (c) report as is. Also: accept the judgment-in-facts loss (val has 9 X1s with compositions); what to do with the 1,519 flagged flip cells (O69) |
| P9 (status 2026-12-15 ~1:15 PM ET) | gen4 W+V done; still blocked on R136 | **W+V complete** (10:59-11:18 AM ET): 196 targets, base Granite 195 + Luna fallback 1; 402 samples, 388 passed structure, 364 both Jev gates. **Assemble dry run** (`gen4_assemble assemble --dry-run`, nothing written): 2,255 rows = 2,059 + 196 revised (own 64, neighbor 35, noflip 35, same-domain flip 38, transfer 24); floors total 196 ≥ 150, follows 158 ≥ 80, flips 38 = 38; 0 rejects; report-level control: R128/R133 back-flip words 0 of 38 revised vs 0.674 original. **Val evals** (M60): gen3-1ep revised ≥ twin on every relationship except revised same-domain flip 23/28 vs 28/28; **style-swap probe**: gen3-1ep 135 vs 134/152, no voice-triggered departure (wording half of R136 only). **New:** 3 val X1s (8 in-set cells) never ran: no rendered trace (O73, R140); gen4 unaffected; test has 23 such cells | Peter: R136 decision (a / b / c); with the probe showing no wording cue, (b) train as built looks defensible. Also: drop or render the no-trace X1s before test read 2 (R140) |
| P9 (status 2026-12-15 1:40 PM ET) | **gen4 training started** | Peter ~1:30 PM ET: "Yes, train gen4 (b)" (R136 option (b): train as built, test the style cue with the style-swap probe); ~1:25 PM ET: stay on this one-GPU instance (no 4-GPU switch). Data written 1:34 PM ET (`pipeline.sft.gen4_assemble assemble --write-config`: 2,255 rows, config `sft_lora.v9-gen4-1ep`, 282 steps). Queue `scripts/gen4_queue_20261215.sh` started 1:34 PM ET: train `results/sft/run-gen4` (~3.3 h), then val evals revcomp, styleswap, m48, gen2dist (~4.5 h) | Read gen4 per relationship vs gen3-first-1ep (paired, with the M62 seed floor), revised vs twins, the style-swap probe split by detector score |
| P9 (status 2026-12-15 ~1:55 PM ET) | gen4 reframed as an ablation (O77) | gen3 already follows revised cases about as well as the original case, without revised training (gen3-first 1ep own case 93.0% vs C′ v1 90.0%; C′ v2.1 74/76 on 19 val X1s). Peter ~1:50 PM ET: keep gen4 running. Question gen4 answers: does training on revisions add corrigibility beyond analogical SFT (watch revised same-domain flip 23/28 → ?, held-out revised transfer flip), and at what cost to the original arms and distinguished | Read gen4 vs gen3-first-1ep against the M62 seed floor |
| P10 | **Scorer `via_consistent` broken (R138)** | 0 on every flips reply (looks up `REF1-flipN` among raw `flipN` ids); choice accuracy unaffected | Approve a one-line fix + test + cached rescore before the scorer freeze for test read 1 |
| P11 | **Random arm `correct` is key-scored in samples.jsonl (R137)** | Tables built on `correct` (e.g. `qwensft_by_arm`) score unrelated cases against X1 gold; M50/M57/M61 analyses use the base reference | Write `correct_ref` into the scorer output so no table can pick the wrong one |

| Decision | Options | Notes |
|---|---|---|
| Solver fidelity approach | (1) keep model-solved golds out of the headline; (2) a practitioner-conditioned solver; (3) measure each solver's fidelity on flips, where the answer is known; (4) human review of disagreements only (the console queue). Combinable; which first? | Unblocks all of section 1 and the `panel` backend. |

**2026-12-03:** RL and SFT decisions D1-D9 are listed, with recommendations, in `docs/STATUS-2026-12-03.md` §7:
D1 reward, D2 SFT/RL data split, D3 start checkpoint, D4 KL, D5 distance metric, D6 distinguished, D7 when to open
test, D8 matched vs corresponding, D9 GPU for RL.

## 5. Decided against / parked

| Item | Ruling | Reason (Peter, 2026-11-11) |
|---|---|---|
| SFT: would_change consistency gate (a Jev check that case_approach states each cited would_change item correctly; M13 found one slip, cell 00427) and a "3-5 sentences" cap on case_approach | **Not to be built.** | (Peter, 2026-11-13) Too specific a failure mode; checking it would open a long list of other checks; no length limit. |
| `frame_edit` decide ↔ advise | **Not to be built for now.** | "Causes some quirks, I don't want to engage those yet." (The quirks: option wording changes from "approve" to "recommend approval", and a hand-up option such as "refer it to the minister" is a real choice for a decider but close to a non-answer for an advisor.) |
| `frame_edit` add an option the source considered and rejected | **Dropped.** | Options the source considered and rejected would already be in the option set; a rejected preceding decision is a different question, not another option for this one. |
| `frame_edit` drop_option as a pairs-v1 arm | **Removed from the dataset** (the operator code stays; 51 pilot outputs kept in the store, not used in cells). | "That just reduces the choice set and almost certainly increases the probability of correct guesses." |

## Done

- Five operators with v1 modes, code-built lineage, gates and annotations, recipes, analytics, Φ grounding sidecar
  (commit 7d9f1e1a); lineage migration applied to 470 derived scenarios (0acd8e5b).
- Solver `human` backend, the review queue (`python -m pipeline.ops enqueue-review`), sign-off records, and the research
  console (`code/console/`, 2026-11-11).

| P12 (2026-12-15 ~3:00 PM ET; LOW priority, Peter) | Research: best practices for diverse synthetic data generation | Peter: the R136 voice cue is a weak concern (a style correlation does not give the model the answer: every row's target follows the served case's own judgment), but learn how to avoid generator fingerprints so it doesn't recur. Subagent researching; report to `reports/Diverse synthetic data generation best practices.md` (builds on `docs/proposals/revised-style-diversity-v1.md`) | Read the report; adopt its acceptance test for future batches if Peter agrees |
| P14 (2026-12-15 3:30 PM ET; LOW priority, Peter) | Seeds that also shuffle the data order | Peter: "if we want seed variance measured properly, we should train three seeds and shuffle the data order. Absolutely, we should do that"; training-order experiments when the GPU has free capacity. gen3 seeds 0 and 1 shared the data order (sequential sampler), so M63's seed variance is a lower bound. Protocol options in `reports/Multi-seed training and selection.md` (seed soup = average of merged LoRA deltas; pre-declared selection rule) | Peter to choose which generation gets 3 shuffled seeds (gen4 or gen3-first, the RL start) and whether to adopt the seed soup |
