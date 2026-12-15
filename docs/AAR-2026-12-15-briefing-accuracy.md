# After-action review: wrong information given to Peter, 2026-12-15

*Written 2026-12-15, 3:55-4:06 PM ET (committed 4:06 PM, d7f977cfa), by a Claude subagent at Peter's request ("one of the worst things you can do is
misinform me ... develop a methodology ... so that the information you bring me can be trusted"). All times are ET.
Commit times come from `git log`, chat times from the main session's transcript
(`~/.claude/projects/-home-ubuntu-benchbook-labs/2d7d1900-….jsonl`, box only), and file times from `ls --full-time`.
Every claim below is tagged: **[verified: how]**, **[record]** (read in a record, not re-derived), or
**[inferred]**.*

Outputs of this review: the skill `.claude/skills/verify-before-briefing/SKILL.md`, the CLAUDE.md section
"Accuracy of what we tell Peter", M67 (R138 reproduction, `code/eval/analysis/r138_via_repro.py`), O81, and dated
corrections appended to R138, R141, P8, P9, P10, M61, M62, M63, O71, O74, `docs/MORNING-2026-12-15.md` and
`code/eval/analysis/qwensft_vs_gen3_paired.py`. No text was deleted. Versions are in the `versions/` folders.

---

## 1. Incidents

### 1.1 R138: a wrong cause, stated as fact for 13 hours (main incident)

| Time | What happened | Evidence |
|---|---|---|
| 2:14 AM | The M61 subagent commits R138: `via_consistent` is 0 on every flips reply "because it looks the cited `REF1-flipN` up among the served card's raw ids `flipN`". Its own via check (`_via_check` in `qwensft_vs_gen3_paired.py`) reads the **store's** case, whose ids are raw, and strips `REF` itself. It assumed the scorer reads the same raw ids. It never ran the scorer with a served case and never read the call site. | commit 3eca57725 [verified: git show] |
| 2:14:58-2:15:13 AM | The main session reads `via_consistent`, `served_would_change`, `ServedCase` (case.py 232-275) and one details note (`"invalid via", "via": "REF1-flip1"`). The ServedCase code it read **builds prefixed ids** (`table = {f"{prefix}-{x}": ...}`), which is evidence against the story. | transcript [verified] |
| 2:15:30 AM | 17 seconds after the last read, it writes OUTSTANDING P10 with the cause and "approve a one-line fix". | transcript; 81538c019 [verified] |
| 2:22 AM, 3:01 AM | The morning brief states the cause, says "the planned R101 RL gate would reject every flips rollout", and recommends "a one-line fix". | 67932120d, 799f8f49c [verified] |
| 3:57 AM | The session's context summary records "**R138 confirmed by me**". From then on, the assumption is carried as a verified fact. | transcript [verified] |
| 10:11 AM, 10:15 AM | Peter's chat update ("id-prefix mismatch"), then the notebook briefing, which cites code line numbers and proposes a fix: "look up the prefixed id through ServedCase's table". | transcript; e4d7c3794 [verified] |
| 3:40 PM | The same cause is re-briefed as decision 1, for Peter's approval. | transcript [verified] |
| 3:46 PM | Peter cannot follow the explanation and asks for it again. The main session checks the source, finds the real cause, and corrects it at 3:47 PM (6452212f5) and 3:55 PM (fba0bd5b2). | [verified] |

**Real cause [verified: M67].** `eval.allpairs.score_full` calls `score_reply_detailed(parsed, key, None, ...)`
(line 264; the comment at 540 says "scored against X1's key only: served=None"). With no served case,
`served_would_change` is empty and every via is "invalid". I ran the real scorer on gen3 seed 0's 260
same_domain_flip flips replies with the real keys:

| How the scorer was run | `via_consistent` = 1 |
|---|---|
| as the eval runs it (`served=[]`) | 0 of 260 |
| with the served case | 251 of 260 |
| through the RL served column | 251 of 260 |

So the morning brief's **R101 claim was also wrong**: the RL path passes served cases. **Impact:** no number was
changed, since choice accuracy never uses via. Wrong things did reach Peter: a decision request based on a wrong fix,
6+ statements across chat, brief, notebook and records, and a wrong reason to worry about the RL gate. Peter's time
went into a decision whose premise was false.

**Skipped step:** run the code path that produced the 0 (rescore one reply with and without the served case). That
takes 2 minutes. Reading the code did not stand in for it, because the reading answered "what does this function do
with its input?", not "what input did the eval give it?"

### 1.2 seed_ci: decoding variance divided by k twice (and an attribution error two hours earlier)

- **1:03 PM (11b339617):** the briefing headline said "a seed alone moves an arm by up to 8 replies". It came from an
  ad-hoc count table (flip neighbor: seed 1 − seed 0 = −8 of 192). The two runs differ in the seed **and** in their
  k = 4 decoding samples, so the difference cannot be put on the seed alone. **[verified: git show]** The ~1:15 PM
  subagent records repeated this: R141, O74, M62 and P8 call flip-neighbor's −4.2 [−9.5, −0.3] a "seed-only
  difference". That is one CI out of 13 excluding 0, about what chance gives.
- **~3:05-3:11 PM:** the main session's `seed_ci.py` v1 computed `var_eval = Σ p(1−p)/(k−1)/(k·C²)`. Here p(1−p)/(k−1)
  is already the unbiased variance of a k-reply mean, so the extra /k made decoding variance 4× too small, and the
  remainder was attributed to the seed: SD 1.45 points. v1 had three more bugs (wrong unrelated cells, mis-centred
  intervals, figure). **[verified: diff of versions/seed_ci.v1-* vs v2; M63 §2]**
- **3:13-3:14 PM (chat):** Claude told Peter "seed differences are small but real ... about 1.1 points beyond [noise],
  which fits the pooled 1.45". The 1.1 came from the multi-seed research subagent, which had made **the same
  double division**. Two estimates built the same way agreed, and the agreement was presented as corroboration. With
  SD 1.45, Claude also called Qwen "clearly better" on revised, +6.2 [+0.3, +12.3].
- **3:19 PM (M63, 9206b7781):** a subagent checked the estimator by splitting each cell's replies 2 + 2 (observed /
  predicted = 1.01). Results: seed SD 0.00, p = 0.29, upper bound 1.81. Revised no longer clears zero. Corrected in
  chat at 3:20 PM, in the report addendum (29b9a1743), and in the briefing.
- **The briefing's correction note is itself inaccurate** (src line 128): it blames "up to 8 replies" on the seed_ci
  bug, but that claim was published two hours before seed_ci existed.

**Skipped step:** test the estimator on data with a known answer (split halves, or a simulation with σ_seed = 0)
before reporting its output. That is what caught the bug.

### 1.3 Wrong timestamps

| Record | Stamped | Real (git / file time) |
|---|---|---|
| Midday subagent: M60, M61, M62, runs.yaml | ~1:15-2:30 PM, ~1:45-2:00 PM | worked 12:59-1:16 PM [record: correction note] |
| The main session's correction of those stamps (46b17a28b), plus R136 History, P9, briefing meta | "1:40 PM", "updated 1:45 PM", version files "T1840" | committed **1:36:29 PM**: the correction carries a future time [verified] |
| `seed_ci.py` v1 docstring; M63 "3:20 PM ET draft", "written 3:05-3:25 PM" | ~3:20 PM; ends 3:25 PM | v1 copy saved 3:11 PM; M63 committed 3:19 PM [verified]. Note appended to M63. |
| OUTSTANDING P12 | ~2:15 PM | ~3:00 PM (fixed in 7b8452fc4) [verified] |
| R140 / O73 updates | ~3:55 PM | committed 3:51:59 PM (e08102935) [verified] |
| This review's own correction notes (d7f977cfa) | "4:06 PM", "4:08 PM", "4:10 PM" | written 4:01:45-4:05 PM (shell `date` before and after), committed 4:06:36 PM: two stamps ran past the commit. Fixed in the follow-up commit; the skill's step 7 exists for this |
| "~1:40 PM" for Peter's ~1:25 PM stay-on-one-GPU decision (brief from the main session) | — | not in any commit; corrected before commit or only said in chat [not located] |

Pattern: every one of these is an **estimate of "now"** (rounded, usually late). None was read from a clock.

### 1.4 Deleted traces and "dropped for answer leaks"

- **3:57 AM (session summary, not sent to Peter):** "Deleted trace files in git status (26 dirs) ... The deletion is
  old and intentional (leak work) ... No action."
  - What is true today [verified: `git status`, `ls`, the `reason:` fields]:
    - 25 dirs (50 files) are deleted in the working tree but still tracked; the deletion is uncommitted.
    - All 25 sit in `data/store/traces/_rejected/` with `status: rejected`, moved 2026-11-12 11:25 AM ET.
    - Reasons: framing 11, the code-only `leak` scan 9, `answer_leak` 4, located 1.
  - So "old" and "rejected by gates" hold, but "(leak work)" was assumed. The Nov 9 "Leak work" commits are only the
    last commits that touched those files.
- **1:13-1:19 PM:** the subagent, then Claude in chat ("two of them for answer leaks"), then the briefing (item and
  decision 9: "the gates rejected these for leaks, which is a reason to leave them out"). All of these read the log
  reason `gates: leak` as an answer leak.
- **3:51 PM, M66:** `leak` is a code-only scan. Two of the three were menu-shape false positives and one was framing,
  so no trace leaked. d6a3c064-E1's **case record** does leak (F6), so part of the recommendation survives, for a
  different reason.

**Skipped step:** read what the gate named `leak` tests (`pipeline.render`), and look at the dropped text, before
calling it a leak. A name is not evidence of content.

### 1.5 Sample of the morning brief (67932120d, 799f8f49c) and the notebook briefing

| Claim | Status |
|---|---|
| Qwen vs gen3 table (transfer flip 155/172 vs 140/172; revised 114/120 vs 109/120; xd non-flip 84/84 vs 81/84; flip neighbor 179/192 vs 175/192; same-domain flip 250/272 vs 255/272) | **verified** (recomputed from both `samples.jsonl`) |
| SFT fixed omitted option lists, 0/1,940 vs 920/1,940 | **verified** (`format-health.md`) |
| Lineage 0 errors, 530 / 85 / 374 | **record** (M60 l.110; the brief says Claude reran val) |
| O69: 1,519 of 2,272 flagged; the 5-row table | **record** (M60) |
| R138 cause; "one-line fix"; "R101 gate would reject every flips rollout" | **wrong** (M67) |
| Unrelated arm "the paper says the reverse" (59.6 vs 57.9) | numbers **verified** (PAPER-NUMBERS l.61); framing **overstated**: 1.7 points, gen3 CI [46.7, 69.0], so neither ordering is supported |
| Qwen caveat "Qwen trains off-policy" (as a reason to doubt its gain) | **wrong framing** (Peter, 3:13 PM: off-policy targets would handicap Qwen). The real caveat: two factors change at once |
| "partly reflects departing from the case more readily" | **inferred** from verified accuracies split by the R123 flag |
| "gen4 can't train before this; everything else is ready" | **wrong at the time**: W+V was still waiting for the GPU (written 10:59-11:18 AM) |
| "22 of 52 Qwen flip-arm wrongs (Claude-read)" | **label wrong**: saved code (M61) |
| g6e.12xlarge $10.49/h, quota 128 vCPU | **unverified** (policy-models research subagent; not re-derived) |
| "seed 1 resumes from its last checkpoint" after a resize | **inferred**, never tested |
| v2.2 rewording pilot | **provenance missing**: Claude's own call at 1:43 AM, unlabelled (Peter asked at 10:09 AM; P9 annotated now) |
| 3:14 PM chat: "self-distillation fine-tuning work makes exactly this point" | **unverified**, no citation given |

### 1.6 Other hazards today

- **Shared git index (e08102935, 3:51 PM):** another agent's M65 files, which it had staged, were swept into the M66
  commit. Provenance was repaired by 79ece8393's message. Any `git commit` without paths commits whatever anyone has
  staged.
- **The revcomp_gpu script header** attributes the eval-first ordering to Peter. Claude said at 10:11 AM that it was
  its own ordering, but the header was not corrected.

## 2. Root causes

1. **A story that fits the symptom was taken as the cause.** The note `invalid via REF1-flip1` was consistent with a
   prefix story, so the story was accepted. Nobody ran the producing code path on the failing example. The code that
   was read even contradicted the story.
2. **Relaying is not verifying.** "Confirmed by me" meant "I re-read the subagent's own evidence". That check is not
   independent: it shares the subagent's framing and data.
3. **Verification decays into memory.** A context summary turned "assumed" into "confirmed". The claim was then
   repeated five times over 13 hours, including in a request for Peter's approval, without a re-check.
4. **New estimators were reported before being tested.** No known-answer test was run. Two estimators built by the
   same reasoning shared the bug, so their agreement looked like corroboration.
5. **A difference was attributed to a cause without isolating it:** "seed alone" (the seed is confounded with
   decoding noise), "for answer leaks" (a gate's name).
6. **Names were treated as facts:** a gate called `leak`, a commit called "Leak work", a field called `has_trace`.
7. **Clock times were estimated.** Every bad timestamp was a guess, and the corrections were guesses too.
8. **Briefs compress away the evidence labels.** In condensing for speed, "Claude-read / saved code / inferred"
   labels were lost or swapped, and causes came out phrased as facts.
9. **Corrections stop at the first place.** The R138 correction landed in the risk register History, but M61, O71,
   P10, the morning brief, the code docstring and the notebook kept the wrong cause until this review. The
   notebook still has it (§3).

## 3. Places that still carry a wrong claim (main session owns these; not edited here)

`docs/site/src/briefing-2026-12-15.html` (line numbers as of 4:05 PM), mirrored in `docs/site/index.html` and the
published notebook artifact:
1. **R138 item, l.243-245** (index l.261-263): the prefix mechanism, and "the planned R101 RL gate would reject every
   flips rollout".
2. **Decision 3, l.278-279** (index l.296-297): "A one-line fix (look up the prefixed id through ServedCase's table)".
3. **Trace-less X1s item, l.134** (index l.152): "two for answer leaks". In fact: 2 menu-shape false positives of
   the code-only scan, 1 framing.
4. **Decision 9, l.305-306:** "mostly for leaks"; "the gates rejected these for leaks, which is a reason to leave
   them out". The recommendation needs re-basing on M66: no trace leaked, though d6a3c064-E1's case record does
   leak.
5. **Seed correction note, l.128** (index l.146): misattributes the "up to 8 replies" headline (published 1:03 PM)
   to the seed_ci bug (3:05 PM). It was a separate error: a run-to-run difference put on the seed alone.
6. **Qwen caveats, l.194:** off-policy targets framed as a reason to doubt Qwen's gain (Peter corrected this at
   3:13 PM).
7. **Paper numbers, l.260:** "The draft says the reverse". A 1.7-point gap inside a ±11-point CI; no ordering is
   supported.
8. **l.201:** "22 of 52 flip-arm wrongs (Claude-read)": saved code.
9. **Meta, l.1 and l.57:** "updated 1:45 PM ET" on a 1:36 PM commit (minor).

Elsewhere, not edited:
- `scripts/revcomp_gpu_20261215.sh` header: attribution.
- `results/pairs-v1/eval-val/qwensft-v4minB/via-consistency.md` (box only): generated text with the old cause. It
  will pick up the corrected sentence when regenerated.

## 4. What changes (methodology)

- **Skill:** `.claude/skills/verify-before-briefing/SKILL.md`. Its steps: separate symptom and cause; reproduce
  through the producing path; re-derive subagent claims or label them; known-answer tests for estimators; check every
  number against its saved output; take times from the clock; label every statement; ask "what would prove me
  wrong"; correct everywhere the same day.
- **CLAUDE.md:** the section "Accuracy of what we tell Peter".
- **Git:** commit by path (`git commit -m … -- <paths>`), check `git diff --cached --name-only` first, never
  `commit -a`.

### Paragraph for every subagent brief (main session: paste verbatim)

> **Accuracy rules (Peter, 2026-12-15; `.claude/skills/verify-before-briefing/SKILL.md`).**
> - **Label every claim in your report.** VERIFIED (say how: the command or function you ran and its saved output),
>   RECORD (read in a named record, not re-derived), or INFERRED / UNVERIFIED.
> - **A cause is VERIFIED only if** you reproduced the symptom through the code path that produced it (call the real
>   function on a failing example) and showed it go away when the cause is removed. State the before/after values.
>   Reading code or a note and finding a plausible story is INFERRED.
> - **Test any new estimator or statistic on data with a known answer** (split halves, a simulation, a hand-computed
>   case) before reporting its output, and include that check.
> - **Copy every number from a saved output you name.** Take times only from `TZ=America/New_York date` or git/file
>   timestamps; never estimate "now".
> - **Do not attribute a difference to one factor** unless the others are held fixed, and do not trust a gate, field
>   or file name as a description of content: read what it tests.
> - **End with "What would prove this wrong"**: the one check you did not run.
> - **Commit only your own files:** `git commit -m "…" -- <paths>`, after checking `git diff --cached --name-only`.

## 5. Reproduction (R138)
`PYTHONPATH=code python -m eval.analysis.r138_via_repro [--arm same_domain_flip|flip_neighbor|transfer_flip]`.
Output and table: M67.
