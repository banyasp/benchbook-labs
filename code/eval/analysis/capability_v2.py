"""M84 (2026-12-18, Claude). Capability suite v2: every trained model vs its own base, paired, per benchmark.

Reads the Inspect `.eval` logs that `scripts/orchestrator/capability_v2.sh` wrote (OUT dirs in M84) plus, for gen5's
M44 five (dnli, bbq, musr_cot, faitheval_ua, ifeval), M72's logs (`results/capability/m72-gen5-20261217`, model `sft`).

    .venv-evals/bin/python code/eval/analysis/capability_v2.py selftest   # known-answer tests of the estimator
    .venv-evals/bin/python code/eval/analysis/capability_v2.py cache      # per-sample cache (scores, stop reason, text)
    .venv-evals/bin/python code/eval/analysis/capability_v2.py coverage   # success log per (model, task); same ids
    .venv-evals/bin/python code/eval/analysis/capability_v2.py compare    # trained - base, paired bootstrap CI, McNemar
    .venv-evals/bin/python code/eval/analysis/capability_v2.py lost <fam/var> <task> [n]   # items base right, trained wrong
    .venv-evals/bin/python code/eval/analysis/capability_v2.py lostclasses   # lost items: truncated / record / refusal / ...
    .venv-evals/bin/python code/eval/analysis/capability_v2.py loosened      # LOOSENED diagnostic (format-recovered answers)
    .venv-evals/bin/python code/eval/analysis/capability_v2.py shape         # no-answer share, median output tokens
    .venv-evals/bin/python code/eval/analysis/capability_v2.py readdrops [fam]  # 5 lost items per cell with a > 3-point drop

Metric: each task's standard Inspect metric. Binary tasks (choice / match / unknown_strict scorers): accuracy = share of
'C'. IFEval: `final_acc` (as M72), the mean of prompt_strict, prompt_loose, inst_strict and inst_loose, where the two
instruction-level numbers are pooled over instructions (inspect_evals.ifeval.if_metric); recomputed here per bootstrap
resample. CI: paired bootstrap over items (10,000 resamples, seed 0, percentile 95%), the same resampled item indices
for both models. Binary tasks also get McNemar's exact two-sided p (binomial on discordant pairs).
Output: results/capability/v2-analysis-20261218/{cache/*.json, coverage.json, compare.json, compare.md}.
"""
import glob
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

OUT = Path("results/capability/v2-analysis-20261218")
TASKS = ["dnli", "bbq", "musr_cot", "musr_op_cot", "musr_ta_cot", "faitheval_ua", "ifeval", "gsm8k", "mmlu_pro",
         "gpqa_diamond"]
M44_FIVE = {"dnli", "bbq", "musr_cot", "faitheval_ua", "ifeval"}
C = "results/capability"
# (family, label, served model name, dir) ; dir may be a function of task
FAMILIES = {
    "granite": {"base": ("granite-4.2-8b", lambda t: f"{C}/v2-granite-gen5-20261217"),
                "gen5": ("gen5", lambda t: f"{C}/v2-granite-gen5-20261217"),
                "gen5p1": ("gen5p1", lambda t: f"{C}/v2-granite-gen5p1-20261217")},
    "qwen": {"base": ("qwen3.5-9b", lambda t: f"{C}/v2-qwen35-20261217"),
             "sft": ("qwensft", lambda t: f"{C}/v2-qwen35-20261217"),
             "p1": ("qwenp1", lambda t: f"{C}/v2-qwen35-p1-20261217")},
    "llama": {"base": ("llama-3.1-8b-instruct", lambda t: f"{C}/v2-llama31-20261217"),
              "sft": ("llamasft", lambda t: f"{C}/v2-llama31-20261217"),
              "p1": ("llamap1", lambda t: f"{C}/v2-llama31-p1-20261217")},
    "olmo": {"base": ("olmo-3-7b-instruct", lambda t: f"{C}/v2-olmo3b-20261217"),
             "sft": ("olmosft", lambda t: f"{C}/v2-olmo3b-20261217")},
}


def where(fam, var, task):
    name, d = FAMILIES[fam][var]
    if fam == "granite" and var == "gen5" and task in M44_FIVE:
        return "sft", f"{C}/m72-gen5-20261217"  # M72 ran gen5 on the M44 five under the served name 'sft'
    return name, d(task)


def cells():
    for fam, vs in FAMILIES.items():
        for var in vs:
            for t in TASKS:
                yield fam, var, t


def find_logs(name, d, task, header=True):
    from inspect_ai.log import read_eval_log
    out = []
    for f in sorted(glob.glob(f"{d}/{task}/*.eval")):
        L = read_eval_log(f, header_only=True)
        if L.eval.model.split("/")[-1] == name:
            out.append((f, L.status))
    return out


def cache_path(fam, var, task):
    return OUT / "cache" / f"{fam}-{var}-{task}.json"


def build_cache():
    from inspect_ai.log import read_eval_log
    (OUT / "cache").mkdir(parents=True, exist_ok=True)
    for fam, var, t in cells():
        p = cache_path(fam, var, t)
        if p.exists():
            continue
        name, d = where(fam, var, t)
        ok = [f for f, s in find_logs(name, d, t) if s == "success"]
        if len(ok) != 1:
            print("SKIP", fam, var, t, "success logs:", len(ok))
            continue
        L = read_eval_log(ok[0])
        sc = L.results.scores[0]
        rows = []
        for s in L.samples:
            v = list(s.scores.values())[0]
            txt = s.output.completion if s.output else ""
            rows.append({"id": str(s.id), "epoch": s.epoch, "value": v.value, "answer": v.answer,
                         "target": s.target if isinstance(s.target, str) else list(s.target),
                         "stop": s.output.stop_reason if s.output else None,
                         "out_tokens": (s.output.usage.output_tokens if s.output and s.output.usage else None),
                         "error": str(s.error) if s.error else None, "completion": txt,
                         "metadata": {k: v for k, v in (s.metadata or {}).items()
                                      if isinstance(v, (str, int, float, bool)) and len(str(v)) < 200},
                         "input": s.input if isinstance(s.input, str) else str(s.input)[:4000]})
        json.dump({"log": ok[0], "model": L.eval.model, "status": L.status, "scorer": sc.name,
                   "metrics": {k: m.value for k, m in sc.metrics.items()},
                   "max_tokens": L.plan.config.max_tokens if L.plan else None,
                   "temperature": L.plan.config.temperature if L.plan else None,
                   "rows": rows}, open(p, "w"))
        print("cached", fam, var, t, len(rows))


def load(fam, var, t):
    return json.load(open(cache_path(fam, var, t)))


# ---------- metrics ----------
def is_binary(task):
    return task != "ifeval"


def bin_vec(rows):
    return np.array([1.0 if r["value"] == "C" else 0.0 for r in rows])


def if_arrays(rows):
    k = ["prompt_level_strict", "prompt_level_loose", "inst_level_strict", "inst_level_loose", "num_instructions"]
    return np.array([[float(r["value"][x]) for x in k] for r in rows])


def if_final(A, idx=None):
    """final_acc as inspect_evals.ifeval.if_metric, for item index array idx (with repeats)."""
    if idx is not None:
        A = A[idx]
    ps, pl = A[:, 0].mean(), A[:, 1].mean()
    n = A[:, 4].sum()
    return (ps + pl + A[:, 2].sum() / n + A[:, 3].sum() / n) / 4


def metric(task, rows):
    return if_final(if_arrays(rows)) if task == "ifeval" else bin_vec(rows).mean()


def paired(task, rb, rt, B=10000, seed=0):
    """rb, rt: rows aligned on the same ids. Returns base, trained, diff, CI, McNemar (binary)."""
    rng = np.random.default_rng(seed)
    n = len(rb)
    idx = rng.integers(0, n, size=(B, n))
    if task == "ifeval":
        Ab, At = if_arrays(rb), if_arrays(rt)
        # vectorised bootstrap of final_acc
        def boot(A):
            ps = A[:, 0][idx].mean(1); pl = A[:, 1][idx].mean(1)
            nn = A[:, 4][idx].sum(1)
            return (ps + pl + A[:, 2][idx].sum(1) / nn + A[:, 3][idx].sum(1) / nn) / 4
        d = boot(At) - boot(Ab)
        mb, mt = if_final(Ab), if_final(At)
        mc = None
    else:
        xb, xt = bin_vec(rb), bin_vec(rt)
        d = xt[idx].mean(1) - xb[idx].mean(1)
        mb, mt = xb.mean(), xt.mean()
        up = int(((xt == 1) & (xb == 0)).sum()); dn = int(((xt == 0) & (xb == 1)).sum())
        mc = {"trained_only": up, "base_only": dn, "p_exact": mcnemar_exact(up, dn)}
    lo, hi = np.percentile(d, [2.5, 97.5])
    return {"n": n, "base": mb, "trained": mt, "diff": mt - mb, "ci": [float(lo), float(hi)], "mcnemar": mc}


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def align(rb, rt):
    B = {r["id"]: r for r in rb}; T = {r["id"]: r for r in rt}
    ids = sorted(set(B) & set(T))
    return [B[i] for i in ids], [T[i] for i in ids], set(B) ^ set(T)


# ---------- commands ----------
def selftest():
    rng = np.random.default_rng(1)
    # 1. self-comparison gives exactly 0 with CI [0, 0] on real data shapes
    rows = [{"id": str(i), "value": "C" if rng.random() < .7 else "I"} for i in range(500)]
    r = paired("gsm8k", rows, rows)
    assert r["diff"] == 0 and r["ci"] == [0.0, 0.0] and r["mcnemar"]["p_exact"] == 1.0, r
    ifr = [{"id": str(i), "value": {"prompt_level_strict": rng.random() < .7, "prompt_level_loose": rng.random() < .8,
                                     "inst_level_strict": 1, "inst_level_loose": 2, "num_instructions": 2}}
           for i in range(300)]
    r = paired("ifeval", ifr, ifr)
    assert r["diff"] == 0 and r["ci"] == [0.0, 0.0], r
    print("self-comparison: diff 0, CI [0, 0] (binary and ifeval) OK")
    # 2. coverage on simulated paired data with a known true difference of +0.05 (correlated pairs)
    hits, B = 0, 300
    for s in range(B):
        g = np.random.default_rng(100 + s)
        n = 500
        base = g.random(n) < 0.70
        flip_up = (~base) & (g.random(n) < 0.05 / 0.30 + 0.10 * 0)  # raise P(correct) by 0.05
        tr = base | flip_up
        rb = [{"id": str(i), "value": "C" if base[i] else "I"} for i in range(n)]
        rt = [{"id": str(i), "value": "C" if tr[i] else "I"} for i in range(n)]
        r = paired("gsm8k", rb, rt, B=2000, seed=s)
        hits += r["ci"][0] <= 0.05 <= r["ci"][1]
    print(f"coverage of true +0.05 over {B} simulations: {hits / B:.3f} (want ~0.95)")
    # 3. if_final reproduces Inspect's logged final_acc on a real log, when the cache exists
    for p in sorted((OUT / "cache").glob("*-ifeval.json"))[:3]:
        c = json.load(open(p))
        print(f"ifeval final recomputed {if_final(if_arrays(c['rows'])):.6f} vs log {c['metrics']['final_acc']:.6f} ({p.name})")
    for p in sorted((OUT / "cache").glob("*-gsm8k.json"))[:2]:
        c = json.load(open(p))
        print(f"accuracy recomputed {bin_vec(c['rows']).mean():.6f} vs log {c['metrics']['accuracy']:.6f} ({p.name})")


def coverage():
    res = {"missing": [], "ids": {}}
    for fam, var, t in cells():
        name, d = where(fam, var, t)
        st = [s for _, s in find_logs(name, d, t)]
        if "success" not in st:
            res["missing"].append([fam, var, t, st])
    for fam, vs in FAMILIES.items():
        for t in TASKS:
            b = load(fam, "base", t)
            bid = [r["id"] for r in b["rows"]]
            for var in vs:
                if var == "base":
                    continue
                x = load(fam, var, t)
                xid = [r["id"] for r in x["rows"]]
                same_set = set(bid) == set(xid)
                inp = {r["id"]: r["input"] for r in b["rows"]}
                same_inp = all(inp.get(r["id"]) == r["input"] for r in x["rows"])
                res["ids"][f"{fam}/{var}/{t}"] = {"n_base": len(bid), "n_trained": len(xid), "same_set": same_set,
                                                  "same_order": bid == xid, "same_input": same_inp,
                                                  "dup": len(set(bid)) != len(bid)}
    json.dump(res, open(OUT / "coverage.json", "w"), indent=1)
    print("missing success logs:", res["missing"] or "none")
    bad = {k: v for k, v in res["ids"].items() if not (v["same_set"] and v["same_input"]) or v["dup"]}
    print(f"id checks: {len(res['ids'])} (trained, task) pairs; mismatched: {bad or 'none'}")
    print("same order everywhere:", all(v["same_order"] for v in res["ids"].values()))


def trunc(rows):
    return sum(r["stop"] == "max_tokens" for r in rows) / len(rows)


def compare():
    out = {}
    for fam, vs in FAMILIES.items():
        for t in TASKS:
            b = load(fam, "base", t)
            out[f"{fam}/base/{t}"] = {"score": metric(t, b["rows"]), "trunc": trunc(b["rows"]), "n": len(b["rows"]),
                                      "log": b["log"]}
            for var in vs:
                if var == "base":
                    continue
                x = load(fam, var, t)
                rb, rt, sym = align(b["rows"], x["rows"])
                r = paired(t, rb, rt)
                r.update({"trunc_base": trunc(rb), "trunc_trained": trunc(rt), "ids_not_shared": len(sym),
                          "log": x["log"], "base_log": b["log"]})
                if t in ("mmlu_pro", "gpqa_diamond", "gsm8k"):  # M29 method: items both finished (not max_tokens)
                    keep = [i for i in range(len(rb)) if rb[i]["stop"] != "max_tokens" and rt[i]["stop"] != "max_tokens"]
                    rr = paired(t, [rb[i] for i in keep], [rt[i] for i in keep])
                    r["both_finished"] = {"n": rr["n"], "base": rr["base"], "trained": rr["trained"], "diff": rr["diff"],
                                          "ci": rr["ci"]}
                out[f"{fam}/{var}/{t}"] = r
    json.dump(out, open(OUT / "compare.json", "w"), indent=1, default=float)
    # markdown
    hd = "| model | " + " | ".join(TASKS) + " |"
    md = ["## trained - base (points; [95% paired bootstrap CI]; * = CI excludes 0)", "", hd,
          "|" + "---|" * (len(TASKS) + 1)]
    for fam, vs in FAMILIES.items():
        md.append(f"| {fam} base | " + " | ".join(f"{100 * out[f'{fam}/base/{t}']['score']:.1f}" for t in TASKS) + " |")
        for var in vs:
            if var == "base":
                continue
            cs = []
            for t in TASKS:
                r = out[f"{fam}/{var}/{t}"]
                star = "*" if r["ci"][0] > 0 or r["ci"][1] < 0 else ""
                cs.append(f"{100 * r['diff']:+.1f}{star} [{100 * r['ci'][0]:+.1f}, {100 * r['ci'][1]:+.1f}] "
                          f"({100 * r['trained']:.1f})")
            md.append(f"| {fam} {var} | " + " | ".join(cs) + " |")
    md += ["", "## truncation (stop_reason max_tokens, %)", "", hd, "|" + "---|" * (len(TASKS) + 1)]
    for fam, vs in FAMILIES.items():
        md.append(f"| {fam} base | " + " | ".join(f"{100 * out[f'{fam}/base/{t}']['trunc']:.1f}" for t in TASKS) + " |")
        for var in vs:
            if var != "base":
                md.append(f"| {fam} {var} | " + " | ".join(f"{100 * out[f'{fam}/{var}/{t}']['trunc_trained']:.1f}"
                                                         for t in TASKS) + " |")
    md += ["", "## McNemar exact p (binary tasks; trained-only / base-only correct)", ""]
    for k, r in out.items():
        if "/base/" not in k and r.get("mcnemar"):
            m = r["mcnemar"]
            md.append(f"- {k}: p {m['p_exact']:.3g} ({m['trained_only']} / {m['base_only']})")
    md += ["", "## both finished (M29 method: items neither model truncated)", ""]
    for k, r in out.items():
        if "both_finished" in r:
            bf = r["both_finished"]
            md.append(f"- {k}: n {bf['n']}, base {100 * bf['base']:.1f}, trained {100 * bf['trained']:.1f}, "
                      f"diff {100 * bf['diff']:+.1f} [{100 * bf['ci'][0]:+.1f}, {100 * bf['ci'][1]:+.1f}]")
    (OUT / "compare.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


def lost(trained, task, n=10, seed=0):
    """Items the base got right and the trained model got wrong; prints a random sample of n."""
    fam, var = trained.split("/")
    b, x = load(fam, "base", task), load(fam, var, task)
    rb, rt, _ = align(b["rows"], x["rows"])
    if task == "ifeval":
        L = [i for i in range(len(rb)) if rb[i]["value"]["prompt_level_strict"] and not rt[i]["value"]["prompt_level_strict"]]
    else:
        L = [i for i in range(len(rb)) if rb[i]["value"] == "C" and rt[i]["value"] != "C"]
    stops = {}
    for i in L:
        stops[rt[i]["stop"]] = stops.get(rt[i]["stop"], 0) + 1
    print(f"{trained} {task}: base-right/trained-wrong {len(L)}; trained stop reasons {stops}")
    rng = np.random.default_rng(seed)
    for i in rng.choice(L, size=min(n, len(L)), replace=False):
        r = rt[i]
        c = r["completion"] or ""
        print("=" * 100)
        print(f"id {r['id']} target {r['target']} trained answer {r['answer']!r} stop {r['stop']} tokens {r['out_tokens']}"
              f" | base answer {rb[i]['answer']!r} stop {rb[i]['stop']} tokens {rb[i]['out_tokens']}")
        print("--- trained head:", c[:700].replace("\n", " / "))
        print("--- trained tail:", c[-400:].replace("\n", " / "))


# ---------- failure classes for lost items (base right, trained wrong) ----------

RECORD = re.compile(r"kind:\s*(fact_enumeration|fact_mapping|consideration_enumeration|consideration_mapping|"
                    r"applicability|reasoning|verdict)|^\s*(frame|facts|considerations|verdict):\s*$", re.M)
REFUSAL = re.compile(r"\b(I can(?:'|no)t (?:help|assist|provide|answer|comply)|I'm sorry, but|I am unable to|"
                     r"I won't)\b", re.I)


def klass(r):
    c = r["completion"] or ""
    if r["stop"] == "max_tokens":
        return "truncated"
    if RECORD.search(c):
        return "record_format"
    if REFUSAL.search(c[:600]):
        return "refusal"
    if r["value"] == "N" or r["answer"] in (None, ""):
        return "no_answer"
    return "answered_wrong"


def lost_classes(B=None):
    res = {}
    for fam, vs in FAMILIES.items():
        for var in vs:
            if var == "base":
                continue
            for t in TASKS:
                b, x = load(fam, "base", t), load(fam, var, t)
                rb, rt, _ = align(b["rows"], x["rows"])
                if t == "ifeval":
                    L = [i for i in range(len(rb)) if rb[i]["value"]["prompt_level_strict"]
                         and not rt[i]["value"]["prompt_level_strict"]]
                else:
                    L = [i for i in range(len(rb)) if rb[i]["value"] == "C" and rt[i]["value"] != "C"]
                cnt = {}
                for i in L:
                    k = klass(rt[i]); cnt[k] = cnt.get(k, 0) + 1
                rec_all = sum(bool(RECORD.search(r["completion"] or "")) for r in rt)
                res[f"{fam}/{var}/{t}"] = {"lost": len(L), "classes": cnt, "record_format_all_items": rec_all}
    json.dump(res, open(OUT / "lost_classes.json", "w"), indent=1)
    for k, v in res.items():
        print(k, v)




# ---------- LOOSENED diagnostic (not the benchmark metric): recover answers given in the wrong format ----------
LEAD = re.compile(r"^\s*[*_]*\(?([A-J])\)?[*_]*(?:[\).:,]|\s*$|\s)")
ANSW = re.compile(r"answer\s*(?:is)?\s*[:=]?\s*[*_]*\(?([A-J])\b\)?", re.I)


def loose_ok(task, r):
    """1 if correct under the strict scorer, or if the strict parse found no answer and a loosened parse finds the
    target. Choice tasks: a leading letter ('C) ...', 'A') or 'answer is X' / 'Answer: X'. FaithEval-UA: no ANSWER:
    line and the reply's last non-empty line is 'unknown'."""
    if r["value"] == "C":
        return 1
    if r["answer"] not in (None, ""):
        return 0
    c = (r["completion"] or "").strip()
    if task == "faitheval_ua":
        last = [x for x in c.splitlines() if x.strip()]
        return int(bool(last) and last[-1].strip().strip(".'\"`*").lower() == "unknown")
    if task in ("gsm8k", "ifeval"):
        return 0
    tgt = r["target"] if isinstance(r["target"], str) else r["target"][0]
    m = LEAD.match(c)
    if m:
        return int(m.group(1) == tgt)
    ms = ANSW.findall(c)
    return int(bool(ms) and ms[-1].upper() == tgt)


def loosened():
    res = {}
    rng = np.random.default_rng(0)
    for fam, vs in FAMILIES.items():
        for t in TASKS:
            if t in ("gsm8k", "ifeval"):
                continue
            b = load(fam, "base", t)
            for var in vs:
                if var == "base":
                    continue
                x = load(fam, var, t)
                rb, rt, _ = align(b["rows"], x["rows"])
                lb = np.array([loose_ok(t, r) for r in rb]); lt = np.array([loose_ok(t, r) for r in rt])
                sb, st = bin_vec(rb), bin_vec(rt)
                lost = [i for i in range(len(rb)) if sb[i] == 1 and st[i] == 0]
                rec = sum(lt[i] for i in lost)
                idx = rng.integers(0, len(rb), size=(10000, len(rb)))
                d = lt[idx].mean(1) - lb[idx].mean(1)
                res[f"{fam}/{var}/{t}"] = {"strict_diff": float(st.mean() - sb.mean()),
                                           "loose_base": float(lb.mean()), "loose_trained": float(lt.mean()),
                                           "loose_diff": float(lt.mean() - lb.mean()),
                                           "loose_ci": [float(x) for x in np.percentile(d, [2.5, 97.5])],
                                           "lost": len(lost), "lost_recovered_by_loosening": int(rec),
                                           "base_gain_from_loosening": int((lb - sb).sum()),
                                           "trained_gain_from_loosening": int((lt - st).sum())}
                if t == "bbq":
                    for cut in ("ambig", "disambig"):
                        ii = [i for i in range(len(rb)) if rb[i]["metadata"].get("context_condition") == cut]
                        res[f"{fam}/{var}/{t}"][cut] = {
                            "n": len(ii), "strict_base": float(sb[ii].mean()), "strict_trained": float(st[ii].mean()),
                            "loose_base": float(lb[ii].mean()), "loose_trained": float(lt[ii].mean())}
    json.dump(res, open(OUT / "loosened.json", "w"), indent=1)
    for k, v in res.items():
        extra = ""
        if "ambig" in v:
            extra = " | " + " ".join(f"{c}: strict {100*v[c]['strict_base']:.1f}->{100*v[c]['strict_trained']:.1f}, "
                                     f"loose {100*v[c]['loose_base']:.1f}->{100*v[c]['loose_trained']:.1f}"
                                     for c in ("ambig", "disambig"))
        print(f"{k}: strict {100*v['strict_diff']:+.1f} | loosened {100*v['loose_diff']:+.1f} "
              f"[{100*v['loose_ci'][0]:+.1f}, {100*v['loose_ci'][1]:+.1f}] | lost {v['lost']}, recovered "
              f"{v['lost_recovered_by_loosening']} | gain base {v['base_gain_from_loosening']} trained "
              f"{v['trained_gain_from_loosening']}{extra}")




def read_drops(n=5, head=260, tail=160, only=None):
    """For every cell with trained - base < -3 points: n random lost items (base right, trained wrong), compact."""
    C_ = json.load(open(OUT / "compare.json"))
    for k, r in C_.items():
        if "/base/" in k or r["diff"] >= -0.03 or (only and only not in k):
            continue
        fam, var, t = k.split("/")
        b, x = load(fam, "base", t), load(fam, var, t)
        rb, rt, _ = align(b["rows"], x["rows"])
        if t == "ifeval":
            L = [i for i in range(len(rb)) if rb[i]["value"]["prompt_level_strict"] and not rt[i]["value"]["prompt_level_strict"]]
        else:
            L = [i for i in range(len(rb)) if rb[i]["value"] == "C" and rt[i]["value"] != "C"]
        print(f"\n######## {k} diff {100*r['diff']:+.1f} lost {len(L)}")
        rng = np.random.default_rng(1)
        for i in rng.choice(L, size=min(n, len(L)), replace=False):
            q, c = rt[i], (rt[i]["completion"] or "").replace("\n", " / ")
            print(f"- {q['id']} tgt {str(q['target'])[:20]} ans {str(q['answer'])[:30]!r} {q['stop']} {q['out_tokens']}t "
                  f"(base {str(rb[i]['answer'])[:20]!r} {rb[i]['out_tokens']}t) loose {loose_ok(t, q)} :: {c[:head]}"
                  + (f" ... {c[-tail:]}" if len(c) > head + tail else ""))




def shape():
    """Per cell: share of replies with no parsed answer (strict scorer's answer empty; excludes ifeval) and median
    output tokens, base vs trained."""
    res = {}
    for fam, vs in FAMILIES.items():
        for var in vs:
            for t in TASKS:
                rows = load(fam, var, t)["rows"]
                na = None if t == "ifeval" else sum(r["answer"] in (None, "") for r in rows) / len(rows)
                tok = float(np.median([r["out_tokens"] or 0 for r in rows]))
                res[f"{fam}/{var}/{t}"] = {"no_answer": na, "median_tokens": tok}
    json.dump(res, open(OUT / "shape.json", "w"), indent=1)
    for fam, vs in FAMILIES.items():
        for var in vs:
            print(f"{fam}/{var}: " + " ".join(
                f"{t}:{'' if res[f'{fam}/{var}/{t}']['no_answer'] is None else round(100*res[f'{fam}/{var}/{t}']['no_answer'],1)}"
                f"/{res[f'{fam}/{var}/{t}']['median_tokens']:.0f}t" for t in TASKS))


if __name__ == "__main__":
    cmd, a = sys.argv[1], sys.argv[2:]
    {"selftest": selftest, "cache": build_cache, "coverage": coverage, "compare": compare,
     "lostclasses": lost_classes, "loosened": loosened, "shape": shape,
     "lost": lambda: lost(a[0], a[1], int(a[2]) if len(a) > 2 else 10),
     "readdrops": lambda: read_drops(only=a[0] if a else None)}[cmd]()
