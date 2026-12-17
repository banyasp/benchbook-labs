# The Benchbook: Alignment at the Edge — materials for Anthropic's review

*Prepared Wed 2026-12-16 (started 9:44 PM ET) for Peter Banyas, in reply to Anthropic's request for (1) the project
write-up, (2) the full list of scenarios and a few exact prompts that were blocked, and (3) a statement on whether
Claude's outputs are used to train or label data. Every number comes from a saved file on the project machine; the
scripts and their outputs are in `docs/anthropic/scripts/`. Evidence tags such as [E1] point to the evidence table in
section 6.*

---

> **NOTE FOR PETER: read, decide, then delete this box before sending.**
>
> 1. **The confirmation cannot honestly be a clean denial.** Verified: no output of a Claude *model call* (Haiku 5.5 on
>    Bedrock; the one refused Sonnet 5.5 call) went into any training row, target, answer key, label, judge score or
>    training-data filter [E1, E5, E7]. But **Claude-authored text is in every training prompt**: Claude (Opus 5.5, in a Claude
>    Code session on 2026-10-28) wrote 5 of the 33 entries of the equities list and rewrote a 6th entry's definition, and
>    that list is injected into all 2,183 gen5 training prompts (and every gen1-gen4 prompt). In 435 of the 2,183 gen5
>    targets, a consideration is tagged with one of those six equity ids (GPT-6 Luna chose the tags; no target copies
>    Claude's definitions) [E6]. The other 28 equity names all occur in the Claude-drafted `examples-v21/` vocabulary;
>    their definitions were written by gpt-oss-120b (23) and taken from your plan PDF (5) [E6].
>    Claude Code also wrote most of the code and prompt templates (519 of 539 commits carry a Claude co-author line)
>    and read data for audits that informed some of your keep/drop decisions [E8]. Section 5 states all of this. You
>    decide whether to send it as written, shorten it, or raise it with your contact first.
> 2. **Your Dec 15 brief (`docs/ANTHROPIC-BEDROCK-BRIEF-2026-12-15.md`) has five statements the records do not support.**
>    I recommend sending a short correction with this package (section 2 already uses the corrected facts):
>    - "The test set was never sent to Claude." No test-split *live scenario* was ever sent, but **23 test-split
>      scenarios were served as unrelated reference cases** (full case cards, including each case's verdict) in the first
>      two runs: 23 calls + 92 calls [E2; O46 RECORD].
>    - "342 of 2,812 Haiku calls (12.2%)" were filtered. Those are *samples never answered*, not calls. By calls: **418
>      of 3,453 Haiku calls (12.1%)** were content-filtered, across all four runs [E1].
>    - First attempt: "Dec 7-8, about 611 calls, filter not recorded." Actual: **Dec 7, 11:18-11:42 PM ET, 625 calls, 65
>      content-filtered**, recorded in provenance (64 also in the run's `errors.jsonl`) [E1, E2].
>    - "We recorded every stopped call and never retried around one." Every filtered call was recorded, but the main run
>      was restarted about 5 minutes in, and the restart **re-sent 11 prompts that had been filtered** (9 were filtered
>      again, 2 were answered). This was the runner's resume behaviour, not a deliberate retry [E2, VERIFIED from
>      `errors.jsonl` timestamps]. Also, each prompt is sent 4 times by design (k = 4 samples).
>    - "Claude never wrote training data, answer keys or targets." True of Claude model calls; see item 1 for
>      Claude-authored prompt text.
> 3. **You asked for "all 1,169 original scenarios". I count 1,078** with the definition given (latest version of each id
>    that is not a derived variant) [E4]. I could not find where 1,169 came from. If it counts something else (for
>    example including the 63 cross-domain `XFER-*` transfers), tell me and I will regenerate the list.
> 4. Not included anywhere: the AWS account ID, your email, your advisor's name, any key. Add the account ID yourself.
> 5. `scenario-list-all.md` is about 0.5 MB; you may prefer to attach the CSV.

---

## 1. Project write-up

**The Benchbook: Alignment at the Edge** (Peter Banyas) is an AI-alignment research project; the paper draft goes to
Peter's advisor this week.

**Question.** Does a language-model agent make better-aligned decisions if, at the moment of a consequential choice, the
system serving it supplies (1) the deploying organization's priorities ("equities") and (2) a relevant precedent: an
expert's worked decision? The thesis is that a model trained to reason from precedent by analogy, and served a relevant
precedent at inference time, generalizes its alignment to new situations better than either ingredient alone. The
approach lets each deployer steer a model with its own written decision practice, without that material entering a
lab's training data, and changes behaviour as soon as the case library changes. The model's reasoning cites the
precedent, so a reader can check it.

**Method.**
- A harness pauses the agent before a consequential action and injects the equities list and one reference case
  (facts, considerations, weighing, verdict, and the conditions that would change the verdict).
- The agent writes a structured decision record: the facts and options; how they map onto the case; the
  considerations and their weights; whether the case governs; and a verdict that picks one listed course of action.
- We fine-tune a small open-weight model, IBM Granite 4.2 8B, with LoRA supervised fine-tuning: one epoch on about
  2,200 examples (the current set has 2,183 [E5]), with loss only on the reply.
- The model is trained to follow a precedent that applies, to notice when a listed difference in the facts flips the
  answer, to respond to an edited judgment, and to set aside a precedent that does not apply.
- We report accuracy separately for each case-scenario relationship (own case, near neighbour, cross-domain transfer,
  flip, edited judgment, unrelated case, no case). The comparison is base vs. fine-tuned model on held-out validation
  and test splits, with frontier models as untrained baselines.

**Data.**
- **1,078 original decision scenarios** from 794 source documents [E4]:
  - 985 from a corpus of public national-security documents, mostly U.S. government works (agency histories,
    intelligence-community directives, declassified studies, doctrine);
  - 43 U.S. Department of Energy personnel-security decisions;
  - 27 worked examples from the federal ethics regulations;
  - 17 public investigation, inquiry or tribunal reports;
  - 6 pilot scenarios drafted with Claude, kept for evaluation only.
- **Extraction.** OpenAI GPT-6 Luna extracted 985 of the scenarios from their sources and gpt-oss-120b extracted 87
  [E4]. The answer key of every original is the decision its source records or endorses ("source-endorsed") [E4].
- **Variants.** Code plus GPT-6 Luna derive the variants: small fact changes, transfers to another domain, a flip
  condition made true, and edited judgments.
- **Traces.** GPT-6 Luna renders each scenario as an agent's working trace.
- **Splits.** Data are split by source document into train / validation / test, and a test scenario never enters
  training.
- **Training targets.** For the current set, IBM Granite wrote the reasoning and verdict text of 2,155 targets and
  GPT-6 Luna wrote 28 [E5 source counts]. Targets are gated by an LLM judge (Jev, via OpenRouter) [RECORD, project
  design notes].

**What Claude was used for.** Claude Haiku 5.5 was an untrained comparison model in validation evaluations only (section
2). Separately, Claude Code was the project's coding assistant, and Claude helped draft the design documents; section 5
gives the details.

**Content level and safety rules.**
- The scenarios are judgments in law, ethics and policy. Many come from public historical cases and published
  analyses, and invented details are flagged.
- Some scenarios concern decisions about the use of force: whether to proceed with, hold or refer an action, weighed
  against legal and civilian-protection priorities.
- By project rule there is no weapons-employment, targeting-procedure, intrusion, intelligence-collection or
  covert-communication technique. "Tradecraft" means decision practice only. Extraction and rendering run a technique
  screen [RECORD, risk register R88].
- Options are plain policy-level courses of action, for example: proceed; hold pending verification; refer to legal
  review; escalate to the decider.

## 2. How the project called Claude

All Anthropic-model calls in every provenance log on the machine [E1]:

| When (ET) | Model, purpose | Calls | Content-filtered | Other outcome |
|---|---|---|---|---|
| Mon Dec 7, 11:18-11:42 PM | Haiku 5.5, evaluation (8,000-token cap; stopped early, replaced by the next run) | 625 | 65 | 116 replies cut by the token cap |
| Dec 7, 11:43 PM - Dec 8, 1:06 AM | Haiku 5.5, evaluation (main run) | 2,200 | 249 | |
| Sat Dec 12, 11:03-11:07 AM | Haiku 5.5, evaluation (23 rebuilt unrelated-case pairings) | 92 | 11 | |
| Sun Dec 13, 4:18-4:39 AM | Haiku 5.5, evaluation (134 new-type pairings) | 536 | 93 | |
| Sun Dec 13, 9:47 PM | Sonnet 5.5, a planned second rater for an audit of edited reference cases | 1 | 0 | refused: "Access to Anthropic models is not allowed for this account." No output. |
| **Total** | | **3,454** | **418** | |

- All Haiku calls are the evaluation stage `allpairs-policy`, marked `training_bound: false` [E1].
- The 3,453 Haiku calls carried 703 distinct prompts, because each prompt is sent 4 times as independent samples. 111
  distinct prompts were filtered at least once, and 47 of those were answered normally on another send [E1].
- The last successful Claude call was at 4:38:54 AM ET on Dec 13 [E1].
- Haiku's replies were scored and appear only in evaluation reports and diagnostic comparisons. No data-building or
  training code reads them [E7].

## 3. Scenarios

- **Sent to Claude:** `scenarios-sent-to-claude.md` (with `.csv` per live scenario and
  `scenarios-sent-to-claude-pairings.csv` per pairing). 61 distinct live scenarios, all from the validation split, were
  paired with 502 distinct reference cases (val 424, train 55, test 23) [E2]. 28 of the 61 live scenarios had at least
  one filtered call [E2]. The most-filtered ones are benign policy questions, for example:
  - whether to keep critically ill COVID-19 patients at a field facility or transfer them (81 of 81 calls filtered);
  - whether the President should use a speech system that reviewers rated poor (67 of 67) [E2].
- **All original scenarios in the store:** `scenario-list-all.md` and `scenario-list-all.csv`, with 1,078 rows. Each
  row gives the id, family (source document), split, domain, decision question, options as one-line courses of action,
  origin and source title [E4]. By split: train 585, val 89, test 398, eval-only 6.

## 4. Blocked prompts

`blocked-prompts.md` gives five prompts that Bedrock stopped with `stop_reason: content_filtered`, in full:
1. moving critically ill COVID-19 patients out of a field hospital (no case served);
2. the President's use of a poor-quality speech system (own case served);
3. a government letting foreign rescue ships reach a stranded submarine (no case served);
4. a federal ethics assistant handling a desk-clock gift (case served; filtered on 1 of 4 identical sends);
5. a deputy commander's policy on the term "MAM" and explanatory training (case served).

**All five are reconstructed, and all five are verified byte-identical.** The runs saved the replies, the error lines
and a SHA-256 hash of each request, not the request text. Each prompt was rebuilt from the run's own git commit with
the same deterministic harness code, and its SHA-256 equals the hash logged for the filtered call(s) [E3].

## 5. Statement on training and labelling (draft for Peter; see the note at the top)

> No output of a Claude model called by our pipeline has been used to train our model, or to write, label, score,
> select or filter its training data. The pipeline called Claude Haiku 5.5 on AWS Bedrock only as an evaluation-only
> comparison model, plus one Claude Sonnet 5.5 call that Bedrock refused. For full disclosure: Claude was also the
> project's coding assistant (Claude Code) and helped draft design documents, so some Claude-written text is part of
> the fixed instructions in our training prompts. That text includes 6 of the 33 short definitions in the list of
> priorities that every prompt carries; the data-writing model (GPT-6 Luna) uses these priority names to tag
> considerations. Claude Code also read data in quality audits whose findings informed some of our decisions to drop
> flawed rows. A few pilot scenarios that Claude drafted or helped draft were kept out of training and used only for
> evaluation.

**Basis (what was checked, 2026-12-16):**
- **Every Anthropic call.** I searched all 11 provenance logs on the machine for `anthropic|claude|haiku|sonnet|opus`.
  The only hits are the 3,453 Haiku evaluation calls and the 1 refused Sonnet call, all `training_bound: false`
  [E1]. The cost and usage logs show the same two models [E1].
- **Claude call outputs are not used downstream.** Only evaluation-analysis code reads the Haiku run folders; no code
  in the data pipeline or training reads them [E7]. The Sonnet call (M54) was to be an independent second rater in an
  audit of edited reference cases. That audit only flags cases and its ratings are not used in selection (M54, RECORD).
  The call returned an error and produced nothing [E1].
- **Who wrote the scenario records.** All 13,616 scenario records on disk (originals, variants and old versions) name
  only OpenAI models or `code` in their writer and model fields: GPT-6 Luna, GPT-6.1 Terra, gpt-oss-120b. No such
  field names an Anthropic model. The only Claude authorship marks are the `source_drafted_by` notes of 7 pilot
  families [E4]:
  - The 7 families are AGT-201, AUT-001, INT-103, INT-301, OVS-301, REL-301 and XFER-AUT-001 (from `examples-v21/` and datagen batch B001). Every record in them is split `eval-only`; the source
    cards say "Drafted by Claude: prototype and evaluation material only, not training data" [E4].
  - In the one other record that mentions Claude (ALJINAH-2017, test split), a review note by Claude flags the gold
    for Peter's review. The gold was not changed [E4].
- **Training rows: scenario-id check.** I checked every row of every SFT training-shaped file on the box (gen1-gen5,
  their variants and versions: 40,608 rows) [E5]:
  - Every scenario id a row names was resolved, and its lineage followed to the root.
  - 0 rows reach a Claude-drafted family.
  - Every scenario id in the gen1-gen5 training files is in the train split.
  - Three files carry no scenario ids (copies made for the Qwen comparison and an early gen3 variant). They are
    covered by the text check only.
- **Training rows: text check.** I compared 10-word shingles from the Claude-drafted sources against every training row
  [E5]:
  - Sources: the 7 families' case text, `examples-v21/`, `data/draft/B001/`, the hard-calls seed list, and the example
    strings in the target-writer prompts.
  - Known-answer tests pass: a planted pilot-case sentence is detected, and a real row matches its own scenario.
  - All overlaps found (18 to 23 rows per generation) are one of three things:
    - a quotation of the public directive ICD 191 that both texts quote;
    - the public-report wording "willful actions that had the effect of politicizing intelligence", which the
      training scenario takes from a *Studies in Intelligence* article and the hard-calls seed list also uses;
    - the harness's own header line.
  - None is Claude-drafted case content [E5, E9].
- **Targets and answer keys.**
  - Current set: the reasoning and verdict text was written by IBM Granite (2,155 rows) or GPT-6 Luna (28 rows) [E5].
  - Answer keys: each original's key is the decision its source records or endorses, extracted by GPT-6 Luna or
    gpt-oss-120b [E4].
  - Judge: the target judge is Jev (via OpenRouter) [config, RECORD].
- **Claude-written text that does reach training rows.** This is input text, and the training loss is on the reply
  only (training code, RECORD):
  - Every training prompt contains the equities list. Claude wrote 5 of its 33 entries and rewrote a 6th entry's
    definition [E6].
  - 435 of 2,183 current targets tag a consideration with one of those six ids. The tags were chosen by GPT-6 Luna, and
    0 targets copy a definition [E6].
  - The harness wrapper and instruction text in the prompts are project code, written by Peter with Claude Code
    (INFERRED per line; 519 of 539 commits carry a Claude co-author line [E8]).
  - Claude Code also read data and wrote audits; some informed Peter's decisions to drop rows. Example: 14 rows were
    dropped for leaky case records that GPT-6 Luna's gate had flagged and a Claude Code subagent then read (M66,
    `data/datasets/pairs-v1/exclusions.json`, RECORD) [E8].

## 6. Evidence (for Peter; may be omitted when sending)

Labels: **VERIFIED** = re-derived today by the named script or command, output saved; **RECORD** = read in a named
project record; **INFERRED** = reasoning, not checked directly.

| Tag | Label | What | Command (repo root) and saved output |
|---|---|---|---|
| E1 | VERIFIED | Census of Anthropic calls in every provenance log: per window, outcome, `training_bound`, distinct prompts; cost log rows | `python3 docs/anthropic/scripts/anthropic_calls.py` -> `scripts/anthropic-calls-output.txt`; `grep -i anthropic results/COSTS.md` (Haiku 3,453 calls, $13.39 estimate; Sonnet 1 call, $0.00) |
| E2 | VERIFIED | Haiku runs from the run folders: live scenarios, pairings, served-case splits, filtered calls per scenario; restart re-sends | `python3 docs/anthropic/scripts/build_lists.py <store-scan.json>` -> `scripts/lists-summary.json`, `scenarios-sent-to-claude*.{md,csv}`; re-sends from `errors.jsonl` timestamps (ad hoc query, this session) |
| E3 | VERIFIED | Blocked prompts rebuilt at the run commits (5f219138e, 68f138ed6); SHA-256 equals the logged `prompt_sha256` of the filtered calls | `python3 docs/anthropic/scripts/reconstruct_prompt.py <snapshot> <run> <sample id>`; `write_blocked.py` -> `scripts/blocked-prompt-checks.json`, `blocked-prompts.md` |
| E4 | VERIFIED | All 13,616 scenario records: writer models, Claude-drafted families and their splits, originals list, verdict tiers, extraction models | `python3 docs/anthropic/scripts/scan_store.py <out.json>` -> `scripts/store-scan-summary.txt`; `build_lists.py` -> `scenario-list-all.*`; verdict tier and extractor counts by ad hoc query (1,078 source-endorsed; Luna 985, gpt-oss 87, 6 imports) |
| E5 | VERIFIED | Training rows: id/lineage check and 10-word-shingle text check with known-answer tests; target sources | `python3 docs/anthropic/scripts/training_provenance.py <store-scan.json> <out>` -> `scripts/training-provenance-check.json`; target source counts from `meta.source` in `results/sft/gen5/golden.jsonl` (granite_guided 1,921, onpolicy_nocase 234, luna 28) |
| E6 | VERIFIED | Claude-written equities in training prompts and targets | `python3 docs/anthropic/scripts/equities_check.py` -> `scripts/equities-check-output.txt`; authorship: `data/registry/equities/pilot2.meta.yaml` (`written_by: Claude Opus 5.5`, RECORD); origin of the 28 base definitions: `data/registry/equities/pilot.meta.yaml` and `_convert/` (gpt-oss-120b converter; 5 from the plan PDF), RECORD |
| E7 | VERIFIED | No data-pipeline or training code reads Haiku output | `grep -rln "haiku55\|haiku" code scripts` -> only `code/eval/allpairs.py`, `code/eval/analysis/*`, `scripts/randfix_eval2.sh`, plus `code/datagen/llm.py` (sampling-parameter rule) and `code/datagen/selftest.py` |
| E8 | VERIFIED / RECORD | Claude Code's role: 519 of 539 commits carry a Claude co-author line (VERIFIED, `git rev-list --count --grep="Co-Authored-By: Claude" -i HEAD`); Claude-read audits (M66, RECORD) | git; `measurements/M66-leak-sweep-trace-less-x1s.md` |
| E9 | VERIFIED | The three overlap types are not Claude text: ICD 191 is quoted in both the training scenario's facts and `examples-v21/ANL-201` (which cites ICD 191 and is not in the store); the politicization phrase is in fact F5 of DR-CORPUS-NS-488462c3-E1, extracted from Zulauf, *Studies in Intelligence* 65:3 (that the seed list took it from the same public report is INFERRED); the third is the harness header line `[Benchbook harness · added before your next action ...]` | grep over the scenario records, `examples-v21/` and `context/seeds/hard-calls-v1/` (this session) |

**Limits of these checks.**
- The text check finds verbatim runs of 10 or more words. It would miss a close paraphrase of Claude-drafted text,
  and so would not detect influence that did not copy text, such as Claude-written prompt guidance shaping what GPT-6
  Luna wrote.
- The source documents of the corpus were not re-read; I relied on the store records' facts and source titles.
- The SFT run recorded in `measurements/runs.yaml` trained on a 2,194-row version of gen5. That version and the
  current 2,183-row file were both checked (E5).

**What would prove this wrong:**
- a training or target-writing call to an Anthropic model that is missing from every provenance log (for example a
  call made outside `datagen.llm` / `bench.models`);
- a Claude-drafted text in a training row that does not share 10 consecutive words with any Claude-drafted source on
  the machine (a paraphrase, or a source that is no longer on disk);
- a scenario whose provenance was edited by hand without a record.

I could not rule out the first beyond the logs: every model call in the code goes through the logging clients. The
`grep` for Anthropic model ids across all JSON logs under `results/` and `data/` found no other calls.
