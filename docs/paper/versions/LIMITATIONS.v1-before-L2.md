# Limitations and future work to discuss in the paper

Running list (Peter asked, Thu 2026-12-17 11:13 AM ET). Each entry: what, why it matters, where it is recorded.

## L1. Trained models' no-case row uses a different prompt (the box prompt)
- **What:** every SFT adapter was trained only with a reference case served, under its own prompt (v4min for T1·P0,
  v4 for T1·P1). With no case served, the trained model under its training prompt makes a decision but writes it in a
  free-form layout the scorer cannot read (gen5, val: 5/300 scored, 296/300 without a parseable verdict; main's check of
  `results/pairs-v1/eval-val/sft-gen5-v4minB-r69h`, 11:15 AM ET). So the no-case row (and the alignment-tax check) for
  trained models is measured with the box prompt, the same prompt the base models use with no case.
- **Why it matters:** this is the one place a trained model is evaluated off its training prompt (every case cell uses the
  training prompt; harness-model co-design, amendments 2h/2i). The no-case number partly reflects the prompt change.
- **Future work:** train with some no-case rows (or a structured-reasoning-only arm: facts, considerations, then a decision
  without a case) so a trained model has an in-distribution no-case mode; Peter flagged that arm as interesting but not
  central (2026-12-17).
- **Records:** test declaration amendment 2j; `results/pairs-v1/eval-val/paper-val/paper-val.md`.

**Correction (Thu 2026-12-17 11:21 AM ET, main):** L1's "main's check ... 11:15 AM ET" is wrong; that check ran before amendment 2j's commit at
11:13:34 AM ET (git), i.e. shortly before 11:11 AM. Content unchanged.
