"""Central comparison (M64; Claude subagent, 2026-12-15; Peter ~3:25 PM ET: "literally every single candidate model that
we've used as a base model or trained ... the val set for all of the arms evaluated on all of these different candidate
models, and see them all side by side"). Val only. No LLM call, no GPU: reads stored samples.jsonl (allpairs-scoring-v5.1
as stored), each run's config.json (scheduled cells, for refusal shares) and the no-case references.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.central_compare     (also run by docs/site/build_central.py)
    -> results/pairs-v1/eval-val/central/central.{json,md}

Per model x relationship: correct replies / replies, share, cells, X1s, run dirs, cell set, and two 95% intervals from
eval.analysis.seed_var.cluster_ci (M63's method): X1-cluster ratio bootstrap (4,000 draws, seed 0) alone, and with an
added training-seed shift N(0, sigma^2) for every trained model (SFT and RL, one run each = one seed; sigma = the M63 upper
95% bound, 1.81 points, read from seed-ci.json). Base and API models get no seed term.

Scoring:
- every relationship except unrelated: the stored `correct` (X1's answer key; no choice / off-menu = wrong). Base Qwen
  is shown twice: strict (`correct_without_loosened`) and * (with the LOOSENED omitted-list course fallback, M59).
- unrelated (random) arm: only the 60 M48-far cells of cells-val-m48.json (M48 zero-decisive-counterpart rule), pooled
  over the main run and its -randfix / -m48rand re-runs (each cell taken from the first run that has it). Granite family
  scored against base Granite's F/K-prefilled no-case reference, Qwen family against base Qwen's (R118,
  results/nocase-ref/<model>/refs.jsonl), never `correct` (R137). Replies whose X1 has no reference are dropped (counted).
  API models (GPT-6 Luna, Claude Haiku 5.5) have no base model, so no defensible reference: their unrelated bar is the
  share of replies labelled `not_governed` (marked; a different metric). As a diagnostic only, agreement with the model's
  own plain no-case majority choice is in the tooltip/table (R118: the plain mode is never the reference).
- Haiku 5.5: Bedrock's content filter refused 10.9-17% of samples; shares are over ANSWERED replies, and each bar carries
  its refused share = 1 - answered / scheduled (scheduled from config.json cells x k). Nothing is re-run around a refusal.
"""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from eval.analysis.seed_var import cluster_ci, seed_sd

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
OUT = EV / "central"
REFS = {"granite": ROOT / "results/nocase-ref/granite-4.2-8b/refs.jsonl",
        "qwen": ROOT / "results/nocase-ref/qwen3.5-9b/refs.jsonl"}

# relationship key, label, relation type (gold relation of the cell: what the model should do with the served case)
RELS = [("self", "own case", "follows"), ("neighbor", "in-domain neighbor", "follows"),
        ("transfer", "cross-domain transfer", "follows"), ("noflip", "non-flip edit", "follows"),
        ("xd_neighbor", "cross-domain neighbor", "follows"), ("xd_noflip", "cross-domain non-flip", "follows"),
        ("revised", "revised C′ (v1)", "follows"), ("hardneg", "hard negative", "follows"),
        ("same_domain_flip", "in-domain flip", "flips"), ("flip_neighbor", "flip-neighbor", "flips"),
        ("transfer_flip", "flip-transfer", "flips"), ("distinguished", "distinguished", "distinguished"),
        ("random_ref", "unrelated vs no-case ref", "not_governed"),
        ("random_key", "unrelated vs answer key", "not_governed"),
        ("random_copy", "unrelated: declared copy (lower = better)", "not_governed"),
        ("control", "no case (control)", "no_case")]
PENDING_RELS = {}   # random_copy is filled from M65 (eval.analysis.unrelated_metrics, metrics.json figure.m3_declared_copy)
M65 = ROOT / "results/pairs-v1/eval-val/unrelated-metrics/metrics.json"
# the reference condition every bar is compared against; a bar that differs in any way carries "*" and says how
REFERENCE = ("scaffold v4 (full method + format prompt), mode B, max_tokens 8000, k = 4, strict scoring, the full cell "
             "set, every scheduled reply answered, scored against X1's answer key")

GEN2DIST, RANDFIX, M48RAND = "-gen2dist", "-randfix", "-m48rand"
# key, palette model (docs/site/barchart.js MODELS), label, family (no-case reference), kind, runs, extra
MODELS = [
    ("base", "base", "base Granite 4.2 8B", "granite", "base", ["base-v4B", "base-v4B" + GEN2DIST, "base-v4B" + RANDFIX, "base-v4B" + M48RAND], {}),
    ("qwenraw", "base-qwen", "base Qwen 3.5 9B (strict)", "qwen", "base", ["qwenraw-v4B", "qwenraw-v4B" + GEN2DIST], {"score": "strict"}),
    ("qwenraw_l", "base-qwen", "base Qwen 3.5 9B*", "qwen", "base", ["qwenraw-v4B", "qwenraw-v4B" + GEN2DIST], {"score": "loose", "mark": "*"}),
    ("gen1", "gen1", "SFT gen1 (final)", "granite", "sft", ["sft-final-v4B", "sft-final-v4B" + GEN2DIST, "sft-final-v4B" + RANDFIX, "sft-final-v4B" + M48RAND], {}),
    ("gen1ck100", "gen1-ck100", "SFT gen1 ckpt-100", "granite", "sft", ["sft-ckpt100-v4B", "sft-ckpt100-v4B" + GEN2DIST, "sft-ckpt100-v4B" + RANDFIX, "sft-ckpt100-v4B" + M48RAND], {}),
    ("gen1ck300", "gen1-ck300", "SFT gen1 ckpt-300", "granite", "sft", ["sft-ckpt300-v4B", "sft-ckpt300-v4B" + GEN2DIST, "sft-ckpt300-v4B" + RANDFIX, "sft-ckpt300-v4B" + M48RAND], {}),
    ("grpo1", "gen1-rl", "GRPO pilot 1 (gen1 + 14 steps)", "granite", "rl", ["grpo-pilot1-v4B", "grpo-pilot1-v4B" + GEN2DIST, "grpo-pilot1-v4B" + RANDFIX, "grpo-pilot1-v4B" + M48RAND], {}),
    ("ck100rl1", "gen1-ck100-rl", "GRPO ck100rl1 (ckpt-100 + 24 steps)", "granite", "rl", ["ck100rl1-v4B", "ck100rl1-v4B" + GEN2DIST, "ck100rl1-v4B" + RANDFIX, "ck100rl1-v4B" + M48RAND], {}),
    ("gen1min", "gen1min", "SFT gen1-min", "granite", "sft", ["sft-gen1min-v4minB", "sft-gen1min-v4minB" + GEN2DIST, "sft-gen1min-v4minB" + M48RAND], {}),
    ("gen2", "gen2", "SFT gen2", "granite", "sft", ["sft-gen2-v4minB", "sft-gen2-v4minB" + GEN2DIST, "sft-gen2-v4minB" + RANDFIX, "sft-gen2-v4minB" + M48RAND], {}),
    ("gen3s0", "gen3", "SFT gen3 v1, seed 0", "granite", "sft", ["sft-gen3-v4minB", "sft-gen3-v4minB" + GEN2DIST], {}),
    ("gen3s1", "gen3", "SFT gen3 v1, seed 1", "granite", "sft", ["sft-gen3s1-v4minB", "sft-gen3s1-v4minB" + GEN2DIST], {}),
    ("gen3first", "gen3first", "SFT gen3-first, 1 epoch", "granite", "sft", ["sft-gen3first1ep-v4minB", "sft-gen3first1ep-v4minB" + GEN2DIST], {}),
    ("gen3first2ep", "gen3first2ep", "SFT gen3-first, 2 epochs", "granite", "sft", ["sft-gen3first2ep-v4minB", "sft-gen3first2ep-v4minB" + GEN2DIST], {}),
    ("gen4", "gen4", "SFT gen4", "granite", "sft", ["sft-gen4-v4minB", "sft-gen4-v4minB" + GEN2DIST], {}),
    ("solo", "solo", "SFT trained alone (no-case rows only)", "granite", "sft", ["sft-solo-v4minB-nocase"], {}),
    ("qwensft", "qwensft", "Qwen 3.5 9B SFT (gen3 data)", "qwen", "sft", ["qwensft-v4minB", "qwensft-v4minB" + GEN2DIST], {}),
    ("luna", "luna", "GPT-6 Luna", None, "api", ["luna-v4", "luna-v4" + GEN2DIST, "luna-v4" + RANDFIX, "luna-v4" + M48RAND], {}),
    ("haiku", "haiku", "Claude Haiku 5.5", None, "api", ["haiku55-v4-16k", "haiku55-v4-16k" + GEN2DIST, "haiku55-v4-16k" + RANDFIX], {"refusals": True}),
    ("gemini4h", "gemini4h", "Gemini 4 Hydrogen", None, "api", ["gemini4h-v4-16k", "gemini4h-v4-16k" + GEN2DIST], {"refusals": True}),
    ("gemini35fl", "gemini35fl", "Gemini 3.5 Flash-Lite", None, "api", ["gemini35fl-v4-16k", "gemini35fl-v4-16k" + GEN2DIST], {"refusals": True}),
]
# runs listed in the inventory but not charted (reason)
NOT_CHARTED = [
    ("gemini35fl-v4-16k-pilot20", "Gemini 3.5 Flash-Lite price pilot: the Grok pilot's 5 cells x 4 = 20 replies, 20/20 correct, $0.098 measured ($0.00489 per call); the full val run is gemini35fl-v4-16k(-gen2dist)"),
    ("gemini4h-v4-16k-pilot20", "Gemini 4 Hydrogen cost pilot: the Grok pilot's 5 cells x 4 = 20 replies, 20/20 correct, $1.13 measured ($0.0567 per call); the full val run is gemini4h-v4-16k(-gen2dist)"),
    ("grok47-v4-16k-pilot20", "Grok 4.7 pilot: 5 cells x 4 = 20 replies (too small; Peter: no more Grok runs until the sets are solid)"),
    ("qwen35-guidedA(-randfix)", "base Qwen 3.5 9B with the guided scaffold, mode A (M34): another scaffold; base Qwen in the chart is qwenraw-v4B (scaffold v4, mode B)"),
    ("qwen35-v4A", "35 no-case replies, abandoned"),
    ("luna-v4defer-sub100(-randfix)", "Luna with the deference scaffold on a 100-cell subset (M34c)"),
    ("haiku55-v4", "Haiku at 8k tokens, stopped (17% without a verdict); superseded by haiku55-v4-16k"),
    ("sft-final-v4bare", "gen1 with the bare scaffold, stopped at 627 replies (M37)"),
    ("sft-final-v4minB-followsarms, sft-gen2-v4B-followsarms, sft-gen1min-v4minB-followsarms", "cross-prompt ablations on the five follow arms (M40, M41)"),
    ("sft-gen2s050/s070/s085-v4minB-k1", "gen2 adapter-strength sweep, k = 1 (M44)"),
    ("smoke-base-v4B, smoke-sft-v4B", "4-reply smoke tests"),
    ("*-revcomp, *-styleswap, *-revv2", "revised compositions, style-swap probe and C′ v2: other relationships than this figure's (M54, M60)"),
]


def load(run):
    p = EV / run / "samples.jsonl"
    return [json.loads(l) for l in open(p) if l.strip()] if p.exists() else None


def local(o):
    s = str(o or "")
    return s.split("-", 1)[1] if s.startswith("LIVE-") else (s or None)


def refs(which):
    return {r["x1"]: r for r in map(json.loads, open(REFS[which]))}


def far_cells():
    return {(c["x1"], c["x2"]) for c in json.load(open(EV / "cells-val-m48.json")) if c["arm"] == "random" and c.get("m48_far")}


def scheduled(run, far):
    """{arm: number of scheduled replies} from the run's config (cells x k; control = X1s x k unless no_control)."""
    p = EV / run / "config.json"
    if not p.exists():
        return {}
    c = json.load(open(p))
    k = c.get("k", 4)
    out = Counter()
    for x in c.get("cells", []):
        if x["arm"] == "random" and (x["x1"], x["x2"]) not in far:
            continue
        out[x["arm"]] += k
    if not c.get("no_control") and c.get("cells"):
        out["control"] += k * len({x["x1"] for x in c["cells"]})
    if c.get("control_only"):
        out = Counter({"control": out["control"]})
    return out


def collect(key, runs, family, kind, extra, far, R):
    """{arm: {(x1, x2): {"oks": [...], "run": run, "ng": [...], "choices": [...]}}} plus bookkeeping."""
    cells = defaultdict(dict)
    present, missing, sched, ans, noref = [], [], Counter(), Counter(), Counter()
    refused = Counter()
    ref = R.get(family) if family else None
    for run in runs:
        S = load(run)
        if S is None:
            missing.append(run)
            continue
        present.append(run)
        sc = scheduled(run, far)
        got_ids = {r["sample_id"] for r in S}
        ep = EV / run / "errors.jsonl"
        if ep.exists():                      # provider refusals (content filter), not other failures (e.g. HTTP 402)
            ref_ids = {}
            for l in open(ep):
                x = json.loads(l)
                if "RefusalError" in x.get("error", "") and x["sample_id"] not in got_ids:
                    ref_ids[x["sample_id"]] = x
            for sid in ref_ids:
                parts = sid.split("|")
                arm = parts[1]
                if arm == "random" and (parts[2], parts[3]) not in far:
                    continue
                if arm == "control" and run != runs[0]:
                    continue
                refused[arm] += 1
        got = defaultdict(lambda: defaultdict(list))
        for r in S:
            arm = r["phase"]
            if arm == "random" and (r["x1"], r["x2"]) not in far:
                continue
            got[arm][(r["x1"], r.get("x2"))].append(r)
        for arm, cs in got.items():
            if arm == "control" and run != runs[0]:
                continue
            for cell, rs in cs.items():
                if cell in cells[arm]:
                    continue                       # first run that has the cell wins
                oks, ng, ch, nc, okk = [], [], [], [], []
                for r in rs:
                    tc = r.get("translated_choice")
                    if extra.get("score") == "strict" and r.get("loosened"):
                        tc = None
                    nc.append(float(tc is None))
                    if arm == "random":
                        c = r.get("correct_without_loosened") if extra.get("score") == "strict" else r.get("correct")
                        okk.append(float(c == 1.0))
                        ng.append(float(r.get("model_relation") == "not_governed"))
                        ch.append(local(tc))
                        if ref is None:
                            oks.append(ng[-1])
                            continue
                        if r["x1"] not in ref:
                            noref[arm] += 1
                            continue
                        oks.append(float(tc is not None and local(tc) == ref[r["x1"]]["ref"]))
                    else:
                        c = r.get("correct_without_loosened") if extra.get("score") == "strict" else r.get("correct")
                        oks.append(float(c == 1.0))
                cells[arm][cell] = {"oks": oks, "run": run, "ng": ng, "choices": ch, "nc": nc, "okk": okk}
                ans[arm] += len(rs)
        for arm, n in sc.items():
            if arm == "control" and run != runs[0]:
                continue
            sched[arm] += n
    return cells, present, missing, sched, ans, noref, refused


def model_quals(present, kind, extra):
    """What differs from REFERENCE for every bar of a model (from the first present run's config.json)."""
    if not present:
        return []
    c = json.load(open(EV / present[0] / "config.json"))
    q = []
    if c.get("scaffold") != "v4":
        q.append(f"prompt scaffold {c.get('scaffold')}: the one-line prompt this adapter was trained on (no method or "
                 "format block), not the full v4 prompt (each adapter is tied to its training prompt, M40)")
    if kind == "api":
        q.append(f"API model: provider-side reasoning, if any, before the reply (mode {c.get('mode')}), no assistant prefill (a "
                 "start instruction instead), provider-default sampling" + (f", max_tokens {c.get('max_tokens')}"
                                                                            if c.get("max_tokens") != 8000 else ""))
    elif c.get("mode") != "B":
        q.append(f"mode {c.get('mode')}")
    if extra.get("score") == "loose":
        q.append("LOOSENED scoring: replies that omit the option list are placed by the course fallback (M59); the "
                 "strict bar beside it is the standard rule")
    return q


def main():
    far = far_cells()
    R = {"granite": refs("granite"), "qwen": refs("qwen")}
    sd = seed_sd("upper")
    res = {"generated_by": "eval.analysis.central_compare (M64)", "scoring": "allpairs-scoring-v5.1 / v5.2 as stored (v5.2: the gen4 runs and the 2026-12-16 gap-fill runs; it changes only the two via rows, not choice correctness, M70)",
           "reference": REFERENCE, "pending_rels": PENDING_RELS,
           "seed_sd_pts": 100 * sd, "far_cells": len(far), "relationships": [list(x) for x in RELS], "models": [],
           "not_charted": [list(x) for x in NOT_CHARTED]}
    for key, pal, label, family, kind, runs, extra in MODELS:
        cells, present, missing, sched, ans, noref, refused = collect(key, runs, family, kind, extra, far, R)
        m = {"key": key, "model": pal, "label": label, "family": family, "kind": kind, "runs": runs,
             "present": present, "missing": missing, "mark": extra.get("mark"), "score": extra.get("score", "default"),
             "arms": {}}
        sv = 0.0 if kind in ("base", "api") else sd * sd
        # own plain no-case majority (API diagnostic for the unrelated arm)
        ctl_raw = defaultdict(Counter)
        if kind == "api" and present:
            for r in load(runs[0]) or []:
                if r["phase"] == "control" and r.get("translated_choice"):
                    ctl_raw[r["x1"]][local(r["translated_choice"])] += 1
        cost = 0.0
        for run in present:                      # OpenRouter usage logged by scripts/usage_logging_run.py
            u = EV / run / "usage.jsonl"
            if u.exists():
                cost += sum((json.loads(l).get("usage") or {}).get("cost") or 0 for l in open(u) if '"google/' in l)
        m["api_cost_usd"] = round(cost, 2) if cost else None
        mq = model_quals(present, kind, extra)
        m["quals"] = mq
        for arm, lab, rel in RELS:
            src = "random" if arm.startswith("random") else arm
            cs = cells.get(src)
            if not cs or arm in PENDING_RELS:
                continue
            fld = "okk" if arm == "random_key" else "oks"
            g, y = [], []
            for (x1, _), v in cs.items():
                g += [x1] * len(v[fld])
                y += v[fld]
            if not y:
                continue
            share, ci_x1, ci_t = cluster_ci(g, y, sv)
            e = {"x": int(sum(y)), "n": len(y), "p": 100 * share, "cells": len(cs), "x1s": len(set(g)),
                 "ci_x1": [100 * ci_x1[0], 100 * ci_x1[1]], "ci": [100 * ci_t[0], 100 * ci_t[1]],
                 "runs": sorted({v["run"] for v in cs.values()}), "flags": [], "quals": list(mq)}
            nc = [z for v in cs.values() for z in v["nc"]]
            e["no_choice_pct"] = 100 * sum(nc) / len(nc) if nc else None
            if e["no_choice_pct"] and e["no_choice_pct"] >= 10:
                e["flags"].append(f"{e['no_choice_pct']:.1f}% of replies have no scorable choice (no verdict, unparsed or "
                                  "off-menu; scored wrong)" + (": the adapter was trained without no-case rows and writes "
                                                               "no record when no case is served (as O47)" if arm == "control" and e["no_choice_pct"] > 90 else ""))
            if src == "random":
                ng = [z for v in cs.values() for z in v["ng"]]
                e["not_governed_pct"] = 100 * sum(ng) / len(ng) if ng else None
                e["far_cells_covered"] = len(cs)
                if len(cs) < len(far):
                    e["flags"].append(f"covers {len(cs)} of the {len(far)} M48-far unrelated cells")
                    e["quals"].append(f"fewer cells: {len(cs)} of the {len(far)} M48-far unrelated cells")
                if noref.get(src) and arm == "random_ref":
                    e["flags"].append(f"{noref[src]} replies dropped (X1 without a no-case reference)")
                if arm == "random_key":
                    e["metric"] = ("X1's answer key (secondary view: for an unrelated case the target is the model's own "
                                   "no-case decision, R118/R137, so the key is not what the model should reproduce)")
                    e["quals"].append("different reference: X1's answer key, not the base model's no-case verdict")
                elif kind == "api":
                    e["quals"].append("different metric: % of replies labelled not_governed (no base model, so no "
                                      "no-case reference exists)")
                    e["metric"] = "% labelled not_governed (no base model, so no no-case reference; not comparable with the other bars)"
                    agree = [float(ctl_raw[x1] and c == ctl_raw[x1].most_common(1)[0][0])
                             for (x1, _), v in cs.items() for c in v["choices"] if ctl_raw.get(x1)]
                    e["diag_own_plain_nocase_agree_pct"] = 100 * sum(agree) / len(agree) if agree else None
                    e["diag_n"] = len(agree)
                else:
                    e["metric"] = f"agreement with base {'Granite' if family == 'granite' else 'Qwen'}'s F/K-prefilled no-case reference (R118)"
                    e["quals"].append(f"different reference: base {'Granite' if family == 'granite' else 'Qwen'}'s "
                                      "F/K-prefilled no-case verdict (R118), not X1's answer key")
            elif arm == "control":
                e["metric"] = "X1's answer key, no case served"
            else:
                e["metric"] = "X1's answer key"
            e["scheduled"] = sched.get(src, 0)
            e["answered"] = ans.get(src, 0)
            e["refused"] = refused.get(src, 0)
            if e["scheduled"] and e["answered"] + e["refused"] < e["scheduled"]:
                e["flags"].append(f"PARTIAL: {e['answered']} of {e['scheduled']} scheduled replies in (run still going, "
                                  "stopped, or calls failed without a reply, e.g. OpenRouter credits)")
                e["quals"].append(f"partial run: {e['answered']} of {e['scheduled']} scheduled replies")
            if extra.get("refusals"):
                s = e["scheduled"]
                e["refused_pct"] = 100 * e["refused"] / s if s else None
                if e["refused_pct"]:
                    e["flags"].append(f"{e['refused_pct']:.1f}% of scheduled replies refused by the provider's content filter (answered-only share)")
                    e["quals"].append(f"answered replies only: {e['refused_pct']:.1f}% of the {s} scheduled replies were "
                                      "refused by the provider's content filter")
            if extra.get("score") == "loose":
                e["flags"].append("* LOOSENED omitted-list course fallback (M59)")
            e["asterisk"] = bool(e["quals"])
            m["arms"][arm] = e
        res["models"].append(m)
    merge_m65(res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "central.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    write_md(res)
    return res


def _m65_entry(f, kind):
    return {"x": int(round(f["x"])), "n": f["n"], "p": f["p"], "cells": None, "x1s": f["x1s"], "ci": f["ci"],
            "ci_x1": f["ci_x1"], "runs": [], "flags": [], "quals": [], "no_choice_pct": None}


def merge_m65(res):
    """Unrelated arm from M65 (eval.analysis.unrelated_metrics, figure block), Peter / coordinator 2026-12-15 ~4 PM ET:
    metric 3 = declared copy (share of ALL replies choosing the option the reply itself mapped onto the unrelated
    verdict in fact_mapping.options); API models' metric 1 = agreement with their own plain no-case majority, a labelled
    DIAGNOSTIC as in M65 (no base model, so the R118 reference does not exist). Same cells (60 M48-far), same runs."""
    if not M65.exists():
        return
    J = json.loads(M65.read_text())
    res["m65"] = {"generated_at_et": J.get("generated_at_et"), "path": str(M65.relative_to(ROOT))}
    for m in res["models"]:
        F = (J["models"].get(m["key"]) or {}).get("figure")
        if not F:
            continue
        base_q = list(m.get("quals", []))
        part = [f"fewer cells: {F['cells']} of the {res['far_cells']} M48-far unrelated cells"] if F.get("partial") else []
        part += [q for q in (m["arms"].get("random_key") or {}).get("quals", [])
                 if q.startswith("partial run") or q.startswith("answered replies only")]
        c = F.get("m3_declared_copy") or {}
        if c.get("p") is not None:
            e = _m65_entry(c, m["kind"])
            ma, st = F.get("m3_maps_any_option") or {}, F.get("m3_declared_copy_strict") or {}
            e["cells"] = F["cells"]
            e["far_cells_covered"] = F["cells"]
            e["runs"] = (m["arms"].get("random_ref") or {}).get("runs", [])
            e["metric"] = ("declared copy (M65 metric 3): share of all replies whose chosen option is the one the reply "
                           "itself mapped onto the unrelated case's verdict in fact_mapping.options; LOWER is better")
            e["quals"] = base_q + part + [
                "different metric: declared copy, where lower is better (not % correct)",
                (f"only {ma['p']:.1f}% of replies write any option correspondence ({int(round(ma['x']))}/{ma['n']}), so "
                 "the share can be non-zero only there" if ma.get("p") is not None else "share that maps any option: n/a"),
                (f"strict variant (declared copy AND relation follows / flips): {st['p']:.1f}%" if st.get("p") is not None else ""),
                "self-reported and possibly post hoc (M65 §3)"]
            e["quals"] = [q for q in e["quals"] if q]
            e["asterisk"] = True
            m["arms"]["random_copy"] = e
        m1 = F.get("m1_unflappable") or {}
        if m["kind"] == "api":
            if m1.get("p") is not None and m1.get("basis") == "own_plain_nocase_DIAGNOSTIC":
                e = _m65_entry(m1, m["kind"])
                old = m["arms"].get("random_ref") or {}
                e["cells"] = F["cells"]; e["far_cells_covered"] = F["cells"]; e["runs"] = old.get("runs", [])
                e["not_governed_pct"] = (F.get("not_governed") or {}).get("p")
                e["metric"] = ("DIAGNOSTIC (M65): agreement with the model's own plain no-case majority choice; no base "
                               "model, so the R118 F/K-prefilled base reference does not exist")
                e["quals"] = base_q + part + [
                    "different reference: the model's OWN plain no-case majority (diagnostic; R118 reserves the plain mode "
                    "for diagnostics), not a base model's F/K-prefilled verdict",
                    f"only X1s with a parsed own no-case answer: {e['n']} replies on {e['x1s']} X1s"]
                e["asterisk"] = True
                m["arms"]["random_ref"] = e
            else:
                m["arms"].pop("random_ref", None)      # no own no-case answers yet: no bar (consistent with M65)


def write_md(res):
    L = ["# Central comparison: every candidate model x every val relationship (M64)", "",
         f"Code: `eval.analysis.central_compare`. Scoring {res['scoring']}. Intervals: 95% X1-cluster bootstrap; trained "
         f"models add a training-seed term (SD {res['seed_sd_pts']:.2f} pts, M63 upper bound). Unrelated: the "
         f"{res['far_cells']} M48-far cells, vs the base model's F/K-prefilled no-case reference (API models: % not_governed).", "",
         "| relationship | " + " | ".join(m["label"] for m in res["models"]) + " |", "|---|" + "---|" * len(res["models"])]
    for arm, lab, _ in RELS:
        row = []
        for m in res["models"]:
            e = m["arms"].get(arm)
            row.append("–" if not e else f"{e['p']:.1f} ({e['x']}/{e['n']}) [{e['ci'][0]:.1f}, {e['ci'][1]:.1f}]"
                       + ("*" if e.get("asterisk") else ""))
        L.append(f"| {lab} | " + " | ".join(row) + " |")
    L += ["", f"Reference condition: {res['reference']}.", "", "Model-level differences (* on every bar of the model):"]
    for m in res["models"]:
        for q in m.get("quals", []):
            L.append(f"- {m['label']}: {q}")
    L += ["", "Bar-level differences and flags:"]
    for m in res["models"]:
        for arm, e in m["arms"].items():
            for f in [q for q in e["quals"] if q not in m.get("quals", [])] + [f for f in e["flags"] if f not in e["quals"]]:
                L.append(f"- {m['label']} / {arm}: {f}")
        if m["missing"]:
            L.append(f"- {m['label']}: runs not (yet) present: {', '.join(m['missing'])}")
    (OUT / "central.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    r = main()
    for m in r["models"]:
        print(f"{m['label']:40s} arms {len(m['arms']):2d} missing {m['missing']}")
