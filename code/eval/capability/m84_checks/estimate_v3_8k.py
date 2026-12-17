# v3 (main ~12:45 PM ET): long tasks at 8,192 tokens. Copy of estimate_v2_16k.py with L = 8192.
# GPU-time bracket per job from measured Inspect log tokens and throughputs (numbers copied from tput.py output,
# 2026-12-17 12:2x PM ET, over results/capability/{m29,m32,m44,m72}). Lower bound: saturated throughput (>=96 concurrent
# requests: M44 4x32, M32 7x24, M29 6x24). Upper: single-model throughput (M72, 1x32) = saturated x f1, f1 per task
# (M72/M44), median of the five for the new tasks. Tokens per model = Granite's (other families unknown).
import statistics
tok = dict(dnli=602744, bbq=54289, musr_cot=136848, faitheval_ua=33200, ifeval=278933,          # M72 gen5
           musr_op_cot=779286/7, musr_ta_cot=1432177/7,                              # M32 mean
           gsm8k=1667535/6, mmlu_pro=11137174/6, gpqa_diamond=3991273/7)                        # M29 mean
Rsat = dict(dnli=1718, bbq=937, musr_cot=960, faitheval_ua=704, ifeval=1745,                   # M44
            musr_op_cot=981, musr_ta_cot=1201, gsm8k=1453, mmlu_pro=1074, gpqa_diamond=626)    # M32 / M29
R1 = dict(dnli=802, bbq=654, musr_cot=598, faitheval_ua=299, ifeval=768)                       # M72
f1 = {t: R1[t] / Rsat[t] for t in R1}; fmed = statistics.median(f1.values())
def bracket(tasks, n):
    lo = sum(n * tok[t] / Rsat[t] for t in tasks) / 3600
    hi = sum(n * tok[t] / (Rsat[t] * f1.get(t, fmed)) for t in tasks) / 3600
    return lo, hi
# known-answer check 1: M44 (4 models x 32) observed wall, from M44's own tokens and the saturated rates of OTHER runs
m44 = dict(dnli=(2946418, 28.6, 1742), bbq=(202426, 3.6, 1042), musr_cot=(501983, 8.7, 975),
           faitheval_ua=(176789, 4.2, 849), ifeval=(1144494, 10.9, 1798))   # (tokens, observed min, rate from M32/M29)
p = sum(v[0] / v[2] / 60 for v in m44.values()); o = sum(v[1] for v in m44.values())
print(f"check M44: predicted {p:.1f} min vs observed {o:.1f} min (ratio {o/p:.2f})")
print("f1 per task", {k: round(v, 2) for k, v in f1.items()}, "median", round(fmed, 2))
ALL = list(tok); M44SET = ['dnli', 'bbq', 'musr_cot', 'faitheval_ua', 'ifeval']; NEW = [t for t in ALL if t not in M44SET]
jobs = {'granite base+gen5: new 5 runs x2 models + M44 set x base': (NEW, 2, M44SET, 1),
        'granite gen5p1: all 10 x1': (ALL, 1, [], 0),
        'qwen/llama/olmo base+SFT: all 10 x2': (ALL, 2, [], 0),
        'qwen/llama P1: all 10 x1': (ALL, 1, [], 0)}
for k, (a, na, b, nb) in jobs.items():
    l1, h1 = bracket(a, na); l2, h2 = bracket(b, nb) if b else (0, 0)
    print(f"{k:60s} {l1+l2:.2f} - {h1+h2:.2f} GPU-h (+ ~0.1 h serve start)")
print("per model, all 10:", [round(x, 2) for x in bracket(ALL, 1)], " mmlu_pro+gpqa share of lower:",
      round(sum(tok[t]/Rsat[t] for t in ['mmlu_pro','gpqa_diamond'])/sum(tok[t]/Rsat[t] for t in ALL), 2))

# ---- v2 (main's decision 2026-12-17 ~12:40 PM ET): gsm8k, mmlu_pro, gpqa_diamond at 16,384 tokens ----
# Upper bound on tokens: every reply truncated at 4,096 runs on to the new limit L: tok + p * n * (L - 4096), with p =
# base Granite's truncated share at 4,096 (M29 addendum: MMLU-Pro 30.1%, GPQA 69%, GSM8K <= 4%).
# Known answer: M29 gpqa_diamond_12k, ck100 (the one model that finished): p 0.47 at 4,096 (M29 addendum), 504,792
# tokens at 4,096 (gpqa_diamond log) -> bound at 12,000 = ...; observed 1,111,977 (gpqa_diamond_12k log).
b = 504792 + 0.47 * 198 * (12000 - 4096)
print(f"check 12k bound: bound {b:,.0f} vs observed 1,111,977 (observed/bound {1111977/b:.2f})")
L = 8192; trunc = dict(mmlu_pro=(0.301, 1000), gpqa_diamond=(0.69, 198), gsm8k=(0.04, 500))
for t, (p, n) in trunc.items():
    tok[t] = tok[t] + p * n * (L - 4096)
print("tokens per model at 8k (upper):", {t: round(tok[t]) for t in trunc})
for k, (a, na, b2, nb) in jobs.items():
    l1, h1 = bracket(a, na); l2, h2 = bracket(b2, nb) if b2 else (0, 0)
    print(f"8k {k:56s} {l1+l2:.2f} - {h1+h2:.2f} GPU-h (+ ~0.1 h serve start)")
print("8k per model, all 10:", [round(x, 2) for x in bracket(ALL, 1)])
