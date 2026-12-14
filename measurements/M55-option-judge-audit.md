# M55 · 2026-12-14 · Option-judge audit: off-menu replies come mostly from a judge-cache order bug

**Status: COMPLETE (audit); fix and rescoring not done** (waiting on Peter). Peter asked 2026-12-14 ~10 AM ET: "why
would the option judge be failing to match a reply to an option? have a subagent go investigate; read all of them."
Report `results/pairs-v1/eval-val/option-judge-audit/REPORT.md` (box only), with `classifications.jsonl`,
`all-samples-corrected.jsonl`, `variants-offmenu.jsonl`. Code (new files): `code/eval/analysis/option_judge_audit.py`,
`option_judge_audit_labels.py`.

## Data
Val runs `results/pairs-v1/eval-val/{sft-gen3-v4minB, sft-gen3first1ep-v4minB, sft-gen3first2ep-v4minB}` and their
`-gen2dist` siblings (2,720 replies each); all 342 off-menu replies read. Base contrast: `base-v4B(-gen2dist)`, 45 of its
207 off-menu replies read (all 17 in the own-case arm). Leads from M54: `base-v4B-revv2` 03902 #1, `sft-gen3-v4minB`
revised 04458 #1.

## Finding: the cache, not the judge
`scorers.judge.CachedJudge` keys on the rendered prompt but stores the probabilities in the caller's candidate order.
`render_choice` shuffles candidates with a seed from `_perm(item, candidates)`, which depends on the caller's order, so
two calls with the same candidate texts in different orders can render the identical prompt (with two candidates about
half the time; parent check: 21 of 40 random items give identical prompts for [A, B] and [B, A]). The second call then
reads the first call's answer in the wrong order: the R pass comes back crossed, S collapses and the reply is
off-menu. R98's earlier explanation (Jev confused by identical LIVE-Ox labels) is wrong: the judge never sees the ids.
Parent verified the mechanism by reading `code/scorers/judge.py` (`_perm`, `render_choice`, `CachedJudge`).

| off-menu cause (SFT runs) | gen3 v1 | 1 epoch | 2 epochs |
|---|---|---|---|
| total off-menu | 112 | 124 | 106 |
| cache collision | 64 | 81 | 80 |
| YAML broke the option list | 10 | 5 | 5 |
| duplicate option | 8 | 11 | 6 |
| judge missed a paraphrase | 13 | 12 | 6 |
| hybrid course | 5 | 7 | 4 |
| answers a different question | 12 | 7 | 5 |
| copies the served case's option | 0 | 1 | 0 |

Of the 342: 256 clearly chose the gold option, 33 clearly a wrong key option, 24 a key option on a looser reading (16
gold, 8 wrong), 29 truly off-menu (25 in the unrelated arm: invented conditional or procedural courses).

## Corrected choice accuracy, all case arms (2,476 replies; no choice = wrong)

| model | as scored | cache fixed | hand-checked (clear) |
|---|---|---|---|
| gen3 v1 | 2,126 (85.9%) | 2,185 (88.2%) | 2,203 (89.0%) |
| 1 epoch | 2,135 (86.2%) | 2,212 (89.3%) | 2,228 (90.0%) |
| 2 epochs | 2,148 (86.8%) | 2,224 (89.8%) | 2,234 (90.2%) |

(The report labels gen3 v1 "final, 2 ep"; it is one pass over 2,946 rows.) Per-arm tables in the report, e.g. gen3 v1
neighbor 89.4 → 95.6 (cache fix), flip-neighbor 83.9 → 90.6, distinguished 79.6 → 83.5.
- M53: the 2-epoch run's cross-domain non-flip "drop" is an artifact: 13 of 16 misses off-menu, all 13 chose gold;
  corrected 81/84 (96.4%), not 68/84. "7 naming the gold id" was coincidence (only 6 number options in the key's order).
  1 vs 2 epochs corrected: 2,228 vs 2,234; no winner; largest real gap flip-transfer (90.1 vs 82.0 for 2 epochs).
- Base own case: all 17 off-menu replies chose gold (11 YAML: a comment after the closing quote of a copied option;
  5 cache; 1 duplicate). Corrected 225/244 (92.2%), not 208/244 (85.2%). Revised (115/120, 95.8%) has no off-menu
  because base words the colliding Senate X1's options differently there.

## Fixes (audit's estimates; Peter decides)
1. Cache stores answers in shown-label order (map back through the permutation); re-ask ambiguous entries; rescore.
   Recovers 225 of 342 SFT off-menu, 0 false matches, changes 0 of 7,085 SFT matched replies. The same cache serves
   fact and consideration alignment and the GRPO reward (not measured).
2. Tolerant option parsing when the first document fails: +17 SFT, +28 hand-labelled base, 0 false.
3. Duplicate options: map an unpaired chosen option to the one key option it covers above 0.5: +12, 1 wrong.
4. Course-text fallback only when the id cannot be resolved, threshold 0.9: +68 after fix 1, 0 wrong, forces 8 truly
   off-menu onto a key option (at 0.5 it forces 19 of 29).
5. Not recommended: one-pass fallback (10 wrong + 17 forced); relabelling ids (no effect).
No silent false matches in 20 matched replies read and a 600-reply course check.

## LLMs in the loop
Policy replies as stored (Granite 4.2 8B base and LoRAs). Judge: Jev 1.14 via OpenRouter, 15,257 fresh calls ($0.33)
for the label-order re-reads. Classifications: Claude-read (subagent), no second reader.
