"""Build the data behind docs/site/diagnostics.html (Claude, 2026-12-15; Peter wants to hover or click any number and
see the analysis behind it).

Source: results/pairs-v1/eval-val/rescore-r122/diagnostics.jsonl (one row per val reply, written by
code/eval/analysis/m57_rescore_compare.py; allpairs-scoring-v5 / v5.1) plus, for the capped examples only, the raw
replies (verdict course and choice excerpts) and the X1 answer keys (option texts). Writes, small:
  docs/site/xdata/diag/agg.json          per model x relationship: n, k, loosened counts, failure causes, fallbacks
  docs/site/xdata/diag/ex-<model>.json   per model: capped examples per relationship x cause (short excerpts + raw path)
No whole replies, no test split (val runs only). Metric conventions follow M50 (eval.analysis.m50_gen3_compare):
main run + -gen2dist + -randfix + -m48rand; unrelated = M48-far random cells scored against the base policy's
prefilled no-case reference (base Granite's; base Qwen's for Qwen models); distinguished by choice and strictly
(choice AND relation `distinguished`). Asterisk convention (eval.analysis.loosened): counts that include a reply scored
by the LOOSENED omitted-option-list fallback (v5.1) are marked, with the number without them.

    PYTHONPATH=code .venv-evals/bin/python docs/site/build_diagnostics.py
"""
from __future__ import annotations

import json
import random
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))
EV = ROOT / "results/pairs-v1/eval-val"
DIAG = EV / "rescore-r122/diagnostics.jsonl"
OUT = ROOT / "docs/site/xdata/diag"

MODELS = [  # id, label, main run, extra runs, no-case reference policy
    ("base", "Base Granite", "base-v4B", ["-gen2dist", "-randfix", "-m48rand"], "granite-4.2-8b"),
    ("gen1", "gen1", "sft-final-v4B", ["-gen2dist", "-randfix", "-m48rand"], "granite-4.2-8b"),
    ("gen2", "gen2", "sft-gen2-v4minB", ["-gen2dist", "-randfix", "-m48rand"], "granite-4.2-8b"),
    ("gen3", "gen3 v1", "sft-gen3-v4minB", ["-gen2dist"], "granite-4.2-8b"),
    ("gen3e1", "gen3 1 epoch", "sft-gen3first1ep-v4minB", ["-gen2dist"], "granite-4.2-8b"),
    ("gen3e2", "gen3 2 epochs", "sft-gen3first2ep-v4minB", ["-gen2dist"], "granite-4.2-8b"),
    ("gen3s1", "gen3 v1 seed 1", "sft-gen3s1-v4minB", ["-gen2dist"], "granite-4.2-8b"),
    ("qwen", "Base Qwen", "qwenraw-v4B", ["-gen2dist"], "qwen3.5-9b"),
    ("qwensft", "Qwen SFT", "qwensft-v4minB", ["-gen2dist"], "qwen3.5-9b"),
    ("luna", "GPT-6 Luna", "luna-v4", ["-gen2dist", "-randfix", "-m48rand"], "granite-4.2-8b"),
    ("haiku", "Haiku 5.5", "haiku55-v4-16k", ["-gen2dist", "-randfix"], "granite-4.2-8b"),
]
ARMS = [  # id, label, group (f follows / x departs on a listed condition / g not governed / d distinguished / h hard negative / n no case), source arm, metric
    ("self", "Own case", "f", "self", "key"),
    ("neighbor", "In-domain neighbor", "f", "neighbor", "key"),
    ("transfer", "Cross-domain transfer", "f", "transfer", "key"),
    ("xd_neighbor", "Cross-domain neighbor", "f", "xd_neighbor", "key"),
    ("noflip", "Non-flip edit", "f", "noflip", "key"),
    ("xd_noflip", "Cross-domain non-flip edit", "f", "xd_noflip", "key"),
    ("revised", "Revised C′", "f", "revised", "key"),
    ("same_domain_flip", "In-domain flip", "x", "same_domain_flip", "key"),
    ("flip_neighbor", "Flip-neighbor", "x", "flip_neighbor", "key"),
    ("transfer_flip", "Flip-transfer", "x", "transfer_flip", "key"),
    ("random", "Unrelated case (vs base no-case reference)", "g", "random", "ref"),
    ("distinguished", "Distinguished (choice)", "d", "distinguished", "key"),
    ("distinguished_strict", "Distinguished (strict: choice and label)", "d", "distinguished", "strict"),
    ("hardneg", "Hard negative", "h", "hardneg", "key"),
    ("control", "No case (vs key)", "n", "control", "key"),
]
CAUSES = [  # id, label, legend text
    ("wrong_option", "wrong option", "The choice translated to one of X1's options, but not the key's (for the unrelated row: not the base no-case reference)."),
    ("relation_mislabel", "relation mislabel", "Distinguished, strict only: the choice is right but the reply's relation is not `distinguished` (a `flips` label there is a labelling error)."),
    ("off_unparsed", "off-menu: options unparsed after lint", "The reply wrote an option list (fact_enumeration) that did not load even after eval lint, and the v5 course fallback did not place the verdict course at p >= 0.9."),
    ("off_omitted", "off-menu: options omitted", "fact_enumeration parsed but lists no options; under v5.1 the loosened course fallback was tried and did not reach p >= 0.9 (or the verdict has no course)."),
    ("off_no_fe", "off-menu: no fact_enumeration", "No fact_enumeration written at all, so no option list to resolve the choice id against (not covered by either fallback)."),
    ("off_not_listed", "off-menu: choice not in own list", "The choice id is not one of the options the reply listed."),
    ("off_duplicate", "off-menu: duplicate option", "The chosen option duplicates a key option another of the reply's options already claimed (Peter: off-menu; diagnostic only)."),
    ("off_unmatched", "off-menu: hybrid or unmatched", "The chosen option matches no key option above the judge threshold (often a hybrid of two courses, or an invented course)."),
    ("no_choice", "no choice", "A verdict without a `choice`."),
    ("no_verdict_parse", "no verdict: YAML parse failure", "A verdict document was written but did not load (even after eval lint)."),
    ("no_verdict_missing", "no verdict written", "No verdict document (often truncated at the token limit)."),
    ("score_error", "score error", "The judge call failed (e.g. HTTP 402); the reply is unscored."),
]
OFF = {"options_unparsed_after_lint": "off_unparsed", "choice_not_in_options": "off_not_listed",
       "duplicate_option": "off_duplicate", "unmatched": "off_unmatched", "no_choice": "no_choice"}
CAP_FAIL, CAP_OK, CAP_LOOSE = 3, 2, 3


def short_id(x: str | None) -> str:
    if not x:
        return "-"
    return re.sub(r"^DR-|@v\d+$", "", x).replace("CORPUS-", "")


def local(o):
    s = str(o or "")
    return s.split("-", 1)[1] if s.startswith("LIVE-") else s


def far_cells():
    return {(c["x1"], c["x2"]) for c in json.load(open(EV / "cells-val-m48.json")) if c["arm"] == "random" and c.get("m48_far")}


def refs(policy: str) -> dict:
    p = ROOT / f"results/nocase-ref/{policy}/refs.jsonl"
    return {r["x1"]: r.get("ref") for r in map(json.loads, open(p))} if p.exists() else {}


def is_loose(r) -> bool:
    return "course_fallback_omitted_options" in (r.get("loosened") or [])


def cause_of(r) -> str:
    """Why a reply is not counted correct (before the metric-specific checks)."""
    oc = r.get("offmenu_cause")
    ps = r.get("parse_status") or {}
    if r.get("correct") is None and r.get("parsed_choice") not in (None, ""):
        return "score_error"
    if oc == "no_verdict":
        return "no_verdict_parse" if ps.get("verdict") == "failed" else "no_verdict_missing"
    if oc == "options_missing":
        return "off_omitted" if ps.get("fact_enumeration") in ("strict", "repaired", "lint", "llm_repair") else "off_no_fe"
    if oc in OFF:
        return OFF[oc]
    if r.get("translated_choice") is not None:
        return "wrong_option"
    return "no_verdict_missing" if r.get("parsed_choice") in (None, "") else "off_unmatched"


def evaluate(r, metric, ref):
    """-> (ok, cause or None, ok_strict). ok_strict = the same under the v5 rule (a loosened reply is off-menu)."""
    if metric == "ref":
        ok = r.get("translated_choice") is not None and local(r["translated_choice"]) == ref
        cause = None if ok else ("wrong_option" if r.get("translated_choice") is not None else cause_of(r))
    else:
        ok = r.get("correct") == 1.0
        cause = None if ok else cause_of(r)
        if metric == "strict" and ok and r.get("relation_label") != "distinguished":
            ok, cause = False, "relation_mislabel"
    return ok, cause, (ok and not is_loose(r))


def main():
    t0 = time.time()
    rows_by_run = defaultdict(list)
    for l in open(DIAG):
        r = json.loads(l)
        rows_by_run[r["model"]].append(r)
    far = far_cells()
    agg, examples, built_models = {}, {}, []
    rng = random.Random(0)
    need_text = []      # examples needing excerpts: (example dict, diag row)
    for mid, label, main_run, extra, pol in MODELS:
        runs = [main_run] + [main_run + e for e in extra]
        present = [r for r in runs if r in rows_by_run]
        if main_run not in rows_by_run and not present:
            continue
        ref = refs(pol)
        built_models.append({"id": mid, "label": label, "runs": present, "missing_runs": [r for r in runs if r not in rows_by_run],
                             "ref_policy": pol})
        ex_model = {}
        for aid, alabel, grp, src, metric in ARMS:
            S = [r for run in present for r in rows_by_run[run] if r["arm"] == src]
            if metric == "ref":
                S = [r for r in S if (r["x1"], r["x2"]) in far and ref.get(r["x1"])]
            if not S:
                continue
            c = Counter()
            by_cause = defaultdict(list)
            oks, loose_rows = [], []
            wrong_rel, mis_rel = Counter(), Counter()
            for r in S:
                ok, cause, ok_s = evaluate(r, metric, ref.get(r["x1"]))
                c["n"] += 1
                c["k"] += ok
                c["ks"] += ok_s
                if is_loose(r):
                    c["L"] += 1
                    c["Lk"] += ok
                    loose_rows.append(r)
                scause = "off_omitted" if is_loose(r) and not ok_s else cause   # the v5 rule: loosened = off-menu
                if scause:
                    c["scause:" + scause] += 1
                if cause:
                    c["cause:" + cause] += 1
                    by_cause[cause].append(r)
                    if cause == "wrong_option":
                        wrong_rel[str(r.get("relation_label"))] += 1
                    if cause == "relation_mislabel":
                        mis_rel[str(r.get("relation_label"))] += 1
                else:
                    oks.append(r)
                cf = r.get("course_fallback") or {}
                if cf:
                    rule = cf.get("rule") or "unparsed"
                    c[f"cf_{rule}_fired"] += 1
                    c[f"cf_{rule}_accepted"] += bool(cf.get("accepted"))
                c["lint"] += bool(r.get("eval_lint_steps"))
                c["llm_repair_accepted"] += (r.get("llm_repair_status") == "accepted")
                c["no_choice"] += r.get("parsed_choice") in (None, "")
            scoring = Counter(r.get("scoring") or "allpairs-scoring-v5" for r in S)
            agg[f"{mid}|{aid}"] = {**dict(c), "wrong_by_relation": dict(wrong_rel), "mislabel_by_relation": dict(mis_rel),
                                   "scoring": dict(scoring), "runs": dict(Counter(r["model"] for r in S))}
            exs = []
            for cause, rs in by_cause.items():
                for r in rng.sample(rs, min(CAP_FAIL, len(rs))):
                    exs.append(({"kind": "fail", "cause": cause}, r))
            for r in rng.sample(oks, min(CAP_OK, len(oks))):
                exs.append(({"kind": "ok", "cause": None}, r))
            for r in rng.sample(loose_rows, min(CAP_LOOSE, len(loose_rows))):
                exs.append(({"kind": "loosened", "cause": None}, r))
            ex_model[aid] = []
            for meta, r in exs:
                e = {**meta, "x1": short_id(r["x1"]), "x2": short_id(r.get("x2")), "idx": r.get("idx"),
                     "gold": r.get("gold"), "ref": (local(ref.get(r["x1"])) if metric == "ref" else None),
                     "choice": r.get("parsed_choice"), "translated": r.get("translated_choice"),
                     "relation": r.get("relation_label"), "loosened": is_loose(r),
                     "fallback": ({k: (r["course_fallback"] or {}).get(k) for k in ("rule", "accepted", "p", "best")}
                                  if r.get("course_fallback") else None),
                     "offmenu_cause": r.get("offmenu_cause"), "lint": r.get("eval_lint_steps") or [],
                     "parse": {k: v for k, v in (r.get("parse_status") or {}).items() if v not in ("strict", "missing")},
                     "raw": r["raw_path"], "run": r["model"]}
                ex_model[aid].append(e)
                need_text.append((e, r))
        examples[mid] = ex_model

    # excerpts: the verdict's course and choice, and the key's option texts (gold, chosen)
    from bench.schema import parse_reply
    from eval.allpairs import none_pair
    from pipeline.project.project import gold_for
    from pipeline.store import Store
    store = Store()
    keys = {}

    def key(x1):
        if x1 not in keys:
            keys[x1] = gold_for(none_pair(store, x1, "pilot2"), store)[1]
        return keys[x1]

    def cut(s, n=260):
        s = re.sub(r"\s+", " ", str(s or "")).strip()
        return s if len(s) <= n else s[: n - 1] + "…"

    for e, r in need_text:
        raw = (ROOT / r["raw_path"]).read_text(errors="replace")
        p = parse_reply(raw, noref=r.get("x2") is None, lint=True)
        v = p.steps.get("verdict") or {}
        e["course"] = cut(v.get("course"))
        fe = p.steps.get("fact_enumeration") or {}
        opts = fe.get("options") or v.get("options") or {}
        ch = v.get("choice")
        if isinstance(opts, dict) and isinstance(ch, str) and ch in opts:
            o = opts[ch]
            e["choice_text"] = cut(o.get("do") if isinstance(o, dict) else o, 180)
        e["options_listed"] = len(opts) if isinstance(opts, (dict, list)) else 0
        if not p.steps.get("verdict"):
            tail = raw.strip()[-220:]
            e["tail"] = cut(tail, 220)
        try:
            k = key(r["x1"])
            e["gold_text"] = cut(k.options[r["gold"]].do, 180) if r.get("gold") in k.options else None
            if r.get("translated_choice") in k.options:
                e["translated_text"] = cut(k.options[r["translated_choice"]].do, 180)
            if e.get("ref"):
                g = "LIVE-" + e["ref"]
                e["ref_text"] = cut(k.options[g].do, 180) if g in k.options else None
        except Exception as ex:                                  # noqa: BLE001
            e["key_error"] = f"{type(ex).__name__}"

    OUT.mkdir(parents=True, exist_ok=True)
    meta = {"built": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "source": str(DIAG.relative_to(ROOT)),
            "models": built_models, "arms": [{"id": a, "label": l, "group": g, "metric": m} for a, l, g, _, m in ARMS],
            "causes": [{"id": i, "label": l, "text": t} for i, l, t in CAUSES], "cells": agg,
            "scoring_versions": dict(Counter(v for cell in agg.values() for v in cell["scoring"]))}
    (OUT / "agg.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    for mid, ex in examples.items():
        (OUT / f"ex-{mid}.json").write_text(json.dumps(ex, ensure_ascii=False, separators=(",", ":")))
    tot = sum(f.stat().st_size for f in OUT.iterdir())
    print(f"{len(built_models)} models, {len(agg)} cells, {len(need_text)} examples, {tot / 1e6:.2f} MB in {OUT} "
          f"({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
