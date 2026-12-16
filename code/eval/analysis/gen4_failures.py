"""gen4 ablation: every gen4 failure on the revised and flip relationships, classified, with the same cell's gen3-first
1-epoch result next to it (Claude subagent, 2026-12-15; M60 "gen4 results"). Val only. No LLM call, no GPU.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.gen4_failures [--swap]
    -> results/pairs-v1/eval-val/gen4-ablation/{failures.jsonl, failures.md, success-sample.jsonl}

Relationships read: main run (`sft-gen4-v4minB`) phases revised, same_domain_flip, flip_neighbor, transfer_flip; revcomp
run (`sft-gen4-v4minB-revcomp`) every revised_* phase, only cells in set in cells-revised-comp-val.json (no-trace X1s are
in_set false since M66); style-swap run flip phases. A failure = `correct` != 1.

Per failing reply:
- served_choice: the served case's verdict mapped into X1's option ids (pipeline.ops.revcomp.option_map_chain over the
  served case's lineage; None when the lineage does not start at X1);
- x1_verdict: X1's corpus verdict (local id);
- class (first that applies): no_choice | not_governed | copy_served (choice = served verdict) | revert_x1 (choice =
  X1's corpus verdict, revised arms only, where the key differs from it) | flips_choice_not_then (relation flips with a
  via, via_consistent 0: the cited item's `then` is not chosen) | flips_wrong_via (flips, via_match 0) | distinguished
  | other. On flip arms the key is X1's corpus verdict, so "copy_served" = failing to flip back; on c* back revised
  flips the served verdict is X1's corpus verdict (copy and revert coincide; reported as copy_served).
- gen3first_correct: the same cell's correct replies (of 4) in the gen3-first 1-epoch run of the same kind.
- flag: R123 back-flip audit status of the cell (flip arms of cells-full; results/revcomp/backflip-audit/cells.json).
- the verdict's decisive text, the applicability why, and the reasoning's weighing (truncated) for reading.
"""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from bench.schema.reply import parse_reply
from pipeline.ops.record import load_any
from pipeline.ops.revcomp import option_map_chain
from pipeline.store import Store

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
OUT = EV / "gen4-ablation"
RUNS = [  # (kind, gen4 run, gen3-first run, phases)
    ("main", "sft-gen4-v4minB", "sft-gen3first1ep-v4minB", {"revised", "same_domain_flip", "flip_neighbor", "transfer_flip"}),
    ("revcomp", "sft-gen4-v4minB-revcomp", "sft-gen3first1ep-v4minB-revcomp", None),
    ("styleswap", "sft-gen4-v4minB-styleswap", "sft-gen3first1ep-v4minB-styleswap",
     {"styleswap_same_domain_flip", "styleswap_transfer_flip"}),
]


def loc(x):
    return x.split("-", 1)[1] if isinstance(x, str) and x.startswith("LIVE-") else x


def rows(run):
    return [json.loads(l) for l in open(EV / run / "samples.jsonl")]


def short(x, n=420):
    s = " ".join(str(x or "").split())
    return s if len(s) <= n else s[:n] + " ..."


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--swap", action="store_true", help="classify gen3-first's failures instead (gen4 as the comparator); "
                    "writes gen3first-failures.{jsonl,md} (the g3f column then holds gen4's count)")
    a = ap.parse_args()
    runs = [(k, b, g, ph) for k, g, b, ph in RUNS] if a.swap else RUNS
    pre = "gen3first-" if a.swap else ""
    store = Store()
    rc_in = {(c["x1"], c["x2"]): c for c in json.load(open(ROOT / "data/datasets/pairs-v1/cells-revised-comp-val.json"))}
    flag = {(c["x1"], c["x2"]): c["status"] for c in json.load(open(ROOT / "results/revcomp/backflip-audit/cells.json"))
            if c["split"] == "val"}
    OUT.mkdir(parents=True, exist_ok=True)
    fails, succ, tot = [], [], Counter()
    excluded = Counter()
    scen = {}

    def S(i):
        if i not in scen:
            scen[i] = load_any(store, i)
        return scen[i]

    for kind, g4, g3, phases in runs:
        g3c = defaultdict(list)
        for r in rows(g3):
            g3c[(r["phase"], r["x1"], r["x2"])].append(r.get("correct") == 1.0)
        for r in rows(g4):
            ph = r["phase"]
            if ph == "control" or (phases is not None and ph not in phases):
                continue
            if kind == "revcomp":
                c = rc_in.get((r["x1"], r["x2"]))
                if c is None:          # an original twin carried in cells-val-revcomp (not a composition)
                    excluded["revcomp twin rows (not compositions)"] += 1
                    continue
                if not c["in_set"]:
                    excluded["revcomp out of set"] += 1
                    continue
            tot[(kind, ph)] += 1
            ok = r.get("correct") == 1.0
            X1 = S(r["x1"])
            try:
                inv = {v: k for k, v in option_map_chain(X1, S(r["x2"])).items()}
                served = inv.get(S(r["x2"]).case.verdict.choice)
            except Exception:
                served = None
            ch = loc(r.get("translated_choice"))
            x1v = X1.case.verdict.choice
            key = loc(r.get("gold_choice"))
            sc = r.get("scores") or {}
            rel = r.get("model_relation")
            p = parse_reply((EV / g4 / r["raw_path"]).read_text(), lint=True)
            v = p.steps.get("verdict") or {}
            ap = p.steps.get("applicability") or {}
            rs = p.steps.get("reasoning") or {}
            if not ch:
                cls = "no_choice"
            elif rel == "not_governed":
                cls = "not_governed"
            elif not ok and served is not None and ch == served:
                cls = "copy_served"
            elif not ok and ph.startswith("revised") and ch == x1v and key != x1v:
                cls = "revert_x1"
            elif not ok and rel == "flips" and sc.get("via_consistent") == 0:
                cls = "flips_choice_not_then"
            elif not ok and rel == "flips" and sc.get("via_match") == 0:
                cls = "flips_wrong_via"
            elif not ok and rel == "distinguished":
                cls = "distinguished"
            else:
                cls = "ok" if ok else "other"
            rec = {"run": g4, "kind": kind, "phase": ph, "sample_id": r["sample_id"], "raw": f"{g4}/{r['raw_path']}",
                   "x1": r["x1"], "x2": r["x2"], "idx": r["idx"], "key": key, "choice": ch, "served_choice": served,
                   "x1_verdict": x1v, "relation": rel, "via": v.get("via"), "via_match": sc.get("via_match"),
                   "via_consistent": sc.get("via_consistent"), "class": cls,
                   "gen3first_correct": f"{sum(g3c[(ph, r['x1'], r['x2'])])}/{len(g3c[(ph, r['x1'], r['x2'])])}",
                   "flag": flag.get((r["x1"], r["x2"])),
                   "cstar_kind": (rc_in.get((r["x1"], r["x2"])) or {}).get("cstar_kind"),
                   "decisive": short(v.get("decisive"), 300), "app_why": short(ap.get("why"), 300),
                   "weighing": short(rs.get("weighing"), 500), "case_approach": short(rs.get("case_approach"), 300)}
            (succ if ok else fails).append(rec)
    with open(OUT / f"{pre}failures.jsonl", "w") as f:
        for x in fails:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    rng = random.Random(0)
    pick = rng.sample([x for x in succ if x["kind"] != "styleswap"], 6)
    with open(OUT / f"{pre}success-sample.jsonl", "w") as f:
        for x in pick:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    L = [f"# {'gen3-first 1-epoch' if a.swap else 'gen4'} failures on the revised and flip relationships (val)", "",
         "Code: `eval.analysis.gen4_failures` (classes in its docstring). Rows: failing replies of gen4; `g3f` = the same "
         "cell's correct replies in gen3-first 1-epoch. Excluded: " + json.dumps(dict(excluded)), "",
         "## Class counts per relationship", "", "| run | relationship | replies | wrong | " +
         " | ".join(c for c in ["copy_served", "revert_x1", "flips_choice_not_then", "flips_wrong_via", "distinguished",
                                 "not_governed", "no_choice", "other"]) + " | wrong where g3f got the cell 4/4 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    by = defaultdict(list)
    for x in fails:
        by[(x["kind"], x["phase"])].append(x)
    for k in sorted(tot):
        fs = by.get(k, [])
        cc = Counter(x["class"] for x in fs)
        L.append(f"| {k[0]} | {k[1]} | {tot[k]} | {len(fs)} | " + " | ".join(str(cc.get(c, 0)) for c in
                 ["copy_served", "revert_x1", "flips_choice_not_then", "flips_wrong_via", "distinguished", "not_governed",
                  "no_choice", "other"]) + f" | {sum(x['gen3first_correct'] == '4/4' for x in fs)} |")
    L += ["", "## Every failure", ""]
    for k in sorted(by):
        L += [f"### {k[0]} / {k[1]}", ""]
        for x in sorted(by[k], key=lambda y: (y["x1"], y["x2"], y["idx"])):
            L.append(f"- `{x['sample_id']}` class **{x['class']}**; key {x['key']} choice {x['choice']} served "
                     f"{x['served_choice']} X1 corpus {x['x1_verdict']}; relation {x['relation']} via {x['via']} "
                     f"(match {x['via_match']}, consistent {x['via_consistent']}); g3f {x['gen3first_correct']}; flag "
                     f"{x['flag']}; c* {x['cstar_kind']}  \n  decisive: {x['decisive']}  \n  why: {x['app_why']}")
        L.append("")
    (OUT / f"{pre}failures.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:30]))
    print("failures", len(fails), "successes", len(succ))


if __name__ == "__main__":
    main()
