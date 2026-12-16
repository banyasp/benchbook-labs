# Test split: declared reads (written before the test opens)

Written by Claude on Peter's decision, Tue 2026-12-15 ~12:45 AM ET, before any test-split reply has been generated or read.

**Read 1 (opens once, Tue 2026-12-15 or when the 4-GPU box is up):** `scripts/test_once_runbook.sh` cells
`data/datasets/pairs-v1/cells-test-m49.json` (2,322) + `cells-test-gen2dist.json` (601), k = 4, as frozen. The revised
arm in read 1 uses the C′ v1 cells already in that set (143). Scoring: allpairs-scoring-v5 (R122 cache fix, eval lint,
course fallback for unparsed option lists) plus the course fallback for omitted option lists (Peter 2026-12-15), which is
marked with an asterisk wherever it changes a number.

**Read 2 (later, declared now):** C′ v2.1 own-case cells and the revised compositions (revised neighbor / transfer /
noflip / cross-domain / flip, `docs/proposals/revised-compositions-v1.md`) on test X1s, built by the C′ v2.1 pipeline
with prompts frozen on train + val only. These cells do not exist yet. They are run once, after val results, and
reported separately from read 1. No read-1 test reply is read to change any prompt, gate or cell of read 2.

Nothing from either read is ever used for training or tuning.

## Amendment 1 (written Wed 2026-12-16 5:26 PM ET, before any test-split reply has been generated or read)

Written by Claude after Peter's 2026-12-16 rulings on the back-flip repair (M69, M73) and the data freeze; Peter may
revert it before read 1 starts. `results/pairs-v1/eval-test/` is empty at the time of writing.

- **Read 1 cells (primary):** the frozen `.r69g` test files in `data/datasets/pairs-v1/backflip-repair/`:
  `cells-test-m49.r69g.json` (2,322 cells, 71 out of set) and `cells-test-gen2dist.r69g.json` (601, 0 out of set),
  k = 4. Repaired facts are used only inside flip cells; every other cell is its original cell. Cells marked
  `in_set: false` (unstatable back-flips R146, case-record leaks R143, trace-less X1s R140) are skipped by
  `eval.allpairs` (commit a359a98d5).
- **Read 1 cells (secondary, reported beside the primary):** the original `cells-test-m49.json` and
  `cells-test-gen2dist.json` as declared above (pre-repair), on the same replies where the cell is unchanged.
- **Scoring:** allpairs-scoring-v5.2 (R138 via fix, M70) in place of v5. Unrelated cells are scored against each
  model's own base no-case reference (R118).
- **Models:** base Granite 4.2 8B; the frozen Granite SFT adapter (gen5 or gen3-first 1-epoch, chosen on val and
  recorded here before its test read); base Qwen 3.5 9B; Qwen SFT (gen3-qwen35); Olmo 3 7B Instruct base and SFT if
  onboarded; frontier baselines GPT-6 Luna, Claude Haiku, Gemini 3.5 Flash-Lite (Peter, 2026-12-16).
- **Read 2:** unchanged in purpose; its revised-family cells are the original v1 cells (the C′ carry was undone, M73).
- **Amendment 1a (5:42 PM ET, Peter):** the frozen Granite SFT adapter for test is **gen5** (`results/sft/run-gen5/adapter`), chosen before its val result. Haiku is dropped from test for now.
- **Amendment 1b (6:33 PM ET):** Gemini 3.5 Flash-Lite is NOT approved for test (Peter, 2026-12-16: about $56-63 per read from his own OpenRouter funds; revisit only if he approves). Baselines on test for now: GPT-6 Luna and Amazon Nova 2 Lite (Bedrock). Llama 3.1 8B only as a locally served open model, once Hugging Face access is granted. Shared sampling for every open model: T 1.0 / top_p 0.95 (R148).
