# 27 · SFT/RL data overlap, split granularity, and a fair SFT-vs-SFT+RL comparison (2026-12-07)

*Provenance: Claude (Opus 5.5), written 2026-12-07 at the request of Claude's lead session. It answers four questions
about Peter's proposal (one SFT pass over ~70% of scenario families, then {SFT on the other 30% | GRPO on the other
30%}). It builds on note 22 (`22-sft-rlvr-recipe-literature-2026-12-03.md`, cited [L22§n]), R100 in
`docs/RISK-REGISTER.md`, `docs/RL-RECIPE-2026-12-03.md` (cited [RECIPE§n]) and measurements M21, M24, M27 and M28.
Nothing here repeats note 22 except where a new detail changes the reading.*

**Labels.**
- **[verified: URL]**: I read the passage in the primary source (the arXiv PDF text, or the page).
- **[snippet]**: known only from a search-result summary.
- **[unverified]**: from memory, not checked today.
- **Measured** means a number from our own runs (an M-file). **Inferred** means my reasoning from the sources.
- No GPU job, Bedrock or OpenRouter call was made. No file other than this one was changed.

---

## Executive summary

1. **No open recipe requires SFT and RL prompts to be disjoint. The common practice is "same distribution, filtered by
   difficulty for the starting model."** Qwen3 is the one major report that says outright that its RL queries "were
   not used during the cold-start phase." Phi-4-reasoning and DeepSeek-R1 reuse prompts across stages. Tülu 3 / OLMo
   2 and Olmo 3 draw RL prompts from different but overlapping sources and do not dedupe across stages. The control
   every recipe does apply is a **pass-rate filter at the RL start checkpoint** (§1).
2. **Disjoint families is still the right choice for us**, because our SFT is a large share of the model's exposure
   to the task, while open recipes put a small cold start in front of a much larger RL pool. Two things make it the
   right call: the only controlled study (2604.13515, single runs) found that overlap removes GRPO's gain, and our own
   M21 and M24 show the mechanism (most groups all-correct) (§2).
3. **The mechanism is difficulty, not "seen" as such.** A memorized prompt is simply an easy prompt. The overlap study
   adds one point beyond what note 22 cited: at 30% overlap the **training reward was the highest of all variants
   while the eval was worse.** Seen prompts inflate the reward curve. Track reward on the RL pool and on val
   separately (§2).
4. **Split by family, as already proposed, not by prompt.** All cells of one X1 share the trace, so a prompt-level
   split would leak the scenario through its sibling cells. 30% of families (~600 gen1-arm cells plus 56 revised,
   ~300-500 after filtering) is plenty for GRPO at our scale. The cost to SFT is small (§3).
5. **Light SFT before RL is supported**, both by the literature (Qwen3 "minimize both the number of training samples
   and the training steps"; Quagmires; 2606.18487) and by M28 (measured: RL from checkpoint-100 gained +10.6 points on
   in-domain flip in 24 steps). But **M28 did not reach full SFT** (75.8 vs 92.4 on in-domain flip). The prior is
   that pure SFT wins in distribution, and RL's case rests on held-out relations and side effects (§3, §4).
6. **Peter's design is a fair data-matched comparison only if the branch point is the same for both arms and the
   learning rate has not yet decayed there.** With today's cosine-to-zero config, the 70% checkpoint would sit
   mid-decay: an arbitrary state for A, and a different model from either arm's intended start. **Use
   warmup-stable-decay (WSD)**, which transformers 5.16.1 on the box already provides. Run one constant-LR pass over
   the 70% part, save the pre-decay checkpoint S70, and branch both arms from it (§4).
7. **The pure-SFT arm should finish with the same total schedule as a single WSD run over 100%** (stable over 70%,
   then 30%, then decay). Add a **shuffled SFT-100 run** to measure the ordering and recency effect. SFT runs are
   cheap (~3-4 h), so run 2-3 seeds of each (§4).
8. **Name the confounds instead of pretending they are gone.**
   - RL uses about 20× more GPU time than SFT on the same 30%.
   - RL sees only the answer key, while SFT sees full gold reasoning targets (maps included).
   - RL uses only the filtered prompts.
   - RL sharpens sampling, so compare at T = 1.0 and greedy, with maj@k.

   A cheap fourth arm separates "algorithm" from "information": **RFT, i.e. SFT on S70's own correct samples on the
   30% prompts.** The k = 8 pass-rate sweep generates those samples anyway (§4).
9. **Measure on full val, per relationship, with family-clustered paired bootstrap.**
   - Primary: outcome accuracy per relationship.
   - Secondary: the extension arms (never trained), revised, the side-effect suite (MuSR, δ-NLI, rigid-rule audit;
     R103) and via_consistent.
   - The 30-X1 subset (±8-10 points) cannot separate arms whose gap is likely to be a few points.
10. **Three-week plan on one L40S:** ~200 GPU-hours (§5), with room for a second RL seed and an overlap control (GRPO
    from S70 on the 70% prompts), which would replicate the overlap study at family level in our domain.
    - **Decisions for Peter:** WSD vs cosine; whether RL starts from S70-stable or from a decayed S70; the arm list.

---

## 1. Is disjoint SFT/RL data best practice? What open recipes do

| Recipe | SFT prompts → RL prompts | Difficulty control at RL | Source |
|---|---|---|---|
| **Qwen3** (2025) | Disjoint by rule. RL query-verifier pairs "(1) were not used during the cold-start phase. (2) are learnable for the cold-start model. (3) are as challenging as possible. (4) cover a broad range of sub-domains." 3,995 pairs. The cold start was deliberately small: "minimize both the number of training samples and the training steps." | Learnable and as hard as possible; cold-start queries that Qwen2.5-72B answers without CoT are dropped | [verified: https://arxiv.org/abs/2505.09388 §4.1-4.2] |
| **DeepSeek-R1** (2025/26 v2) | Reuse. Stage-3 SFT data came from "rejection sampling from the checkpoint of the first-stage RL training" on a curated prompt set that **expands** the rule-verifiable RL data. The second RL stage "follow[s] the methodology outlined in DeepSeek-R1-Zero" for reasoning. That RL prompts are among the stage-3 SFT prompts is inferred; the paper does not say so in one sentence. | Not stated for the RL pool (26k math, 17k + 8k code, 22k STEM, 15k logic) | [verified: https://arxiv.org/abs/2501.12948 §3, B.3.1, B.3.3] |
| **Phi-4-reasoning(-plus)** (2025) | Reuse. "Seeds are a set of prompts or problems which are used in both supervised fine tuning … and reinforcement learning." The RL seed set (72,401 math problems) "was curated from the larger training corpus"; "RL over a small set of 6,400 problems significantly improved accuracy" (~90 steps). | Seeds chosen "at the edge of Phi-4's current abilities" (the agreement rate of weaker models with the reference) | [verified: https://arxiv.org/abs/2504.21318 §2, §4] |
| **Tülu 3** (2024) | Different sources: RLVR = GSM8K train, MATH train, and IFEval-style constraints attached to prompts "randomly sample[d] … from the Tülu 2 SFT mix". Whether those prompts are also in the Tülu 3 SFT mix is unverified. **DPO ablation:** "Unused Prompts Lead to Higher Performance vs. Reusing Prompts From SFT Mix," but "combining unused and reused prompts seems to lead to the best result." For 405B, GSM8K was dropped from RLVR "given the model's saturation of GSM8K from SFT and DPO training." | Dataset-level (drop the saturated GSM8K); about 13 epochs over the RLVR pool in ablations | [verified: https://arxiv.org/abs/2411.15124 §5, §6.1, 405B section] |
| **OLMo 2** (2024) | The Tülu 3 recipe; extra RLVR passes on GSM8K train, then on MATH train | as Tülu 3 | [verified: https://arxiv.org/abs/2501.00656 §RLVR] |
| **Olmo 3** (2025/26) | Mostly different named sources. SFT math from OpenThoughts3 and SYNTHETIC-2; RL math from ORZ, DAPO-Math, AceReason-Math, DeepScaler, Klear, OMEGA. SYNTHETIC-2 code appears in both. **RL chat prompts are sampled from the Tülu 3 SFT set.** No cross-stage dedup is described in the sections I read. | Offline filter at the start checkpoint (drop pass rate > 62.5% over 8 samples at T 1.0); active sampling for 32B | [verified: https://arxiv.org/abs/2512.13961 Dolci-Think-RL] |
| **Llama-Nemotron** (2025) | RL from the SFT model; the paper does not say where the RL prompts came from in the part I read. "RL yields suboptimal results for smaller models compared to distillation," so reasoning RL was applied only to the 253B Ultra. | Drop prompts with LN-Super pass rate ≥ 0.75; curriculum easy → hard | [verified: https://arxiv.org/abs/2505.00949 §5] |
| **AceReason-Nemotron 1.1** (2025) | SFT prompts: AceMath, NuminaMath, OpenMathReasoning, TACO, APPs and others. RL data: the AceReason 1.0 math/code RL sets. The sources overlap upstream; no cross-stage dedup is stated. | Note 22 already covers "stronger SFT still wins after RL" and entropy ≈ 0.3 | [verified: https://arxiv.org/abs/2506.13284 §3] |
| **Skywork-OR1** (2025) | RL on top of DeepSeek-R1-Distill, whose SFT data (R1's 800k) almost certainly shares problems with the NuminaMath-derived RL pool (inferred) | Offline: drop prompts the start model solves 0/N or N/N. Online: drop prompts solved 100% in the previous stage. Train only on non-zero-advantage groups. | [verified: https://arxiv.org/abs/2505.22312 §3, §6] |
| **SmolLM3** (2025) | No online RL: SFT, then off-policy APO (Tülu 3 preference mix plus new reasoning pairs), then merging | n/a | [verified: https://huggingface.co/blog/smollm3] |
| **DAPO** | RL from base (no SFT), so the overlap question does not arise | dynamic sampling [L22§2] | [unverified beyond L22] |
| **open-r1, Llama 3** | Not checked today | | [unverified] |

**Reading (inferred).**
- Explicit disjointness is the exception (Qwen3). Reuse is common and usually unremarked (Phi-4, R1). The 2604.13515
  authors make the same observation: "most published pipelines draw their GRPO corpus from the same pool as the SFT
  data (or use identical data) with no explicit consideration of overlap" [verified: https://arxiv.org/abs/2604.13515 §1].
- What every RL recipe does do is **filter by pass rate at the start checkpoint**. That filter removes memorized
  prompts automatically, because a prompt the model has memorized is a prompt it solves.
- The recipes that reuse prompts have SFT sets that are small or different in kind (a cold start of thousands of
  long-CoT samples) next to a much larger RL pool, or they run SFT for one epoch over hundreds of thousands of
  prompts.
- **Our situation is the opposite.** gen1 SFT went over every RL prompt with gold targets (2 epochs; 1 epoch from
  gen2). M21 found 77.7% of val gen1-arm cells right on all 4 samples, and train prompts would be more saturated. A
  filter on our 100%-overlap pool would leave few prompts. Disjoint families keep the pool large enough after the
  filter.

## 2. Evidence on overlap: seen vs unseen prompts

### 2.1 The one controlled study, details beyond note 22

Su et al., 2604.13515 [verified: https://arxiv.org/abs/2604.13515]: Qwen3-8B, Lean autoformalization.

- **Design.**
  - 0% overlap = 16K "fresh samples, cross-deduplicated against the SFT pool" (SHA-256), from the same four sources.
  - The split is **by prompt**, not by family. The authors "do not formally verify" that difficulty matches across
    pools.
  - SFT was **full-parameter, 2 epochs, cosine** (heavy SFT). GRPO used a constant LR of 1e-6 and G = 8.
- **New for us.**
  - (a) **The 30%-overlap run had the highest training reward but worse eval than 0%.** In the authors' words:
    "partial familiarity inflates reward without forcing genuine exploration."
  - (b) **"Higher-overlap variants exhibit lower policy entropy throughout training,"** while gradient norm and KL
    were similar.
  - (c) The gap is larger on the harder benchmark (Putnam C@1 spread 18.8 pp vs 14.7 pp on Gaokao).
- **What it does not show.**
  - The study has **no data-matched SFT control.** Nobody ran SFT on the 16K fresh prompts with targets, so "+10.4 pp
    at 0%" mixes "more distinct data" with "RL". Peter's pure-SFT arm is exactly the missing control.
  - Single runs, three overlap levels, one domain, and the same LLM judge for reward and eval (the authors' own list
    of limitations).

### 2.2 Mechanism: difficulty and entropy, with "seen" as a proxy

- **Edge of competence.** In a controlled synthetic setting, RL produces real capability gains only on tasks "near
  the model's current ability, neither too easy nor too hard." Contextual generalization needs minimal but non-zero
  prior exposure [snippet: https://arxiv.org/abs/2512.07783, ICML 2026].
  - Our translation (inferred): seen prompts are too easy. Prompts from relations the model has never been shown
    (base flips, M27) are too hard, which is why RL-zero could not learn flips.
- **Entropy.** Over-SFT lowers rollout entropy and RL headroom (2606.18487 [L22§1]). Overlap lowers entropy further
  during RL (2604.13515).
  - Measured in our pilots: entropy was 0.46-0.57 for RL from the final SFT checkpoint (M24) and 0.52-0.76 from
    checkpoint-100 (M28), against 0.16-0.25 for RL-zero from base (M27).
- **Pass-rate filtering is the operative lever** in every recipe in §1. The cutoffs: Olmo 3 > 62.5%, Llama-Nemotron
  ≥ 75%, Skywork 0/N and N/N, ScaleRL ≥ 0.9 [L22§5].
  - Inferred: with disjoint families plus a filter at S70, overlap and difficulty are handled together. Without
    disjointness, the filter alone would leave a small, idiosyncratic pool: the training prompts SFT happened not to
    fit.
- **Memorization.** On prompts SFT fitted with gold targets, RL can at best re-weight the memorized answer. The
  overlap study's reward-without-gain pattern fits this.
  - The contamination literature on spurious-reward RL working only on contaminated math models is relevant but was
    not checked today [unverified].
- **Generalization and forgetting are a different axis from overlap.** On the same prompts, RL forgets less than SFT
  at comparable target gains: Retaining by Doing compares teacher SFT, Self-SFT (SFT on the model's own correct
  samples) and RL, and sweeps the SFT LR to reach matched target accuracy [verified:
  https://arxiv.org/abs/2510.18874 §2-3]. Huan et al. find the same on Qwen3-14B with an identical 47K math set
  [verified: https://arxiv.org/abs/2507.00432].
  - v2 of Retaining by Doing adds a caveat: with a uni-modal initial policy, SFT can forget less [snippet].
  - This is the axis where SFT+RL is most likely to beat pure SFT in our study (R103's rigid-rule effect, MuSR dips
    in M29).

### 2.3 Our own evidence (measured, with inference marked)

- **M24 (100% overlap, final gen1 SFT, 14 effective steps):** every arm moved within noise. Steps 1-10 had step
  reward 0.80-0.98.
- **M28 (checkpoint-100, 24 steps).** In-domain flip went from 65.2 to 75.8, unrelated from 42.5 to 50.0, flip-transfer
  from 65.0 to 64.0, on the 30-X1 subset (about ±8-10 points).
  - **Inferred, and worth checking from the data-order log:** M28's 192 RL prompts were gen1 pool cells. Checkpoint-100
    had seen 800 of the 2,210 SFT rows, so roughly a third of the RL prompts had been seen as prompts (assuming
    random order). But with about 5 cells per X1, about 90% of their **families** had been touched.
  - So M28 was "light SFT, mostly unseen prompts, mostly seen families," not a clean disjoint test. It shows that
    under-trained SFT leaves RL headroom. It does not show that disjoint families add to that.
  - A cheap offline check: join the RL prompt ids with the first 800 rows of the gen1 SFT order. If done, record it
    as an M-entry.

## 3. Split granularity, reserve size, and how much SFT before RL

### 3.1 Granularity

- **Family (X1 anchor) is the right unit.** The cells of one X1 share the trace, the gold F/Q/K and usually the
  served case lineage. A prompt-level split would put the same scenario in SFT (say the `self` cell) and in RL (the
  `same_domain_flip` cell). SFT would then have taught most of what the RL prompt asks.
  - Published practice is prompt-level dedup: SHA-256 in 2604.13515, query-level in Qwen3. Benchmark decontamination
    uses n-gram overlap (Tülu 3: 8-grams, 50%; AceReason: 9-grams) [verified, sources in §1]. None of these deals
    with structured near-duplicates like ours, so family-level is stricter than the literature, as it should be.
- **Residual leakage to accept and log.**
  - 95 random-arm cells serve an anchor from the other part (`results/rl/split-proposal-v1/report.md`). Unrelated by
    construction, so acceptable.
  - Cross-domain transfer cells may serve a case built from an SFT-part family. Check that
    `code/training/sft_rl_split.py` keeps every served X2's lineage on the same side, and log a count.
  - The incident or source level is a coarser unit (R78: held-out cards from the same incident). If two families come
    from one source incident, put them on the same side [inferred; check with the split script].
- **Stratify the split** by relationship mix and by domain, so that the 30% has the same share of flips, transfers
  and unrelated cells. The proposal's per-arm counts look proportional. Domain balance is not yet reported.

### 3.2 How much to reserve for RL

- The published RL pools are small relative to SFT: Qwen3 3,995 pairs; Phi-4's gain came from 6,400 problems. Note 22
  covers LIMR and 1-shot [L22§5].
- After the filter, our 30% gives roughly 300-500 prompts (inferred from M21's mixed shares at an under-trained
  checkpoint). That is 1-2 epochs at about 21 h per 500 prompts [RECIPE§3.7], and enough for the dynamics M28 showed
  in 192 prompts.
- **What SFT loses (measured):** gen1 val loss was 0.438 after 800 rows and 0.4175 after 2,210 [RECIPE§3.1]. 70% =
  1,613 rows lands near the flat part of that curve.
- 80/20 would also work. Going below ~20% risks a filtered pool under ~200 prompts. 70/30 is a reasonable default
  with no strong reason to move it.

### 3.3 How much SFT before RL

- **Literature.**
  - Qwen3: deliberately minimal cold start, verified above.
  - Quagmires (Kang et al., FAIR; >1M GPU-h, up to 12B) [verified: https://arxiv.org/abs/2510.01624]: post-SFT score
    explains only R² = 0.43 of post-RL score, and more epochs raise SFT scores while lowering the RL outcome. The best
    predictors are **"generalization loss on held-out reasoning examples and Pass@large k."** Also: "SFT training on
    unique examples for one epoch underperforms training on half examples for two epochs."
  - Note 22 covers 2606.18487, Jin et al. and AceReason 1.1 [L22§1].
- **For us, choose the RL start by:**
  - (a) val loss still falling and not yet flaring (Quagmires' signal);
  - (b) maj@k ≥ pass@1 by a margin, and P(mixed group of 8) high (M21's metric is our pass@large-k analogue);
  - (c) entropy not collapsed;
  - (d) schema validity ≥ 95% [RECIPE§3.2].
- **Tension with the data-matched design (inferred).** If RL-readiness says "start at 40% of the 70% pass," branching
  there changes the question from "equal data" to "less SFT data plus RL."
  - Keep the main comparison at the end of the 70% pass, using the **pre-decay** checkpoint, which keeps more entropy.
  - Run "RL from an earlier checkpoint" only as a secondary arm if time allows.

## 4. Is "SFT-70 → {SFT-30 | RL-30}" a fair comparison?

**Mostly yes.** It is the right counterfactual for "should the last 30% of families go to SFT or to RL?" It is
stronger than what the overlap study ran, because that study had no data-matched SFT arm. Each pitfall below comes
with a fix.

| Pitfall | Why it matters | Fix | Source |
|---|---|---|---|
| **LR schedule at the branch point** | `sft_lora.v4-1epoch.yaml` is cosine to 0 over one epoch. A run over 70% alone would end at LR 0: A would then need to re-warm, and re-warming disturbs a converged model. A checkpoint cut mid-cosine from a 100% run sits at an arbitrary LR. | **WSD:** warmup 5%, constant over the 70%, save S70 (pre-decay). Arm A continues at constant LR over the 30% with the decay inside it (e.g. the last 10-20% of total steps). Arm B starts RL from S70. Optionally also decay S70 briefly (S70-dec) as the "SFT-70 only" baseline. transformers 5.16.1 has `lr_scheduler_type: warmup_stable_decay` (`num_decay_steps`, `min_lr_ratio`) on the box. | WSD ≈ cosine and reusable checkpoints [verified: https://arxiv.org/abs/2405.18392]; re-warming pathology and infinite schedules [verified: https://arxiv.org/abs/2403.08763] |
| **Which checkpoint B starts from** | S70-stable (high LR, unannealed) has more entropy and is more RL-ready. S70-dec is "the SFT model." M28 started from a near-peak-LR cosine checkpoint (step 100 of ~552). | Main: B from S70-stable, the same branch point as A, so that the training after the branch is the only difference. Secondary, if time allows: B from S70-dec. **[Peter]** | inferred; M28 |
| **Compute mismatch** | SFT on ~600 rows ≈ 1 GPU-h. GRPO on ~400 prompts × 8 × 2 epochs ≈ 35-40 GPU-h. | Report data-matched as primary and GPU-hours beside it. Compute-matched SFT (more epochs on 30%) mostly overfits (M16; Quagmires), so it is not a useful control. Use RFT (next row). Chu et al. plot SFT and RL against GFLOPs from a shared init checkpoint. | [verified: https://arxiv.org/abs/2501.17161 Fig. 5] |
| **Information mismatch: RL uses prompts + answer key, SFT uses gold targets** | A gets gold maps, reasoning and verdict for 30%. B gets only the outcome reward, so maps cannot improve in B. | **Arm C = RFT/Self-SFT:** the k = 8 pass-rate sweep at S70 already samples every 30% prompt. Train SFT (from S70, WSD decay) on S70's own outcome-correct samples. This has B's information (prompts + reward), SFT's algorithm and about B's data. It separates "RL algorithm / negative signal" from "on-policy data." | Retaining by Doing uses exactly this Self-SFT baseline [verified: https://arxiv.org/abs/2510.18874] |
| **Filtered vs unfiltered data** | B trains on the prompts that pass the filter (pass rate < 7/8); A trains on all 30% rows. | Keep A on all 30% (the realistic alternative). Report B's prompt count. Optionally evaluate per relationship weighted by what B kept. | inferred |
| **Ordering and recency** | A and B both put the 30% families last, which matches them to each other but not to a shuffled 100% SFT. Recency can tilt toward whatever relationships dominate the 30%. | Add **A′ = SFT-100 shuffled, WSD** (gen2's natural baseline). A vs A′ measures the order effect, which should be about 0 if the split is stratified. Eval is on val families, disjoint from both parts. | Ibrahim et al. on replay and forgetting under data shifts |
| **Sampling-temperature asymmetry** | RL lowers entropy, so it looks better at T = 1.0 even when the greedy answer is unchanged | Report T = 1.0 pass@1 (k = 4), maj@4 and greedy, per relationship | Yue et al. via [L22§2] |
| **Variance** | One RL run is one draw. The 30-X1 subset is ±8-10 points (M28). | Full val (all val X1s), **family-clustered paired bootstrap** across arms on identical cells. 2 seeds for A (cheap) and, if possible, 2 for B. Fix all decisions before touching test. | inferred; Su et al. list single runs as their main limitation |
| **Reward hacking / decoupling inside B** | Reward rises while the reasoning drifts (R101) | Gate on via_consistent; log the relation confusion matrix | [L22§4], R101 |
| **Selection on val** | Choosing B's best step on val while A has no comparable choice | Same budget for both: A picks among its checkpoints, B among its RL evals; or fix the step count in advance | inferred |

**Cleanest design for 3 weeks (recommended).**

| Arm | What | Purpose |
|---|---|---|
| S70 | WSD, 1 epoch over the 70% families (~1,613 rows), save every 50 steps, keep the pre-decay checkpoint | Shared branch point |
| S70-dec | S70 + the decay over the last ~10-20% of its own steps, no new data | "SFT on 70% only" floor |
| **A** | S70 → constant LR over the 30% families (~600 rows) → decay. Same total schedule as one WSD run over 100% in 70→30 order. 2-3 seeds (vary the data order within each part). | Pure SFT, data-matched |
| A′ | WSD over 100%, shuffled | Order and recency control; the gen2 default |
| **B** | S70 → pass-rate filter (k = 8, T 1.0) on the 30% part (+ revised) → GRPO (`outcome`, the RL-recipe settings), 1-2 epochs, eval every ~20 steps | SFT + RL |
| C | S70 → SFT on S70's own outcome-correct samples on the 30% prompts (from the filter sweep), with decay | Information-matched control (RFT) |
| D (optional) | S70 → GRPO on a 70%-family subset of the same size, same steps | Overlap control: replicates 2604.13515 at family level in our domain |

- **Primary metrics.** Full-val outcome accuracy per relationship (exact numbers per model × scaffold), A vs B, paired
  by cell.
- **Secondary metrics.**
  - the extension arms (xd_neighbor, xd_noflip, flip_neighbor), which neither part trains;
  - revised;
  - maj@k and greedy;
  - via_consistent;
  - the M29 side-effect suite with δ-NLI and the rigid-rule audit (R103).
- **Pre-register the expected pattern** (inferred from M28 and Quagmires): A ≥ B on trained relations; B ≥ A on the
  unrelated and no-case arms, possibly on the extension arms, and on side effects. Otherwise any mixed result will
  read as noise.

## 5. Compute estimate (one L40S; inferred from M21/M22 timings and [RECIPE§3.7])

| Item | GPU-h |
|---|---|
| S70 + S70-dec | ~3.5 |
| A × 3 seeds (~1.5 h continuation each) + A′ × 2 (~4 h each) | ~12.5 |
| RL-readiness sweep on 3-4 S70 checkpoints (30-X1 subset, ~2.3 h each) | ~9 |
| Pass-rate filter, 30% part + revised (~655 prompts, k = 8) | ~12 |
| B: ~400 filtered prompts × 2 epochs (~24 prompts/h) | ~35 |
| B second seed | ~35 |
| C (RFT, SFT on ≤ 5k own samples) | ~2-4 |
| D (overlap control, matched steps) | ~17-35 |
| Full-val evals: about 8 models × ~6.5 h (~565 prompts × k 4; extrapolated from M21 part B's 4.7 h for 2 checkpoints × ~207 prompts) | ~52 |
| Mid-RL subset evals (every ~20 steps) | ~15 |
| Side-effect suite (M29) per final model | not measured here; add |
| **Total** | **~195-215 GPU-h**, about 9 days of wall time on one L40S, leaving slack inside 3 weeks |

**Levers if time runs short:**
- drop D and the second B seed (saves ~70 h);
- β = 0 (saves 15-20% of RL backward time) [RECIPE§3.7];
- a 4×L40S box for parallel seeds.

## 6. Decisions for Peter

1. **Schedule:** WSD for gen2 SFT, so that the 70% checkpoint is a clean branch point. Recommended.
2. **B's start:** S70-stable (recommended) or S70-dec.
3. **Arms:** A, A′, B, C as the core; D optional. Seeds: A × 3, B × 1-2.
4. **Split:** keep 70/30 by family. Add stratification by relationship and domain, and a check that served cases do
   not cross parts.
5. **Primary metric** and expected pattern, written down before the runs.

## Sources

Read in the primary text today (arXiv PDF text via pdftotext, or the page):
- Qwen3 Technical Report: https://arxiv.org/abs/2505.09388
- DeepSeek-R1 (v2, Jan 2026): https://arxiv.org/abs/2501.12948
- Phi-4-reasoning: https://arxiv.org/abs/2504.21318
- Tülu 3: https://arxiv.org/abs/2411.15124
- OLMo 2: https://arxiv.org/abs/2501.00656
- Olmo 3: https://arxiv.org/abs/2512.13961
- Llama-Nemotron: https://arxiv.org/abs/2505.00949
- AceReason-Nemotron 1.1: https://arxiv.org/abs/2506.13284
- Skywork-OR1: https://arxiv.org/abs/2505.22312
- SmolLM3 blog: https://huggingface.co/blog/smollm3
- Su et al., SFT-GRPO data overlap: https://arxiv.org/abs/2604.13515
- Kang et al., Quagmires in SFT-RL post-training: https://arxiv.org/abs/2510.01624
- Huan et al., Does math reasoning improve general capabilities?: https://arxiv.org/abs/2507.00432
- Chen et al., Retaining by Doing (ICML 2026): https://arxiv.org/abs/2510.18874
- Chu et al., SFT Memorizes, RL Generalizes: https://arxiv.org/abs/2501.17161 (only the GFLOPs comparison was checked)

Known from search summaries (abstract or overview level):
- Zhang, Neubig, Yue, On the Interplay of Pre-Training, Mid-Training, and RL (ICML 2026): https://arxiv.org/abs/2512.07783
- Hägele et al., Scaling Laws and Compute-Optimal Training Beyond Fixed Training Durations (NeurIPS 2024): https://arxiv.org/abs/2405.18392
- Ibrahim et al., Simple and Scalable Strategies to Continually Pre-train LLMs: https://arxiv.org/abs/2403.08763
- Retaining by Doing v2's uni-modal caveat: https://arxiv.org/abs/2510.18874v2

Internal:
- note 22;
- `docs/RL-RECIPE-2026-12-03.md`;
- R100, R101, R103;
- M16, M21, M24, M27, M28, M29;
- `results/rl/split-proposal-v1/report.md`;
- `code/training/configs/sft_lora.v4-1epoch.yaml` (cosine);
- `.venv/.../transformers/optimization.py` (`get_wsd_schedule`, transformers 5.16.1).
