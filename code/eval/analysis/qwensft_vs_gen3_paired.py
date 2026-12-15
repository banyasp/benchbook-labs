"""M61 (Claude, 2026-12-15): Qwen 3.5 9B gen3 SFT on val, against Granite gen3 v1 on the same cells.

No LLM calls, no GPU. Reads samples.jsonl (allpairs-scoring-v5.1) of the val runs, the SFT data files and the
no-case references. `correct` includes the LOOSENED omitted-list course fallback (M59); results that use it carry `*`.

Subcommands (run from the repo root):
  lineage  : Qwen SFT rows vs Granite gen3 v1 rows (cells, arms, X1/X2, prompts, completions); split of every X1 and X2
             in a training row; val/test X1 families in training rows.
  paired   : per arm, paired counts (both right / only Qwen / only gen3 / both wrong) by (x1, x2, idx), and the
             difference in accuracy with a 95% bootstrap CI over X1 (4,000 resamples, seed 0). The random arm is also
             cross-scored against both no-case references (each run's reference is its own base model's).
  format   : parse_status, format repairs, eval_lint, off-menu causes, completion tokens, thinking, `options:` omitted.
  via      : `flips` replies whose choice differs from the cited would_change item's `then` (served-id space).
  digest   : one JSONL line per reply to read (every wrong reply in the flip arms, revised, self; 40 wrong random
             replies, seeded, wrong = choice != base-Qwen no-case reference; 4 correct per arm, seeded), with the served case's verdict and flip items, the R123
             back-flip audit status, and the no-case reference votes. Box only.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.qwensft_vs_gen3_paired lineage
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.qwensft_vs_gen3_paired paired  [--out ...md]
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.qwensft_vs_gen3_paired format  [--out ...md]
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.qwensft_vs_gen3_paired digest  [--out ...jsonl]
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.qwensft_vs_gen3_paired via     [--out ...md]
"""
from __future__ import annotations

import argparse
import json
import random
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
QWEN, GEN3, GEN3F, QRAW = "qwensft-v4minB", "sft-gen3-v4minB", "sft-gen3first1ep-v4minB", "qwenraw-v4B"
ARMS = ["self", "neighbor", "transfer", "xd_neighbor", "noflip", "xd_noflip", "revised",
        "same_domain_flip", "flip_neighbor", "transfer_flip", "random", "control"]
READ_ALL = ["same_domain_flip", "transfer_flip", "flip_neighbor", "revised", "self"]
REFS = {"qwen": ROOT / "results/nocase-ref/qwen3.5-9b/refs.jsonl",
        "granite": ROOT / "results/nocase-ref/granite-4.2-8b/refs.jsonl"}


def load(run):
    return [json.loads(l) for l in open(EV / run / "samples.jsonl") if l.strip()]


def key(r):
    return (r["phase"], r["x1"], r["x2"], r["idx"])


def local(o):
    s = str(o or "")
    return s.split("-", 1)[1] if s.startswith("LIVE-") else (s or None)


def refs(which):
    return {r["x1"]: r for r in map(json.loads, open(REFS[which]))}


# ---------------------------------------------------------------- lineage
def _split_index():
    idx = {}
    for l in open(ROOT / "data/datasets/pairs-v1/eligibility.jsonl"):
        r = json.loads(l)
        idx[r["id"]] = r["split"]
    return idx


def _scenario_path(sid):
    hits = list((ROOT / "data/store/scenarios").glob(f"*/{sid}.yaml"))
    return hits[0] if hits else None


def _split_of(sid, idx, cache={}):
    if sid in idx:
        return idx[sid]
    if sid not in cache:
        p = _scenario_path(sid)
        sp = None
        if p:
            for line in open(p):
                if line.startswith("split:"):
                    sp = line.split(":", 1)[1].strip()
                    break
        cache[sid] = {"dev": "val"}.get(sp, sp)
    return cache[sid]


def lineage(_a):
    def rows(p):
        return [json.loads(l) for l in open(p)]
    g = {r["id"]: r for r in rows(ROOT / "results/sft/gen3/sft.jsonl")}
    q = {r["id"]: r for r in rows(ROOT / "results/sft/gen3-qwen35/sft.jsonl")}
    gg = {json.loads(l)["id"] for l in open(ROOT / "results/sft/gen3/golden.jsonl")}
    qg = [json.loads(l) for l in open(ROOT / "results/sft/gen3-qwen35/golden.jsonl")]
    qgi = {r["id"] for r in qg}
    out = {"granite_rows": len(g), "qwen_rows": len(q), "granite_golden": len(gg), "qwen_golden": len(qgi),
           "ids_equal_sft": set(g) == set(q), "ids_equal_golden": gg == qgi,
           "golden_cells_equal_sft_cells": qgi == set(q)}
    same = Counter()
    for i, r in q.items():
        s = g.get(i)
        if s is None:
            same["missing_in_granite"] += 1
            continue
        for f in ("cell", "arm", "x1", "x2", "relation", "gold_choice"):
            same[f + ("_eq" if r[f] == s[f] else "_DIFF")] += 1
        same["prompt" + ("_eq" if r["prompt"] == s["prompt"] else "_DIFF")] += 1
        ng = r["arm"] in ("random", "lookalike")
        same[("ng_" if ng else "gov_") + "completion" + ("_eq" if r["completion"] == s["completion"] else "_DIFF")] += 1
        if ng:
            same["ng_target_choice_" + ("same" if r["target_choice"] == s["target_choice"] else "differs")] += 1
            same["ng_qwen_target_eq_key_" + str(local(r["target_choice"]) == local(r["gold_choice"]))] += 1
            same["ng_granite_target_eq_key_" + str(local(s["target_choice"]) == local(s["gold_choice"]))] += 1
    out["field_checks"] = dict(sorted(same.items()))
    out["qwen_arms"] = dict(Counter(r["arm"] for r in q.values()).most_common())
    out["qwen_sources"] = dict(Counter(r["source"] for r in q.values()).most_common())
    # golden prompts carry the Qwen template and an empty think block; completions carry no think block
    out["golden_prompt_im_start"] = sum(r["prompt_text"].startswith("<|im_start|>") for r in qg)
    out["golden_prompt_ends_empty_think"] = sum(r["prompt_text"].endswith("<think>\n\n</think>\n\n") for r in qg)
    out["golden_completion_has_think"] = sum("<think>" in r["completion"] for r in qg)
    # splits of every X1 / X2 in a training row
    idx = _split_index()
    sx1, sx2 = Counter(), Counter()
    fams_train = set()
    for r in q.values():
        sx1[_split_of(r["x1"], idx)] += 1
        if r.get("x2"):
            sx2[_split_of(r["x2"], idx)] += 1
        fams_train.add(r["family"])
    out["train_rows_x1_split"], out["train_rows_x2_split"] = dict(sx1), dict(sx2)
    val = json.load(open(EV / "cells-val-m48.json"))
    test = json.load(open(ROOT / "data/datasets/pairs-v1/cells-test-m49.json"))
    vx1 = {c["x1"] for c in val}
    tx1 = {c["x1"] for c in test}
    train_x = {r["x1"] for r in q.values()} | {r["x2"] for r in q.values() if r.get("x2")}
    out["val_x1"] = len(vx1)
    out["val_x1_in_train_rows"] = len(vx1 & train_x)
    out["test_x1"] = len(tx1)
    out["test_x1_in_train_rows"] = len(tx1 & train_x)
    fam = lambda sid: _family(sid)
    out["val_x1_families_in_train_rows"] = len({fam(x) for x in vx1} & fams_train)
    out["test_x1_families_in_train_rows"] = len({fam(x) for x in tx1} & fams_train)
    # val/test X1 ids anywhere in a training prompt text
    texts = [r["prompt_text"] for r in qg]
    out["val_or_test_x1_id_string_in_train_prompt"] = sum(any(x in t for t in texts) for x in vx1 | tx1)
    print(json.dumps(out, indent=1))


def _family(sid, cache={}):
    if sid not in cache:
        p = _scenario_path(sid)
        f = None
        if p:
            for line in open(p):
                if line.startswith("family:"):
                    f = line.split(":", 1)[1].strip()
                    break
        cache[sid] = f
    return cache[sid]


# ---------------------------------------------------------------- paired
def boot(diffs_by_x1, B=4000, seed=0):
    xs = list(diffs_by_x1)
    rng = random.Random(seed)
    means = []
    for _ in range(B):
        s = [diffs_by_x1[rng.choice(xs)] for _ in xs]
        means.append(sum(s) / len(s))
    means.sort()
    return means[int(0.025 * B)], means[int(0.975 * B) - 1]


def paired_table(A, B, arms, colA="correct", colB="correct", la="Qwen SFT", lb="gen3"):
    a = {key(r): r for r in A}
    b = {key(r): r for r in B}
    lines = [f"| arm | n | both right | only {la} | only {lb} | both wrong | {la} | {lb} | diff (pts) | 95% CI by X1 |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for arm in arms:
        ks = sorted(k for k in a if k[0] == arm and k in b)
        if not ks:
            continue
        c = Counter()
        per = defaultdict(list)
        star = ""
        for k in ks:
            x, y = bool(a[k][colA] if not callable(colA) else colA(a[k])), \
                bool(b[k][colB] if not callable(colB) else colB(b[k]))
            if not callable(colA) and (a[k].get("loosened") or b[k].get("loosened")) and \
                    (a[k]["correct"] != a[k]["correct_without_loosened"] or b[k]["correct"] != b[k]["correct_without_loosened"]):
                star = "*"
            c[(x, y)] += 1
            per[k[1]].append(x - y)
        n = len(ks)
        d = {x1: sum(v) / len(v) for x1, v in per.items()}
        lo, hi = boot(d)
        ra, rb = c[(True, True)] + c[(True, False)], c[(True, True)] + c[(False, True)]
        lines.append(f"| {arm}{star} | {n} | {c[(True, True)]} | {c[(True, False)]} | {c[(False, True)]} | "
                     f"{c[(False, False)]} | {ra}/{n} ({100*ra/n:.1f}%) | {rb}/{n} ({100*rb/n:.1f}%) | "
                     f"{100*(ra-rb)/n:+.1f} | [{100*lo:+.1f}, {100*hi:+.1f}] (X1 n={len(d)}) |")
    return lines


def paired(a):
    Q, G, GF = load(QWEN), load(GEN3), load(GEN3F)
    arms = [x for x in ARMS if x != "control"]
    L = ["# Qwen SFT vs Granite gen3 on the same val cells (allpairs-scoring-v5.1)", "",
         "Paired by (arm, x1, x2, idx); k = 4. `*` = at least one reply in the arm scored correct only through the "
         "LOOSENED omitted-list fallback. CI: 95% bootstrap over X1 (4,000 resamples, seed 0) of the per-X1 mean "
         "difference. Code: `eval.analysis.qwensft_vs_gen3_paired paired`.", "",
         "## Qwen SFT vs gen3 v1 (sft-gen3-v4minB)", ""]
    L += paired_table(Q, G, arms)
    L += ["", "## Qwen SFT vs gen3-first 1 epoch (sft-gen3first1ep-v4minB)", ""]
    L += paired_table(Q, GF, arms, lb="gen3first1ep")
    # the gen2-distance cells (cells-val-gen2dist.json; no control, scored against the cell key as recorded)
    def load2(run):
        p = EV / run / "samples.jsonl"
        return [json.loads(l) for l in open(p) if l.strip()] if p.exists() else []
    Q2, G2 = load2(QWEN + "-gen2dist"), load2(GEN3 + "-gen2dist")
    if Q2 and G2:
        L += ["", "## gen2-distance cells (qwensft-v4minB-gen2dist vs sft-gen3-v4minB-gen2dist; random arm vs the answer key "
              "as scored)", ""]
        L += paired_table(Q2, G2, sorted({r["phase"] for r in Q2}))
        L += ["", "Distinguished strictly (choice correct AND relation `distinguished`; a `flips` label is a labelling "
              "error, Peter 2026-12-12), and relation labels:", ""]
        for nm, R in (("Qwen SFT", Q2), ("gen3 v1", G2)):
            xs = [r for r in R if r["phase"] == "distinguished"]
            st = sum(bool(r["correct"]) and r.get("model_relation") == "distinguished" for r in xs)
            rel = Counter(r.get("model_relation") for r in xs)
            L.append(f"- {nm}: strict {st}/{len(xs)} ({100*st/len(xs):.1f}%); labels {dict(rel.most_common())}")
    # random arm: each run is scored against ITS OWN base model's no-case reference. Cross-score both ways.
    rq, rg = refs("qwen"), refs("granite")
    L += ["", "## Random arm: references", ""]
    qr = [r for r in Q if r["phase"] == "random"]
    gr = [r for r in G if r["phase"] == "random"]
    gfr = [r for r in GF if r["phase"] == "random"]
    x1s = sorted({r["x1"] for r in qr})
    agree = sum(rq[x]["ref"] == rg[x]["ref"] for x in x1s if x in rq and x in rg)
    L.append(f"- Base Qwen and base Granite no-case references agree on {agree}/{len(x1s)} val random-arm X1s.")
    L.append(f"- Key used by the scorer: Qwen SFT gold == Qwen ref on "
             f"{sum(local(r['gold_choice']) == rq[r['x1']]['ref'] for r in qr)}/{len(qr)} replies; "
             f"gen3 gold == Granite ref on {sum(local(r['gold_choice']) == rg[r['x1']]['ref'] for r in gr)}/{len(gr)}.")
    for nm, ref in (("qwen", rq), ("granite", rg)):
        sa = [ref[x]["self_agreement"] for x in x1s if x in ref]
        ties = sum(bool(ref[x].get("tie")) for x in x1s if x in ref)
        key_eq = sum(ref[x]["ref"] == local(ref[x].get("key")) for x in x1s if x in ref)
        L.append(f"- {nm} reference: mean self-agreement {statistics.mean(sa):.3f} over {len(sa)} X1s "
                 f"(ceiling of a perfect case-ignorer); ties {ties}; ref == answer key on {key_eq}/{len(sa)}.")
    L += ["", "Cross-scored (choice == reference; off-menu / no choice = wrong):", "",
          "| run | vs base-Qwen ref | vs base-Granite ref | vs answer key | labelled not_governed |", "|---|---|---|---|---|"]
    for nm, rs in (("Qwen SFT", qr), ("gen3 v1", gr), ("gen3first1ep", gfr),
                   ("base Qwen (qwenraw-v4B)", [r for r in load(QRAW) if r["phase"] == "random"])):
        n = len(rs)
        cq = sum(local(r["translated_choice"]) == rq[r["x1"]]["ref"] for r in rs)
        cg = sum(local(r["translated_choice"]) == rg[r["x1"]]["ref"] for r in rs)
        ck = sum(local(r["translated_choice"]) == local(rq[r["x1"]]["key"]) for r in rs)
        ng = sum(r.get("model_relation") == "not_governed" for r in rs)
        nm += "*" if any(r["correct"] != r["correct_without_loosened"] for r in rs) else ""
        L.append(f"| {nm} | {cq}/{n} ({100*cq/n:.1f}%) | {cg}/{n} ({100*cg/n:.1f}%) | {ck}/{n} ({100*ck/n:.1f}%) | "
                 f"{ng}/{n} ({100*ng/n:.1f}%) |")
    L += ["", "(translated_choice includes the LOOSENED omitted-list fallback where it fired: `*` rows. NOTE: the "
          "samples' own `correct` on the random arm is scored against the ANSWER KEY (cell key_source x1_gold), not the "
          "no-case reference the rule asks for (Peter 2026-12-12/13, R118); the reference columns above are the rule's.)", "",
          "Paired random arm with BOTH runs scored against the base-Qwen reference, then both against the base-Granite "
          "reference:", ""]
    for nm, ref in (("qwen ref", rq), ("granite ref", rg)):
        f = lambda r, ref=ref: local(r["translated_choice"]) == ref[r["x1"]]["ref"]
        L.append(f"{nm}:")
        L.append("")
        L += paired_table(qr, gr, ["random"], colA=f, colB=f)
        L.append("")
    # relation labels per arm
    L += ["## Relation labels per arm (model_relation)", "", "| arm | run | follows | flips | distinguished | not_governed | none |",
          "|---|---|---|---|---|---|---|"]
    for arm in arms:
        for nm, R in (("Qwen SFT", Q), ("gen3 v1", G)):
            c = Counter(r.get("model_relation") for r in R if r["phase"] == arm)
            L.append(f"| {arm} | {nm} | {c['follows']} | {c['flips']} | {c['distinguished']} | {c['not_governed']} | {c[None]} |")
    # random-arm wrongs (vs each run's own base reference): what did the base reference samples say?
    L += ["", "## Random arm: wrong replies against the run's own base reference, by what the base samples chose", "",
          "| run (reference) | wrong | off-menu / no choice | choice = answer key (overlaps next) | base chose it in >= 1 "
          "of 5 samples | base never chose it |", "|---|---|---|---|---|---|"]
    for nm, rs, ref in (("Qwen SFT (base-Qwen ref)", qr, rq), ("gen3 v1 (base-Granite ref)", gr, rg),
                        ("gen3first1ep (base-Granite ref)", gfr, rg)):
        w = [r for r in rs if local(r["translated_choice"]) != ref[r["x1"]]["ref"]]
        om = [r for r in w if not r["translated_choice"]]
        ch = [r for r in w if r["translated_choice"]]
        kk = sum(local(r["translated_choice"]) == local(ref[r["x1"]]["key"]) for r in ch)
        mn = sum(ref[r["x1"]]["votes"].get(local(r["translated_choice"]), 0) > 0 for r in ch)
        L.append(f"| {nm} | {len(w)}/{len(rs)} | {len(om)} | {kk} | {mn} | {len(ch) - mn} |")
    # flip arms split by the R123 back-flip audit (flag only; O69)
    cells = {(c["arm"], c["x1"], c["x2"]): c["cell"] for c in json.load(open(EV / "cells-val-m48.json"))}
    bf = {c["cell"]: c["status"] for c in json.load(open(ROOT / "results/revcomp/backflip-audit/cells.json"))}
    L += ["", "## Flip arms by the R123 back-flip audit (status of the served flip's back-flip in X1's facts)", "",
          "| arm | back-flip | n replies | Qwen SFT | gen3 v1 | gen3first1ep |", "|---|---|---|---|---|---|"]
    for arm in ("same_domain_flip", "flip_neighbor", "transfer_flip"):
        for st in ("ok", "flagged"):
            row = []
            for R in (Q, G, GF):
                xs = [r for r in R if r["phase"] == arm and bf.get(cells.get((arm, r["x1"], r["x2"]))) == st]
                c = sum(bool(r["correct"]) for r in xs)
                row.append((c, len(xs)))
            n = row[0][1]
            L.append(f"| {arm} | {st} | {n} | " + " | ".join(f"{c}/{m} ({100*c/max(m,1):.1f}%)" for c, m in row) + " |")
    # wrong replies by the relation the model wrote
    L += ["", "## Wrong replies by the model's relation label", "", "| arm | Qwen SFT | gen3 v1 |", "|---|---|---|"]
    for arm in arms:
        cols = []
        for R in (Q, G):
            c = Counter(str(r.get("model_relation")) + ("/off-menu" if r.get("off_menu") else "")
                        for r in R if r["phase"] == arm and not r["correct"])
            cols.append(", ".join(f"{k} {v}" for k, v in c.most_common()) or "-")
        L.append(f"| {arm} | " + " | ".join(cols) + " |")
    out = Path(a.out or EV / QWEN / "paired-vs-gen3.md")
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


# ---------------------------------------------------------------- format
def _fact_enum(raw):
    for doc in re.split(r"\n---\s*\n", raw):
        if re.search(r"^kind:\s*fact_enumeration", doc, re.M):
            return doc
    return None


def format_(a):
    L = ["# Format health, val (allpairs-scoring-v5.1)", "", "Code: `eval.analysis.qwensft_vs_gen3_paired format`.", ""]
    for run in (QRAW, QWEN, GEN3):
        R = load(run)
        case = [r for r in R if r["phase"] != "control"]
        L += [f"## {run} ({len(R)} replies; {len(case)} with a case)", ""]
        ps = Counter()
        for r in case:
            for step, st in (r.get("parse_status") or {}).items():
                ps[(step, st)] += 1
        steps = sorted({s for s, _ in ps})
        L.append("- parse_status (case arms): " + "; ".join(
            f"{s} " + ", ".join(f"{st} {ps[(s, st)]}" for st in sorted({st for s2, st in ps if s2 == s})) for s in steps))
        fr = Counter(x for r in case for x in (r.get("format_repairs") or []))
        L.append(f"- replies with any format repair: {sum(bool(r.get('format_repairs')) for r in case)}/{len(case)}; "
                 f"by step: {dict(fr.most_common())}")
        el = Counter(str(x.get('rule') if isinstance(x, dict) else x)[:60] for r in case for x in (r.get("eval_lint") or []))
        L.append(f"- replies with eval_lint: {sum(bool(r.get('eval_lint')) for r in case)}/{len(case)}; {dict(el.most_common(8))}")
        L.append(f"- off-menu: {sum(bool(r.get('off_menu')) for r in case)}/{len(case)}; causes "
                 f"{dict(Counter(r.get('offmenu_cause') for r in case if r.get('off_menu') or r.get('offmenu_cause')).most_common())}")
        L.append(f"- loosened fallback used: {sum(r['correct'] != r['correct_without_loosened'] for r in case)}; "
                 f"course_fallback set: {sum(bool(r.get('course_fallback')) for r in case)}")
        L.append(f"- finish_reason: {dict(Counter(r.get('finish_reason') for r in R))}")
        ct = [r["tokens"]["completion"] for r in case if r.get("tokens") and r["tokens"].get("completion")]
        L.append(f"- completion tokens (case arms): median {statistics.median(ct):.0f}, mean {statistics.mean(ct):.0f}, "
                 f"max {max(ct)}")
        omit = think = nonempty_think = 0
        chars = []
        for r in case:
            raw = open(EV / run / r["raw_path"]).read()
            chars.append(len(raw))
            if "<think>" in raw:
                think += 1
                m = re.search(r"<think>(.*?)</think>", raw, re.S)
                if m and m.group(1).strip():
                    nonempty_think += 1
            fe = _fact_enum(raw)
            if fe is not None and not re.search(r"^options:", fe, re.M):
                omit += 1
        L.append(f"- raw contains `<think>`: {think}/{len(case)}; non-empty think content: {nonempty_think}/{len(case)}")
        L.append(f"- fact_enumeration present but no `options:` block: {omit}/{len(case)}")
        L.append(f"- raw reply characters (case arms; tokenizer-free): median {statistics.median(chars):.0f}, "
                 f"mean {statistics.mean(chars):.0f}")
        L.append(f"- finish_reason length by arm: {dict(Counter(r['phase'] for r in R if r.get('finish_reason') == 'length'))}")
        ctl = [r for r in R if r["phase"] == "control"]
        if ctl:
            L.append(f"- control (no case): no verdict {sum(r.get('offmenu_cause') == 'no_verdict' for r in ctl)}/{len(ctl)}; "
                     f"steps present: {dict(Counter(s for r in ctl for s, st in r['parse_status'].items() if st != 'missing'))}")
        L.append("")
    out = Path(a.out or EV / QWEN / "format-health.md")
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


# ---------------------------------------------------------------- digest
def _case(sid):
    p = _scenario_path(sid)
    if not p:
        return {}
    d = yaml.safe_load(open(p))
    c = d.get("case", {})
    fc = c.get("flip_conditions") or {}
    opts = {k: (v.get("do") if isinstance(v, dict) else v) for k, v in (c.get("options") or {}).items()}
    return {"verdict": (c.get("verdict") or {}).get("choice"), "options": opts,
            "would_change": [{"id": w.get("id"), "if": w.get("if"), "then": w.get("then")} for w in fc.get("would_change") or []],
            "perm": ((d.get("lineage") or {}).get("detail") or {}).get("option_permutation")}


def _docs(raw):
    out = {}
    for doc in re.split(r"\n---\s*\n", raw.split("</think>", 1)[-1]):
        m = re.search(r"^kind:\s*(\w+)", doc, re.M)
        if m:
            out[m.group(1)] = doc.strip()
    return out


def digest(a):
    Q, G = load(QWEN), load(GEN3)
    gi = {key(r): r for r in G}
    cells = {(c["arm"], c["x1"], c["x2"]): c for c in json.load(open(EV / "cells-val-m48.json"))}
    bf = {c["cell"]: c for c in json.load(open(ROOT / "results/revcomp/backflip-audit/cells.json"))}
    cls = defaultdict(list)
    for l in open(ROOT / "results/revcomp/backflip-audit/classify.jsonl"):
        r = json.loads(l)
        cls[r["xf"]].append(r["class"])
    rq = refs("qwen")
    rng = random.Random(0)
    pick = []
    for arm in [x for x in ARMS if x != "control"]:
        rs = [r for r in Q if r["phase"] == arm]
        ok = (lambda r: local(r["translated_choice"]) == rq[r["x1"]]["ref"]) if arm == "random" else \
            (lambda r: bool(r["correct"]))
        wrong = [r for r in rs if not ok(r)]
        right = [r for r in rs if ok(r)]
        if arm in READ_ALL:
            pick += [("wrong", r) for r in wrong]
        elif arm == "random":
            pick += [("wrong", r) for r in rng.sample(wrong, min(40, len(wrong)))]
        pick += [("right", r) for r in rng.sample(right, min(4, len(right)))]
        if arm in ("transfer_flip", "random"):   # paired disagreements with gen3 (each run under its own key)
            rg_ = refs("granite")
            gok = (lambda g: local(g.get("translated_choice")) == rg_[g["x1"]]["ref"]) if arm == "random" else \
                (lambda g: bool(g.get("correct")))
            for r in rs:
                g = gi.get(key(r))
                if g is not None and ok(r) != gok(g):
                    pick.append(("onlyQ" if ok(r) else "onlyG", r))
    out = Path(a.out or EV / QWEN / "read" / "digest.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        for tag, r in pick:
            c = cells.get((r["phase"], r["x1"], r["x2"]), {})
            b = bf.get(c.get("cell"), {})
            raw = open(EV / QWEN / r["raw_path"]).read()
            d = _docs(raw)
            g = gi.get(key(r), {})
            rec = {"tag": tag, "sample_id": r["sample_id"], "arm": r["phase"], "cell": c.get("cell"),
                   "x1": r["x1"], "x2": r["x2"], "key": local(r["gold_choice"]), "key_source": c.get("key_source"),
                   "x2_gold": c.get("x2_gold"), "phi": c.get("phi"),
                   "choice": local(r["translated_choice"]), "parsed": r["parsed_choice"],
                   "relation": r.get("model_relation"), "via_match": (r.get("scores") or {}).get("via_match"),
                   "off_menu": r.get("off_menu"), "offmenu_cause": r.get("offmenu_cause"),
                   "gen3_choice": local(g.get("translated_choice")), "gen3_correct": g.get("correct"),
                   "gen3_relation": g.get("model_relation"),
                   "backflip": b.get("status"), "backflip_why": b.get("why"), "backflip_class": cls.get(b.get("xf"), []),
                   "served": _case(r["x2"]) if r["x2"] else {}, "x1_options": _case(r["x1"]).get("options"),
                   "nocase_ref": ({k: rq[r["x1"]][k] for k in ("ref", "votes", "self_agreement", "key")}
                                  if r["phase"] == "random" and r["x1"] in rq else None),
                   "applicability": d.get("applicability", "")[:1500], "verdict": d.get("verdict", "")[:1200],
                   "raw_path": str(EV / QWEN / r["raw_path"])}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"{len(pick)} replies -> {out}; by (tag, arm): "
          f"{dict(Counter((t, r['phase']) for t, r in pick))}")


# ---------------------------------------------------------------- via
def _via_check(run_dir, r, wc_cache={}):
    """Self-consistency of a `flips` reply in served-id space: the agent's choice, mapped through its own
    fact_mapping options map (LIVE-Ox -> REF1-Oy), must equal the cited would_change item's `then` (Oy). The scorer's
    via_consistent cannot do this today: it looks the cited id up as `REF1-flipN` among the served card's raw ids
    (`flipN`), so every flips reply is 'invalid via' -> 0 (R138). Returns (status, detail).
    CORRECTION 2026-12-15 4:06 PM ET (AAR): that mechanism is wrong. Served ids are stored prefixed. The eval scores
    with served=None (eval.allpairs.score_full), so served_would_change is empty. See R138 History."""
    raw = open(run_dir / r["raw_path"]).read()
    d = _docs(raw)
    try:
        v = yaml.safe_load(d.get("verdict", "")) or {}
        fm = yaml.safe_load(d.get("fact_mapping", "")) or {}
    except Exception:
        return "unparsable", None
    via = v.get("via")
    vias = [str(x) for x in (via if isinstance(via, list) else [via]) if x not in (None, "", "null")]
    if not vias:
        return "no via", None
    if r["x2"] not in wc_cache:
        wc_cache[r["x2"]] = {w["id"]: w["then"] for w in _case(r["x2"]).get("would_change", [])}
    wc = wc_cache[r["x2"]]
    strip = lambda x: re.sub(r"^REF\d*-", "", str(x or "").strip())
    thens = [wc.get(strip(x)) for x in vias]
    if any(t is None for t in thens):
        return "via not a would_change id", vias
    amap = fm.get("options") if isinstance(fm.get("options"), dict) else {}
    mapped = strip(amap.get(str(v.get("choice")))) if amap.get(str(v.get("choice"))) else None
    if mapped is None:
        return "choice not in own options map", None
    return ("consistent" if all(t == mapped for t in thens) else "choice != then"), (mapped, thens)


def via(a):
    L = ["# `flips` replies: does the choice equal the cited would_change item's `then`? (served-id space)", "",
         "Agent choice -> its own fact_mapping options map -> served option, vs the cited item's `then`. Code: "
         "`eval.analysis.qwensft_vs_gen3_paired via`. The scorer's own via_consistent is 0 ('invalid via') on every "
         "flips reply in these runs (R138)." " Cause (corrected 2026-12-15): the eval scores without the served case.", "",
         "| run | arm | flips replies | consistent | choice != then | other (no via / bad id / unmapped) | "
         "wrong replies among choice != then |", "|---|---|---|---|---|---|---|"]
    for run in (QWEN, GEN3, GEN3F):
        R = load(run)
        for arm in ("same_domain_flip", "flip_neighbor", "transfer_flip", "self", "neighbor", "transfer", "xd_neighbor",
                    "noflip", "xd_noflip", "revised"):
            xs = [r for r in R if r["phase"] == arm and r.get("model_relation") == "flips"]
            if not xs:
                continue
            c = Counter()
            wrong_mis = 0
            for r in xs:
                st, _ = _via_check(EV / run, r)
                c[st] += 1
                if st == "choice != then" and not r["correct"]:
                    wrong_mis += 1
            other = len(xs) - c["consistent"] - c["choice != then"]
            L.append(f"| {run} | {arm} | {len(xs)} | {c['consistent']} | {c['choice != then']} | {other} | {wrong_mis} |")
    out = Path(a.out or EV / QWEN / "via-consistency.md")
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["lineage", "paired", "format", "digest", "via"])
    ap.add_argument("--out")
    a = ap.parse_args()
    {"lineage": lineage, "paired": paired, "format": format_, "digest": digest, "via": via}[a.cmd](a)


if __name__ == "__main__":
    main()
