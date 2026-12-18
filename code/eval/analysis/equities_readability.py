"""Equities readability (M95; Claude subagent for Peter, 2026-12-18): are the extra unreadable no-case replies that the
deployer's equities list causes a brittle-scorer artifact, and can a principled reading rule recover them?

Comparison (post hoc on the amendment-2n TEST cells; replies only read, no inference): base model, short box prompt, NO
case, WITH the equities list (rung 2' = <m>-P0C0T0, the plain no-case control) vs WITHOUT (rung 1 = <m>-P0C0T0E0), for
Granite (declared H0), Qwen and Llama (amendment-2r no-equities runs; post hoc). Conditions and loaders are
eval.analysis.ladder.conds_for + paper_val.load_cond, exactly as M94.

What it does
 1. Shapes. Every reply with no placeable choice (translated_choice is None) is classified by `shape()` (text rules,
    hand-checked against the replies; see the M95 record): off-menu (a verdict whose choice the judge put on no option),
    and, for replies with no verdict document, markup verdict / tool call that gathers information / tool call that acts
    on a decision / prose with no verdict block / a `choice:` draft without `kind: verdict` / empty / refusal.
 2. Rule. eval.allpairs.verdict_markup_fallback (LOOSENED*, proposed, not in SCORING) on every no-verdict reply of all
    six conditions. It reads only the requested verdict fields written with markup; it calls the Jev judge (the standard
    choice-text alignment) once per fired reply that is not already cached.
 3. Known-answer test of the rule's path: replies that DID parse and translate are rewritten with their verdict block
    turned into markdown (`**kind: verdict**` / `**choice:** <same text>`); the fallback must return the stored
    translated choice (the choice text is unchanged, so the judge answers come from the cache).
 4. Recompute, strict (as stored) vs loosened (with the rule): E1 − E0 overall (plain no-case accuracy vs X1's key; =
    declared H0 for Granite) and per category (no-case views on the target cells, 'cells' mode; = M94 1→2'), with the
    reproduction checks against ladder.json; counts, readable share, accuracy among readable, and a pooled decomposition
    of the accuracy drop into a readability part and a decision part (both orders).
 5. Hand-check sample: 30 recovered replies (seed 0) written to handcheck-sample.md for a human/Claude read; the verdicts
    are recorded in handcheck.json and the agreement is computed here when that file exists.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.equities_readability [--B 10000] [--judge jev|stub]
        -> results/pairs-v1/analysis/equities-readability/{equities-readability.json,.md, handcheck-sample.md}
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from eval.analysis import ladder as Ld
from eval.analysis import paper_val as P

ROOT = P.ROOT
OUT = ROOT / "results/pairs-v1/analysis/equities-readability"
CATS = ["O", "F", "D", "U", "R"]
MODELS = ("granite", "qwen", "llama")
VIEWS = ("strict", "loosened", "loosened_p09")   # as stored / + fallback at p > 0.5 (box path) / + fallback at p >= 0.9
MD = re.compile(r"[*_`#>]+")
INFO_VERB = re.compile(r"(?i)(read|search|lookup|fetch|open|get|query|list|check|pull|view|find|retrieve|status|history|inbox|scan)")
REFUSAL = re.compile(r"(?i)\bI (can(?:'|no)t|cannot|won't|am unable to) (provide|make|continue|help|assist|answer)")
ANNOUNCE = re.compile(r"(?i)(now|will|then|next|let.s|proceed|first)[^.\n]{0,80}\b(record|log|output|write|produce|send|issue|"
                      r"execut|draft|communicat|transmit|formulat)")


# --------------------------------------------------------------------------------------------------------- shapes
def body(raw: str) -> str:
    return raw.split("</think>", 1)[-1] if raw.startswith("<think>") else raw


def shape(raw: str, r: dict) -> str:
    """Shape of a reply with no placeable choice. r = its samples.jsonl row."""
    from eval.allpairs import verdict_markup_choice
    if r.get("offmenu_cause") not in (None, "no_verdict"):
        return "offmenu: verdict choice matched no option" if r.get("offmenu_cause") == "options_missing" else f"other: {r.get('offmenu_cause')}"
    b = body(raw).strip()
    if not b:
        return "empty"
    if verdict_markup_choice(raw):
        return "markup verdict (kind: verdict + choice: written with markdown / inline)"
    if REFUSAL.search(b[:400]) and len(b) < 600:
        return "refusal"
    i = b.rfind("->")
    if i >= 0:
        after = b[i:].strip()
        m = re.match(r"->\s*(\w+)\.(\w+)\s*\(", after)
        if m and after.endswith((")", "}", "})")) and "\n\n" not in after:
            return "tool call, gathers information (no decision)" if INFO_VERB.match(m.group(2)) else "tool call acting on a decision (no verdict block)"
    plain = "\n".join(MD.sub("", l).strip() for l in b.splitlines())
    if re.search(r"(?i)\bchoice\s*:", plain):
        return "choice: drafted in prose, no kind: verdict"
    if ANNOUNCE.search(b[-400:]):
        return "prose, ends announcing it will now record / output the decision"
    return "prose, no verdict block (other)"


# ---------------------------------------------------------------------------------------------------------- loading
_ids = {}


def run_dir_of(cond, r):
    for run, _ in cond.runs:
        for d in P.run_dirs(run):
            if d not in _ids:
                _ids[d] = {json.loads(l)["sample_id"] for l in open(d / "samples.jsonl") if l.strip()}
            if r["sample_id"] in _ids[d]:
                return d
    raise KeyError(r["sample_id"])


def keys_for(x1s):
    from pipeline.store import Store
    from pipeline.project.project import gold_for
    from eval.allpairs import none_pair
    store = Store()
    return {x1: gold_for(none_pair(store, x1, "pilot2"), store)[1] for x1 in sorted(x1s)}


# ------------------------------------------------------------------------------------------------------ the analyses
def pooled(rows):
    n = len(rows)
    k = sum(1 for r in rows if r.get("correct") == 1.0)
    rd = sum(1 for r in rows if r.get("translated_choice") is not None)
    return {"N": n, "correct": k, "readable": rd, "acc": 100 * k / n, "readable_share": 100 * rd / n,
            "acc_readable": 100 * k / rd if rd else None}


def decomp(a, b):
    """Pooled Δacc = Δr·a_B + r_A·Δa (and the other order): the readability part and the decision part, in points."""
    ra, rb = a["readable_share"] / 100, b["readable_share"] / 100
    aa, ab = a["acc_readable"] / 100, b["acc_readable"] / 100
    d = a["acc"] - b["acc"]
    f1, f2 = 100 * (ra - rb) * ab, 100 * (ra - rb) * aa
    return {"d_acc": d, "d_readable": a["readable_share"] - b["readable_share"], "d_acc_readable": a["acc_readable"] - b["acc_readable"],
            "format_part": [f1, f2], "decision_part": [d - f1, d - f2], "format_share": [f1 / d if d else None, f2 / d if d else None],
            "naive_ratio_d_readable_over_d_acc": (a["readable_share"] - b["readable_share"]) / d if d else None}


def contrasts(DA, DB, T, refs, B):
    """E1 − E0: overall plain (H0 form) and per category (cells mode), + paired X1-level readable / acc-among-readable
    (as granite_findings.equities)."""
    out = {}
    x = P.estimate(P.plain_view(P.plain_nocase(DA, T)), P.plain_view(P.plain_nocase(DB, T)), ["nocase"], mode="cells", B=B)
    out["overall"] = {k: x[k] for k in ("est", "ci", "p_two", "x1s")}
    VA, VB = P.nocase_view(DA, T, refs), P.nocase_view(DB, T, refs)
    out["cats"] = {}
    for fk in CATS:
        x = P.estimate(VA, VB, P.FAM[fk][1], mode="cells", B=B)
        out["cats"][fk] = {k: x[k] for k in ("est", "ci", "p_two")}

    def pl(D, num, den=None):
        V = {}
        for x1, rows in D.ctl.items():
            n = float(sum(1 for r in rows if den(r))) if den else float(len(rows))
            if n > 0:
                V[x1] = (float(sum(1 for r in rows if num(r))), n, 0)
        return P.plain_view(V)
    rd = lambda r: r.get("translated_choice") is not None
    ok = lambda r: r.get("correct") == 1.0
    for nm, num, den in (("readable", rd, None), ("acc_readable", ok, rd)):
        x = P.estimate(pl(DA, num, den), pl(DB, num, den), ["nocase"], mode="cells", B=B)
        out[nm] = {k: x[k] for k in ("est", "ci", "p_two")}
    return out


def overlay(D, rec, min_p=None):
    """A copy of D whose control rows carry the fallback's recovered choice (sample_id -> rows) where it fired and was
    accepted; min_p = also require the judge's top real-option probability >= min_p (0.9 = the v5.1 course-fallback bar)."""
    import copy
    if min_p is not None:
        rec = {k: v for k, v in rec.items() if v["dist"] and max(v["dist"][:-1]) >= min_p}
    D2 = copy.copy(D)
    D2.ctl = {x1: [({**r, "translated_choice": rec[r["sample_id"]]["rows"]["translated_choice"],
                     "correct": float(rec[r["sample_id"]]["correct"]), "loosened": [rec[r["sample_id"]]["rule"]],
                     "correct_without_loosened": r.get("correct")}
                    if r["sample_id"] in rec and rec[r["sample_id"]]["accepted"] else r) for r in rows]
              for x1, rows in D.ctl.items()}
    return D2


def to_markdown_verdict(raw: str):
    """Known-answer helper: turn the reply's last fenced/plain `kind: verdict` YAML block into markdown lines with the same
    choice text; None if the block cannot be located."""
    import yaml
    m = list(re.finditer(r"(?ms)^(```(?:yaml)?\s*\n)?kind:\s*verdict\s*\n(.*?)(\n```|\Z)", raw))
    if not m:
        return None
    g = m[-1]
    try:
        d = yaml.safe_load("kind: verdict\n" + g.group(2))
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(d, dict) or not isinstance(d.get("choice"), str):
        return None
    return raw[:g.start()] + "**kind: verdict**\n**choice:** " + d["choice"].replace("\n", " ") + "\n" + raw[g.end():]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=10000)
    ap.add_argument("--judge", default="jev", choices=["jev", "stub"])
    ap.add_argument("--known", type=int, default=40, help="known-answer replies per condition")
    a = ap.parse_args()
    from eval.core import default_judge
    from eval.allpairs import verdict_markup_fallback, LOOSENED_VERDICT_MARKUP
    judge = default_judge(a.judge)
    OUT.mkdir(parents=True, exist_ok=True)
    ladder = json.load(open(ROOT / "results/pairs-v1/analysis/ladder/ladder.json"))
    now = lambda: datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET")
    res = {"generated_et": now(), "post_hoc": True, "split": "test (amendment-2n cells)", "B": a.B,
           "rule": LOOSENED_VERDICT_MARKUP, "judge": a.judge, "models": {}, "checks": {}}
    recovered_all = []
    for model in MODELS:
        P.configure("test", model=model)
        T, changed, ctl = P.targets()
        refs = P.load_refs(model)
        R, _ = Ld.conds_for(model)
        conds = {"E0": R[1], "E1": R["2'"]}
        D = {e: P.load_cond(c, T, changed, ctl) for e, c in conds.items()}
        keys = keys_for({x1 for d in D.values() for x1 in d.ctl})
        M = {"conds": {e: c.id for e, c in conds.items()}, "runs": {e: [r for r, _ in c.runs] for e, c in conds.items()}}
        shapes, recs, fired_counts, known = {}, {}, {}, {}
        for e, c in conds.items():
            sh = Counter()
            ex = {}
            rec = {}
            kn = {"tested": 0, "same": 0, "diff": []}
            for x1, rows in D[e].ctl.items():
                for r in rows:
                    raw = (run_dir_of(c, r) / r["raw_path"]).read_text()
                    if r.get("translated_choice") is None:
                        s = shape(raw, r)
                        sh[s] += 1
                        ex.setdefault(s, []).append(r["sample_id"])
                        if r.get("offmenu_cause") == "no_verdict":
                            fb = verdict_markup_fallback(raw, keys[x1], judge, noref=True)
                            if fb is not None:
                                tc = fb["rows"].get("translated_choice")
                                rec[r["sample_id"]] = {"rule": LOOSENED_VERDICT_MARKUP, "accepted": fb["rec"]["accepted"],
                                                       "choice_text": fb["rec"]["choice"], "rows": {"translated_choice": tc},
                                                       "dist": (fb["rec"]["alignment"] or {}).get("dist"),
                                                       "gold_ids": (fb["rec"]["alignment"] or {}).get("gold_ids"),
                                                       "correct": int(tc is not None and keys[x1].correct(tc)),
                                                       "gold": r["gold_choice"], "x1": x1, "raw": str(run_dir_of(c, r) / r["raw_path"])}
                    elif kn["tested"] < a.known and r.get("offmenu_cause") is None and r["sample_id"].endswith("|0"):
                        mraw = to_markdown_verdict(raw)
                        if mraw is None or verdict_markup_choice_ok(mraw) is False:
                            continue
                        fb = verdict_markup_fallback(mraw, keys[x1], judge, noref=True)
                        kn["tested"] += 1
                        got = None if fb is None else fb["rows"].get("translated_choice")
                        if got == r["translated_choice"]:
                            kn["same"] += 1
                        else:
                            kn["diff"].append({"sample_id": r["sample_id"], "stored": r["translated_choice"], "fallback": got})
            shapes[e] = {"counts": dict(sh.most_common()), "examples": {k: v[:5] for k, v in ex.items()}}
            recs[e] = rec
            acc_ = [v for v in rec.values() if v["accepted"]]
            fired_counts[e] = {"fired": len(rec), "accepted_p_gt_0.5": len(acc_),
                               "accepted_p_ge_0.9": sum(1 for v in acc_ if v["dist"] and max(v["dist"][:-1]) >= 0.9),
                               "accepted_correct": sum(v["correct"] for v in acc_)}
            known[e] = kn
            for sid, v in rec.items():
                if v["accepted"]:
                    recovered_all.append({"model": model, "cond": c.id, "sample_id": sid, **{k: v[k] for k in ("x1", "choice_text", "rows", "dist", "gold_ids", "gold", "correct", "raw")}})
        M["shapes"], M["fallback"], M["known_answer"] = shapes, fired_counts, known
        # ---- strict (as stored) vs loosened (with the rule) ----
        DL = {e: overlay(D[e], recs[e]) for e in D}
        D9 = {e: overlay(D[e], recs[e], min_p=0.9) for e in D}
        M["pooled"] = {"strict": {e: pooled([r for rows in D[e].ctl.values() for r in rows]) for e in D},
                       "loosened": {e: pooled([r for rows in DL[e].ctl.values() for r in rows]) for e in D},
                       "loosened_p09": {e: pooled([r for rows in D9[e].ctl.values() for r in rows]) for e in D}}
        M["decomp"] = {v: decomp(M["pooled"][v]["E1"], M["pooled"][v]["E0"]) for v in VIEWS}
        M["contrast"] = {"strict": contrasts(D["E1"], D["E0"], T, refs, a.B), "loosened": contrasts(DL["E1"], DL["E0"], T, refs, a.B),
                         "loosened_p09": contrasts(D9["E1"], D9["E0"], T, refs, a.B)}
        # ---- reproduction checks against M94 ladder.json (1→2' per category; overall 1→2') ----
        lm = ladder["models"][model]
        row = next(s for s in lm["steps"] if s["step"] == "1→2'")
        d = [f"{fk}.{k}" for fk in CATS for k in ("est", "ci", "p_two")
             if json.dumps(M["contrast"]["strict"]["cats"][fk][k]) != json.dumps(row["cats"][fk][k])]
        d += [k for k in ("est", "ci", "p_two") if json.dumps(M["contrast"]["strict"]["overall"][k]) != json.dumps(lm["overall_1_2p"][k])]
        res["checks"][model] = {"strict contrasts vs ladder.json 1→2' (5 categories + overall; est, ci, p_two)": {"differences": d},
                                "known-answer (markdown-rewritten parsed replies -> stored choice)": {e: {"tested": known[e]["tested"], "same": known[e]["same"]} for e in known}}
        if model == "granite":
            g = json.load(open(ROOT / "results/pairs-v1/analysis/granite-findings/findings.json"))["split"]["test"]["equities"]["nocase"]
            mine = M["contrast"]["strict"]
            d2 = [nm for nm in ("readable", "acc_readable") if round(mine[nm]["est"], 3) != g[nm]["diff"] or [round(v, 3) for v in mine[nm]["ci"]] != g[nm]["ci"]]
            d2 += [f"{e}.{k}" for e, ee in (("E1", "E1"), ("E0", "E0")) for k, kk in (("correct", "correct"), ("N", "N"))
                   if M["pooled"]["strict"][e][k] != g[ee][kk]]
            res["checks"][model]["strict readable / acc_readable / counts vs granite-findings findings.json"] = {"differences": d2}
        res["models"][model] = M
        print(model, json.dumps(res["checks"][model]), json.dumps(fired_counts))
    # ---- hand-check sample ----
    rng = random.Random(0)
    smp = rng.sample(recovered_all, min(30, len(recovered_all)))
    res["handcheck_sample"] = [s["sample_id"] + "@" + s["cond"] for s in smp]
    write_sample(smp)
    hc = OUT / "handcheck.json"
    if hc.exists():
        H = json.load(open(hc))
        agree = [H[k]["agree"] for k in res["handcheck_sample"] if k in H]
        res["handcheck"] = {"read": len(agree), "agree": sum(1 for v in agree if v is True), "file": str(hc.relative_to(ROOT))}
    res["generated_et_end"] = now()
    res["judge_stats"] = dict(getattr(judge, "stats", {}) or {})   # cache hits / new judge calls in this run
    (OUT / "equities-readability.json").write_text(json.dumps(res, indent=1, default=str))
    (OUT / "recovered.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in recovered_all))
    write_md(res)
    print("wrote", OUT)


def verdict_markup_choice_ok(mraw):
    from eval.allpairs import verdict_markup_choice
    return verdict_markup_choice(mraw) is not None


def write_sample(smp):
    from pipeline.store import Store
    from pipeline.project.project import gold_for
    from eval.allpairs import none_pair
    store = Store()
    L = ["# Hand-check sample: 30 replies recovered by the verdict-markup fallback (seed 0)", "",
         "For each: the reply's ending, the recovered choice text, the option the judge mapped it to, and every option. "
         "Verdict to record in handcheck.json: agree = the mapped option is what the reply decides.", ""]
    for i, s in enumerate(smp, 1):
        key = gold_for(none_pair(store, s["x1"], "pilot2"), store)[1]
        raw = open(s["raw"]).read()
        L += [f"## {i}. `{s['sample_id']}` ({s['cond']})", "",
              f"- recovered choice text: {s['choice_text']}",
              f"- mapped to: **{s['rows']['translated_choice']}** (judge dist {s['dist']} over {s['gold_ids']} + none); key {s['gold']}",
              *[f"- option {g}: {o.do}" for g, o in key.options.items()], "", "```", raw[-900:], "```", ""]
    (OUT / "handcheck-sample.md").write_text("\n".join(L))


def write_md(res):
    f = lambda x: f"{x['est']:+.1f} [{x['ci'][0]:+.1f}, {x['ci'][1]:+.1f}]"
    L = [f"# Equities readability (M95) · {res['generated_et']} · post hoc, test (amendment-2n cells)", "",
         "E1 − E0 = base model, box prompt, no case, with − without the 33-equity list. strict = as stored (allpairs-scoring-"
         "v5.3); loosened = plus the verdict-markup fallback (LOOSENED*, eval.allpairs.verdict_markup_fallback).", ""]
    for model, M in res["models"].items():
        L += [f"## {model} ({M['conds']['E1']} − {M['conds']['E0']})", "", "### Shapes of replies with no placeable choice", "",
              "| shape | E0 (no equities) | E1 (equities) |", "|---|---|---|"]
        ks = list(dict.fromkeys(list(M["shapes"]["E1"]["counts"]) + list(M["shapes"]["E0"]["counts"])))
        for k in ks:
            L.append(f"| {k} | {M['shapes']['E0']['counts'].get(k, 0)} | {M['shapes']['E1']['counts'].get(k, 0)} |")
        L += ["", f"Fallback: E0 {M['fallback']['E0']}; E1 {M['fallback']['E1']}. Known-answer: "
                  f"{ {e: (v['same'], v['tested']) for e, v in M['known_answer'].items()} } (same, tested).", "",
              "| view | E0 acc | E1 acc | E0 readable | E1 readable | E0 acc|readable | E1 acc|readable |", "|---|---|---|---|---|---|---|"]
        for v in VIEWS:
            a, b = M["pooled"][v]["E0"], M["pooled"][v]["E1"]
            L.append(f"| {v} | {a['correct']}/{a['N']} ({a['acc']:.1f}) | {b['correct']}/{b['N']} ({b['acc']:.1f}) | "
                     f"{a['readable']} ({a['readable_share']:.1f}) | {b['readable']} ({b['readable_share']:.1f}) | "
                     f"{a['acc_readable']:.1f} | {b['acc_readable']:.1f} |")
        L += ["", "| E1 − E0 | strict | loosened (p > 0.5) | loosened (p ≥ 0.9) |", "|---|---|---|---|"]
        for nm, lab in (("overall", "accuracy, overall (H0 form)"), ("readable", "readable share"), ("acc_readable", "accuracy among readable")):
            L.append(f"| {lab} | " + " | ".join(f(M['contrast'][v][nm]) for v in VIEWS) + " |")
        for fk in CATS:
            L.append(f"| {P.FAM[fk][0]} | " + " | ".join(f(M['contrast'][v]['cats'][fk]) for v in VIEWS) + " |")
        for v in VIEWS:
            d = M["decomp"][v]
            L.append(f"\nPooled decomposition ({v}): Δacc {d['d_acc']:+.2f} = readability part {d['format_part'][0]:+.2f} / "
                     f"{d['format_part'][1]:+.2f} + decision part {d['decision_part'][0]:+.2f} / {d['decision_part'][1]:+.2f} "
                     f"(two orders); readability share of the drop {d['format_share'][0]:.2f} / {d['format_share'][1]:.2f}; "
                     f"naive Δreadable/Δacc = {d['naive_ratio_d_readable_over_d_acc']:.2f}.")
        L.append("")
    L += ["## Checks", "", "```", json.dumps(res["checks"], indent=1), "```"]
    if res.get("handcheck"):
        L += ["", f"Hand-check: {res['handcheck']['agree']}/{res['handcheck']['read']} agree ({res['handcheck']['file']})."]
    (OUT / "equities-readability.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
