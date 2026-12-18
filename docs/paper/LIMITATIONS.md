# Limitations and future work to discuss in the paper

Running list (Peter asked, Thu 2026-12-17 11:13 AM ET). Each entry: what, why it matters, where it is recorded.

**Amendment 2n note (Claude subagent, Thu 2026-12-17 10:30 PM ET):** the 5 eval-only scenarios (hand-drafted worked
examples, families AUT-001, INT-301, OVS-301, REL-301) are out of the test set and every paper count (Peter, ~10:15 PM ET;
test declaration amendment 2n): 873 anchors (was 878), 2,739 test cells on 369 X1s (was 2,796 on 374). The change is post hoc
for Granite (its original-set test result, M85, was read first); the re-run on the reduced set changed no pass/fail among
the 16 tests (M88). Disclose in the paper if Peter wants it. The entries below were written before 2n; none quotes a test
number or the 878.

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

## L2. The trained model's dependence on the equities' content is not measured
- **What:** the equities are part of the trained reasoning structure (consideration enumeration ties each consideration to
  a named equity), and every Granite gen5 training row carries the same equities block (2,183/2,183 rows, one distinct
  block; counted by `docs/site/build_paper_thesis.py` from `results/sft/gen5/golden.jsonl`, Thu 2026-12-17). Peter
  (2026-12-17, about 12:53 PM ET; `docs/paper/PETER-MUSINGS.md`): no trained model is evaluated without equities, because
  removing them is out of distribution for the harness-model co-design.
- **Why it matters:** the paper can say the trained procedure is built around the deployer's equities (a design property),
  and that equities alone do not steer an untrained model (H0, measured), but not how much a trained model's choices
  depend on which equities are listed. Training used one list throughout, so it gave no signal for responding to a
  different list (inferred).
- **Future work:** the equity-perturbation operator (`docs/proposals/equities-perturbation-v1.md`): swap in another
  deployer's equities (E′) with keys derived for E′, and measure whether the trained model's choices follow.
- **Records:** Paper pack evidence table rows E7, E8 (`docs/site/paper-pack.html#evidence`).

## L3. Every scenario is national security; transfer to an unrelated domain is untested
- **What:** train, val and test all come from the national-security corpus (one held-out domain at most). Peter
  (Thu 2026-12-17 7:45 PM ET): build a test set on a subject that has nothing to do with national security, by running
  an unrelated corpus through the same generation pipeline (extract decisions, render traces, build the relationship
  arms and keys), then evaluate the already-trained models on it with no retraining. The question: does training for
  discernment and corrigibility (read the served case, follow it, depart from it, or ignore it) carry over to a domain the
  model never saw, or did it partly learn national-security content?
- **Why it matters:** a scrutinizing reviewer will ask whether the gains are the analogical skill or domain knowledge.
  A large gain on an unrelated domain would support the skill reading; no gain would limit the claim.
- **Plan:** not for the draft to Peter's professor; aim to finish within about a month, before submission. Candidate
  domains: any field with documented decisions and stated reasons (e.g. medical ethics committees, sports officiating,
  corporate compliance, school administration); pick one where the pipeline's sources are public.
- **Records:** Peter's request in this conversation; to be tracked in `docs/OUTSTANDING.md`.
- **Widened (Peter, Thu 2026-12-17 ~9 PM ET):** the same new-domain test should also swap in a different deployer's
  equities, so it tests both at once: different fact patterns, considerations, weighing and equities. Does the trained
  model still do as well? This also covers L2 (dependence on the equities' content). Target: next week; first step is
  figuring out how to generate the data (corpus, equities list, keys) for the new domain.
