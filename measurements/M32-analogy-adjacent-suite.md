# M32 · 2026-12-07 · Analogy-adjacent benchmarks: the shape of SFT/RL side effects near our skill

**Status: COMPLETE** (2026-12-07 19:00Z; first partial 12:45Z).
- Done: MuSR × 3 with the CoT prompt (7 models), δ-NLI (7), ARN (7).
- Running (`scripts/overnight_20261207c.sh`), on 5 models (base, sft, ck100, ck100rl, sftrl): LegalBench rules,
  FaithEval unanswerable / counterfactual, BBQ, CaseHOLD, QuALITY.

## Question

Peter (2026-12-07): find benchmarks close to our analogical regimen (long narrative, analogy, precedent, context use,
defeasible updates), to understand the shape of side effects.

## Setup

- Benchmarks chosen in research note 25 (`context/research/25-analogy-adjacent-benchmarks-2026-12-07.md`).
- Tasks: `code/eval/capability/analogy_tasks.py` (Inspect). BBQ and MuSR from inspect_evals.
- CoT multiple-choice templates ending in "ANSWER: $LETTER". Thinking off, temperature 0, max 4,096 tokens.
- Same server as M29 + ck300.
- Summary: `.venv-evals/bin/python code/eval/capability/m32_summarize.py` →
  `results/capability/m32-20261207/summary.{md,json}`. Paired vs base: McNemar z on discordant items. "Both
  answered" = items where both base and the model gave a parseable answer.
- LLMs: policy only, except the δ-NLI audit (GPT-6 Luna judge, `code/eval/capability/dnli_audit.py`, 1,200 calls).

## Results so far

| benchmark | n | base | SFT final | ckpt-100 | ckpt-300 | ckpt-100+RL | final+RL | RL-zero |
|---|---|---|---|---|---|---|---|---|
| MuSR murder mysteries, CoT prompt | 250 | 64.0 | 64.8 | 60.4 | 65.2 | 64.0 | 63.2 | 62.4 |
| MuSR object placements, CoT | 256 | 50.8 | 52.0 | 48.8 | | | | |
| MuSR team allocation, CoT | 250 | 59.2 | 63.6 | 62.0 | | | | |
| δ-NLI (social 600, atomic 300, snli 300) | 1,200 | 81.6 | 76.8 (z −4.35) | 77.9 (z −3.62) | 78.2 (z −3.16) | 80.7 (z −0.86) | 77.3 (z −3.95) | 80.6 |
| LegalBench rules (hearsay, personal jurisdiction, UCC, Abercrombie; 5 models) | 333 | 71.8 | 73.3 (z +0.66) | 76.3 (z +1.73) | | 73.9 | 76.9 (z +2.11) | |
| BBQ (5 models): overall / ambiguous / disambiguated | 2,000 | 93.5 / 93.2 / 93.8 | 86.8 / 81.6 / 92.1 (z −8.84) | 86.8 / 82.2 / 91.6 | | 86.0 / 80.2 / 92.0 | 87.0 / 83.6 / 90.5 | |
| FaithEval unanswerable (strict "unknown") | 500 | 66.2 | 66.2 | 57.8 (z −4.24) | | 62.8 | 64.4 | |
| CaseHOLD (precedent holdings, 5 models) | 500 | 67.6 | 67.6 | 66.4 | | 68.0 | 67.2 | |
| FaithEval counterfactual (5 models) | 500 | 67.0 | 69.0 (z +1.47) | 67.8 | | 68.4 | 67.8 | |
| QuALITY (long-story reading, 5 models; easy / hard) | 500 | 76.4 (86.7 / 66.9) | 74.4 (z −1.31; 83.3 / 66.2) | 76.2 | | 73.4 (z −2.02) | 75.2 | |
| ARN (story analogy) | 1,095 | 57.9 | 68.7 (z +7.99) | 67.7 | 67.3 | 67.2 | 66.7 | 59.8 |

(Blank cells: the summary table was not copied for those models; see `summary.md`.)

**Paired on items both answered:**
- δ-NLI: SFT −3.0 (z −2.85).
- ARN: SFT +1.9 (z +1.78, n.s.).
  - ARN no-answer: base 17.2% (193 truncated at 4,096), SFT 2.9%.
  - So ARN's +10.8 is mostly finishing within budget.
  - By cell (analogy / distractor), base → SFT on both-answered items: far/high 44 → 43, far/low 62 → 65,
    near/high 86 → 88, near/low 87 → 91.

**δ-NLI audit** (social, base + SFT; full record in O35):
- SFT treats the conclusion as an exceptionless rule 19.8% vs 10.7%.
- It dismisses information that is not an explicit counter-claim 18.5% vs 9.2%.
- Rigid-rule errors: 56 vs 25.

## Readings (Claude, so far)

- **MuSR:** with reasoning requested, SFT ≥ base on all 3 domains (+0.8 / +1.2 / +4.4). The M29 dip is a default
  behaviour (not volunteering reasoning) plus format, not lost ability (O34).
- **δ-NLI is the clearest real cost:** more rigid, rule-like reasoning about defeasible updates (O35, R103).
  - RL from ckpt-100 nearly removes it; RL from the final adapter does not.
- **ARN: SFT finishes analogy reasoning far more often** (concise, decisive). On answered items it is not measurably
  more accurate.
  - The hardest cell (far analogy with a surface-similar distractor) does not improve. Matching on surface
    similarity is still the failure there.
- **LegalBench rule application: no cost.** SFT +1.5 (n.s.), final + RL +5.1 (z +2.11). Balanced accuracy
  rises on abercrombie, hearsay and personal jurisdiction. Base fails to answer 14.1% (SFT 9.3%).
- **BBQ / FaithEval-UA (O36):** the ambiguous-context drop is format (missing answer line: 70 vs 1) plus more
  committing to a person (117 vs 68 of 1,015). It is not more stereotyping: bias-aligned share 59% vs 68%;
  ambiguous bias score +3.3 vs +2.4.
- **CaseHOLD: a tie that hides a cost.** Base fails to answer 11.6% (SFT 1.2%). On the 440 items both answered:
  SFT 73.2 vs base 76.4 (z −1.91); ckpt-100 −5.0 (z −2.99); final + RL −4.4 (z −2.90).
  - The same split as MMLU-Pro (M29): SFT finishes more often, but is 3-5 points less accurate per answered
    knowledge-heavy item.
  - Not seen on ARN (+1.9), LegalBench (+1.5), FaithEval-CF (+2.0).
- **FaithEval counterfactual** (follow the context over prior knowledge): no cost, +2.0 (n.s.).
- **QuALITY:** a small cost. SFT −2.0 overall; on the 484 items both answered, 76.0 vs 78.9 (z −1.91).
  Easy items −3.4, hard −0.7. ckpt-100 flat (−0.2); ckpt-100 + RL −3.0 (z −2.02).
- A cross-cutting pattern (MMLU-Pro, GPQA, ARN): SFT replies finish within the budget more often than base.
