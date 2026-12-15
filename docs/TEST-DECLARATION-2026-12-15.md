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
