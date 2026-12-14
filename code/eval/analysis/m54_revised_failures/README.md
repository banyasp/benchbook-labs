# M54 revised-arm failure read (helpers, 2026-12-14)

Ad-hoc helpers used by the Claude subagent that wrote `results/revised-v2/FAILURES.md` (box only).
Run with `.venv-evals/bin/python` from anywhere (absolute paths inside).

- `wrong.py`  builds `results/revised-v2/failures-rows.json` (one row per reply on the 28 v2 cells and the 28 matching v1 cells, 4 runs) and lists the wrong replies.
- `tri.py`    per wrong reply: format report, how the choice was resolved, verdict text.
- `fmt.py`    parse-failure and unresolved-choice counts per model x version.
- `cs.py CELL [facts] [x1] [v1] [v2]`  X1 / C′ v1 / C′ v2 options, considerations, reasoning, verdict, flip conditions.
- `rd.py MODEL VER CELL IDX`  condensed view of one reply (options, mapping notes, applicability, reasoning, verdict).
- `feat.py`   per-cell accuracy (4 runs) and C′ features (decisive weights, strong original-only considerations, length, inherited would_not_change).
- `wnc.py`    would_not_change and watch_for text of every v2 C′ (inherited prose check).
- `dec.py`    X1 facts that state an assessment or judgment (decider-assessment check).
