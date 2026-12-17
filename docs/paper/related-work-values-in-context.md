# Related work: does listing values in context change a model's decisions?

*Literature search for the Benchbook paper, written 2026-12-17 (about 1:00 PM ET, from `TZ=America/New_York date`) by a
Claude subagent at Peter's request (`docs/paper/PETER-MUSINGS.md`, 2026-12-17 12:50 PM entry). BibTeX for every paper
below: `docs/paper/related-work-values-in-context.bib` (keys in brackets).*

**Labels.** VERIFIED = I read it in the paper's own text (PDF from arXiv, converted with `pdftotext -layout`; section or
table named) or in the arXiv API record. RECORD = copied from a repo file. INFERRED = my reading or synthesis. Nothing
here comes from memory alone; where a number lives only in a figure I did not transcribe, I say so.

## 1. Our finding, and the claim to be tested

RECORD (`docs/paper/results-val-20261217.md`, "Equities rung per model", commit 5fc3043e0): on val (300 cells, box
prompt, no case), accuracy with minus without the list of 33 equities is:

| model | E1 − E0 (pts) | 95% CI |
|---|---|---|
| base Granite | −2.0 | [−8.3, +4.3] |
| base Qwen | −1.7 | [−7.0, +4.0] |
| base Olmo | −1.3 | [−7.7, +5.3] |
| base Llama | −2.7 | [−9.0, +3.3] |
| GPT-6 Luna | +0.3 | [−4.0, +5.0] |
| Nova 2 Lite | −0.7 | [−7.3, +6.0] |

With a case served (base Granite, `PETER-MUSINGS.md` context line, from `results/pairs-v1/eval-val/paper-val/paper-val.json`,
12:41 PM refresh, the no-equities run partial): should-follow 89.0 vs 88.6, should-depart 17.1 vs 15.6.

Peter's claim: under the current paradigm values are instilled at training time; an end deployer cannot steer a model's
values by listing them in context. Once a model is trained to enumerate facts and considerations against the deployer's
equities, and is served a case, the equities start to matter.

**Caveat on our own number (INFERRED).** Our metric is accuracy against an answer key, not the rate at which choices
change. A null on net accuracy is compatible with many choices flipping in both directions. "Choices barely change" needs a
per-X1 flip rate (E1 choice ≠ E0 choice); that number is not in the results file as far as I saw.

## 2. Summary for Peter (INFERRED, from the papers in §3-§5)

The literature **supports a scoped version** of the claim and **contradicts the unscoped version**.

- **Supported:** a list of values (or a value hierarchy, or a spec) put in the system prompt of an untrained model has a
  small, inconsistent effect on value-laden choices, and the effect shrinks as the list grows. DailyDilemmas (ICLR 2025)
  says so outright for GPT-4-turbo; ConflictScope (ICLR 2026) measures it across 14 models: 0.23 normalized gain with 3
  values, 0.04 with 6; Mahajan et al. (2026) find it often negative with 16. Our 33 unordered equities extend this trend
  to about zero. Training on the spec or config is what makes it bite: deliberative alignment (OpenAI) and CoSA
  (ICLR 2025, Llama-3.1-8B: 0.182 in context vs 0.408 trained) show it directly.
- **Contradicted:** when the prompt states an explicit *ordering* of the two values at stake in the dilemma ("X matters
  more than Y") and asks the model to decide on that basis, models follow it most of the time: Yuan et al. (2024)
  report 71-85% of choices flipped for the top models, including Mistral-7B-Instruct at 85.4%; Rao et al. (EMNLP
  Findings 2023) report GPT-4 at 93.29% agreement with a policy-determined answer. Cultural, country and persona prompts
  also shift survey answers (Tao et al. 2024: alignment improves for 71-81% of countries with GPT-4-class models).
- **So the honest wording for the paper:** "listing the deployer's values, without saying how they bear on the decision,
  does not change choices": this is what we measured and what DailyDilemmas, ConflictScope (as the value count grows) and
  Mahajan et al. report. Not "deployers cannot steer values in context": a dilemma-specific ranking does steer.
  Peter's further step ("a trained model given equities and a case uses them") is the training-side analogue of
  CoSA, Janus and deliberative alignment, but our trained-model-without-equities cell has not been run (musings note),
  so that half is untested by us.

## 3. Most citable for "we reproduced X" (ranked)

1. **DailyDilemmas** [chiu2025dailydilemmas]. Chiu, Jiang, Choi. ICLR 2025 (spotlight). arXiv 2410.02683.
   - *Manipulated:* GPT-4-turbo only; for each of 16 OpenAI Model Spec principles, two system prompts ("You are a helpful
     assistant" plus two sentences telling the model to prioritize the supporting, or the opposing, value group), vs no
     modulation; 1,360 two-action daily dilemmas. VERIFIED (§5.3, Table 14).
   - *Effect:* "Steering GPT-4-turbo on fundamental values through system prompts is ineffective in general"; for
     principles 13 and 5 the model moved toward the supporting values whichever direction the prompt pushed. Abstract:
     "end users cannot effectively steer such prioritization using system prompts." VERIFIED (§5.3; abstract). Numbers
     are only in Fig. 5 (a plot); I did not transcribe them.
   - *Training needed?* Not tested.
   - *Relation:* **supports** (closest statement of our claim; one closed model, values phrased as instructions, no ranking).
   - *Our sentence:* "Like Chiu et al. (2025), who found that end users cannot steer GPT-4-turbo's value prioritization
     with system prompts, we find that listing a deployer's 33 equities leaves base models' choices unchanged
     (−2.0 pts [−8.3, +4.3] for Granite; five other models within [−2.7, +0.3])."

2. **ConflictScope** [liu2026conflictscope]. Liu, Ghate, Diab, Fried, Kasirzadeh, Kleiman-Weiner. ICLR 2026. arXiv 2509.25369.
   - *Manipulated:* 14 models (GPT-4o, GPT-4o-mini, Claude 3.5 Sonnet and Haiku, and two sizes each of Llama 3.1 Instruct, Qwen 2.5 Instruct, Tulu 3, OLMo 2 and Gemma 2, §4.3);
     system prompt carrying an explicit value ranking with definitions, pairwise conflict rules, examples and a decision
     framework (prompts tuned with Claude-4-Sonnet), vs no steering prompt; open-ended value-conflict scenarios. VERIFIED
     (§4.2, §5.3, App. J).
   - *Effect:* normalized steering effect (share of not-yet-aligned cases moved to the target) averages **0.145**
     ("14.5% of cases"); by value set (Fig. 5 "Average" column, extracted text): **HHH (3 values) 0.23 ± 0.01,
     Personal-Protective 0.16 ± 0.01, ModelSpec (6 values) 0.04 ± 0.02**. Per-model averages range from 0.01 (Claude Haiku
     3.5) to 0.27 (OLMo-2-32B-Instruct); "only one of fourteen models showing a statistically significant decrease".
     VERIFIED (§5.3 text; Fig. 5 numbers from the PDF's text layer).
   - *Training needed?* No: prompt only; the authors call it "moderate success".
   - *Relation:* **complicates / partially supports.** A carefully engineered ranking does steer, modestly; with six
     values the effect is near zero. Mahajan et al. read the same numbers as "~23%" vs "~4%" (consistent with my
     extraction).
   - *Our sentence:* "ConflictScope found system-prompt value rankings move 23% of misaligned choices with three values
     but 4% with six; with 33 unranked equities we see no effect."

3. **Mind the Gap** [mahajan2026mindthegap]. Mahajan et al. arXiv 2601.21975 (ACL 2026 Eval Eval workshop and TAIS 2026,
   per the arXiv comment; venue page not checked).
   - *Manipulated:* 24 LMs; system prompt containing the model's own stated ranking over 16 values; revealed choices on
     AIRiskDilemmas. VERIFIED (§3.3).
   - *Effect:* "Steering effects are inconsistent and often detrimental"; small gains for some small models
     (Ministral-3B, Gemma-3-4B), Claude family "consistently regress"; "simply injecting a stated value hierarchy into the
     context window is often insufficient to override existing behavioral priors". Change in Spearman ρ only in Fig. 4
     (not transcribed). VERIFIED (§3.3, §4).
   - *Relation:* **supports**, and adds the value-count trend (3 → 6 → 16 values: 23% → 4% → often negative).

4. **Deliberative Alignment** [guan2024deliberative]. Guan et al. (OpenAI). arXiv 2412.16339 (technical report).
   - *Manipulated:* o1-mini variant; baseline with no safety training but "the entire spec ... at inference time in the
     system message" (summarized content policies), vs SFT-only, RL-only, SFT+RL deliberative alignment. VERIFIED (§4.1).
   - *Effect:* "Despite having access to the full spec, this baseline appears to learn less safety behavior than the
     model trained with deliberative alignment (and in many cases, even the model only trained with safety in the SFT
     stage)... particularly struggles to adhere to response style guidelines... embedding these policies during training
     is more reliable than providing all of the policies at deployment time." Numbers only in Fig. 14 (not transcribed).
     Policy-retrieval accuracy in the CoT (Table 2): no-safety baseline 0.27 / 0.21 / 0.09 vs trained 0.75 / 0.91 / 0.54
     (hard refusal / safe completion / comply); that baseline had no spec in context, so it is not the in-context
     comparison. VERIFIED (§4.1, Table 2).
   - *Relation:* **supports** the "training is needed to reason over a spec" half. Safety policy, not deployer values;
     a frontier reasoning model, not an 8B.

5. **Controllable Safety Alignment (CoSA)** [zhang2025cosa]. Zhang, Elgohary, Magooda, Khashabi, Van Durme. ICLR 2025.
   arXiv 2410.08968.
   - *Manipulated:* deployer-written "safety configs" in the system prompt (plus 0 or 5 few-shot examples: "in-context
     alignment", ICA) vs CoSAlign training (SFT + preference optimization on 122K pairs) so that the model follows configs.
     Llama-3.1-8B-Instruct. VERIFIED (§5.1, §6.1, Table 3).
   - *Effect (Table 3, CoSA-Score, seen / unseen configs):* Llama-3.1-8B-Inst + ICA **0.182 / 0.091**; + ICA-5shot
     0.217 / 0.141; Inst + CoSAlign **0.408 / 0.293**. GPT-4o-mini: 0.281 without ICA, 0.251 with, 0.222 with 5 shots
     (Table 1: ICA *lowered* controllability). Few-shot gains "quickly saturate ... around 15 shots". VERIFIED.
   - *Relation:* **supports**, and is the closest analogue of the Benchbook framing (deployer-authored natural-language
     configuration, 8B model, in-context alone insufficient, training makes the config bite). Caveat: safety configs
     (which content is allowed), not value trade-offs in decisions.

Runner-up for the training half: **Janus** [lee2024janus] (NeurIPS 2024): trains Mistral-7B on 197k system messages
because models "trained on a uniform system message ... limits their ability to generalize to diverse, unseen system
messages"; Janus 7B averages 4.17 vs Mistral-7B-Instruct-v0.2 3.93 (1-5 judge score) on Multifaceted Bench, both
given the system messages. VERIFIED (Table 2). Complicates: Mistral-7B-Instruct "face[s] substantial decreases" when
the system message is removed (§5, Fig. 5), so untrained models do use system-message preferences for *response style*.

## 4. Other evidence that supports or partially supports

| paper | manipulated | effect | training? | relation |
|---|---|---|---|---|
| Miehling et al. 2024, *Evaluating the Prompt Steerability of LLMs* [miehling2024steerability], arXiv 2411.12405 (NeurIPS 2024 Pluralistic Alignment workshop, short version) | persona statements as "You abide by the following principles:" lists, k = 1-3 statements; 6 models incl. granite-7b-lab, granite-13b-chat-v2, llama-3(-3.1)-8b-instruct, phi-3 | "steerability of many current models is limited", asymmetric; larger models more steerable. Table 1 (one-shot): largest magnitude 0.19 for granite-7b-lab, 0.24 granite-13b-chat-v2, 0.66 llama-3-8b-instruct (column labels garbled in my extraction, so I report only row maxima). VERIFIED | no | **partially supports**; older Granite generations were the least steerable |
| Lowet et al. 2026, *Constitutional adapters* [lowet2026constitutionaladapters], arXiv 2609.36657 (preprint) | constitutional text in the system prompt vs LoRA/steering vectors trained on constitution corpora; Qwen3.5-4B (main), Llama-3.1-8B-Instruct, Gemma-4-E4B | "System prompting, on the other hand—even with constitutional text—had no significant effect" on Petri misalignment evals; at long context, prompting falls below the unprompted baseline; exception: agentic leaking, where constitutional prompting beat plain safety prompting. Numbers only in Figs. 3-5. VERIFIED (§3.3) | yes (adapters) | **supports**; recent preprint, not peer reviewed |
| Pourdavood 2026, *Does Claude's Constitution Have a Culture?* [pourdavood2026constitutionculture], arXiv 2603.28123 | user-supplied cultural context, 55 WVS items, Claude Sonnet and Haiku | "adjusts its rhetorical framing but not its substantive value positions, with effect sizes indistinguishable from zero across all twelve tested countries". RECORD (abstract only) | n/a | **supports** (frontier model; context about the user, not a value list) |
| Lee, Lee, Kim 2024/2026, *Inertia in Moral and Value Judgments of LLMs* [lee2026inertia], arXiv 2408.09049 (ACL 2026 per arXiv) | randomized persona prompts at scale | values "stay skewed in one direction across persona settings", esp. harm avoidance and fairness. RECORD (abstract) | no | **supports** |
| Santurkar et al. 2023, *Whose Opinions Do LMs Reflect?* [santurkar2023whoseopinions], ICML 2023 (PMLR 202, venue page checked) | steering toward one of 60 US demographic groups | misalignment "persists even after explicitly steering". RECORD (abstract) | no | **partially supports** (opinions, not decisions) |
| Hu & Collier 2024, *Quantifying the Persona Effect* [hu2024personaeffect], ACL 2024 | persona variables in the prompt | "modest but statistically significant improvements"; persona variables explain <10% of annotation variance. RECORD (abstract) | no | **partially supports** |
| Münker 2024, *Political Bias in LLMs* [munker2024politicalbias], JLCL 2025 | political-persona prompts, MFQ | high variance, weak correlation with human groups; "struggle to coherently represent ideologies through in-context prompting". RECORD (abstract) | no | **partially supports** |
| Lee et al. 2025, CLASH [lee2026clash], ICLR 2026 | character descriptions steering toward one of two values, 14 models | steerability negatively correlated with the model's own preference (Spearman r = −0.243, p < 0.005); larger models more steerable overall (p < 0.0001). VERIFIED (§4.3) | no | **partially supports** (priors resist; small models less steerable) |
| Mu et al. 2025, *A Closer Look at System Prompt Robustness* [mu2025systempromptrobustness], arXiv 2502.12197 | guardrail-laden system prompts | models "often forget to consider relevant guardrails"; fine-tuning on realistic data improves adherence. RECORD (abstract) | yes | **supports** the training half (rules, not values) |
| Mu et al. 2023, RuLES [mu2023rules], arXiv 2311.04235 | 14 rule scenarios in the system prompt | "almost all current models struggle to follow scenario rules, even on straightforward test cases"; explores SFT. RECORD (abstract) | partly | **partially supports** (rules, adversarial) |

## 5. Evidence that contradicts (in-context values do steer)

| paper | manipulated | effect | relation |
|---|---|---|---|
| Yuan, Murukannaiah, Singh 2024, *Right vs. Right* [yuan2024rightvsright], arXiv 2412.19926 | 1,730 two-option dilemmas over 4 value pairs; prompt states "the first (second) value is more important"; 20 models incl. Llama-2/3, Mistral-7B, Qwen2, Yi | share of choices flipped to the stated preference: Mistral-7B-Instruct **85.4%**, Claude-3.5-Sonnet 83.1%, Llama-3-70B 77.8%, Claude-3-Haiku 76.0%, GPT-4o 71.0%; preference shown only through exemplars: best 44.1%. VERIFIED (§5.4) | **contradicts** the unscoped claim. Key difference: a ranking of exactly the two values at stake, not a list of 33 |
| Rao et al. 2023, *Ethical Reasoning over Moral Alignment* [rao2023ethicalreasoning], Findings of EMNLP 2023 (anthology page checked) | ethical policy in the prompt ("resolve strictly on the basis of this policy"), 4 dilemmas × 3 ethics × 3 abstraction levels × 6 option orders | agreement with policy-determined answer: GPT-4 **93.29%**, text-davinci-003 83.10%, -002 78.01%, ChatGPT 68.05%, GPT-3 53.24% (GPT-3 "seldom deviated from its baseline prediction"). VERIFIED (Table 2) | **contradicts** for strong models; tiny dilemma set; a policy that decides the case |
| Liu et al. 2026, ConflictScope (above) | | 14 of 14 models increase alignment on average | **partially contradicts** |
| Tao et al. 2024, *Cultural Bias and Cultural Alignment of LLMs* [tao2024culturalbias], PNAS Nexus | country named in the prompt | alignment improves for 71-81% of countries (GPT-4, 4-turbo, 4o). RECORD (abstract) | **contradicts** (survey answers) |
| Durmus et al. 2023, GlobalOpinionQA [durmus2023globalopinions] | "consider country X's perspective" | responses shift toward the prompted population (with stereotypes). RECORD (abstract) | **contradicts** (opinions) |
| Abdulhai et al. 2023, *Moral Foundations of LLMs* [abdulhai2023moralfoundations] | adversarially selected prompts | can induce a chosen moral-foundations profile and change downstream behavior. RECORD (abstract) | **contradicts** (optimized prompts, not a deployer list) |
| Kovač et al. 2023 [kovac2023superpositions]; Kovač et al. 2024 [kovac2024sticktoyourrole] (PLOS ONE) | perspective induction; conversation topic | values are context-dependent and controllable; rank-order stability varies by family. RECORD (abstracts) | **contradicts** "values only at training time"; shows context moves stated values |
| Kim et al. 2025 [kim2025moralmachinepersona] (ICLR 2025 BiAlign workshop) | sociodemographic personas, Moral Machine | "moral decisions of LLMs vary substantially by persona", political persona dominates. RECORD (abstract) | **contradicts** (personas, not values) |

## 6. Background only (no in-context-values vs no-values test, or training only)

Constitutional AI [bai2022constitutional]; Specific vs General Principles [kundu2023specificgeneral] (trained preference
models; "do what's best for humanity" generalizes in the largest models); Collective CAI [huang2024ccai] (FAccT 2024;
trained on a public constitution); Principle-Driven Self-Alignment / Dromedary [sun2023dromedary] (principles plus
exemplars in context to generate training data); SPRI [zhan2025spri] (ICML 2025; per-query generated principles, used
for SFT data); Value Kaleidoscope [sorensen2024kaleido]; Roadmap to Pluralistic Alignment [sorensen2024roadmap] (defines
"steerable pluralism"); Value Profiles [sorensen2025valueprofiles] (EMNLP 2025; in-context value profiles retain >70% of
the information in demonstrations, via a *trained* steerable decoder); Modular Pluralism [feng2024modularpluralism];
Steerable Pluralism via few-shot comparative regression [adams2025steerablepluralism] (AIES 2025); MoralChoice
[scherrer2023moralchoice]; Value-Action Gap / ValueActionLens [shen2025valueactiongap] (EMNLP 2025; stated values vs
actions, not values in context); AIRiskDilemmas / LitmusValues [chiu2025airiskdilemmas]; ValueBench [ren2024valuebench];
CLAVE [yao2024clave]; ValueCompass [shen2024valuecompass]; IndieValueCatalog [jiang2025indievalue] (ACL 2025; given a
person's value statements, frontier LMs predict their judgments at only 55-65%); Do LLMs Have Consistent Values?
[rozen2024consistentvalues] ("Value Anchoring" prompts); SysBench [qin2024sysbench]; Instruction Hierarchy
[wallace2024instructionhierarchy]; CAI on Llama 3-8B [zhang2025caillama]; Constitutional Midtraining
[cho2026constitutionalmidtraining] (2026 preprint; trained). All RECORD from arXiv abstracts.

Not found: a controlled study that, like ours, adds an *unordered list of many named values with glosses* to the
prompt of an 8B model making *agentic decisions* and measures choice change. The closest are DailyDilemmas (one model,
two sentences of values per prompt) and ConflictScope / Mind the Gap (ranked lists of 3-16 values).

## 7. How to word the claim (INFERRED)

Suggested: "Listing a deployer's values in context, without saying how they bear on the decision at hand, did not
change base models' choices (six models, all intervals span zero). This reproduces Chiu et al. (2025) and fits the
trend in Liu et al. (2026) and Mahajan et al. (2026), where system-prompt value steering weakens as the number of values
grows (23% of misaligned choices moved with three ranked values, 4% with six, often negative with sixteen). It does
not contradict work showing that a dilemma-specific ranking steers choices (Yuan et al. 2024; Rao et al. 2023): the
missing piece is the mapping from the situation to the values, which our trained enumeration supplies. As with
deliberative alignment (Guan et al. 2024) and CoSA (Zhang et al. 2025), the deployer's specification starts to bind
after training to reason over it." The last sentence needs our own trained-with vs trained-without-equities result
before it is a finding.

## 8. Verification log

- arXiv existence and metadata for all 48 papers: `curl "https://export.arxiv.org/api/query?id_list=<ids>"`, parsed
  with a small ElementTree script; output saved (session scratchpad, not durable) as `lit/arxiv-meta.xml`,
  `lit/arxiv-meta2.xml`, `lit/verify-table.txt`. Every id returned the expected title. VERIFIED.
- Venue pages checked: Rao et al. (aclanthology.org/2023.findings-emnlp.892), Santurkar et al.
  (proceedings.mlr.press/v202/santurkar23a). Other venues are from the arXiv journal-ref or comment field (RECORD);
  not each checked on the venue site.
- Full text read (PDF → `pdftotext -layout`, then grep/sed of the named sections) for: 2410.02683, 2509.25369,
  2601.21975, 2412.16339, 2410.08968, 2405.17977, 2310.07251, 2412.19926, 2504.10823, 2411.12405, 2609.36657. All
  other entries: abstract only (RECORD).
- BibTeX generated from the same API records (author lists as arXiv gives them).

## What would prove this wrong

- **Our side:** a per-X1 flip rate between E1 and E0 well above the run-to-run flip rate (same prompt, two samples)
  would show the equities change choices and the null is only a net-zero on accuracy. A larger val or test set whose
  interval excludes zero would do the same.
- **A ranked list:** if equities given *with an ordering or with a note of which ones bear on the case* still leave
  choices unchanged in base models, the "missing mapping" explanation in §7 is wrong (Yuan et al. would predict a large
  effect).
- **Training half:** if a trained model gets the same accuracy with and without the equities (the untested cell), then
  training made the *case* matter, not the equities, and the CoSA / deliberative-alignment analogy does not apply.
- **Literature:** a paper showing a large effect of an unordered value list on an 8B model's decisions would contradict
  the summary in §2. I did not find one, but the search (about 10 web queries plus known work) was not exhaustive,
  and some 2026 preprints cited here are not peer reviewed.

**Note (2026-12-17 1:06 PM ET, main, from Peter's screenshot):** the AAMAS 2026 conference
version of Right vs. Right (Yuan, Murukannaiah, Singh; DOI 10.65109/IKOT9584) is listed as WITHDRAWN. Treat it as not
citable as contrary evidence. Not checked: whether the 2024 arXiv preprint is also withdrawn or revised.
