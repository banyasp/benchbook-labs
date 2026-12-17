# Rescore after allpairs-scoring-v5.3 (verdict in the reasoning block) — note for main

Written 2026-12-16 (ET) with M77. allpairs-scoring-v5.3 (Peter 2026-12-16 ~8:10 PM ET) reads a verdict written inside
the `kind: reasoning` document when a reply has no `kind: verdict` document. The code went live in the working tree at
8:07:52 PM ET (`code/eval/allpairs.py` mtime; `code/bench/schema/reply.py` 8:07:41 PM ET). An `eval.allpairs run`
process imports the scorer when it starts, so a process started before then scores with v5.2 to the end.

**In-flight at the change (VERIFIED: `TZ=America/New_York ps -eo pid,lstart,args`, read 2026-12-16 ~8:15 PM ET; all on
firo). Rescore each cache-only once it finishes:**

| pid | started (ET) | run |
|---|---|---|
| 1034889 | 7:31:21 PM | results/pairs-v1/eval-val/base-v4boxB-r69h |
| 1039979 | 7:36:29 PM | results/pairs-v1/eval-val/base-v4B-r69hpatch |
| 1069506 | 7:57:34 PM | results/pairs-v1/eval-val/olmoraw-v4B-r69h (the one that matters: base Olmo) |
| 1084281 | 8:05:01 PM | results/pairs-v1/eval-val/qwenraw-v4boxB-r69h |
| 1040023 | 7:36:30 PM | results/pairs-v1/eval-test/base-v4B-r69h-p1of8 (test: main's call; M77 did not touch or read it) |
| 1040060 | 7:36:30 PM | results/pairs-v1/eval-test/base-v4B-r69h-p2of8 (test) |
| 1071553 | 7:58:38 PM | results/pairs-v1/eval-test/base-v4B-r69h-p3of8 (test) |

Command (cache-only; a Jev cache miss is a new call, counted in the manifest's `judge_cache.fresh`):

    PYTHONPATH=code .venv/bin/python -m eval.allpairs rescore --run <run dir>

Then `eval.analysis.choice_path_audit <run dir>` shows the `[verdict in reasoning block]` paths.
A run that is resumed after 8:07 PM ET appends v5.3 samples to a v5.2 file: rescore it too (one version per file).
Every run started after the change (e.g. olmo-baseval's second run `olmoraw-v4B-r69h-gen2dist`, olmo-sft-val) is v5.3.
Measured reach on existing val runs: M77.

## Orchestrator jobs (added 2026-12-16 8:29 PM ET, main's follow-up)
13 CPU jobs `rs53-*` in `jobs.yaml` (priority 40, `gpus: 0`, firo), each after its run's producer job is done and
no `eval.allpairs run` process holds that run (`not_running`; patterns checked live with `pgrep -f`: each matched
exactly its run's process):
- val `base-v4B-r69hpatch` (after `basepatch`, already done), `base-v4boxB-r69h` and `qwenraw-v4boxB-r69h` (after
  tracked `trk-box-r69h`), `olmoraw-v4B-r69h` (after `olmo-baseval`, which also runs its gen2dist run); each also
  writes `<run>/choice-path-audit-v5.3.txt`;
- the 6 Granite SFT v4min runs with affected no-case control replies (M77 reach): `sft-gen1min-v4minB`,
  `sft-gen3-v4minB`, `sft-gen3first1ep-v4minB`, `sft-gen3first2ep-v4minB`, `sft-gen3s1-v4minB`, `sft-gen4-v4minB` (no
  deps; stored v5.1 / v5.2, so a v5.1 run also gets the v5.2 via rows);
- test `base-v4B-r69h-p{1,2,3}of8` (after `t-base-v4-m49-p{1,2,3}of8`; stdout to /dev/null, never read).
  **Flag:** `docs/TEST-DECLARATION-2026-12-15.md` line 30 declares allpairs-scoring-v5.2. Parts started after 8:07 PM
  ET already score v5.3 inline. Rescoring p1-p3 makes the read one version, and the declaration needs an amendment
  (main / Peter).
Not scheduled: `base-v4boxB-r69h-gen2dist`, `qwenraw-v4boxB-r69h-gen2dist` (finished at v5.2 before the change; the
M77 scan found 0 affected replies, so v5.3 = v5.2 for them).
`--once --dry-run` on a copy of state.json (8:29 PM ET): the 7 unblocked jobs would start; the other 6 are blocked on
their producers.
