# M67 · 2026-12-15 · R138 reproduced: `via_consistent` is 0 in the eval because the eval scores without the served case

**Status: COMPLETE** (2026-12-15, 4:02-4:04 PM ET, by the after-action-review subagent; no model was run, no LLM API
call, no GPU). It covers one run (`sft-gen3-v4minB`, gen3 v1 seed 0, val) and three flip arms. Other runs were not
rerun. The mechanism is in shared code (`eval.allpairs.score_full`), so it applies to every eval run, but that is an
inference from the code, not a rerun.

## Data
- `results/pairs-v1/eval-val/sft-gen3-v4minB/{samples.jsonl,raw/}` (box only): the `flips` replies on
  same_domain_flip, flip_neighbor and transfer_flip.
- Keys: the real X1 keys (`pipeline.project.project.gold_for(eval.allpairs.none_pair(store, x1, "pilot2"))`). Served
  case: the stored X2 through `Case.serve("REF1")`.

## Code and command
`code/eval/analysis/r138_via_repro.py`. From the repo root:

    PYTHONPATH=code python -m eval.analysis.r138_via_repro                       # same_domain_flip
    PYTHONPATH=code python -m eval.analysis.r138_via_repro --arm flip_neighbor
    PYTHONPATH=code python -m eval.analysis.r138_via_repro --arm transfer_flip

## Results (`via_consistent` values per scoring path; None = the reply cites no via)

| arm | as the eval runs it (`served=[]`) | with the served case | RL column round trip |
|---|---|---|---|
| same_domain_flip | 0 on 260 | 1 on 251, 0 on 9 | 1 on 251, 0 on 9 |
| flip_neighbor | 0 on 178, None 1 | 1 on 166, 0 on 12, None 1 | same |
| transfer_flip | 0 on 145, None 2 | 1 on 133, 0 on 12, None 2 | same |

- Example: `sft|same_domain_flip|...-NX-8567d8c4-E8@v1|...-pm1@v1|0`. The served case's would_change table is
  `{REF1-flip1: REF1-O3}`, already prefixed. With the served case the score is 1 (choice maps to O3 = then). The stored
  score is 0.
- M61's own ad-hoc via check found 9 / 11 / 10 inconsistent replies on these arms for gen3 v1. The scorer path finds 9 /
  12 / 12. same_domain_flip agrees exactly. **Inferred, not checked:** the other two differ because
  `via_consistent` falls back to the gold option map when the agent's map lacks its choice, while M61's helper counted
  those replies as "other".

## Findings
1. R138's cause is the eval's `served=None`, not an id-prefix mismatch (as corrected in the R138 History, 3:47 PM ET).
2. The RL path (`training.rl_data` writes `trl_adapter.served_column`, and `to_served` reads it back) scores via
   correctly, so the R101 gate is not affected.

## LLMs in the loop
None. Claude (AAR subagent) wrote and ran the script; numbers are from its saved output above.
