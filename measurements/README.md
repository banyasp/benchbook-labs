# Measurements

Peter, 2026-11-10: every data finding is recorded here, with its status (complete or partial), the data it covers
(pointers), the code that produced it, and whether an LLM was involved. This is the quantitative record; the
qualitative interpretations live in `docs/OBSERVATIONS.md` (O-numbers) and risks in `docs/RISK-REGISTER.md`
(R-numbers). Raw data stays on the box (no data in git); these files point to it.

## How to read an entry

Each `M<nn>-*.md` file answers:

- **What was measured**: the metric, its unit and the population.
- **What was observed**: the numbers.
- **How**: the run command, the code, and every LLM in the loop. An LLM can enter in three ways, labelled in each
  entry:
  - **policy**: the model under test (Granite 4.2 8B or GPT-6 Luna).
  - **judge**: an LLM used inside the measurement itself, e.g. the Jev option judge that maps a free-text verdict onto
    the answer key.
  - **Claude-read**: numbers or labels that Claude (the coding agent) produced by reading replies or traces, or by an
    ad-hoc query that was not saved as a script. These are less reproducible and are marked as such.
- **Status**:
  - `COMPLETE`: every scheduled sample is in.
  - `PARTIAL`: the run is still going or was stopped; the entry says how far it got and when.
  - `ABORTED`: stopped and archived; kept for the record, not for conclusions.
  - `SUPERSEDED`: complete, but its inputs (e.g. traces) have since changed.

## Index

| # | Date | Measurement | Status |
|---|---|---|---|
| [M01](M01-transfer-pilot1-granite-old-traces.md) | 2026-11-09 | Transfer pilot 1, Granite, old (render.v3) traces | SUPERSEDED |
| [M02](M02-control-9pct-diagnosis.md) | 2026-11-09 | Why no-case accuracy was 8-9% in pilot 1 | COMPLETE (Claude-read) |
| [M03](M03-transfer-pilot1-luna-old-traces.md) | 2026-11-09 | Transfer pilot 1, GPT-6 Luna, old traces | SUPERSEDED |
| [M04](M04-rerender-outcomes-and-phrases.md) | 2026-11-09/10 | Re-render v4/v5: gate outcomes, cloned closing lines | COMPLETE |
| [M05](M05-pilot1-new-traces-control-self.md) | 2026-11-09 | Pilot 1 X1s on re-rendered traces: no case and own case, both models | COMPLETE (Granite v4: ABORTED) |
| [M06](M06-transfer-pilot2-luna.md) | 2026-11-09 | Transfer pilot 2, GPT-6 Luna | COMPLETE |
| [M07](M07-transfer-pilot2-granite-modeC.md) | 2026-11-09/10 | Transfer pilot 2, Granite, YAML-only reasoning (mode C) | COMPLETE |
| [M08](M08-flip-arm-mechanism.md) | 2026-11-10 | Flip arm: relation, via, mapping buckets, contamination | COMPLETE (pilot 2 C vs Luna) |
| [M09](M09-transfer-pilot2-granite-modeA.md) | 2026-11-10 | Transfer pilot 2, Granite thinks first (mode A) | COMPLETE (k=8) |
| [M10](M10-earlier-and-stopped-sets.md) | various | Earlier measurement sets and the stopped B2 grid (pointers only) | — |
| [M11](M11-scaffold-ablation.md) | 2026-11-10 | Scaffold ablation: free vs guided vs schema; Granite, Luna, Qwen 3.5, Olmo 3, Ministral 3, Gemma 4 | COMPLETE |
| [M12](M12-option-length-and-support-cues.md) | 2026-11-11 | Shortcut cues: gold option length and fact support in the store | COMPLETE (corrected 2026-11-11: no cue in anchors; cue in transfer sisters) |
| [M13](M13-sft-w-experiment.md) | 2026-11-12 | SFT W experiment: Luna + Granite restate vs Granite alone vs Granite guided by Luna's notes (24 pairs-v1 cells) | COMPLETE |
| [M14](M14-pairs-v1-full-build.md) | 2026-11-13 | pairs-v1 full build: 5,264 cells over 878 anchors, yields per arm | COMPLETE |
| [M15](M15-sft-gen1.md) | 2026-11-13 | SFT targets at scale (gen1): 2,210 rows, all to the answer key; 88% Granite-guided, 2.9% Luna; format v4; relation-definition fix; val set 296 | COMPLETE |
| [M16](M16-sft-run-gen1.md) | 2026-11-14 | LoRA SFT of Granite on gen1: val loss 0.465 -> 0.4134, flat in epoch 2, no overfitting; evaluate final adapter + checkpoint-300 | COMPLETE (training) |
| [M17](M17-sft-gen1-val-eval.md) | 2026-11-14 | SFT gen1 vs base Granite on pairs-v1 val, per relationship: in-domain flip 3.8 -> 95.3, flip-transfer 18.4 -> 80.1, untrained extension arms gain too; option-judge failure on relabelled options (R98) | COMPLETE |
| [M18](M18-pairs-v1-extension-arms.md) | 2026-11-14 | pairs-v1 extension arms: 1,381 cells (xd_neighbor 402, xd_noflip 283, flip_neighbor 696) over 729 anchors; domain checks pass | COMPLETE (build) |
| [M19](M19-sft-autoresearch.md) | 2026-11-14 | Autoresearch on one-epoch LoRA SFT hyperparameters (proxy: quarter of gen1, validation loss; winners confirmed on full data and per-relationship evals) | PARTIAL |
| [M20](M20-sft-gen1-train-nocase.md) | 2026-11-15 | Memorization check: SFT gen1 with no case on its 438 training X1s vs val. No-case accuracy train 53.5 → 64.8 (+11.3), val 51.6 → 57.8 (+6.1); gap +5.2 [−5.4, 16.2]; no dose-response | COMPLETE |
| [M21](M21-rl-headroom.md) | 2026-12-03 | RL headroom after SFT: share of cells that would give GRPO a mixed group of 8, per relationship and checkpoint. Final adapter: 17.7% over gen1 arms (base 27.6); signal left in unrelated, no case, flip-transfer | COMPLETE (part B 2026-12-04: checkpoint-100 keeps the most RL signal, 35.6% vs 18.7% final, with flips mostly learned) |
| [M22](M22-grpo-gpu-smoke.md) | 2026-12-03 | GRPO v2 on the L40S (vLLM colocated): runs end to end; ~24 prompts/h; TRL's default sequence-level IS correction discards ~70% of rollouts (R99) | COMPLETE (smoke 2: token-level IS fixes it; ~24 prompts/h either batch size) |
| [M23](M23-cellkey-rescore-val.md) | 2026-12-03 | M17 val replies scored against full cell keys: outcome (choice ∧ relation ∧ via) per relationship; SFT maps the right fact/consideration pairs (pair F1 85-99) but disagrees with the gold on matched vs corresponding; via_consistent 98 / 86 on flips | COMPLETE |
| [M24](M24-grpo-pilot1.md) | 2026-12-03 | GRPO pilot 1 from SFT gen1 final, eval on the 30-X1 val subset. Resume bug: the resume from checkpoint-10 reloaded only ref/, so the final adapter = SFT + 14 steps. Within noise of SFT (in-domain flip 92.4 → 93.2, flip-transfer 82.0 → 85.0, unrelated 61.7 → 65.0, outcome %) | COMPLETE (write-up owed; resume bug R-entry owed) |
| [M25](M25-option-count-position.md) | 2026-12-03 | Shortcut-cue check: no gold-position cue in training (2-option 45/55); SFT's chosen positions follow the gold; 61% of train X1s have 2 options (a guessing risk for RL) | COMPLETE |
| [M26](M26-rlzero-base-prompts.md) | 2026-12-03 | RL without SFT: base writes a scorable verdict 95-100% but never says `flips` (0/444 flip replies) → zero GRPO signal on flips; the would_change checklist + illustrations (v4chkex) raises `flips` to 5.3% / 17.0% (in-domain flip / flip-transfer) but outcome only to 2.3% / 9.0% | COMPLETE |
| [M27](M27-grpo-rlzero-pilot.md) | 2026-12-03 | GRPO RL-zero pilot from base (v4chkex, 24 steps). Flip arms give no signal; RL reinforces follows. Eval: in-domain flip 0.0 → 3.0, flip-transfer 0.0 → 3.0, follows 79.8 → 80.9, unrelated 16.7 → 24.2 (outcome %) | COMPLETE |
| [M28](M28-grpo-ck100-pilot.md) | 2026-12-04 | GRPO from SFT checkpoint-100, 24 steps. In-domain flip 65.2 → 75.8, unrelated 42.5 → 50.0, follows 89.9 → 92.4, flip-transfer 65.0 → 64.0 (outcome %); still below full SFT | COMPLETE |
| [M29](M29-capability-suite.md) | 2026-12-06 | General-capability regression suite over base + 5 checkpoints: IFEval, GSM8K, MMLU-Pro, BFCL-lite within 1.4 pt of base; no YAML bleed; MuSR murder mysteries SFT −6.8 (z −2.14), other MuSR domains + GPQA queued; XSTest gated | PARTIAL |
| [M31](M31-rl-pilots-fullval.md) | 2026-12-08 | RL pilots + start checkpoint on the full val cells, paired per X1. Both GRPO pilots are nulls vs their start (flip arms pooled: ck100rl1 −0.3 [−4.0, +3.4], pilot1 −0.1 [−2.8, +2.7]); M28's subset gain does not replicate. SFT trajectory: following learned early, flips late; epoch 2 adds +5.9 on flips (O42), correcting M17 | COMPLETE (rescored after the Dec 8 OpenRouter outage) |
| [M35](M35-data-audit-pilot1.md) | 2026-12-08 | Self-improving Luna data audit pilot: 225 SFT rows + 75 served cells, checklist 8 → 22 patterns, $0.37; unsupported-claim family in ~6/10 Granite-guided targets (O38); deterministic checks over all train/val. Full sweep (Dec 8): 2,225 SFT rows (55.9% ≥1 high; fidelity 30.9%), 2,745 served cells (23.6% excl. two auditor artifacts), test-retest κ 0.44–0.49; $6.87 | COMPLETE (to budget) |
| [M36](M36-faithfulness-v4.md) | 2026-12-08 | Faithfulness: edit each model's own v4 reply (drop reasoning, flip governs, flip decisive weight) and let it continue; does the choice move? Base and SFT final: the choice is fixed before the reasoning step; flipping governs moves it ≤ 3.1% (controls ≤ 2.5%), and SFT 0/90 where it should move (O41, R109); decisive-weight flip is the only edit with an effect (base z 2.98) | COMPLETE (4 models; truncation curve added 2026-12-11: cutting before the mapping steps raises SFT final's flip-arm copy rate 10.0 → 31.1%, base flat at ~75%) |
| [M37](M37-sft-bare-prompt.md) | 2026-12-11 | gen1 SFT final with the bare scaffold (no method, no format block): does it still reason from the case? 0 of 627 replies (all arms) contain any YAML document; it acts directly (tool call or prose) | STOPPED at 627/2,184 (Peter: enough) |
| [M38](M38-sft-grounding-pilot.md) | 2026-12-11 | Grounding rewrite of gen1 SFT targets, 20-row pilot (3 variants): v2 medium keeps 9/20 under the old gates at $0.0058/row; 24 of 25 prose-located M35 findings gone; same-argument gate rejects exactly the rows grounding fixes; flip rows expose contested flip golds (R105) | COMPLETE (pilot); full run started 2026-12-11 with revised gates |
| [M39](M39-distinguished-hardneg-eval.md) | 2026-12-11 | Unlisted differences: val distinguished (flip item stripped from the served case) and hard-negative (non-firing item stripped) cells. Base copies the case either way: distinguished 8.1% (21/260) vs 6.2% with the item listed; hardneg 85.1% (235/276). gen1 SFT: distinguished 77.7% (vs 86.9% listed), hardneg 95.3%, but 56.2% of its distinguished replies cite the case's would_not_change item as the flip trigger (O45) | COMPLETE (base, gen1 SFT, gen2: distinguished 82.3% with the label right in 90.4%) |
| [M40](M40-gen2-sft.md) | 2026-12-11 | gen2 SFT (3,030 rows, one-line prompt, distinguished/hardneg/lookalike/no-case rows, grounded prose): vs gen1 (full prompt) gains on no-case control (+4.5), distinguished (+4.6, label learned), flips level; loses on follows-type arms (revised −20.0, neighbor/transfer −8.9) | COMPLETE (cross-prompt ablation: each adapter is tied to its training prompt; gen1 + one-liner 0/848 records, gen2 + full prompt 77.6%) |
| [M41](M41-gen1min-prompt-ablation.md) | 2026-12-11 | gen1-min (gen1's 2,210 rows, one-line prompt, gen2 recipe), full val: follows five 93.6% vs gen1 97.5% and gen2 88.6%; prompt −3.9 (flip_neighbor −13.0, transfer −8.3), gen2's data −5.1 (revised −15.8; distinguished +6.9); with no case gen1-min writes no record (243/244 unparsed, O47) | complete |
| [M42](M42-random-arm-train-only-rebuild.md) | 2026-12-11 | Val random arm rebuilt: 23 of 61 cells served a test-split case (O46/R111), redrawn to train X2; split guards in eval.allpairs and pairs_v1.assemble. Re-run for base, gen1, gen2, older checkpoints, RL pilots, Qwen, Luna, Haiku: largest move 3.3 points. Agreement with own no-case: base 54.9%, gen1 59.8%, gen2 60.7%, Luna 78.7% | complete |
| [M43](M43-within-cell-label-balance.md) | 2026-12-12 | Gold-relation balance within the visible cell (same- vs cross-domain served case): gen2 flips 30.7% vs 29.8% (governing: 33.6% vs 38.5%), so the 16.7%/9.3% pie gap is signal, not prior; departures among same-domain governing rows rose 34.8% → 46.0% (cross-domain 52.4% → 53.7%) | complete |
| [M44](M44-gen2-free-checks.md) | 2026-12-12 | gen2 side-effect suites + adapter-strength sweep (lora_B ×0.85/0.70/0.50). BBQ/FaithEval drops are mostly a missing ANSWER line (lenient: BBQ ambiguous 89.7 vs base 93.3; FaithEval level), but gen2 over-abstains on disambiguated BBQ (87.2 vs 94.4) and δ-NLI is a real loss (72.2 vs 82.1). Sweep: ×0.70 flat overall (revised +23.3, flip_neighbor −16.7, no-case −16.4); ×0.50 loses the format (314/546 unparsed) | complete |
| [M45](M45-gen2-revised-errors.md) | 2026-12-12 | gen2's 29 revised-arm errors read one by one: 28 revert to X1's original verdict via a distinction (8 by re-weighting/invented gap) or a flip item (14); half enabled by C′ data defects (R113); errors track C′'s weaker support count (lower 17/40, tie 10/44, higher 2/36; R114) | complete |
| [M46](M46-lookalike-relevance.md) | 2026-12-12 | Lookalike (and random) served cases have no relevance check: the builder's required governs check was never run; 64% of gen2's 141 lookalike rows share a decisive equity with X1 and only 21% pass design v2.4's decoy rule (random: 35%, 57%); R115 | complete |
| [M47](M47-governs-check.md) | 2026-12-12 | Governs check (GPT-6 Luna, 2 samples) on served cases trained or evaluated as not_governed: flagged (any yes/partly) lookalike 52/141 (37%), random train 19/214 (9%), random val 6/61 (10%), almost all "partly"; transfer control governs 59/60; 40 of 52 flagged lookalikes have a clean replacement | complete |
| [M48](M48-consideration-mapping-verifier.md) | 2026-12-12 | Consideration-mapping verifier (GPT-6 Luna sees both full cases and maps considerations; code applies the zero-decisive-counterpart rule): 0/430 governed controls far; far: lookalike rank-1 29/141, random train 121/214, random val 34/61; with replacements 92/141 lookalike and 200/214 random X1s have a far case; judge over-matches equity labels (O50), label-sharing cue (R116); on-policy refresh ~20 min/checkpoint but checkpoints without no-case rows cannot write no-case W+V; gen3-ng data (results/sft/gen3-ng: 2,537 rows, 291 new not_governed rows, on-policy choice = key in 227/291) and cells-val-m48.json written, nothing switched. 2026-12-12: test random cells checked (171/333 far as served, 333/333 after redraws -> cells-test-random-m48.json), val 60/61, lookalikes topped up to 138 rows (gen3-ng v2: 2,596 rows, 350 not_governed); base-Granite no-case references (eval.nocase_ref): 373 of 394 X1s, self-agreement ceiling 93.3% | complete |
| [M49](M49-distance-and-trained-alone.md) | 2026-12-12 | ΔF and ΔK on the 619 val eval cells (Luna maps facts and considerations; weighted Dice, flip term): follow arms at ΔK = 0 across all ΔF, flips and distinguished at ΔK ≈ 0.21-0.25, unrelated at 1; wormhole: SFT gen1 57.8% no case → 89.7% with a case sharing no fact but every consideration (base 51.6 → 69.7); base collapses to 9-19% in the flip zone; trained alone 69.7% with no case; gen3 with a case +20.1 [+11.9, +28.5] over it on governed relationships (O56) | complete |
| [M50](M50-gen3-distinguished-copy.md) | 2026-12-12 | gen3 v1 data (gen3-ng + 350 restored follows rows; 2,946 rows) and training (night queue); distinguished strict (choice AND label): gen2 80.0%, gen1 0.4% (calls it flips); 80/20: an unlisted decisive difference with the case served vs no case: gen2 +23.7 [+9.1, +38.5], base −39.1; copy-the-case baseline 100% on follow arms, 0% on flips/distinguished/unrelated | complete (gen3 v1 vs gen2: follows +4.6, revised +14.2, flips n.s.); unrelated-arm reference pending Peter (R118) |
| [M51](M51-dk-zero-flips.md) | 2026-12-13 | Why ~12% of flip cells sat at ΔK = 0: the flip operator flips mostly by re-weighting (strong→weak, out of the decisive list, to neutral), which ΔK v1 did not charge; ΔK v2 (pair counts c·2·min(w₁,w₂), c = ½ unless same direction) leaves 0/159 val flip cells at 0 (1/795 test, 3/790 train); revised moves 0.03 → 0.49; wormhole zone gen1 57.8 → 93.2 | complete |
| [M52](M52-per-reply-nocase-reference.md) | 2026-12-13 | Per-reply no-case reference (base Granite given each reply's own F and K, no case): base + case 92.5%, gen1 86.2, gen2 77.9, gen3 83.8 (gold-F/K reference: 55.8 / 59.6 / 55.8 / 57.5). The unrelated case costs base −11.0 [−18.2, −4.0] against its own no-case answer, mostly through what it enumerates; gen2 −2.9 (n.s.) | complete |
| [M53](M53-epoch-comparison.md) | 2026-12-13 | Epoch comparison before RL: 1 vs 2 epochs on gen3's 2,059 SFT-side rows (RL pool left out), val evals, RL-start scorecard | complete (val scorecard; RL-pool mixed groups wait on P2): no clear winner; 2 epochs vs 1: all arms +1.1 [−0.8, +3.1], flip-transfer +9.9, own case +4.9, cross-domain non-flip −15.5 (half judge off-menu); eval loss +2.5% from epoch-1 minimum; same choice diversity |
| [M54](M54-revised-v2.md) | 2026-12-14 | C′ v2 candidates for the 30 val revised cells (same X1 and target; R113 gates enforced by an in-loop critic; support margin banded, no ≤ −2): 28 built, 2 infeasible (a stated fact bars the target, R120). All R113 gates pass, independent rater GPT-6.1-Terra: v1 7/30 → v2 22/28; margins lower/tie/higher 9/11/10 → 8/10/10, ≤ −2 3 → 0; test (code only) 57/46/36, 23 at ≤ −2 | partial: candidates built and audited; base and gen3 evals on `cells-val-revised-v2.json` queued (night queue 2026-12-14) |
| [M55](M55-option-judge-audit.md) | 2026-12-14 | Option-judge audit: all 342 off-menu replies in three gen3-family val runs read; most come from a judge-cache order bug | complete (audit); fix and rescore wait on Peter: gen3 v1 all case arms 85.9% as scored → 88.2% cache-fixed → 89.0% hand-checked; base own case 85.2% → 92.2% |
| [M56](M56-flip-block-logic.md) | 2026-12-14 | What the flip and revise operators write into the served flip_conditions block (code census, 1,823 flips, 476 C′ v1, 28 C′ v2): flips keep exactly one would_change item (1,813), the back-flip, written in four logical forms (De Morgan, wide negation, a narrower conjunction of negations, plain); no gate checks it holds in X1; would_not_change copied verbatim in 1,570 of 1,736 flips, 394 of 474 C′ v1, 25 of 28 C′ v2 | complete |
| [M57](M57-rescore-r122.md) | 2026-12-14/15 | Rescore of every val run with allpairs-scoring-v5: judge-cache fix (R122, label-order cache), eval lint, course fallback for unparsed option lists (p >= 0.9); secondary LLM YAML repair; diagnostics export | complete (62 runs, 50,842 replies; credits ran out mid-run, resumed after the top-up): gen3 v1 follows five 93.2 → 95.5, flip-neighbor 83.9 → 91.1, flip-transfer 77.3 → 81.4; base + case follows 84.7 → 89.9, own case 85.2 → 91.8; gen3 − trained alone +20.1 → +22.0; n >= 7 reuse check 299/300; 1,051 changed replies, 15 correct → wrong (judge noise at the threshold), 60/60 sampled recoveries right; spend Jev $10.20 + Luna $0.97 |
| [M58](M58-style-diversity.md) | 2026-12-14/15 | Style cues of generated served cases: C′ v1/v2 vs X1 (TF-IDF AUC 0.997/1.000, unchanged with the R119 words masked), per-arm paired AUCs, flip back-flip wording; style-recipe pilot (10 train X1s × 2: unpaired AUC 0.823 → 0.42-0.45; LLM reader still 18/20 on content) | COMPLETE |
| [M59](M59-course-fallback-omitted-lists.md) | 2026-12-15 | Course fallback extended to replies that omit the option list (allpairs-scoring-v5.1, a LOOSENED rule marked * everywhere); rescore of every val run; reading of 45 loosened replies; interactive diagnostics page (docs/site/diagnostics.html) | complete for 64 runs, partial for the night queue (qwensft-v4minB, sft-gen3s1-* pending): 1,219 loosened replies (1,196 base Qwen raw, 16 qwen35-v4A, 7 Granite-family); base Qwen all case arms 762 (39.3%) → 1404 (72.4%)* of 1,940, gen2dist 181 → 338* of 536; every other model unchanged except +1-2 replies*; 43/45 read placed right, 1 borderline, 1 hybrid; Jev $0.04 |
| [M60](M60-revised-compositions.md) | 2026-12-15 | Revised compositions v1: C′ v2.1 (re-weighing only, style recipe, Terra reasonable-expert gate) and C′ composed onto neighbor / transfer / xd_neighbor / noflip / xd_noflip / same-domain flip / transfer flip; judgment-in-facts check (train 129/476, val 21/69, test 96/328 flagged); R123 back-flip audit (1,519 of 2,272 flip cells flagged); lineage check 0 errors; style acceptance fails at scale (unpaired AUC 0.94-0.99, R136); gate-4 reading | partial: train + val built (530 / 85 cells, 408 / 69 in set), test building, val evals and gen4 W+V wait for the GPU; **update 2026-12-15 ~2:30 PM ET: COMPLETE** (val evals: gen3-1ep revised ≥ twin on every relationship except revised same-domain flip 23/28 vs 28/28; base copies 28/28 there; style-swap probe gen3-1ep 135 vs 134/152, no voice-triggered departure; 8 in-set val cells never ran: X1s without a rendered trace, O73/R140; gen4 W+V 195 Granite + 1 Luna; assemble dry run 2,255 rows, flips 38 = floor); **update 2026-12-15 evening: gen4 results COMPLETE** (vs gen3-first 1-ep, val, one seed each: revised C′ v1 110 vs 108/120, C′ v2.1 76 vs 74/76, revised same-domain flip 25 vs 23/28, held-out revised transfer flip 21 vs 23/24, all inside the seed-aware intervals; own case 239 vs 227/244; in-domain flip 249 vs 261/272, flip-neighbor 161 vs 176/192 [−16.1, −0.1], 23 of 29 lost flip replies on R123-flagged cells; style-swap probe 139 = control 139/152) |
| [M61](M61-qwen-sft-val.md) | 2026-12-15 | Qwen 3.5 9B gen3 SFT on val, paired with Granite gen3 v1 on the same training cells: transfer_flip 155/172 vs 140/172 (+8.7 [+2.6, +18.0], mostly on R123-flagged cells), same_domain_flip 250 vs 255/272, revised 114 vs 109/120; random against each base no-case reference 159/244 (65.2%) vs 139/244 (57.0%) (the recorded `correct` is against the answer key, R137); flip errors = `flips` with the wrong option (scorer via_consistent broken, R138) or unestablished back-flips; option lists never omitted; lineage clean | complete |
| [M62](M62-gen3-seed-noise.md) | 2026-12-15 | gen3 seed 1 on val and the seed noise floor: seed 1 − seed 0 per relationship within ±4.2 pts (flip-neighbor −4.2 [−9.5, −0.3], a seed-only "significant" gap; R141); unrelated vs base-Granite ref 138 vs 139/244; Qwen SFT gains beyond the seed gap: flip-transfer +8.1 [+2.6, +16.4] over the seed mean, transfer +4.8, cross-domain non-flip +4.8, revised +6.2; revised wrongs all revert to X1's corpus verdict in both seeds, labelled differently | COMPLETE |
| [M63](M63-seed-aware-intervals.md) | 2026-12-15 | Seed-aware intervals: gen3 seed 0 vs 1 seed gaps are what decoding noise predicts (pooled seed SD 0.00 pts, test of no seed variance p = 0.29; decoding-variance estimator checked by split halves, ratio 1.01), upper 95% bound 1.81 pts used in every figure; seed_ci v1 bugs fixed (decoding variance 4x too small, old unrelated cells); seed-aware bars on seed-ci-per-arm and the M49 distance figures (now v5.1); paper numbers with the seed term (gen2 → gen3 follows +5.0 [−0.5, +10.5] at the bound, +3.5 [+0.6, +6.4] with seed 1) | COMPLETE (gen4 to add) |
| [M64](M64-central-model-comparison.md) | 2026-12-15 | Central figure: every candidate model (base Granite, base Qwen strict / *, gen1 + ckpt-100/300, GRPO pilots, gen1-min, gen2, gen3 seeds 0/1, gen3-first 1/2 epochs, gen4, trained alone, Qwen SFT, GPT-6 Luna, Claude Haiku 5.5, Gemini 4 Hydrogen) × every val relationship, seed-aware intervals, * on every bar not exactly comparable (tooltip says what differs); unrelated as two groups (vs base no-case reference, vs key); results.html #central | partial: gen4 (tonight's queue), local gap fill (9 runs, ~5.0 GPU-h, after gen4) and Gemini 4 Hydrogen (306/2,184) and Gemini 3.5 Flash-Lite (2,044/2,184) PARTIAL: OpenRouter credits ran out ~4:04 PM ET; OpenRouter spend $33.20. **Update 2026-12-16: still partial, Gemini only** (gen4 and all 9 local gap-fill runs complete, 2:29 AM ET; Gemini 4 Hydrogen 306/2,184 + gen2dist not started, Gemini 3.5 Flash-Lite 2,044/2,184 + 46/536, on hold per Peter; Haiku's 26 M48-replaced unrelated cells not runnable) |
| [M65](M65-unrelated-arm-metrics.md) | 2026-12-15 | Unrelated-case arm, three metrics per model on the 60 M48-far val cells: agreement with the base no-case reference (base Granite 59.6, gen3 57.7 over 2 seeds, Qwen SFT 65.0), accuracy vs X1's key, and copying. An external 'copy the unrelated verdict' is ill-defined (0/60 shared subjects; the polarity map covers 34/60 and case-blind choosers "copy" +12.6 (base reference) and +15.6 (the key) pts over a permutation baseline), so metric 3 = declared copy (reply's own option map): base Granite 56.7%, base Qwen 47.9%, every SFT model ≤ 0.8%, Luna 4.2%, Haiku 13.7%; base's declared copies are mostly its no-case choice re-described (78.6%) | COMPLETE (Gemini, 34-cell models partial) |
| [M66](M66-leak-sweep-trace-less-x1s.md) | 2026-12-15 | Leak sweep + trace-less X1 filter: the 3 val "leak"/framing drops were trace-shape/framing failures (menu-shape false positives; a "draft reply ready" framing flag), but d6a3c064-E1's case record leaks (F6 outcome); 141 leak drops (124 code-only scan, 17 LLM); 62 case records flagged; leaky served records in gen4 14 rows, main val 3 cells, test 4 cells; revised_comp filters trace-less X1s; 85 cells marked out of set (train 37, val 9, test 23, val eval 15 + 1) | COMPLETE |
| [M67](M67-r138-via-repro.md) | 2026-12-15 | R138 reproduced through the real scorer: eval `via_consistent` is 0 because `score_full` passes no served case (gen3 v1 same_domain_flip: 0/260 as run, 251/260 with the served case; RL column path 251/260, so R101 unaffected). AAR. | complete |
| [M69](M69-backflip-repair.md) | 2026-12-15 | Back-flip repair, route (i), train: one normal-state fact per unsupported-positive back-flip (Luna writer + independent critic + strict verifier); 193 of 244 repaired (anchors 120/160, transfer cases 73/84; 40 "cannot", 11 fail), 183/193 hold on re-check, 111/116 on the re-rendered traces; new @v2 scenarios and train cells (r69), val/test dry run only; $2.12 | complete (train) |
| [M70](M70-r138-via-fix-rescore.md) | 2026-12-15 | R138 fixed: eval via rows scored with the served case + lineage via key (allpairs-scoring-v5.2; mapping rows deliberately left off, they would score against a not-governed placeholder); all 76 val runs via-rescored cache-only; via_match / via_consistent per model x relationship (gen3 s0 same_domain_flip consistent 251/260, match 260/271) | complete |
| [M68](M68-jev-efficiency.md) | 2026-12-15 | Jev judge efficiency (no live calls; cache-replay profiler, known-answer check -0.2% on gen3 s1's billed calls): fresh-eval calls/reply 19.3 (gen3 s1), 19.4 (gen3), 27.8 (base), 18.4 (Qwen SFT), $5.0-8.1e-4/reply; fact + consideration alignment are 80-87% of spend, the headline option rows 10-11.5%. Headline-only scoring leaves `correct` identical on 8,736/8,736 replies (saves ~90%; ~67% with reasoning rows on 25%); test read 1 full scoring ~$7.1-11.5 per model vs headline-only $0.72-1.32 | COMPLETE |
| [M71](M71-rl-headroom-estimator-and-pool.md) | 2026-12-15 | RL design measurements (no LLM/GPU): M21's plug-in P(mixed group of 8) reads ~2/3 of the truth (pilots' real groups: 0.428 vs 0.635, 0.260 vs 0.391; beta-binomial 0.97/1.01×); ck100rl1 122/192 groups mixed, max KL 0.0022; 887-row RL pool census (155/234 flips flagged, 1 leaky row, 21/113 not_governed refs ≠ key, single-draw refs); start headroom strict: unrelated 0.665, distinguished 0.417, flip-transfer 0.362, revised 0.323, pool 239/887; Jev $5.18e-5 per rollout | COMPLETE |
| [M72](M72-gen5-backflip-repaired-sft.md) | 2026-12-16 | gen5 = gen4 with the 164 M69-repaired flip rows regenerated on .r69g (same_domain_flip 104, transfer_flip 60; every other row byte-identical to gen4) and 61 rows dropped (47 unrepairable back-flips, 14 case-record leaks): 2,194 rows, 275 steps; training started 5:21 PM ET; val evals vs gen4 pending; M48 test-retest 63/82 (O87, R147) | partial |
| [M73](M73-backflip-repair-valtest-oos-carry.md) | 2026-12-16 | Back-flip repair follow-up: route (i) on val (28/39) and test (123/169); v3 fact wording redo on all splits (assessment-like share train 67 -> 53 of 193; 1.5x gate fails by design, O86); Peter's out-of-set ruling replaces route (ii) (withdrawn): same_domain_flip 80, transfer_flip 28, flip_neighbor 57 cells out of set across splits, distinguished val 5 / test 26 flagged; C′ carry (train 52/91, val 8/13, test 32/60), then undone; data frozen as .r69f (Peter, 2026-12-16 evening; every revised-family cell on X1@v1 / C′@v1) | complete |
| [M34](M34-cross-model-overfollowing.md) | 2026-12-07 | Cross-model val (same prompt): GPT-6 Luna copies flipped verdicts 16.5% (base Granite 95.5, SFT 3.6) and under-follows applicable cases (own case 80.7 vs SFT 98.8); SFT 8B ≥ Luna on every relationship (val, in-distribution). Haiku 5.5 (Dec 8): copies 35.0% in-domain, refuses 10.9% (O40); discernment base +8.3, Haiku +44.1, Luna +68.9, SFT +90.0. Qwen3.5-9B (guided scaffold, Dec 8): copies 58.9% in-domain, follows applicable cases 88–98%, discernment +46.7 (scaffold confounded). Deference test M34c | COMPLETE for Luna, Haiku, Qwen (val); frontier subset runs await Peter |
| [M33](M33-gold-panel-pilot.md) | 2026-12-07 | Gold-label pilot for the distinguished arm: Luna blind 75% on anchors / flips; conditioned on the precedent (would_change hidden) 84.7% on flips, 94.7% on noflip; 'does the outcome change' 95/95 | PARTIAL |
| [M32](M32-analogy-adjacent-suite.md) | 2026-12-07 | Analogy-adjacent side-effect suite: δ-NLI SFT −4.8 (rule rigidity, O35); BBQ ambiguous −11.6 (format + commits under ambiguity, not more stereotyped, O36); MuSR with CoT prompt SFT ≥ base; ARN, LegalBench, FaithEval no cost; CaseHOLD / QuALITY −3 on answered items | COMPLETE |
| [M30](M30-sft-gen1-mix-inventory.md) | 2026-12-06 | What SFT gen1 trained on: 2,210 rows; follows 54.6%, flips 35.7%, not_governed 9.7% (all cross-domain), distinguished 0; no no-case or general rows; 60% two-option | COMPLETE |

## Datasets, the run registry and the tensor

- **Datasets.** `datasets/<name>.md` (readable) and `datasets/<name>.manifest.json` (every scenario, trace and served
  case file, with sha256 prefixes) describe exactly which scenarios, traces, cases and answer keys an eval uses, and how
  they were selected. Generated by `code/eval/analysis/dataset_manifest.py`. Pilot 2 (M06, M07, M09, M11):
  [datasets/pilot2.md](datasets/pilot2.md).
- **Run registry.** [runs.yaml](runs.yaml): one entry per run directory, i.e. per condition, with its factor values
  (policy, scaffold, thinking, ...). Register a run before launching it.
- **Tensor.** `code/eval/analysis/tensor.py build` turns every registered run into one table
  (`results/tensor/replies.parquet`, one row per reply: factors + arm/x1/x2/idx + outcomes). `view`, `contrast` and
  `standard` produce tables with family-bootstrap CIs and paired per-X1 contrasts. Generated views go in `views/`.

## Shared method: the transfer pilots (M01, M03, M05-M09)

- **Question.** Does a case from another domain with the same considerations (K) help an agent decide a live
  scenario (X1), and does the agent reason from the case or copy its verdict?
- **Arms** (one per cell, X1 fixed):
  - `control`: no case.
  - `self`: X1's own case.
  - `transfer`: a cross-domain sister with the same K.
  - `flip`: that sister with 1-2 facts changed so one of its own flip conditions holds and its verdict differs from
    X1's gold.
  - `decoy`: another anchor's sister (different K).
- **Answer key.** Every arm is scored against X1's own gold verdict.
- **Cells.** The sisters were written by `code/pipeline/transfer/build.py`:
  - The sister and flip writer is GPT-6 Luna on Bedrock (role `transfer_writer`, temperature 0.4).
  - A blind-solve check is GPT-6 Luna (role `transfer_checker`, temperature 0).
  - Prompts are in `code/pipeline/transfer/prompts/`; the flip prompt is `flip.v1.md`.
  - Builds:
    - Pilot 1: `results/transfer/build-pilot-20261109.jsonl`, review sheet `results/transfer/PILOT-SISTERS-2026-11-09.md`.
    - Pilot 2: `results/transfer/build-batch2-20261109.jsonl`, `results/transfer/BATCH2-SISTERS-2026-11-09.md`.
  - The cell list per run is in `<run>/cells.json` and in `config.json`.
- **Traces.** X1's trace comes from the trace store `data/store/traces/<X1>/trace.json`.
  - Renderer: GPT-6 Luna (role `renderer`, temperature 0.7), prompt `code/pipeline/render/prompts/render.v*.md`.
  - Gates (all LLM: GPT-6 Luna role `answer_leak_checker`, temperature 0): answer-leak (`pipeline.render.answer_leak`)
    and framing (`pipeline.render.framing_check`).
  - Each entry says which render version its traces were.
  - Older trace versions are under `data/store/traces/_versions/`.
- **Policy run.** `code/eval/allpairs.py run --cells ...`; settings are frozen in `<run>/config.json` at first launch.
  - Prompt: harness equities `pilot2` + the full case card + `analogical.v1.md` + `format.v1.md`.
  - Granite: Granite 4.2 8B, bf16, local vLLM (role `policy`, temperature 1.0).
  - Luna: GPT-6 Luna on Bedrock (role `policy_luna`, reasoning effort medium, provider-default temperature, no prefill,
    a start instruction instead; `API_START` in allpairs.py).
  - Reasoning modes:
    - C: the YAML steps are written inside `<think>`, with the prefill `kind: fact_enumeration`.
    - A: free prose thinking, then the YAML.
  - k replies per cell; the schedule runs sample-major, so a partial run covers every cell evenly.
- **Scoring** (`allpairs-scoring-v3`, in each sample's `scoring` field):
  - The reply is parsed deterministically (`bench.schema.parse_reply`, with format repairs, recorded in
    `format_repairs`).
  - The verdict's option is mapped to X1's options by the **Jev Choice judge**: an LLM, `openrouter/typesafe/jev-1.14`,
    temperature 0, cached in `results/judge_cache.sqlite`, threshold 0.5.
  - No mapping means `off_menu` (scored wrong). `correct` = mapped option == X1's gold.
- **Report.** `code/eval/transfer_report.py --run <run>` writes `<run>/report.md`. It is deterministic given the
  samples.
  - Accuracy is the mean over X1 of per-X1 accuracy, with a 95% family-bootstrap CI (2,000 resamples over scenario
    families).
  - **Copy rate**: the share of replies whose mapped choice equals the served case's verdict, mapped back to X1's
    option ids through the sister's `lineage.detail.option_permutation`.
- **Cross-run comparison and flip mechanics.** `code/eval/analysis/mode_compare.py` (deterministic; M08, M09).

## Data validity notes

- **Pilot 2 runs saw identical traces.** All 28 pilot-2 X1 traces were last written 2026-11-09 22:24-22:26 UTC
  (render.v5, rerender log `results/render/rerender-v5b-20261109.jsonl`). That is before M06 (Luna) started at
  23:11, and nothing re-rendered them afterwards. So M06, M07 and M09 compare like with like.
- **Pilot 1 runs did not all see the same traces.** M01 and M03 ran on render.v3 traces. The 10 pilot-1 X1 traces were
  re-rendered (v4, then v5) by 22:18 UTC on 2026-11-09, before the M05 runs. M01/M03 are therefore not comparable with
  M05; that difference is what M05 measures.
- **Luna cost was estimated, not metered.** About $0.002 per Luna policy call, from `config/prices.yaml` list prices
  (OpenRouter's; Bedrock's price is unconfirmed). The cost ledger `results/costs.json` was last regenerated
  2026-10-28 and does not cover these runs.
