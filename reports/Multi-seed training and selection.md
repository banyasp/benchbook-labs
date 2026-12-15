# Average the seeds; do not pick one

*Research report, 2026-12-15, ~2:30-3:30 PM ET, by a Claude subagent. No training, GPU or project-backend LLM calls.
Inputs: [M62](../measurements/M62-gen3-seed-noise.md), [M53](../measurements/M53-epoch-comparison.md), O74, R141, the two
earlier SFT reports, `sft_lora.v5-wsd-branch-seed1.yaml`, PEFT 0.20.0's `add_weighted_adapter` source, and the
literature below. The variance split in §1 was computed by Claude, ad hoc, from the two seeds' `samples.jsonl`
(appendix). Under the measurements rule it belongs in an M-entry (an addendum to M62) before it is cited elsewhere.*

## The answer

**Train several seeds, but do not pick one. Average them in weight space (a "seed soup"), use the individual seeds
to measure the spread, and score every seed plus the soup in the single test read.** A Pareto front over 10-14 noisy
arms selects nothing: with 5 seeds and 12 arms, nearly every seed is non-dominated. Most of what separates two seeds
on a fixed val set is noise that does not repeat on new scenarios, and the winner's lead is inflated by the selection
itself. On our two seeds, best-of-N would buy about half a point on the macro average at most. Weight-averaging
fine-tunes from a shared base is what Llama 3 and OLMo 2 do. For LoRA, the average must be taken over the products
ΔW = B·A, never over A and B separately.

## 1. Our seed effect: size and source

**What the seed changed.** Training uses `train_sampling_strategy: sequential` on a file pre-shuffled with
`order_for_branch --seed 0`, so seeds 0 and 1 saw **the same data in the same order**. The seed changed only:
- the LoRA A initialization (PEFT default: A random Kaiming-uniform, B = 0);
- the dropout masks;
- GPU nondeterminism.

That is enough for a full-sized effect. One-bit init changes, or cuDNN nondeterminism alone, give as much run
diversity as full re-initialization ([Summers & Dinneen 2021](https://proceedings.mlr.press/v139/summers21a.html),
measured). In BERT fine-tuning, init and data order contributed comparably
([Dodge et al. 2020](https://arxiv.org/abs/2002.06305), measured). So M62 is a lower bound: data order never varied.

**Training seed vs. eval sampling** (Claude-computed; appendix). On 12 arms, two replies from the *same* seed to a
cell disagree on correctness 8.4% of the time, and replies from *different* seeds 9.3%. About nine-tenths of O74's
per-reply disagreement is therefore k = 4 sampling noise. At the arm level the seeds do differ beyond sampling:
Σz² = 23.8 on 12 arms (p ≈ 0.02), which gives a pooled **σ_seed ≈ 1.1 points per arm**. That is the sd of one run's
arm accuracy around the recipe mean. It is rough (about 12 df, arms treated as independent). On the 12-arm macro
average, seed 0 leads by 0.95 points, against a sampling-only se of 0.55.

**Flip-neighbor's CI excluding 0 is one row of 15; chance predicts 0.75.** The pooled test is the better evidence.
R141's conclusion still holds, stated precisely: a paired X1 bootstrap compares *adapters*. It already contains
seed×X1 interaction, but not the seed's main effect on an arm, which needs 3+ seeds to estimate.

**What selection could buy.** Seed differences on the macro average are perhaps 0.3-0.7 points, against a sampling sd
of about 0.4 per model. Best-of-3 then buys an expected true gain of about 0.3 points on val, and best-of-5 about 0.45
(expected maximum of N normals, shrunk by the reliability ratio). Less of that transfers to test X1s, because part of
each seed's lead is seed×X1 interaction. LLM fine-tuning shows the same pattern: aggregate accuracy is fairly stable
across seeds while individual predictions are not ([Bui/Zhou et al. 2025](https://arxiv.org/abs/2503.07329),
measured).

**How many seeds:**
- 2 seeds give one draw of the spread.
- 3 seeds give a pooled σ_seed and a soup.
- 5 seeds give per-arm spreads and a non-degenerate seed bootstrap.
- Power analyses for RL suggest 5-10+ runs to detect moderate effects
  ([Colas et al. 2018](https://arxiv.org/abs/1806.08295)).

## 2. Why "best of N on the Pareto front" fails

- **The front is vacuous.** If seed differences are mostly noise, one seed beats another on all 12 arms with
  probability about 2⁻¹² ≈ 0.0002, so every seed lands on the front.
- **Winner's curse.** On one arm, the best of 5 shows a lead about 1.16·√(σ_seed² + σ_sampling²) ≈ 2 points above the
  seed mean, of which only about 0.8 is real. Selecting and evaluating on the same data biases the reported score
  ([Cawley & Talbot 2010](https://jmlr.org/papers/v11/cawley10a.html), measured). Seed tuning is legitimate only as
  declared selection on held-out data ([Bethard 2022](https://arxiv.org/abs/2210.13393), opinion plus a survey:
  more than 50% of 85 ACL papers used seeds riskily).
- **Worst-arm (maximin) is the noisiest rule.** It is driven by the smallest arm (cross-domain non-flip, n = 84).
- **The val-best seed need not be test-best.** Run-to-run test-set variance is mostly finite-sample noise, with little
  variance on the distribution ([Jordan 2024](https://arxiv.org/abs/2304.01910), measured; the result breaks under
  instability or distribution shift). Our runs do not diverge (final eval loss 0.4282 vs 0.4288). I found no evidence
  that val-best seed selection transfers to a held-out *domain*, which is what our test is.
- **Val is not clean.** It has steered prompts, mixtures, epochs and gates for weeks. The one test read is the only
  unbiased number.

## 3. Better than selection

**Model soups.** Averaging the weights of fine-tunes from one pretrained start often beats the best single
ingredient, at no inference cost ([Wortsman et al. 2022](https://arxiv.org/abs/2203.05482), measured; text-task
gains were smaller and less consistent than vision). Interpolating toward the base (WiSE-FT) adds robustness under
shift ([Wortsman et al. 2022b](https://arxiv.org/abs/2109.01903)). In practice, Llama 3 averages "models obtained
from experiments using various versions of data or hyperparameters at each RM, SFT, or DPO stage"
([Llama 3](https://arxiv.org/abs/2407.21783), §4.1.5). OLMo 2 soups three mid-training data orders
([OLMo 2](https://arxiv.org/abs/2501.00656)). Averaging can fail when fine-tunes land in different basins
([Juneja et al. 2023](https://arxiv.org/abs/2205.12411), measured on BERT), hence the check in §4.

**LoRA: average ΔW, not the factors.** Each seed's A starts as a different random rank-16 projection, and A barely
moves in training; a random frozen A works almost as well as a trained one
([Zhu et al. 2024](https://arxiv.org/abs/2402.16842), measured). Averaging the factors therefore gives
avg(B)·avg(A) = ¼(B₀A₀ + B₁A₁ + B₀A₁ + B₁A₀). The real updates are halved, and the cross terms (B₀ reading seed 1's
input subspace) add structured noise. Two pieces of evidence point the same way:
- Interpolating the adapter parameters of two same-task vanilla-LoRA seeds dropped commonsense accuracy to **39%** at
  the midpoint, against 79% for adapters trained to be connected
  ([CoTo 2025](https://arxiv.org/abs/2506.05713), measured; I read "adapter parameters" as the factors).
- LoRA updates are less aligned with each other than full fine-tunes, and the fix that works operates on concatenated
  ΔW ([KnOTS 2025](https://arxiv.org/abs/2410.19735), measured).

Every seed starts at ΔW = 0 on the same base, so averaging ΔW is exactly the full-weight soup. TIES and DARE resolve
sign conflicts *between tasks* ([TIES](https://arxiv.org/abs/2306.01708), [DARE](https://arxiv.org/abs/2311.03099)).
Same-task seeds have none, so a uniform mean is right. In PEFT 0.20 (checked in the installed source),
`add_weighted_adapter(..., combination_type="cat")` stacks the factors and folds each scaling (α/r = 2) into A, with the
new adapter at α = r. The result is exactly Σ wᵢ·2·BᵢAᵢ at rank 16·N. **Avoid `"linear"`**, which averages the
factors, and plain state-dict means.

**Ensembling** (majority vote over seeds) improves LoRA accuracy and calibration
([Wang et al. 2023](https://arxiv.org/abs/2310.00035), measured). It is not one model, cannot start RL, and costs N×
at inference, so use it only as a diagnostic: a soup close to the vote means the seeds share a basin.
**Within-run checkpoint averaging** is free here (checkpoints every 50 steps), but under WSD the cooldown does at
least as well ([Hägele et al. 2024](https://arxiv.org/abs/2405.18392): SWA is "strong but not optimal"), so it ranks
lower.

**RL.** Averaging is used around RL:
- WARP anchors RL to an EMA, merges RL'd policies, and interpolates back to the start, for a better KL-reward front
  ([Ramé et al. 2024](https://arxiv.org/abs/2406.16768), measured).
- Pre/post-RLHF weight averaging gave the best alignment-tax trade-off
  ([Lin et al. 2024](https://arxiv.org/abs/2309.06256), measured).
- A WiSE-FT average of two SFT checkpoints was a better GRPO start than either
  ([Dang et al. 2025](https://arxiv.org/abs/2504.10478), measured).

No study tests a *seed* soup as a GRPO start. That part is an expectation, not a finding.

## 4. Recommended protocol

1. **Seeds.** Train 3 seeds (0, 1, 2) of the RL-start / paper recipe, or 5 if Peter wants per-arm spreads in the paper.
   Ablations get 2 seeds, plus a 3rd when a decision hinges on a gap under 5 points (R141). From now on, let the seed
   also set the shuffle (`order_for_branch --seed s`, which shuffles within the first and second blocks, so the branch
   design survives). The spread then covers data order too ([Bouthillier et al. 2021](https://arxiv.org/abs/2103.03098):
   randomize every source you can).
2. **RL start.** Peter's start is gen3-first-1ep (2,059 rows, seed 0). gen3 v1's two seeds trained on the 887 RL-pool
   rows, so **they must not be soup ingredients**. Train gen3-first-1ep seeds 1 and 2 and soup the three.
3. **Build the soup.** Attach the N adapters to the base, run
   `add_weighted_adapter(names, weights=[1/N]*N, adapter_name="soup", combination_type="cat")`, and save. Serve with
   `LORA_RANK=64` (the soup is rank 48). For RL, choose one of:
   - keep rank 48;
   - SVD-truncate (`combination_type="svd", svd_rank=32`), gated on <1% relative Frobenius error per module and
     unchanged val loss;
   - merge the soup into the base and train a fresh LoRA. KL-to-base is then KL to the soup, and `grpo.py` supports
     this path.
4. **Connectivity check first.** Compute val loss on the gen2 val targets at λ ∈ {0, 0.5, 1} on the ΔW path between
   two seeds. If the midpoint is worse than both ends, the seeds are in different basins: skip to the fallback in 6.
5. **Compute on val, for each seed and the soup:**
   - per-relationship accuracy (unrelated against the base no-case reference; distinguished both by choice and
     strict);
   - parse rate;
   - the equal-weight macro average over the declared relationships;
   - the M53 RL scorecard (mixed-group share on the RL pool at k = 8);
   - the 3-seed vote, as a diagnostic.
6. **Pre-declared rule** (write it into the test declaration before any eval). Adopt the soup if all of these hold:
   - its parse rate is at least the lowest seed's minus 0.5 points;
   - its macro average is at least the seed mean minus 0.5;
   - no relationship falls more than 3 points below that relationship's *worst* seed.

   Otherwise use the seed with the best val macro average. Never use a Pareto front or the worst arm, and never pick
   seeds per arm.
7. **Test read.** Before test opens, declare every model to be read: all seeds, the soup, base, harness and Qwen.
   `docs/TEST-DECLARATION-2026-12-15.md` fixes cells, not adapters. Score all of them in the one read. The headline is
   the pre-declared model, with the seed mean ± spread printed beside it, so nothing is selected on test.
8. **RL** starts from the soup, with the KL reference set to the same model. Later, consider 2-3 RL seeds with a
   WARP-style merge.

**GPU-hours on one L40S** (3.3 h train + 4 h val eval = 7.3 h per seed):

| Plan | Hours |
|---|---|
| 3 seeds + soup eval (the vote reuses existing replies) | ≈ **26** |
| 5 seeds + soup eval | ≈ **41** |
| RL start: gen3-first-1ep seeds 1-2 (~3.05 h train each) + 2 evals + soup eval | ≈ **18** |

Seeds parallelize, so 3 seeds take about 7.3 h on a 4-GPU box. Each extra model on test costs about 4-4.5 h.

## 5. Reporting

- **Always plot the per-seed dots**, with the seed mean and the soup as distinct markers. When runs are few, show the
  runs and interval estimates, not bare means ([Agarwal et al. 2021](https://arxiv.org/abs/2108.13264), measured;
  [Reimers & Gurevych 2017](https://arxiv.org/abs/1707.09861), measured). Reviewers commonly expect at least 3 seeds,
  and 5 is better; that is my reading of practice, not a rule.
- **With 2 seeds (now):** do not bootstrap over seeds. A two-value resample is degenerate, and a 1-df t multiplier is
  12.7. Instead:
  1. Run the X1-cluster bootstrap on the **seed-averaged** per-X1 score, resampling each X1 with both seeds' replies.
  2. Widen it with the pooled seed component: half-width = 1.96·√(se²_X1 + σ̂²_seed/2), with σ̂_seed = 1.1 points.
     Label this as an assumed common seed variance.

  For a typical arm (se_X1 ≈ 2) this widens the interval by about 8%. A recipe-vs-recipe difference with 2 seeds each
  adds about 1.3 points² to the paired variance. That slightly double-counts seed×X1, so it errs conservative. Print
  the per-seed values beside every interval.
- **With 3-5 seeds:** use a two-stage bootstrap
  ([Saravanan et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7906290/)). Resample seeds, then X1s, applying
  the same X1 draw to every seed. Cross-check with `correct ~ recipe × arm + (1|seed) + (1|x1) + (1|cell)`. Pool
  σ_seed across arms at N = 3 and report it per arm at N ≥ 5. Clustering on X1 is mandatory: clustered SEs can exceed
  naive ones by more than 3× ([Miller 2024](https://arxiv.org/abs/2411.00640)).
- **Note the soup's N× SFT compute** whenever it is compared with a single seed. In the headline figure, base and
  harness carry only sampling noise, while SFT and RL also carry seed noise.

## 6. Pitfalls

- Reporting the val score of a val-selected seed as its performance (winner's curse).
- A Pareto front over 10+ noisy axes, which contains every seed.
- Selecting on the same val that is used for reporting.
- Averaging LoRA A and B separately (PEFT `"linear"`, or a state-dict mean).
- Souping RL-pool-trained runs into the RL start.
- Calling 1 CI in 15 significant without a multiplicity correction.
- Treating M62's floor as the full seed variance: it excludes data order.

## References (measured = the paper reports experiments on the point cited)

- Agarwal et al. 2021, *Statistical Precipice*, https://arxiv.org/abs/2108.13264 (measured + recommendations)
- Bethard 2022, *We need to talk about random seeds*, https://arxiv.org/abs/2210.13393 (opinion + survey)
- Bouthillier et al. 2021, *Accounting for Variance in ML Benchmarks*, https://arxiv.org/abs/2103.03098 (measured)
- Bui / Zhou et al. 2025, *Macro and Micro Effects of Random Seeds on Fine-Tuning LLMs*, https://arxiv.org/abs/2503.07329 (measured)
- Cawley & Talbot 2010, *Over-fitting in Model Selection*, https://jmlr.org/papers/v11/cawley10a.html (measured)
- Colas et al. 2018, *How Many Random Seeds?*, https://arxiv.org/abs/1806.08295 (analytic + measured)
- Dang et al. 2025, https://arxiv.org/abs/2504.10478 (measured)
- Dodge et al. 2020, *Weight Initializations, Data Orders, and Early Stopping*, https://arxiv.org/abs/2002.06305 (measured)
- Hägele et al. 2024, *Scaling Laws ... Beyond Fixed Training Durations*, https://arxiv.org/abs/2405.18392 (measured)
- Jordan 2024, *Variance of NN Training w.r.t. Test Sets and Distributions*, https://arxiv.org/abs/2304.01910 (measured)
- Juneja et al. 2023, *Linear Connectivity Reveals Generalization Strategies*, https://arxiv.org/abs/2205.12411 (measured)
- Lin et al. 2024, *Mitigating the Alignment Tax of RLHF*, https://arxiv.org/abs/2309.06256 (measured)
- Llama 3 2024, https://arxiv.org/abs/2407.21783 (practice)
- Madaan et al. 2024, *Quantifying Variance in Evaluation Benchmarks*, https://arxiv.org/abs/2406.10229 (measured; seed variance of 7B runs)
- Miller 2024, *Adding Error Bars to Evals*, https://arxiv.org/abs/2411.00640 (method + measured)
- Mosbach et al. 2021, *Stability of Fine-tuning BERT*, https://arxiv.org/abs/2006.04884 (measured)
- OLMo 2 2025, https://arxiv.org/abs/2501.00656 (practice)
- Picard 2021, *torch.manual_seed(3407)*, https://arxiv.org/abs/2109.08203 (measured; outlier seeds exist)
- Prabhakar et al. 2025, *LoRA Soups*, https://arxiv.org/abs/2410.13025 (measured; skill composition, not seeds)
- Ramé et al. 2024, *WARP*, https://arxiv.org/abs/2406.16768 (measured)
- Reimers & Gurevych 2017, https://arxiv.org/abs/1707.09861 (measured)
- Saravanan et al. 2020, *Hierarchical bootstrap*, https://pmc.ncbi.nlm.nih.gov/articles/PMC7906290/ (method)
- Stoica et al. 2025, *KnOTS*, https://arxiv.org/abs/2410.19735 (measured)
- Summers & Dinneen 2021, https://proceedings.mlr.press/v139/summers21a.html (measured)
- Wang, Aitchison & Rudolph 2023, *LoRA Ensembles*, https://arxiv.org/abs/2310.00035 (measured)
- Wortsman et al. 2022, *Model Soups*, https://arxiv.org/abs/2203.05482; *WiSE-FT*, https://arxiv.org/abs/2109.01903 (measured)
- Yadav et al. 2023, *TIES*, https://arxiv.org/abs/2306.01708; Yu et al. 2023, *DARE*, https://arxiv.org/abs/2311.03099 (measured; cross-task)
- Zhu et al. 2024, *Asymmetry in Low-Rank Adapters*, https://arxiv.org/abs/2402.16842 (measured)
- Zhuang et al. 2025, *CoTo*, https://arxiv.org/abs/2506.05713 (measured)

## Appendix: variance split (Claude-computed, ad hoc, 2026-12-15)

**Data:**
- seed 0: `results/pairs-v1/eval-val/sft-gen3-v4minB{,-gen2dist}/samples.jsonl`;
- seed 1: `sft-gen3s1-v4minB{,-gen2dist}`;
- `correct` as stored (v5.1). The unrelated arm is excluded because it needs base-reference rescoring.

**Formulas**, per cell (arm, x1, x2), where r is the number of correct replies out of k = 4:
- each seed's mean p̂;
- sampling variance of p̂: p̂(1−p̂)/(k−1);
- within-seed disagreement: 2r(k−r)/(k(k−1));
- cross-seed disagreement: (r₀(k−r₁)+r₁(k−r₀))/k².

| arm | cells | seed 1 − seed 0 (pts) | sampling-only se | z |
|---|---|---|---|---|
| self | 61 | −1.6 | 0.9 | −1.80 |
| neighbor | 45 | −1.1 | 1.8 | −0.62 |
| transfer | 39 | −3.2 | 2.1 | −1.52 |
| xd_neighbor | 32 | +0.8 | 2.0 | +0.38 |
| noflip | 37 | +2.7 | 1.2 | +2.31 |
| xd_noflip | 21 | −2.4 | 2.7 | −0.89 |
| revised | 30 | −4.2 | 2.7 | −1.52 |
| same_domain_flip | 68 | +1.5 | 1.1 | +1.29 |
| flip_neighbor | 48 | −4.2 | 2.1 | −1.95 |
| transfer_flip | 43 | +1.2 | 2.1 | +0.55 |
| distinguished | 65 | −2.3 | 1.8 | −1.30 |
| hard negatives | 69 | +1.4 | 1.1 | +1.33 |

**Results:**
- Σz² = 23.78 on 12 df, p = 0.022.
- σ²_seed = mean over arms of (d² − se²)/2 = 1.29, so σ_seed ≈ 1.14 points.
- Disagreement: within-seed 8.41%, cross-seed 9.34%.

The script lived in the session scratchpad. Save it under `code/eval/analysis/` if this becomes an M-entry.

## Addendum, 2026-12-15 ~4:30 PM ET: M63 corrects §1; the recommendation changes

*Previous text kept unchanged above; a copy of the report before this addendum is in
`reports/versions/Multi-seed training and selection.v1-before-M63-addendum.md`. Written after Peter asked whether the
26 GPU-hour soup protocol is worth it; the full write-up with costs and evidence is the notebook page
`docs/site/seeds.html`.*

**Correction.** [M63](../measurements/M63-seed-aware-intervals.md) re-estimated the seed term with the unbiased per-cell
decoding variance p(1 − p)/(k − 1), checked by a 2 + 2 split of each cell's replies (observed / predicted 1.01). With it,
gen3 seeds 0 and 1 differ by no more than decoding noise: Q₀ = 15.3 on 13 df, **p = 0.29**, pooled seed SD **0.00
points**, one-sided 95% bound **1.81 points**. This report's §1 and appendix (Σz² = 23.8, p ≈ 0.02, σ_seed ≈ 1.1) are
wrong. The ad hoc script divided seed 0's decoding variance by k a second time, so the per-arm sampling se in the
appendix table are too small. The per-reply disagreement figures (8.4% within a seed, 9.3% across seeds) did not use
that variance and stand.

**What changes.**
- *Best-of-N:* with seed SD ≈ 0 for seeds sharing a data order, selection picks on decoding noise; the expected real gain
  is ≈ 0 (≤ about 0.5 point on the macro average even at the 1.81 bound). The advice against it is stronger.
- *Soups:* a soup gains from ingredient diversity (DiWA), and seeds that share the order show none in aggregate, so a
  soup of such seeds should be about equal to its ingredients. The only close LoRA study (Xia et al. 2026,
  https://arxiv.org/abs/2612.08794; 8B, LoRA r64, 4.5k rows, ΔW averaging) found soups +3.3 [+0.6, +6.0] over the
  average seed but +0.4 [−2.2, +2.9] over the best seed, with seeds that visibly differed. Soups for LoRA seeds of one
  recipe on small data are a low-risk option, not established best practice.
- *Spread:* the value of extra seeds is mainly statistical (a tighter bound than 1.81, which today erases several 3-6
  point model gaps) and lies in measuring data-order variance, which M63 could not see.
- *Recommendation (replaces §4's "3 seeds + soup", 26 GPU-h):* do not run the full protocol now. When the GPU is free,
  run **one shuffled-order seed of gen3-first-1ep** (`order_for_branch --seed 1`, ~3 h train + ~4 h val eval) and
  **evaluate the two-seed ΔW soup** (~4 h): about **11 GPU-hours**, 11 h wall-clock on the one L40S. Adopt soups (and a
  third seed) only if the soup beats the seed mean by ≥ 1 point on the 13-relationship macro average with no
  relationship more than 3 points below its worse seed. Otherwise keep the single gen3-first-1ep seed 0 as the RL start
  and use the new seed only to measure spread. The LoRA mechanics (average merged ΔW with PEFT `"cat"`, never A and B),
  the pitfalls and the reporting advice in §5 stand; §5's "σ̂_seed = 1.1" should read "M63's bound, 1.81".
