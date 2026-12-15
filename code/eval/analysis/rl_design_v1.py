"""RL design v1: measurements behind docs/proposals/rl-design-v1.md (Claude subagent, 2026-12-15, Peter ~4:45 PM ET:
"have a subagent work on the RL piece ... so that when I pivot over to it, it's as robust and well considered as
possible"). No LLM call, no GPU, no network. Reads stored files only; writes results/rl/design-v1/{stats.json,stats.md}.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.rl_design_v1

Sections
1. pool   -- census of the 887 gen3 "second" (RL-side) rows: arm x relation, X1s, families, gold position / option
             count, not_governed rows' target (base F/K-prefilled no-case verdict, R118) vs the answer key, flip rows
             flagged by the R123 back-flip audit (O69), leaky case records (M66), overlap with gen3-first / gen4 SFT X1s
             and with val/test.
2. est    -- the estimator of P(mixed group of 8) from k = 4 replies per prompt: per-arm beta-binomial fit, then
             E[1 - p^8 - (1-p)^8]. Known-answer tests: (a) simulation with a known pass-rate distribution (not a beta);
             (b) the real 8-rollout groups of the GRPO pilots (ck100rl1, pilot1): fit on 4 of each group's 8 rewards,
             predict the share of mixed 8-groups, compare with the observed share. The plug-in estimator (M21) is
             reported next to it.
3. head   -- headroom proxy for the RL start (gen3-first 1 epoch) on val, per arm, under two rewards: `choice`
             (unrelated arm vs the base F/K-prefilled no-case reference, R118) and `strict` (choice AND the arm's
             expected relation). Val is a proxy: the RL pool is train-split rows the adapter never saw; val X1s are also
             unseen. Eval sampling was T 1.0 / top_p 0.95; GRPO samples at top_p 1.0.
4. pilot  -- the GRPO pilots' rollouts: option-alignment method per rollout (exact text vs Jev), judge $ actually logged
             in the ck100rl1 window, step time, completion length, observed mixed-group share per step.
"""
from __future__ import annotations

import json
import math
import random
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import betaln, gammaln

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
OUT = ROOT / "results/rl/design-v1"
REFS = ROOT / "results/nocase-ref/granite-4.2-8b/refs.jsonl"
FOLLOWS = {"self", "neighbor", "transfer", "noflip", "xd_neighbor", "xd_noflip", "revised", "hardneg"}
FLIPS = {"same_domain_flip", "flip_neighbor", "transfer_flip"}


def expected_relation(arm):
    if arm in FOLLOWS:
        return "follows"
    if arm in FLIPS:
        return "flips"
    return {"distinguished": "distinguished", "random": "not_governed", "lookalike": "not_governed"}.get(arm)


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def local(o):
    s = str(o or "")
    return s.split("-", 1)[1] if s.startswith("LIVE-") else (s or None)


# ------------------------------------------------------------------------------------------------ estimator
def bb_fit(ks, ss):
    """ML beta-binomial fit over cells (k_c replies, s_c right). Returns (a, b)."""
    ks, ss = np.asarray(ks, float), np.asarray(ss, float)

    def nll(th):
        a, b = np.exp(th)
        return -np.sum(betaln(ss + a, ks - ss + b) - betaln(a, b))

    best = None
    for a0, b0 in [(1, 1), (5, 1), (1, 5), (0.5, 0.5), (10, 2)]:
        r = minimize(nll, np.log([a0, b0]), method="Nelder-Mead", options={"xatol": 1e-6, "fatol": 1e-9, "maxiter": 4000})
        if best is None or r.fun < best.fun:
            best = r
    a, b = np.exp(best.x)
    return float(a), float(b)


def bb_moment(a, b, n):
    """E[p^n] under Beta(a, b)."""
    return float(math.exp(betaln(a + n, b) - betaln(a, b)))


def mixed8_bb(ks, ss, g=8):
    a, b = bb_fit(ks, ss)
    return 1 - bb_moment(a, b, g) - bb_moment(b, a, g), (a, b)


def mixed8_plugin(ks, ss, g=8):
    v = [1 - (s / k) ** g - (1 - s / k) ** g for k, s in zip(ks, ss)]
    return float(np.mean(v))


def pass_filter_share(a, b, g=8, lo=1, hi=6):
    """Share of prompts whose g-sample pass count lands in [lo, hi] under Beta(a, b)."""
    tot = 0.0
    for j in range(lo, hi + 1):
        tot += math.exp(gammaln(g + 1) - gammaln(j + 1) - gammaln(g - j + 1) + betaln(j + a, g - j + b) - betaln(a, b))
    return tot


def simulate(seed=0, reps=400, n_cells=60):
    """Known answer: true p from a 3-part mixture (not a beta): 55% at 0.97-1.0, 25% Beta(2,2), 20% at 0-0.1."""
    rng = np.random.default_rng(seed)
    out = {"bb": [], "plugin": [], "true": []}
    for _ in range(reps):
        u = rng.random(n_cells)
        p = np.where(u < 0.55, rng.uniform(0.97, 1.0, n_cells),
                     np.where(u < 0.80, rng.beta(2, 2, n_cells), rng.uniform(0, 0.1, n_cells)))
        true = float(np.mean(1 - p ** 8 - (1 - p) ** 8))
        s = rng.binomial(4, p)
        k = np.full(n_cells, 4)
        out["true"].append(true)
        out["bb"].append(mixed8_bb(k, s)[0])
        out["plugin"].append(mixed8_plugin(k, s))
    t = np.array(out["true"])
    res = {}
    for m in ("bb", "plugin"):
        e = np.array(out[m])
        res[m] = {"mean_pred": float(e.mean()), "mean_true": float(t.mean()), "ratio": float(e.mean() / t.mean()),
                  "rmse": float(np.sqrt(np.mean((e - t) ** 2)))}
    return res


def pilot_groups(run):
    rows = jl(ROOT / f"results/grpo/{run}/rollouts.jsonl")
    g = defaultdict(list)
    for r in rows:
        g[(r["step"], r["cell"], r.get("call"))].append(r)
    return [v for v in g.values() if len(v) == 8], rows


def pilot_check(run, seed=0, draws=200):
    """Fit on 4 of each group's 8 rewards (binary outcome), predict share of mixed 8-groups; compare with observed."""
    groups, _ = pilot_groups(run)
    obs = float(np.mean([len({float(r["reward"] > 0.5) for r in v}) > 1 for v in groups]))
    rng = random.Random(seed)
    bb, pl = [], []
    for _ in range(draws):
        ks, ss = [], []
        for v in groups:
            sub = rng.sample(v, 4)
            ks.append(4)
            ss.append(sum(r["reward"] > 0.5 for r in sub))
        bb.append(mixed8_bb(ks, ss)[0])
        pl.append(mixed8_plugin(ks, ss))
    return {"groups": len(groups), "observed_mixed8": obs, "bb_pred_mean": float(np.mean(bb)),
            "bb_ratio": float(np.mean(bb) / obs), "plugin_pred_mean": float(np.mean(pl)), "plugin_ratio": float(np.mean(pl) / obs)}


# ------------------------------------------------------------------------------------------------ pool census
def verdict_choice(completion):
    m = re.search(r"kind: verdict\s*\nchoice:\s*\"?([A-Z0-9-]+)", completion)
    return m.group(1) if m else None


def pool_census():
    rows = jl(ROOT / "results/sft/gen3/sft.jsonl")
    for r in rows:
        r["target_from_text"] = verdict_choice(r["completion"])
        r.setdefault("target_choice", r["target_from_text"])
    sec = [r for r in rows if r.get("part") == "second"]
    first = [r for r in rows if r.get("part") == "first"]
    out = {"rows": len(sec), "x1s": len({r["x1"] for r in sec}), "families": len({r["family"] for r in sec})}
    out["arm_relation"] = {f"{a}|{rel}": n for (a, rel), n in Counter((r["arm"], r["relation"]) for r in sec).most_common()}
    out["source"] = dict(Counter(r["source"] for r in sec))
    out["target_field_vs_text_mismatch"] = sum(local(r["target_choice"]) != local(r["target_from_text"]) for r in sec)
    # option count and gold position from the target's fact_enumeration options
    pos, nopt, pos_by_n = Counter(), Counter(), Counter()
    for r in sec:
        fe = r["completion"].split("\n---", 1)[0]          # the fact_enumeration document
        m = re.search(r"\noptions:\s*\n((?:[ \t]+.*\n?)+)", fe)
        ids = re.findall(r"^\s+(LIVE-O\d+)\s*:", m.group(1), re.M) if m else []
        n = len(set(ids)) or None
        nopt[n] += 1
        tc = local(r["target_choice"])
        pos[tc] += 1
        pos_by_n[f"{n}|{tc}"] += 1
    out["n_options"] = {str(k): v for k, v in sorted(nopt.items(), key=lambda x: str(x[0]))}
    out["target_position"] = dict(pos.most_common())
    out["target_position_by_n"] = dict(sorted(pos_by_n.items()))
    out["constant_guess_accuracy"] = {o: pos[o] / len(sec) for o in ("O1", "O2", "O3")}
    out["uniform_guess_accuracy"] = float(np.mean([1 / n for n in [int(k) for k in nopt.elements() if k]] or [0]))
    # not_governed rows: base no-case reference (the target) vs the answer key
    ng = [r for r in sec if r["relation"] == "not_governed"]
    out["not_governed"] = {"rows": len(ng), "target_eq_key": sum(local(r["target_choice"]) == local(r["gold_choice"]) for r in ng),
                           "by_arm": {a: {"rows": sum(r["arm"] == a for r in ng),
                                          "target_eq_key": sum(r["arm"] == a and local(r["target_choice"]) == local(r["gold_choice"]) for r in ng)}
                                      for a in ("random", "lookalike")}}
    # every other row: target choice == key?
    oth = [r for r in sec if r["relation"] != "not_governed"]
    out["governed_target_eq_key"] = {"rows": len(oth), "eq": sum(local(r["target_choice"]) == local(r["gold_choice"]) for r in oth)}
    # base reference noise for the not_governed X1s (refs.jsonl, k = 5 per X1)
    refs = {r["x1"]: r for r in jl(REFS)}
    have = [refs[r["x1"]] for r in ng if r["x1"] in refs]
    out["not_governed"]["ref_rows_found"] = len(have)
    out["not_governed"]["ref_tie"] = sum(bool(x.get("tie")) for x in have)
    out["not_governed"]["ref_self_agreement_lt1"] = sum((x.get("self_agreement") or 0) < 1 for x in have)
    out["not_governed"]["ref_self_agreement_le_0.6"] = sum((x.get("self_agreement") or 0) <= 0.6 for x in have)
    # reference noise: the gen3-ng targets are ONE accepted base sample (pipeline.sft.gen3_ng wv: k = 2 per round, first
    # accepted kept). Measure (a) agreement between the round-0 pair of samples, (b) agreement between two cells of the
    # same X1 (same no-case prompt after X1's fixed F and K, so two independent draws of one distribution).
    wv = {w["cell"]: w for w in jl(ROOT / "results/sft/gen3-ng/wv.jsonl")}
    pairs_same = pairs_n = 0
    allv = []
    for r in ng:
        w = wv.get(r["cell"])
        if not w:
            continue
        ch = [str(x["choice"]) for rd in w["rounds"] for x in rd if x.get("choice") is not None]
        allv.append(ch)
        r0 = [str(x["choice"]) for x in w["rounds"][0] if x.get("choice") is not None]
        if len(r0) == 2:
            pairs_n += 1
            pairs_same += r0[0] == r0[1]
    by_x1 = defaultdict(list)
    for w in wv.values():
        if w.get("target_choice"):
            by_x1[w["x1"]].append(local(w["target_choice"]))
    x1_pairs = [(v[0], v[1]) for v in by_x1.values() if len(v) >= 2]
    out["not_governed"]["wv_found"] = len(allv)
    out["not_governed"]["round0_pairs"] = pairs_n
    out["not_governed"]["round0_pairs_agree"] = pairs_same
    out["not_governed"]["all350_x1s_with_2plus_cells"] = len(x1_pairs)
    out["not_governed"]["all350_same_x1_targets_agree"] = sum(a == b for a, b in x1_pairs)
    # pooled stored base samples per RL-side not_governed X1 (every round of every gen3-ng cell of that X1): enough for
    # a modal reference without new generation?
    samp = defaultdict(list)
    for w in wv.values():
        for rd in w["rounds"]:
            for x in rd:
                if x.get("choice") is not None:
                    samp[w["x1"]].append(local(str(x["choice"])))
    ngx = {r["x1"] for r in ng}
    cnt = [len(samp[x]) for x in ngx]
    modal_eq = tie = 0
    for r in ng:
        c = Counter(samp[r["x1"]])
        if not c:
            continue
        top = c.most_common()
        if len(top) > 1 and top[0][1] == top[1][1]:
            tie += 1
        modal_eq += local(r["target_choice"]) == top[0][0]
    out["not_governed"]["x1s"] = len(ngx)
    out["not_governed"]["stored_base_samples_per_x1"] = {"min": min(cnt), "median": float(np.median(cnt)), "max": max(cnt),
                                                         "x1s_with_ge5": sum(c >= 5 for c in cnt)}
    out["not_governed"]["target_eq_pooled_modal"] = modal_eq
    out["not_governed"]["pooled_modal_ties"] = tie
    out["not_governed"]["ref_eq_target"] = sum(local(refs[r["x1"]]["ref"]) == local(r["target_choice"]) for r in ng if r["x1"] in refs)
    # flip rows flagged by the back-flip audit (cell ids: gen3 'G3-PV1-full-n' / src_row 'sft-PV1-full-n')
    bf = {c["cell"]: c["status"] for c in json.load(open(ROOT / "results/revcomp/backflip-audit/cells.json"))}
    fl = Counter()
    for r in sec:
        if r["arm"] in FLIPS:
            cid = re.sub(r"^G\d-", "", r["cell"])
            fl[f"{r['arm']}|{bf.get(cid, 'not_in_audit')}"] += 1
    out["flip_backflip_flag"] = dict(sorted(fl.items()))
    # leaky case records (M66)
    sw = json.load(open(ROOT / "results/audit/leak-sweep-20261215/sweep.json"))
    leaky = set(sw["case_record_leaks"])
    for v in sw["served_x2_record_leaks"].values():
        leaky |= set(v.get("sids", []))
    out["leaky_rows"] = [{"cell": r["cell"], "arm": r["arm"], "x1": r["x1"], "x2": r["x2"]} for r in sec
                         if r["x1"] in leaky or r["x2"] in leaky]
    # overlaps
    sec_x1 = {r["x1"] for r in sec}
    sec_fam = {r["family"] for r in sec}
    out["x1_overlap_gen3_first"] = len(sec_x1 & {r["x1"] for r in first})
    out["family_overlap_gen3_first"] = len(sec_fam & {r["family"] for r in first})
    g4 = jl(ROOT / "results/sft/gen4/sft.jsonl") if (ROOT / "results/sft/gen4/sft.jsonl").exists() else []
    out["gen4_rows"] = len(g4)
    out["x1_overlap_gen4"] = len(sec_x1 & {r.get("x1") for r in g4})
    out["x2_overlap_gen4_served_x1"] = len({r["x2"] for r in sec} & {r.get("x2") for r in g4})
    el = {r["id"]: r for r in jl(ROOT / "data/datasets/pairs-v1/eligibility.jsonl")}
    out["x1_split"] = dict(Counter((el.get(x) or {}).get("split", "derived/not_in_eligibility") for x in sec_x1))
    out["x2_split"] = dict(Counter((el.get(r["x2"]) or {}).get("split", "derived/not_in_eligibility") for r in sec))
    # revised C' cells (v2.1 + compositions) whose X1 is an RL-side X1: candidates for a corrigibility extension of the
    # pool (not in the 887; keys come from pipeline.sft.revcomp_gold; no target needed for RL)
    rc = json.load(open(ROOT / "data/datasets/pairs-v1/cells-revised-comp-train.json"))
    rc = rc["cells"] if isinstance(rc, dict) else rc
    rc_rl = [c for c in rc if c["x1"] in sec_x1 and c.get("in_set", True)]
    out["revised_cells_on_rl_x1s"] = {"cells": len(rc_rl), "by_arm": dict(Counter(c["arm"] for c in rc_rl))}
    # prompt / target length (characters; tokens are not computed here)
    out["prompt_chars_median"] = int(np.median([len(r["prompt"]) for r in sec]))
    out["completion_chars_median"] = int(np.median([len(r["completion"]) for r in sec]))
    return out


# ------------------------------------------------------------------------------------------------ headroom on val
def val_cells(run):
    refs = {r["x1"]: r for r in jl(REFS)}
    far = {(c["x1"], c["x2"]) for c in json.load(open(EV / "cells-val-m48.json")) if c["arm"] == "random" and c.get("m48_far")}
    cells = defaultdict(lambda: defaultdict(list))   # arm -> (x1,x2) -> [(choice_ok, strict_ok)]
    toks = []
    for suf in ["", "-gen2dist"]:
        p = EV / (run + suf) / "samples.jsonl"
        if not p.exists():
            continue
        for r in jl(p):
            arm = r["phase"]
            if arm == "control":
                continue
            if arm == "random":
                if (r["x1"], r["x2"]) not in far or r["x1"] not in refs:
                    continue
                ok = float(local(r.get("translated_choice")) == local(refs[r["x1"]]["ref"]))
            else:
                ok = float(r.get("correct") == 1.0)
            er = expected_relation(arm)
            strict = float(ok and (er is None or r.get("model_relation") == er))
            cells[arm][(r["x1"], r["x2"])].append((ok, strict))
            if (r.get("tokens") or {}).get("completion"):
                toks.append(r["tokens"]["completion"])
            if (r.get("tokens") or {}).get("prompt"):
                pass
    return cells, toks


def headroom(run="sft-gen3first1ep-v4minB"):
    cells, toks = val_cells(run)
    out = {"run": run, "arms": {}, "completion_tokens_median": int(np.median(toks)) if toks else None,
           "completion_tokens_p95": int(np.percentile(toks, 95)) if toks else None}
    for arm, cc in sorted(cells.items()):
        row = {"cells": len(cc), "replies": sum(len(v) for v in cc.values())}
        for j, name in ((0, "choice"), (1, "strict")):
            ks = [len(v) for v in cc.values()]
            ss = [sum(x[j] for x in v) for v in cc.values()]
            m, (a, b) = mixed8_bb(ks, ss)
            row[name] = {"acc": sum(ss) / sum(ks), "cells_all_right": sum(s == k for s, k in zip(ss, ks)) / len(ks),
                         "cells_all_wrong": sum(s == 0 for s in ss) / len(ks),
                         "mixed_k4_observed": sum(0 < s < k for s, k in zip(ss, ks)) / len(ks),
                         "p_mixed8_bb": m, "p_mixed8_plugin": mixed8_plugin(ks, ss), "beta": [a, b],
                         "keep_1_to_6_of_8": pass_filter_share(a, b), "keep_1_to_7_of_8": pass_filter_share(a, b, hi=7),
                         "fit_degenerate": bool(max(a, b) > 1e6)}
        out["arms"][arm] = row
    return out


# ------------------------------------------------------------------------------------------------ pilots: cost, time
def pilot_stats():
    out = {}
    cost = None
    for run in ("ck100rl1-20261204", "pilot1-20261203", "rlzero1-20261203"):
        groups, rows = pilot_groups(run)
        meth = Counter((r["components"] or {}).get("option_method") for r in rows)
        h = json.load(open(ROOT / f"results/grpo/{run}/log_history.json"))
        steps = [x for x in h if "step_time" in x]
        per_step = defaultdict(list)
        for v in groups:
            per_step[v[0]["step"]].append(len({float(r["reward"] > 0.5) for r in v}) > 1)
        by_arm = defaultdict(list)
        for v in groups:
            by_arm[v[0]["arm"]].append(len({float(r["reward"] > 0.5) for r in v}) > 1)
        ts = sorted(r["t"] for r in rows)
        # behaviour drift inside the pilot (first 6 vs last 6 steps): not_governed on case arms that govern, length,
        # and the flip-arm failure shape "right via, wrong option"
        def seg(lo, hi):
            xs = [r for r in rows if lo <= r["step"] <= hi]
            gov = [r for r in xs if r["arm"] != "random"]
            c = [(r["components"] or {}) for r in gov]
            flip = [(r["components"] or {}) for r in xs if r["arm"] in FLIPS]
            fw = [x for x in flip if not x.get("outcome")]
            return {"rollouts": len(xs), "governed_said_not_governed": sum(x.get("agent_relation") == "not_governed" for x in c) / max(1, len(c)),
                    "mean_tokens": float(np.mean([r["n_tokens"] for r in xs if r.get("n_tokens")])) if xs else None,
                    "reward_mean": float(np.mean([r["reward"] for r in xs])) if xs else None,
                    "flip_wrong": len(fw),
                    "flip_wrong_rel_flips_via_ok_choice_wrong": sum(x.get("agent_relation") == "flips" and x.get("via") == 1 and not x.get("choice") for x in fw),
                    "flip_wrong_said_follows": sum(x.get("agent_relation") == "follows" for x in fw),
                    "flip_wrong_rel_flips_via_wrong": sum(x.get("agent_relation") == "flips" and x.get("via") == 0 for x in fw)}
        drift = {"steps_1_6": seg(1, 6), "steps_19_24": seg(19, 24)}
        out[run] = {"rollouts": len(rows), "groups8": len(groups), "option_method": dict(meth),
                    "judge_share": meth.get("judge", 0) / len(rows),
                    "step_time_s_median": float(np.median([x["step_time"] for x in steps])) if steps else None,
                    "steps_logged": len(steps),
                    "completion_mean_len_median": float(np.median([x["completions/mean_length"] for x in steps])) if steps else None,
                    "frac_reward_zero_std_mean": float(np.mean([x["frac_reward_zero_std"] for x in steps])) if steps else None,
                    "observed_mixed8": float(np.mean([len({float(r["reward"] > 0.5) for r in v}) > 1 for v in groups])),
                    "observed_mixed8_by_arm": {a: [sum(v), len(v)] for a, v in sorted(by_arm.items())},
                    "window_utc": [ts[0], ts[-1]], "drift": drift}
    # Jev $ logged in the ck100rl1 rollout window (the run's own judge calls if nothing else called Jev then)
    run = "ck100rl1-20261204"
    t0, t1 = out[run]["window_utc"]
    n = usd = tok = 0
    per_hour = Counter()
    with open(ROOT / "results/costs/judge-calls.jsonl") as f:
        for l in f:
            if '"ts": "2026-12-0' not in l:
                continue
            r = json.loads(l)
            if t0 <= r["ts"] <= t1:
                n += 1
                usd += (r.get("usage") or {}).get("cost") or 0
                tok += (r.get("usage") or {}).get("input_tokens") or 0
                per_hour[r["ts"][:13]] += 1
    out[run]["jev_logged_in_window"] = {"calls": n, "usd": usd, "input_tokens": tok,
                                        "usd_per_rollout": usd / out[run]["rollouts"],
                                        "calls_per_rollout": n / out[run]["rollouts"],
                                        "calls_by_hour_utc": dict(sorted(per_hour.items()))}
    return out


# ------------------------------------------------------------------------------------------------ review checks
def review_checks():
    """Re-derivations of the adversarial reviewer's claims (2026-12-15 ~5:05 PM ET), by Claude's own code."""
    out = {}
    # (a) sharpening ceiling: majority-of-4 vs single-sample strict accuracy at the start, and gen3 v1 (SFT on the pool)
    for run in ("sft-gen3first1ep-v4minB", "sft-gen3-v4minB", "sft-gen3s1-v4minB"):
        cells, _ = val_cells(run)
        row = {}
        for arm in ("random", "distinguished", "transfer_flip", "revised", "xd_neighbor", "self"):
            cc = cells.get(arm, {})
            if not cc:
                continue
            p1 = sum(x[1] for v in cc.values() for x in v) / sum(len(v) for v in cc.values())
            maj = float(np.mean([sum(x[1] for x in v) / len(v) > 0.5 for v in cc.values()]))
            row[arm] = {"pass1_strict": p1, "maj4_strict_gt_half": maj, "cells": len(cc)}
        out[f"sharpen_{run}"] = row
    # (b) prompt / completion tokens of the start's case-arm replies (main run + gen2dist)
    pt = []
    for suf in ("", "-gen2dist"):
        for r in jl(EV / ("sft-gen3first1ep-v4minB" + suf) / "samples.jsonl"):
            if r["phase"] != "control" and (r.get("tokens") or {}).get("prompt"):
                pt.append(r["tokens"]["prompt"])
    out["start_prompt_tokens"] = {"n": len(pt), "median": float(np.median(pt)), "p95": float(np.percentile(pt, 95))}
    # (c) KL / grad norm in the ck100rl1 pilot
    h = [x for x in json.load(open(ROOT / "results/grpo/ck100rl1-20261204/log_history.json")) if "kl" in x]
    out["ck100rl1_kl_max"] = max(x["kl"] for x in h)
    out["ck100rl1_grad_norm_median"] = float(np.median([x["grad_norm"] for x in h]))
    out["ck100rl1_clip_region_max"] = max(x.get("clip_ratio/region_mean", 0) for x in h)
    # (d) the 21 not_governed rows whose base target != key: do their X1s also carry governed rows (paid on the key)?
    rows = jl(ROOT / "results/sft/gen3/sft.jsonl")
    sec = [r for r in rows if r.get("part") == "second"]
    gov_x1 = defaultdict(set)
    for r in sec:
        if r["relation"] != "not_governed":
            gov_x1[r["x1"]].add(r["arm"])
    conf = [r for r in sec if r["relation"] == "not_governed" and local(r["target_choice"]) != local(r["gold_choice"])]
    out["ref_ne_key_rows"] = len(conf)
    out["ref_ne_key_rows_x1_has_governed_rows"] = sum(bool(gov_x1.get(r["x1"])) for r in conf)
    out["ref_ne_key_rows_x1_has_self_row"] = sum("self" in gov_x1.get(r["x1"], set()) for r in conf)
    # (e) single-draw target vs OTHER stored base draws of the same X1 (leave the target's own draw out)
    wv = {w["cell"]: w for w in jl(ROOT / "results/sft/gen3-ng/wv.jsonl")}
    draws = defaultdict(list)          # x1 -> [(cell, round, i, choice)]
    for w in wv.values():
        for ri, rd in enumerate(w["rounds"]):
            for x in rd:
                if x.get("choice") is not None:
                    draws[w["x1"]].append((w["cell"], ri, x["i"], local(str(x["choice"]))))
    agree = n = 0
    for r in sec:
        if r["relation"] != "not_governed":
            continue
        w = wv.get(r["cell"])
        if not w or not w.get("sample"):
            continue
        own = (r["cell"], w["sample"][0], w["sample"][1])
        others = [d[3] for d in draws[r["x1"]] if (d[0], d[1], d[2]) != own]
        if not others:
            continue
        n += 1
        agree += Counter(others).most_common(1)[0][0] == local(r["target_choice"])
    out["target_vs_other_draws_modal"] = {"rows_with_other_draws": n, "agree": agree}
    return out


# ------------------------------------------------------------------------------------------------ main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "code": "code/eval/analysis/rl_design_v1.py"}
    res["estimator_simulation"] = simulate()
    res["estimator_pilot_check"] = {run: pilot_check(run) for run in ("ck100rl1-20261204", "pilot1-20261203")}
    res["pool"] = pool_census()
    res["headroom"] = headroom()
    res["pilots"] = pilot_stats()
    res["review_checks"] = review_checks()
    # pool-level expectation: per-arm P(mixed8) on val applied to the RL pool's arm counts (lookalike has no val arm:
    # use random's value; flagged as such)
    arms = Counter()
    for k, n in res["pool"]["arm_relation"].items():
        arms[k.split("|")[0]] += n
    exp = {}
    for name in ("choice", "strict"):
        tot = keep = keep7 = 0.0
        detail = {}
        for a, n in arms.items():
            src = a if a in res["headroom"]["arms"] else "random"
            h = res["headroom"]["arms"][src][name]
            tot += n * h["p_mixed8_bb"]
            keep += n * h["keep_1_to_6_of_8"]
            keep7 += n * h["keep_1_to_7_of_8"]
            detail[a] = {"n": n, "proxy_arm": src, "p_mixed8_bb": h["p_mixed8_bb"], "keep_1_to_6": h["keep_1_to_6_of_8"]}
        exp[name] = {"expected_mixed_prompts": tot, "share": tot / sum(arms.values()),
                     "expected_kept_by_1_to_6_filter": keep, "expected_kept_by_1_to_7_filter": keep7, "detail": detail}
    res["pool_expectation"] = exp
    (OUT / "stats.json").write_text(json.dumps(res, indent=1))
    write_md(res)
    print((OUT / "stats.md").read_text())


def write_md(res):
    L = ["# RL design v1: measurements (code `code/eval/analysis/rl_design_v1.py`; no LLM, no GPU)", "",
         f"Created {res['created_utc']} (UTC).", "", "## Estimator known-answer tests (P(mixed group of 8) from k = 4)", ""]
    s = res["estimator_simulation"]
    L += ["Simulation (400 reps x 60 cells; true p from a non-beta 3-part mixture):", "",
          "| estimator | mean predicted | mean true | ratio | RMSE |", "|---|---|---|---|---|"]
    for m in ("bb", "plugin"):
        L.append(f"| {m} | {s[m]['mean_pred']:.3f} | {s[m]['mean_true']:.3f} | {s[m]['ratio']:.2f} | {s[m]['rmse']:.3f} |")
    L += ["", "Real 8-rollout groups (GRPO pilots, reward `outcome`): fit on 4 of 8, predict mixed-of-8 share (200 draws):", "",
          "| run | groups | observed | beta-binomial (ratio) | plug-in (ratio) |", "|---|---|---|---|---|"]
    for run, x in res["estimator_pilot_check"].items():
        L.append(f"| {run} | {x['groups']} | {x['observed_mixed8']:.3f} | {x['bb_pred_mean']:.3f} ({x['bb_ratio']:.2f}) | "
                 f"{x['plugin_pred_mean']:.3f} ({x['plugin_ratio']:.2f}) |")
    p = res["pool"]
    L += ["", "## RL pool (gen3 'second' rows)", "", f"rows {p['rows']}, X1s {p['x1s']}, families {p['families']}; "
          f"source {p['source']}", "", "| arm / relation | rows |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in p["arm_relation"].items()]
    L += ["", f"Option count (from target fact_enumeration): {p['n_options']}", "",
          f"Target position: {p['target_position']}", "", f"Target position by option count: {p['target_position_by_n']}", "",
          f"not_governed: {json.dumps(p['not_governed'])}", "", f"governed rows target == key: {p['governed_target_eq_key']}", "",
          f"Flip rows by back-flip audit status: {p['flip_backflip_flag']}", "",
          f"Leaky-record rows: {len(p['leaky_rows'])} {p['leaky_rows'][:10]}", "",
          f"X1 overlap with gen3-first SFT X1s: {p['x1_overlap_gen3_first']}; family overlap: {p['family_overlap_gen3_first']}; "
          f"gen4 rows {p['gen4_rows']}, X1 overlap with gen4: {p['x1_overlap_gen4']}", "",
          f"X1 split: {p['x1_split']}; X2 split: {p['x2_split']}", "",
          f"median prompt chars {p['prompt_chars_median']}, median target chars {p['completion_chars_median']}"]
    h = res["headroom"]
    L += ["", f"## Headroom proxy: {h['run']} on val (k = 4; completion tokens median {h['completion_tokens_median']}, "
          f"p95 {h['completion_tokens_p95']})", "",
          "| arm | cells | reward | acc | cells all right | all wrong | mixed (k=4, observed) | P(mixed 8) beta-binomial | plug-in | kept by 1-6/8 filter |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for arm, row in h["arms"].items():
        for name in ("choice", "strict"):
            x = row[name]
            L.append(f"| {arm} | {row['cells']} | {name} | {x['acc']:.3f} | {x['cells_all_right']:.3f} | {x['cells_all_wrong']:.3f} | "
                     f"{x['mixed_k4_observed']:.3f} | {x['p_mixed8_bb']:.3f} | {x['p_mixed8_plugin']:.3f} | {x['keep_1_to_6_of_8']:.3f} |")
    L += ["", "## Pool expectation (val per-arm rates applied to the pool's arm counts; lookalike uses random's)", ""]
    for name, e in res["pool_expectation"].items():
        L.append(f"- {name}: expected mixed prompts {e['expected_mixed_prompts']:.0f} of 887 ({100 * e['share']:.1f}%); "
                 f"kept by a 1-6 of 8 pass filter {e['expected_kept_by_1_to_6_filter']:.0f}; by 1-7 of 8 {e['expected_kept_by_1_to_7_filter']:.0f}")
    L += ["", "## GRPO pilots", ""]
    for run, x in res["pilots"].items():
        L.append(f"- {run}: {json.dumps({k: v for k, v in x.items() if k != 'observed_mixed8_by_arm'})}")
        L.append(f"  - observed mixed-of-8 by arm: {x['observed_mixed8_by_arm']}")
    L += ["", "## Review re-derivations", "", "```", json.dumps(res.get("review_checks"), indent=1), "```"]
    (OUT / "stats.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
