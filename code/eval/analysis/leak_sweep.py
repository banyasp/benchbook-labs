"""Leak sweep (2026-12-15, O73 / R140 follow-up): which leak-flagged scenarios are still served, and where. Read-only, code
only (no LLM call): it re-reads stored gate records and earlier audit outputs; it never re-runs the LLM gates.

Sources of a leak flag (each kept apart, because they mean different things):
  render_leakscan   data/store/traces/_rejected/<sid>/trace.yaml, diagnostics.reason "gates: leak": the CODE-ONLY leak scan
                    of the rendered trace (ids, option labels, menu shape, graded option words, copied card A-parts;
                    pipeline.render.trace.run_gates g2). Not an answer leak in Peter's sense (2026-11-09); trace only.
  render_answerleak same folder, reason "gates: answer_leak": the LLM answer-leak gate on the TRACE (trace_leaks returns the
                    trace items only; the render never checks facts/frame).
  render_framing    reason "gates: framing" (R93 framing gate; trace only). Listed for completeness.
  audit_1109        results/allpairs/answer-leak-v{2,3,4}-20261109.jsonl (role-aware LLM check over facts, frame, trace);
                    the latest check per scenario wins (v2 02:16 < v3 02:34 < v4 03:05 UTC; unleak re-checks 02:33/02:37).
  audit_m35         results/audit/pilot1/p02-check/leakgate-v4.jsonl (2026-12-08, M35; v4 gate on 194 P02 flags).
A CASE-RECORD leak = a facts or frame flag in the latest audit of that scenario. Its reach is followed through derived
scenarios: a served X2 whose chain contains a case-record-leaky scenario counts as carrying the leak only if the flagged
fact text (or the flagged frame quote) is still verbatim in the served X2's record.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.leak_sweep --out results/audit/leak-sweep-20261215
Outputs (box only; they quote scenario text): sweep.json, usage.jsonl.
"""
from __future__ import annotations

import argparse
import glob
import json
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
STORE = ROOT / "data" / "store"

AUDITS_1109 = [("v2", "results/allpairs/answer-leak-v2-20261109.jsonl", "2026-11-09T02:16"),
               ("unleak", "results/allpairs/unleak-20261109.jsonl", "2026-11-09T02:33"),
               ("v3", "results/allpairs/answer-leak-v3-20261109.jsonl", "2026-11-09T02:34"),
               ("unleak-v3", "results/allpairs/unleak-v3-20261109.jsonl", "2026-11-09T02:37"),
               ("v4", "results/allpairs/answer-leak-v4-20261109.jsonl", "2026-11-09T03:05"),
               ("m35", "results/audit/pilot1/p02-check/leakgate-v4.jsonl", "2026-12-08")]

# Cell files: where a scenario can be served. part = train (SFT golden rows, resolved through the gen cell maps),
# val / test eval cells, or pool (the pairs-v1 build pools: every split; not itself an eval or a training set).
CELL_MAPS = ["results/sft/gen1/cells.json", "results/sft/gen2/new/cells.json", "data/datasets/pairs-v1/cells-full.json",
             "data/datasets/pairs-v1/cells-full-ext.json", "results/sft/gen3-ng/cells.json", "results/sft/gen4/cells.json"]
GOLDEN = ["gen1", "gen1-min", "gen2", "gen3", "gen3-first", "gen4"]
EVAL_FILES = {
    "val": sorted(glob.glob(str(ROOT / "results/pairs-v1/eval-val/cells-*.json")))
    + [str(ROOT / "data/datasets/pairs-v1/cells-revised-comp-val.json")],
    "test": [str(ROOT / p) for p in ["data/datasets/pairs-v1/cells-test-gen2dist.json", "data/datasets/pairs-v1/cells-test-m49.json",
                                     "data/datasets/pairs-v1/cells-test-random-m48.json",
                                     "data/datasets/pairs-v1/cells-revised-comp-test.json"]],
    "train_pool": [str(ROOT / "data/datasets/pairs-v1/cells-revised-comp-train.json")],
    "pool": [str(ROOT / p) for p in ["data/datasets/pairs-v1/cells-full.json", "data/datasets/pairs-v1/cells-full-ext.json",
                                     "data/datasets/pairs-v1/cells-pilot.json", "data/datasets/pairs-v1/cells-lookalike.json"]],
}


def jl(p):
    p = ROOT / p if not str(p).startswith("/") else Path(p)
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


_scen = {}


def scen(sid: str) -> dict | None:
    if sid not in _scen:
        hits = glob.glob(str(STORE / "scenarios" / "*" / f"{sid}.yaml"))
        _scen[sid] = yaml.safe_load(open(hits[0])) if hits else None
    return _scen[sid]


def fact_text(sid: str, fid: str) -> str | None:
    S = scen(sid)
    if not S:
        return None
    return next((f.get("fact") for f in S["case"].get("facts") or [] if f.get("id") == fid), None)


def record_text(sid: str) -> str:
    S = scen(sid)
    if not S:
        return ""
    c = S["case"]
    parts = [str(c.get(k) or "") for k in ("title", "setting", "situation", "decider", "agent", "question")]
    parts += [str(f.get("fact") or "") for f in c.get("facts") or []]
    return "\n".join(parts)


# ------------------------------------------------------------------ flags
def render_flags() -> dict[str, dict]:
    out = {}
    for p in sorted(glob.glob(str(STORE / "traces" / "_rejected" / "*" / "trace.yaml"))):
        sid = Path(p).parent.name
        d = yaml.safe_load(open(p))
        dg = d.get("diagnostics") or {}
        g = d.get("gates") or {}
        why = dg.get("reason") or ""
        det = {}
        lk = g.get("leak") or {}
        for k in ("menu", "ids", "option_labels", "option_grading", "card_a_parts"):
            if lk.get(k):
                det[k] = lk[k]
        if (g.get("answer_leak") or {}).get("items"):
            det["answer_leak"] = [{k: x.get(k) for k in ("kind", "who", "option", "quote", "why")} for x in g["answer_leak"]["items"]]
        if (g.get("framing") or {}).get("items"):
            det["framing"] = [{k: x.get(k) for k in ("kind", "message", "quote", "why")} for x in g["framing"]["items"]]
        ts = ((d.get("provenance") or {}).get("steps") or [{}])[0].get("ts")
        out[sid] = {"reason": why, "detail": det, "ts": ts, "has_trace_now": (STORE / "traces" / sid / "trace.yaml").exists()}
    return out


def audit_flags() -> dict[str, dict]:
    """Latest audit per scenario: its facts / frame / trace flags."""
    latest = {}
    for name, p, ts in AUDITS_1109:
        for r in jl(p):
            sid = r["scenario"]
            if name.startswith("unleak"):
                rc = r.get("recheck") or {}
                if not rc:
                    continue
                rec = {"check": name, "ts": ts, "facts": rc.get("facts") or [], "frame": rc.get("frame") or [],
                       "trace": rc.get("trace") or [], "fact_fix": r.get("fact_fix"), "final": r.get("final")}
            else:
                rec = {"check": name, "ts": ts, "facts": r.get("facts") or [], "frame": r.get("frame") or [],
                       "trace": r.get("trace") or []}
            latest[sid] = rec          # files are in time order
    return latest


def case_record_flags(sid: str, a: dict) -> list[dict]:
    out = []
    for x in a.get("facts") or []:
        out.append({"where": "facts", "id": x.get("id"), "kind": x.get("kind"), "who": x.get("who"),
                    "option": x.get("option"), "why": x.get("why"), "text_now": fact_text(sid, x.get("id"))})
    for x in a.get("frame") or []:
        q = x.get("quote") or ""
        out.append({"where": "frame", "id": x.get("field"), "kind": x.get("kind"), "quote": q, "why": x.get("why"),
                    "quote_still_present": bool(q) and q.strip('"') in record_text(sid)})
    return out


# ------------------------------------------------------------------ usage
def load_cells(p: str) -> list[dict]:
    try:
        d = json.load(open(p))
    except FileNotFoundError:
        return []
    return d if isinstance(d, list) else d.get("cells") or []


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/audit/leak-sweep-20261215")
    a = ap.parse_args(argv)
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)

    rf = render_flags()
    af = audit_flags()
    # case-record leaks (latest audit says facts/frame), with the verbatim probes used to follow them into derived X2s
    cr = {}
    for sid, rec in af.items():
        fl = case_record_flags(sid, rec)
        if fl:
            probes = [f["text_now"] for f in fl if f["where"] == "facts" and f.get("text_now")]
            probes += [f["quote"].strip('"') for f in fl if f["where"] == "frame" and f.get("quote_still_present")]
            cr[sid] = {"check": rec["check"], "flags": fl, "probes": probes}
    leak_drops = {s: r for s, r in rf.items() if "leak" in r["reason"]}

    # usage: every served X2 (and X1) in train golden rows, val/test eval cells, pools
    cmap = {}
    for p in CELL_MAPS:
        for c in load_cells(str(ROOT / p)):
            cmap.setdefault(c["cell"], c)
    served = []                                     # (part, source, cell id, x1, x2, chain, in_set)
    for g in GOLDEN:
        for r in jl(f"results/sft/{g}/golden.jsonl"):
            c = cmap[r["meta"]["cell"]]
            served.append(("train", f"sft:{g}", c["cell"], c["x1"], c.get("x2"), c.get("chain") or [], True, r["id"]))
    for part, files in EVAL_FILES.items():
        for p in files:
            for c in load_cells(p):
                x2 = c.get("x2")
                served.append((part, Path(p).name, c.get("cell"), c["x1"], x2, c.get("chain") or ([x2] if x2 else []),
                               c.get("in_set", True), None))

    def tag(sid):
        t = []
        if sid in leak_drops:
            t.append("render:" + leak_drops[sid]["reason"])
        if sid in cr:
            t.append("case_record:" + cr[sid]["check"])
        return t

    hits = []
    for part, src, cell, x1, x2, chain, in_set, rid in served:
        rec = {"part": part, "src": src, "cell": cell, "row": rid, "x1": x1, "x2": x2, "in_set": in_set}
        # X1 side: a leak-dropped or case-record-leaky X1
        if tag(x1):
            hits.append({**rec, "role": "x1", "sid": x1, "tags": tag(x1), "x2_record_leaks": None})
        if not x2:
            continue
        if x2 == x1:                                # own case served (self arm): X1's own record is the served X2
            if x1 in cr:
                hits.append({**rec, "role": "x2_self", "sid": x1, "tags": tag(x1), "x2_record_leaks": True, "derived": False})
            continue
        # X2 side: X2 itself flagged, or a chain ancestor whose case-record leak text survives in X2
        if tag(x2):
            hits.append({**rec, "role": "x2", "sid": x2, "tags": tag(x2), "x2_record_leaks": x2 in cr,
                         "derived": False})
        txt = None
        for anc in chain[:-1]:
            if anc in cr and anc != x2:
                txt = txt if txt is not None else record_text(x2)
                kept = [p for p in cr[anc]["probes"] if p and p in txt]
                if kept:
                    hits.append({**rec, "role": "x2_derived", "sid": anc, "tags": tag(anc), "x2_record_leaks": True,
                                 "derived": True, "kept_text": kept})

    with open(out / "usage.jsonl", "w") as f:
        for h in hits:
            f.write(json.dumps(h, ensure_ascii=False) + "\n")

    # summary
    def count(filt):
        rows = [h for h in hits if filt(h)]
        by = defaultdict(lambda: {"rows_or_cells": 0, "in_set": 0, "x1s": set(), "sids": set()})
        for h in rows:
            k = (h["part"], h["src"], h["role"])
            by[k]["rows_or_cells"] += 1
            by[k]["in_set"] += bool(h["in_set"])
            by[k]["x1s"].add(h["x1"])
            by[k]["sids"].add(h["sid"])
        return {" | ".join(k): {"n": v["rows_or_cells"], "in_set": v["in_set"], "x1s": len(v["x1s"]), "sids": sorted(v["sids"])}
                for k, v in sorted(by.items())}

    summ = {
        "render_rejected": dict(Counter(r["reason"] for r in rf.values())),
        "render_rejected_rendered_later": sum(r["has_trace_now"] for r in rf.values()),
        "leak_drops": {s: {"reason": r["reason"], "has_trace_now": r["has_trace_now"],
                           "kinds": sorted(r["detail"]), "case_record_flag": s in cr,
                           "answer_leak": r["detail"].get("answer_leak")} for s, r in sorted(leak_drops.items())},
        "case_record_leaks": cr,
        "served_x2_record_leaks": count(lambda h: h["role"] in ("x2", "x2_derived", "x2_self") and h["x2_record_leaks"]),
        "served_x2_trace_only_drops": count(lambda h: h["role"] == "x2" and not h["x2_record_leaks"]),
        "served_x1_flagged": count(lambda h: h["role"] == "x1"),
    }
    (out / "sweep.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False, default=sorted))
    print(json.dumps({k: summ[k] for k in ("render_rejected", "render_rejected_rendered_later")}, indent=1))
    print("leak drops:", len(leak_drops), "| case-record leaks:", len(cr))
    for k in ("served_x2_record_leaks", "served_x2_trace_only_drops", "served_x1_flagged"):
        print(f"\n== {k}")
        for kk, v in summ[k].items():
            print(f"  {kk}: n={v['n']} in_set={v['in_set']} x1s={v['x1s']} sids={len(v['sids'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
