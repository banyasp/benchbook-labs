---
name: verify-before-briefing
description: Use BEFORE telling Peter any finding, diagnosis, cause, number, statistic or timestamp (chat, morning brief, notebook briefing, OUTSTANDING); before writing or updating a record (measurements/, RISK-REGISTER, OBSERVATIONS, runs.yaml); and before relaying anything a subagent reported. Required steps to reproduce causes, test estimators, label evidence, read clocks, and correct errors everywhere the same day.
---

# Verify before briefing

Peter (2026-12-15): "one of the worst things you can do is misinform me." Causes, numbers and provenance you bring
him must be true or plainly labelled. Background: `docs/AAR-2026-12-15-briefing-accuracy.md`.

## The steps

1. **Separate the symptom from the cause.** Write them down separately. The symptom is what the output shows ("0 on
   every flips reply"). The cause is a claim about why, and it stays INFERRED until step 2 is done.
2. **Reproduce the cause through the producing path.** Find the call site that made the output, and what it passed
   in, not just the function body. Run that real code on one failing example and show the before/after: the symptom
   with the cause present, gone with it removed. Save the script (`code/eval/analysis/...`) and cite its output.
   Reading code, a note or a log line and finding a fitting story is not verification.
3. **Re-derive subagent claims before relaying them.** A subagent's claim is UNVERIFIED until you re-derive it
   yourself (step 2 for causes, step 5 for numbers). Re-reading the subagent's own evidence does not count. If there
   is no time, relay it as "subagent's claim, not yet verified".
4. **Test every new estimator on a known answer** before reporting its output: a simulation with the true value set,
   a split-half check (observed / predicted ≈ 1), or a hand-computed toy case. Two estimators built the same way are
   not independent; their agreement is not corroboration.
5. **Check every number against the saved output that produced it**, and name that output. Copy numbers from it;
   never from memory or a summary.
6. **Attribute only what you isolated.** If two factors changed (seed and decoding samples), the difference belongs
   to both. A name is not evidence of content: read what a gate, field or file actually checks or holds.
7. **Take every time from a clock:** `TZ=America/New_York date`, `git log --date=local` with `TZ` set, or
   `ls --full-time`. Never estimate "now". A record time can't be later than its commit.
8. **Label every statement in a brief or record:** VERIFIED (how: the command and output), RECORD (read in a named
   record), INFERRED, or UNVERIFIED. Recommendations must say which labelled premises they rest on. Keep labels when
   you condense.
9. **Ask "what would prove me wrong?"** Name the one observation that would break the claim, then go and look at it.
   If you can't, say that you didn't.
10. **Re-verify before reusing.** "Confirmed" in a context summary or an earlier message is not evidence. Re-run step
    2 before asking Peter to decide anything on it.
11. **Correction protocol.** When a claim you gave Peter turns out wrong:
    - Tell him plainly in your next message: what was wrong, what is right, and what it changes.
    - The same day, append a dated correction (time from step 7) at **every** place it went: chat, MORNING brief,
      notebook, OUTSTANDING, R/O/M records, code docstrings and generated reports. Find them with `grep -rn`.
    - Never delete the old text.
    - A correction note must be accurate too: re-check it against git.

## Worked examples (2026-12-15)

- **R138.** Symptom: `via_consistent` = 0 on every flips reply. The story "it looks `REF1-flip1` up among raw ids" fit
  the note `invalid via REF1-flip1` and was briefed for 13 hours. The 2-minute step-2 run showed the real cause:
  `eval.allpairs.score_full` passes `served=None`. Measured counts: 0/260 as the eval runs it, 251/260 with the served
  case (M67). The code that had been read already showed the ids were stored prefixed.
- **Seed SD.** `seed_ci` v1 divided decoding variance by k twice, giving "seed SD 1.45". A subagent's 1.1, computed
  the same way, looked like confirmation. A split-half check (step 4) gave ratio 1.01 with the fix and seed SD 0.00
  (M63).
- **"Dropped for answer leaks".** The log said `gates: leak`, but that gate is a code-only menu-shape scan. Two of
  the three drops were false positives (M66).
- **Timestamps.** A correction of wrong timestamps was stamped "1:40 PM" in a commit made at 1:36 PM.

## Git hygiene (other agents share the index)
Commit only your own files with `git commit -m "…" -- <path> ...`. Check `git diff --cached --name-only` first.
Never use `git commit -a` or `git add -f`.
