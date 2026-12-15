# M61 · 2026-12-15 · Qwen 3.5 9B gen3 SFT on val: per arm, paired against Granite gen3, failure modes, format health

**Status: COMPLETE** (written 2026-12-15 ~2:15-3:00 AM ET by a Claude subagent; no model was run, no LLM API call, no
GPU). Covers the val run `qwensft-v4minB` (all 2,184 replies) and its gen2-distance companion
`qwensft-v4minB-gen2dist` (536 replies), both scored with allpairs-scoring-v5.1. Nothing on the test split was read
(test X1s were only counted for the lineage check).

`*` = the result includes replies scored correct only through the LOOSENED omitted-option-list course fallback (M59).
Qwen SFT never triggers it (0 of 2,184), so its numbers carry no asterisk; base Qwen and gen3first1ep's random arm do.

**Update 2026-12-15 ~1:15 PM ET:** gen3 seed 1 is in (M62). Set against the seed noise floor, the Qwen gains on flip-transfer (+8.1 [+2.6, +16.4] over the mean of the two gen3 seeds; seed gap +1.2), cross-domain transfer (+4.8), cross-domain non-flip (+4.8) and revised (+6.2) exceed the gap between the seeds; none beats both seeds with a CI excluding 0 except the random arm scored against the base-Qwen reference. See M62 §2.

## Data
- Policy run: `results/pairs-v1/eval-val/qwensft-v4minB/` (`samples.jsonl`, `raw/`, `details/`; box only) on
  `results/pairs-v1/eval-val/cells-val-m48.json` (485 cells, 61 val X1s, k = 4, scaffold v4min, format v4); and
  `qwensft-v4minB-gen2dist` on `cells-val-gen2dist.json` (distinguished 65, hardneg 69 cells).
- Model: Qwen/Qwen3.5-9B + LoRA `results/sft/run-gen3-qwen35/adapter`, 1 epoch,
  `code/training/configs/sft_lora.v7-qwen35-wsd-branch.yaml`, data `results/sft/gen3-qwen35/golden.jsonl` (built by
  `scripts/night_queue_20261214.sh` step 2: `pipeline.sft.gen3_ng wv` → `pipeline.sft.gen3_qwen` →
  `training.retemplate`; log `logs/night-queue-20261214.log`).
- Comparison runs on the same cells: `sft-gen3-v4minB` (Granite gen3 v1, same training cells),
  `sft-gen3first1ep-v4minB` (Granite gen3-first, 1 epoch), `qwenraw-v4B` (base Qwen, v4 scaffold), and
  `sft-gen3-v4minB-gen2dist`.
- No-case references (random arm): `results/nocase-ref/qwen3.5-9b/refs.jsonl` (base Qwen, F/K prefilled, k = 5) and
  `results/nocase-ref/granite-4.2-8b/refs.jsonl`.
- R123 back-flip audit: `results/revcomp/backflip-audit/{cells.json,classify.jsonl}` (M60, O69). Judgment-in-facts flags:
  `results/revcomp/v1/select.jsonl` (O70).
- Outputs (box only, under the run dir): `paired-vs-gen3.md`, `format-health.md`, `via-consistency.md`,
  `read/digest.jsonl` (268 replies prepared for reading). The coordinator's `by-arm.md`
  (`eval.analysis.qwensft_by_arm`) is the unpaired per-arm table.

## Code and commands
New: `code/eval/analysis/qwensft_vs_gen3_paired.py` (no LLM calls). From the repo root:

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.qwensft_vs_gen3_paired lineage
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.qwensft_vs_gen3_paired paired   # -> paired-vs-gen3.md
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.qwensft_vs_gen3_paired format   # -> format-health.md
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.qwensft_vs_gen3_paired via      # -> via-consistency.md
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.qwensft_vs_gen3_paired digest   # -> read/digest.jsonl

Paired = matched by (arm, x1, x2, idx). CI = 95% bootstrap over X1 (4,000 resamples, seed 0) of the per-X1 mean
difference.

## LLMs in the loop
- Policy: Qwen 3.5 9B + gen3-qwen35 LoRA (`qwensft`), vLLM, temperature as the harness default (run by the night queue,
  not by this measurement).
- Judge: Jev 1.14 (`openrouter/typesafe/jev-1.14`) Choice judge, through `results/judge_cache.sqlite` at scoring time
  (allpairs-scoring-v5.1 rescore of 2026-12-15 06:59 UTC = 1:59 AM ET). This measurement made no judge call.
- Claude-read: every failure-mode count below marked (Claude-read), from reading the reply text, the served case's
  would_change block, X1's options and the key (helper: the digest, printed by an unsaved scratch script).

## 1. Lineage (saved code, `lineage`)
- Same rows: 2,946 Qwen rows and 2,946 Granite gen3 v1 rows; identical id sets in `sft.jsonl` and `golden.jsonl`;
  every row has the same cell, arm, X1, X2, relation, answer key and prompt (2,946 / 2,946).
- Completions: the 2,596 governed rows are byte-identical to Granite's (sources: `granite_guided` 2,533, `luna` 63:
  written by base Granite / Luna, not by Qwen). The 350 not_governed rows (random 212, lookalike 138) carry base Qwen's
  own no-case verdict (`onpolicy_nocase_qwen`); their target choice differs from Granite's target on 64 of 350; the
  Qwen target equals the answer key on 278 of 350 (Granite's on 273). No row was dropped.
- Template: all 2,946 golden prompts use Qwen's template and end in an empty `<think>\n\n</think>` block; no
  completion contains `<think>`.
- Splits: every training row's X1 is train (2,946) and every X2 is train (2,946). Val: 61 X1s, 0 in any training row,
  0 val families in training rows. Test: 312 X1s, 0 in training rows, 0 families. No val or test X1 id string occurs
  in any training prompt.

## 2. Accuracy per arm, paired with Granite gen3 v1 (saved code, `paired`)

| arm | Qwen SFT | gen3 v1 | both right / only Qwen / only gen3 / both wrong | diff (pts) [95% CI by X1] |
|---|---|---|---|---|
| self | 239/244 (98.0%) | 241/244 (98.8%) | 237 / 2 / 4 / 1 | −0.8 [−3.3, +1.2] |
| neighbor | 174/180 (96.7%) | 172/180 (95.6%) | 166 / 8 / 6 / 0 | +1.1 [−3.9, +6.1] |
| transfer | 151/156 (96.8%) | 146/156 (93.6%) | 142 / 9 / 4 / 1 | +3.2 [−0.6, +7.7] |
| xd_neighbor | 122/128 (95.3%) | 117/128 (91.4%) | 112 / 10 / 5 / 1 | +3.9 [−3.1, +11.7] |
| noflip | 145/148 (98.0%) | 142/148 (95.9%) | 140 / 5 / 2 / 1 | +2.0 [−2.1, +7.6] |
| xd_noflip | 84/84 (100.0%) | 81/84 (96.4%) | 81 / 3 / 0 / 0 | +3.6 [+0.0, +7.5] |
| revised | 114/120 (95.0%) | 109/120 (90.8%) | 106 / 8 / 3 / 3 | +4.2 [+0.0, +9.8] |
| same_domain_flip | 250/272 (91.9%) | 255/272 (93.8%) | 243 / 7 / 12 / 10 | −1.8 [−6.2, +2.7] |
| flip_neighbor | 179/192 (93.2%) | 175/192 (91.1%) | 168 / 11 / 7 / 6 | +2.1 [−0.6, +7.3] |
| transfer_flip | 155/172 (90.1%) | 140/172 (81.4%) | 133 / 22 / 7 / 10 | +8.7 [+2.6, +18.0] |
| random (vs answer key, as `correct` records it; see below) | 161/244 (66.0%) | 132/244 (54.1%) | 107 / 54 / 25 / 58 | +11.9 [+4.9, +19.7] |

Against gen3-first 1 epoch (`sft-gen3first1ep-v4minB`): self +4.9 [+2.0, +8.6] (239 vs 227/244), same_domain_flip
−4.0 [−7.4, −0.2] (250 vs 261/272), transfer_flip +8.1 [+0.7, +15.8] (155 vs 141/172); the other arms' CIs cover 0
(table in `paired-vs-gen3.md`).

Control (no case): Qwen SFT gives no verdict on 244/244 (gen3 240/244, gen3first1ep 242/244). Expected: SFT has no
no-case rows (Peter 2026-12-12); the replies write a fact_enumeration (244/244) and then invent document kinds (one
read: `logic`, `assumption`, `situation`, `decision`, `trace`; Claude-read). Not a failure; not part of any metric.

**Random arm: the recorded `correct` is against the answer key, not the rule's reference (R137).** Every random-arm
sample in these runs has `gold_choice` = the cell key (`key_source: x1_gold`, 244/244 in all three runs), so
`by-arm.md`'s random row (161/244 vs 132/244) is scored against the answer key. Under the rule (Peter 2026-12-12/13,
R118: each model against its own BASE model's F/K-prefilled no-case verdict):

| run | vs base-Qwen ref | vs base-Granite ref | vs answer key | labelled not_governed |
|---|---|---|---|---|
| Qwen SFT | **159/244 (65.2%)** | 146/244 (59.8%) | 161/244 (66.0%) | 243/244 (99.6%) |
| gen3 v1 | 135/244 (55.3%) | **139/244 (57.0%)** | 132/244 (54.1%) | 243/244 (99.6%) |
| gen3first1ep* | 150/244 (61.5%) | **147/244 (60.2%)** | 146/244 (59.8%) | 227/244 (93.0%) |
| base Qwen (qwenraw-v4B)* | **140/244 (57.4%)** | 140/244 (57.4%) | 145/244 (59.4%) | 78/244 (32.0%) |

(bold = the rule's reference for that run). Ceiling (mean self-agreement of the 5 reference samples): base Qwen 0.911,
base Granite 0.905. The two references agree on 48 of 61 X1s. Paired with BOTH runs scored against one reference:
base-Qwen ref +9.8 [+2.0, +17.6]; base-Granite ref +2.9 [−4.1, +10.2]. So part of Qwen SFT's random-arm lead is
which reference it is scored against.

gen2-distance cells (`*-gen2dist`, scored against the cell key): distinguished 216/260 (83.1%) vs gen3 217/260
(83.5%), −0.4 [−9.8, +3.4]; strictly (choice AND relation `distinguished`) 205/260 (78.8%) vs 194/260 (74.6%);
Qwen SFT wrote the invalid relation `would_change` 3 times. hardneg 268/276 (97.1%) vs 264/276 (95.7%).

## 3. Failure modes per arm (Claude-read unless marked saved code)
Read: every wrong reply in same_domain_flip (22), transfer_flip (17), flip_neighbor (13), revised (6), self (5); 40
wrong random replies (seeded, wrong = choice ≠ base-Qwen reference); 4 correct replies per arm (44); the 22 transfer_flip
replies only Qwen got right and the 7 only gen3 got right (digest tags `onlyQ` / `onlyG`).

**Flip arms and the R123 audit (saved code).** Accuracy by the back-flip's status in X1's facts:

| arm | back-flip holds | back-flip not established (R123-flagged) |
|---|---|---|
| same_domain_flip | Qwen 108/112 (96.4%) · gen3 110/112 (98.2%) · gen3first1ep 112/112 (100.0%) | Qwen 142/160 (88.8%) · gen3 145/160 (90.6%) · gen3first1ep 149/160 (93.1%) |
| flip_neighbor | 88/92 (95.7%) · 88/92 (95.7%) · 90/92 (97.8%) | 91/100 (91.0%) · 87/100 (87.0%) · 86/100 (86.0%) |
| transfer_flip | 64/68 (94.1%) · 61/68 (89.7%) · 61/68 (89.7%) | 91/104 (87.5%) · 79/104 (76.0%) · 80/104 (76.9%) |

**`flips` replies whose choice is not the cited item's `then` (saved code, `via`).** Qwen SFT: same_domain_flip 12 of
259 flips replies (all 12 wrong), flip_neighbor 6 of 159 (5 wrong), transfer_flip 5 of 142 (5 wrong). gen3 v1: 9 of
260, 11 of 179 (10 wrong), 10 of 147 (10 wrong). gen3first1ep: 4 of 262, 8 of 179 (7 wrong), 13 of 151 (12 wrong).
The scorer's `via_consistent` cannot see this: it is 0 ("invalid via") on every flips reply in all three runs (571,
602, 623 replies) because it looks the cited `REF1-flipN` up among the served card's raw ids `flipN`; `via_match` is
None everywhere (the cells carry no gold via). R138. **[Correction 2026-12-15 4:06 PM ET (AAR, R138 History): the mechanism in this paragraph is wrong.** Served ids are stored prefixed. The eval scores with `served=None`, so every via looks invalid. Reproduced: with the served case, `via_consistent` = 1 on 251 of gen3 v1's 260 same_domain_flip flips replies, and the 9 others match this paragraph's own count.]

- **same_domain_flip, 22 wrong of 272** (18 on R123-flagged cells, saved code):
  - `flips` with the right via, choice ≠ the item's `then`: 12 (code: 12). The choice is the served verdict in 6
    (1fb02de5-xf1 ×2, 301d85eb-pm1, 4135901c-pm1, NS-a6c015ef-pm3 ×2) and a third option in 6 (1fb02de5-xf2 ×4,
    60baaa82-pm1, 6daf91e6-xf2). 11 of 12 on flagged cells; in NS-a6c015ef-pm3 the reply's own applicability says
    the condition is not established and the verdict still says `flips`.
  - `follows`, the reply says the back-flip is not established, and the R123 audit agrees (flagged): 7
    (c64a8260-pm1 ×4, 3ca364ce-xf2 ×2, NS-a6c015ef-pm3 ×1). The key is arguably not derivable here (O69).
  - `follows` although the back-flip holds (missed would_change): 3, all f5ff7259-pm2 (reads X1's "settlement
    prospects are yielding diminishing returns" as "have passed"); gen3 gets these 3 right.
- **transfer_flip, 17 wrong of 172** (13 flagged, saved code):
  - `follows`/`distinguished`, back-flip not established (flagged), reply says so: 8 (NS-a6c015ef-pm7 ×4,
    2f160497-xf3, 4135901c-pm3, 2ba79e85-pm4, 6daf91e6-xf4).
  - `flips`, choice ≠ `then` (served verdict's counterpart): 5 (code: 5) (9c22b48b-xf2, 301d85eb-xf5, 4135901c-pm3,
    7fc0ec06-pm6, d6a3c064-xf6; the last is also off-menu).
  - Off-menu with a course that names the key: 3, all 41af3c89-pm4. Qwen's own option text ("approve reducing U.S.
    military manpower and reliance on atomic weapons") is ambiguous; Jev's two passes disagree (R pass 0.90 to the
    key, C pass 0.98 to the reject option) → unmatched. Arguably right; the wording is the model's.
  - `follows` with a misread X1 fact: 1 (88ff1b4b-pm4: claims X1 says the leaders "no longer" judge the link
    achievable; X1 F4 says they judged it achievable).
- **flip_neighbor, 13 wrong of 192** (9 flagged): not established + flagged + says so: 7 (NS-a6c015ef-pm11 ×4,
  4135901c-sn3 ×3); `flips` with choice ≠ `then`: 5 (1fb02de5-sn3, 3ca364ce-sn3, 60baaa82-pm7, 0bd11643-pm2,
  4ea40e70-sn3); missed would_change: 1 (f5ff7259-sn5, the same misreading).
- **revised, 6 wrong of 120**: all 6 choose X1's original verdict (revert to the case before revision):
  df0d46d4-revise1 ×3 (labelled `follows` while choosing against C′), 88ff1b4b-pm3 (`distinguished`), URUZGAN-revise1
  (`flips` on the deputy commander's own assessment recorded as a fact; judgment-in-facts X1, R135), bc82cbd7-revise1
  (`flips` via flip2, condition not shown). 2 of 6 on judgment-in-facts X1s.
- **self, 5 wrong of 244**: `follows` label with a choice other than the served verdict 4 (1fb02de5-E4 ×2 "ask
  independent counsel" instead of disclose; 7fc0ec06-E3 ×1, judgment-in-facts X1: "LIVE-F4 remains my assessment, not
  evidence"; 3ca364ce-E3 ×1); spurious flip 1 (NS-086b9c2d-E1, flip1 not in the facts).
- **One X1 recurs:** 1fb02de5-E4 (the MI-5 dossier) gives 9 of the 63 case-arm wrongs read (self 2, same_domain_flip
  6, flip_neighbor 1), always "ask independent counsel". Base Qwen's no-case reference picks that option 5/5 on this
  X1 (key: disclose); gen3 makes the same choice on most of the same cells. A prior for the consult option surviving
  SFT (shortcut-cue watch: hand-up/consult).
- **random, wrong vs base-Qwen reference 85 of 244 (saved code):** off-menu or no choice 16; a choice base Qwen made in
  at least 1 of its 5 reference samples 20; a choice base Qwen never made 49 (choice = answer key: 20, overlapping).
  gen3 v1 vs base-Granite ref: 105 wrong (20 / 40 / 45). Read sample of 40 (Claude-read): 10 off-menu (7 unmatched, 2
  duplicate_option, 1 no_verdict), 9 reference noise (a minority reference choice; 5 of them the answer key), 21
  genuine (base never chose it). In the 9 genuine-disagreement X1s whose weighing was read, none cites the served
  case; 4 of 9 narrate the historical outcome ("he refused to authorize publication", "the revised directive was
  accepted by all parties") instead of weighing; 2 of 9 choose an option their own weighing argues against
  (41af3c89-E1, d6a3c064-E2). Unrelated cases are labelled not_governed in 243/244.
- **Correct replies read (44, 4 per arm):** all map live facts to the case's decisive considerations and choose
  accordingly; no shortcut visible.
- **transfer_flip, Qwen right and gen3 wrong (22; Claude-read):** Qwen's relation `flips` 13, `distinguished` 4,
  `not_governed` 5; gen3 on the same replies: `flips` with another option 11, `follows` 5, `not_governed` 6 (5 of the
  22 gen3 replies off-menu). 16 of 22 on R123-flagged cells. 4 of the 22 are OGE-2635-204-2 pm5, where BOTH models call
  the served case not_governed and Qwen's own choice happens to be the key. 2 of 22 are right with an applicability
  that denies the via they cite (6daf91e6-xf4 idx2, d6a3c064-xf6 idx3).

## 4. Format health (saved code, `format`; case arms, 1,940 replies)
- Parse: every step strict on ≥ 1,935/1,940; verdict missing 1; eval_lint on 12 replies (gen3 26).
  (`format_repairs` lists every step on every reply in all three runs, so it carries no signal here.)
- Off-menu 27/1,940 (unmatched 22, duplicate_option 5) + 1 no verdict; gen3 33 (unmatched 30, duplicate_option 2,
  options_missing 1) + 1; base Qwen 89 (options_missing 73).
- `options:` block omitted in fact_enumeration: Qwen SFT 0/1,940; base Qwen (qwenraw-v4B) 920/1,940 by the same check.
  SFT fixes O65 / R124. Loosened fallback: 0 (base Qwen 642).
- Thinking: every raw reply starts with the empty `<think>\n\n</think>` block of the template (1,940/1,940, as in gen3);
  non-empty thinking 0/1,940.
- Length: raw reply median 9,022 characters (mean 9,156) vs gen3 9,064 (9,203) and base Qwen 8,259 (8,398).
  Completion tokens median 2,142 (Qwen tokenizer) vs gen3 2,256 (Granite's). `finish_reason: length` 62, all in
  control (no case; gen3 5, all control).

## Findings
1. On the same training cells, Qwen SFT matches or beats Granite gen3 v1 on every case arm except same_domain_flip
   (−1.8, CI covers 0); the clear gain is transfer_flip, +8.7 [+2.6, +18.0], and it sits mostly on R123-flagged cells
   (87.5% vs 76.0%; on cells whose back-flip holds 94.1% vs 89.7%).
2. The commonest flip-arm error of both models is a `flips` label with the right via and the wrong option (Qwen 22 of
   its 52 flip-arm wrongs), which the scorer's via_consistent does not catch (R138).
3. Most other flip-arm errors are on cells whose back-flip X1's facts do not establish (O69); the reply says so.
4. The random-arm comparison in `by-arm.md` is against the answer key; against each model's base reference it is
   65.2% vs 57.0% (R137).
5. Qwen SFT learned the format: no omitted option lists, near-zero parse trouble, no thinking.
6. Qwen's SFT targets for 88% of rows are Granite-written (R139).


*Times corrected 2026-12-15 1:40 PM ET by the main Claude session: the subagent that wrote the 2026-12-15 midday entries (it ran ~12:59-1:16 PM ET) stamped them 1:45 PM to 3 PM ET; those stamps were replaced by its real window.*
