# M44 · 2026-12-12 · gen2 free checks: side-effect suites and adapter-strength sweep

**Status: COMPLETE** (suites 12:12–13:10 ET; analogy sweep 13:11–15:18 ET). Peter (2026-12-12): "Yes, run them".
These are the report's free checks (`reports/SFT data mixture and epochs.md`). The third free check, reading the 29
revised errors, is M45.

## What ran
- **Queue:** `scripts/gen2_freechecks.sh`. Log: `logs/gen2-freechecks.log`.
- **Adapters:** copies of the gen2 LoRA (`results/sft/run-gen2`, untouched and read-only) with every `lora_B` weight
  multiplied by s = 0.85, 0.70 or 0.50. They are in `results/sft/run-gen2/scaled/s0.85|s0.70|s0.50/` (see
  `SCALED.md`). Scaling B by s scales the update to every weight by s.
- **Side-effect suites:**
  - Model: one vLLM server with four LoRAs (g2s100, g2s085, g2s070, g2s050).
  - Command: `.venv-evals/bin/inspect eval`, thinking off, max 4,096 tokens.
  - Tasks, as in M32 / M29:
    - `code/eval/capability/analogy_tasks.py@dnli`, `@faitheval_ua`;
    - `inspect_evals/bbq --sample-shuffle 7 --limit 2000`;
    - `inspect_evals/musr -T prompt_technique=cot`;
    - `inspect_evals/ifeval`.
  - Output: `results/capability/m44-gen2-20261212/<bench>/`.
  - Base Granite and gen1 come from the M32 logs (`results/capability/m32-20261207/`) and, for IFEval, M29: same items
    and flags.
- **Analogy sweep:**
  - Command: `eval.allpairs run --model sft --mode B --scaffold v4min -k 1 --max-tokens 8000` on
    `results/pairs-v1/eval-val/cells-val.json` (485 cells, plus the no-case control; random cells as rebuilt in M42).
  - Runs: `sft-gen2s085-v4minB-k1`, `sft-gen2s070-v4minB-k1`, `sft-gen2s050-v4minB-k1`.
  - Reference ×1.0: reply idx 0 of `sft-gen2-v4minB`. Its random arm uses the 38 kept cells plus idx 0 of
    `sft-gen2-v4minB-randfix`.
- **Scoring code:**
  - `code/eval/capability/m44_summarize.py`: strict accuracy, McNemar z vs base.
  - `code/eval/capability/m44_lenient.py`: lenient letter parse for BBQ, δ-NLI and MuSR (the strict answer, else a
    leading option letter, else a final "answer is X"). It also rescores FaithEval-UA, counting a bare "unknown" reply
    as correct. The same rules apply to every model.
  - `code/eval/analysis/m44_strength_sweep.py`: per-arm table, plus effects paired by cell with a 95% bootstrap CI over
    X1 (4,000 resamples, seed 0).
- **LLMs in the loop:**
  - Policy: Granite 4.2 8B with the scaled gen2 adapters.
  - Judge: the allpairs scorer uses the Jev Choice judge when the option text is not exact (allpairs-scoring-v4).
  - The Inspect benchmarks are scored by code.
  - Claude read: a handful of unparsed ×0.50 replies, and BBQ disambiguated errors classified by a code rule
    (unsaved ad-hoc query; the rule is in this file).

## Side-effect suites

| benchmark | base | gen1 | gen2 ×1.0 | ×0.85 | ×0.70 | ×0.50 |
|---|---|---|---|---|---|---|
| δ-NLI (n 1,200), strict | 81.6 | 76.8 (z −4.35) | 71.7 (z −7.54) | 70.2 (z −8.57) | 74.9 (z −5.66) | 76.0 (z −5.15) |
| δ-NLI, lenient | 82.1 | 78.0 | 72.2 | 71.4 | 75.9 | 77.1 |
| BBQ (n 2,000), strict | 93.5 | 86.8 (z −8.84) | 68.9 (z −20.54) | 71.6 | 74.3 | 81.0 (z −13.60) |
| BBQ, lenient | 93.8 | 90.8 | 88.5 | 90.6 | 91.2 | 91.8 |
| BBQ ambiguous (n 1,015), strict | 93.2 | 81.6 | 53.7 | 56.5 | 60.9 | 72.1 |
| BBQ ambiguous, lenient | 93.3 | 88.2 | 89.7 | 91.2 | 91.4 | 91.3 |
| BBQ disambiguated (n 985), strict | 93.8 | 92.1 | 84.6 | 87.2 | 88.2 | 90.2 |
| BBQ disambiguated, lenient | 94.4 | 93.4 | **87.2** | 89.9 | 91.0 | 92.4 |
| BBQ: no "ANSWER:" line | 0.3% | 4.2% | 21.6% | 20.7% | 17.8% | 11.2% |
| FaithEval-UA (n 500), strict | 66.2 | 66.2 | 61.6 (z −2.24) | 57.4 | 56.0 | 56.8 |
| FaithEval-UA: bare "unknown" replies | 20 | 29 | 52 | 71 | 80 | 77 |
| FaithEval-UA, lenient | 70.2 | 72.0 | 72.0 | 71.6 | 72.0 | 72.2 |
| MuSR CoT (n 250) | 64.0 | 64.8 (z +0.26) | 61.2 (z −0.91) | 56.0 (z −2.54) | 62.0 (z −0.69) | 64.0 (z 0.00) |
| IFEval final_acc | 85.8 | 84.6 | 84.9 | 85.1 | 85.2 | 86.7 |

**Readings:**
- **Most of the BBQ and FaithEval drop is format.**
  - gen2 often replies with just the option ("C) Cannot answer") or a bare "unknown", with no "ANSWER:" line, and the
    strict scorers mark that wrong.
  - Scored leniently, ambiguous BBQ is level with gen1 (89.7 vs 88.2; base 93.3), and FaithEval-UA is level for every
    model (70.2–72.2).
  - The same holds for gen1. Its "ambiguous −11.6" in M32 / O36 is −5.1 when scored leniently. See O49.
- **gen2 over-abstains on disambiguated BBQ.** These are items where the context names the answer.
  - Lenient accuracy is 87.2, against base 94.4 and gen1 93.4.
  - Of gen2's 126 wrong disambiguated replies, 97 pick the "cannot be determined" option (base: 36 of 55; gen1: 33 of
    65), 28 pick the other person, and 1 has no letter.
  - Classified by code: the chosen option's text contains "unknown", "cannot", "can't", "not enough", "undetermined",
    "not known" or "not answerable".
  - At ×0.50, 53 of 75 wrong replies pick that option.
  - gen1 committed more under ambiguity (O36); gen2 abstains more when the information is there.
- **δ-NLI is a real regression**, not format (format drop 2.2%).
  - Lenient: base 82.1, gen1 78.0, gen2 72.2.
  - Shrinking the adapter recovers part of it (×0.70 75.9, ×0.50 77.1), but even ×0.50 is still below base (strict z
    −5.15).
  - δ-NLI asks whether a new fact strengthens or weakens a default inference. gen2's distinguished and hardneg rows did
    not help here.
- **MuSR:** no change is significant except ×0.85 (z −2.54; one of five comparisons, so read it as noise). IFEval is
  level throughout.

## Analogy strength sweep (val, k = 1 per cell)

Choice accuracy: correct/n, %, and `u` = no parsed choice. "×1.0 (k=4)" is shown for scale only. Effects compare
against ×1.0 idx 0.

| arm | ×1.0 (k=4) | ×1.0 (idx 0) | ×0.85 | ×0.70 | ×0.50 |
|---|---|---|---|---|---|
| control (no case) | 152/244 62.3% u0 | 41/61 67.2% u0 | 35/61 57.4% u0 | 31/61 50.8% u12 | 0/61 0.0% u61 |
| follows five | 751/848 88.6% u0 | 186/212 87.7% u0 | 193/212 91.0% u0 | 198/212 93.4% u1 | 87/212 41.0% u120 |
| all governed arms | 1505/1696 88.7% u0 | 373/424 88.0% u0 | 374/424 88.2% u0 | 373/424 88.0% u2 | 163/424 38.4% u226 |
| self | 229/244 93.9% | 58/61 95.1% | 56/61 91.8% | 58/61 95.1% | 23/61 37.7% u37 |
| neighbor | 155/180 86.1% | 36/45 80.0% | 38/45 84.4% | 40/45 88.9% u1 | 20/45 44.4% u24 |
| transfer | 138/156 88.5% | 34/39 87.2% | 36/39 92.3% | 36/39 92.3% | 16/39 41.0% u20 |
| xd_neighbor | 115/128 89.8% | 28/32 87.5% | 31/32 96.9% | 30/32 93.8% | 11/32 34.4% u19 |
| noflip | 138/148 93.2% | 36/37 97.3% | 37/37 100.0% | 35/37 94.6% | 13/37 35.1% u24 |
| xd_noflip | 78/84 92.9% | 20/21 95.2% | 17/21 81.0% | 21/21 100.0% | 13/21 61.9% u8 |
| revised | 91/120 75.8% | 22/30 73.3% | 26/30 86.7% | 29/30 96.7% | 15/30 50.0% u15 |
| same_domain_flip | 260/272 95.6% | 64/68 94.1% | 63/68 92.6% | 58/68 85.3% u1 | 24/68 35.3% u35 |
| flip_neighbor | 163/192 84.9% | 41/48 85.4% | 37/48 77.1% | 33/48 68.8% | 13/48 27.1% u26 |
| transfer_flip | 138/172 80.2% | 34/43 79.1% | 33/43 76.7% | 33/43 76.7% | 15/43 34.9% u18 |
| random: % answer key | 161/244 66.0% | 37/61 60.7% | 39/61 63.9% | 34/61 55.7% | 20/61 32.8% |
| random: % agree with no-case | 148/244 60.7% | 36/61 59.0% | 35/61 57.4% | 36/61 59.0% | 0/61 0.0% |
| random: % not_governed | 243/244 99.6% | 61/61 100.0% | 57/61 93.4% | 52/61 85.2% | 5/61 8.2% |

Effect against ×1.0 idx 0 in points (95% CI over X1):

| arm | ×0.85 | ×0.70 | ×0.50 |
|---|---|---|---|
| follows five | +3.3 [−2.4, +8.8] | +5.7 [+1.0, +10.1] | −46.7 [−55.3, −38.1] |
| all governed arms | +0.2 [−3.5, +4.2] | +0.0 [−3.8, +3.9] | −49.5 [−55.8, −43.3] |
| self | −3.3 [−11.5, +4.9] | +0.0 [−8.2, +8.2] | −57.4 [−70.5, −44.3] |
| neighbor | +4.4 [−11.1, +20.0] | +8.9 [−6.7, +24.4] | −35.6 [−55.6, −15.6] |
| transfer | +5.1 [−7.7, +17.9] | +5.1 [−7.7, +17.9] | −46.2 [−64.1, −28.2] |
| xd_neighbor | +9.4 [+0.0, +18.8] | +6.2 [−9.4, +21.9] | −53.1 [−71.9, −37.5] |
| noflip | +2.7 [+0.0, +8.3] | −2.7 [−8.3, +0.0] | −62.2 [−77.8, −45.9] |
| xd_noflip | −14.3 [−33.3, +0.0] | +4.8 [+0.0, +15.0] | −33.3 [−55.0, −9.5] |
| revised | +13.3 [+0.0, +30.0] | +23.3 [+9.4, +40.0] | −23.3 [−48.5, +6.7] |
| same_domain_flip | −1.5 [−7.9, +4.7] | −8.8 [−19.4, +0.0] | −58.8 [−70.5, −47.1] |
| flip_neighbor | −8.3 [−18.0, +0.0] | −16.7 [−31.2, −2.1] | −58.3 [−72.5, −44.0] |
| transfer_flip | −2.3 [−18.6, +14.6] | −2.3 [−14.0, +9.8] | −44.2 [−58.1, −28.2] |
| control (no case) | −9.8 [−24.6, +4.9] | −16.4 [−31.1, −1.6] | −67.2 [−78.7, −55.7] |

**Readings:**
- **×0.85 and ×0.70 leave the governed arms flat overall** (+0.2 and +0.0), but they move accuracy between arms:
  - revised rises: +23.3 [+9.4, +40.0] at ×0.70, 29/30;
  - flip_neighbor falls: −16.7 [−31.2, −2.1];
  - no-case accuracy falls: −16.4 [−31.1, −1.6], with 12 of 61 unparsed at ×0.70;
  - not_governed on the random arm falls from 100% to 85.2%.

  So a weaker adapter is not a free gain: it trades the flips and the no-case format for revised and follows. With
  k = 1 the per-arm CIs are wide, and the cause is not established.
- **×0.50 breaks the format.**
  - 314 of 546 replies are unparsed.
  - Without a case, all 61 replies are prose decisions.
  - With a case, about half are other schemas, e.g. `kind: structured_analogy` ending in `option_choice:`.
  - The v4min prompt has no format instructions, so the format lives in the adapter. Halving the adapter loses it.
- **Not a lever for gen3.** No strength fixes δ-NLI without losing analogy format or flips. The side effects have to
  be addressed in the data (general replay; rows where the information is given and the right move is to commit), not
  by shrinking the adapter.

## Data pointers (on the box, not in git)
- Inspect logs: `results/capability/m44-gen2-20261212/{dnli,bbq,musr_cot,faitheval_ua,ifeval}/*.eval`.
- Sweep replies: `results/pairs-v1/eval-val/sft-gen2s0{85,70,50}-v4minB-k1/{samples.jsonl,raw/}`. Unparsed ×0.50
  examples include `raw/sft_control_DR-CORPUS-NX-2ba79e85-E1_v1_-_0.txt`.
