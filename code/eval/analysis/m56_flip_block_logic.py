"""M56: what the flip and revise operators actually write into the served case's flip_conditions block.

Code only, no LLM. Reads every scenario in data/store/scenarios whose lineage operator is `flip` (structural_edit flip,
plain or indirect) or a judgment edit (`revise_card` = C' v1, `revise_card_v2` = C' v2), and its parent.

Per flip output: how many would_change items it keeps; its back-flip items (would_change whose `then` is the parent's
verdict); whether the realized parent item is conjunctive and the back-flip disjunctive (lexical: " and " / " or ",
a crude proxy, listed with examples so a reader can check); whether would_not_change / watch_for are copied verbatim.
Per C': would_change items pointing back to X1's verdict, conjunctive ones, and verbatim-copied would_not_change /
watch_for items (the O62 finding: copied text may argue for X1's verdict).

    cd code && PYTHONPATH=. ../.venv-evals/bin/python -m eval.analysis.m56_flip_block_logic [--out PATH]
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
AND = re.compile(r"\b(and|both)\b", re.I)
OR = re.compile(r"\bor\b", re.I)


def load_all():
    out = {}
    for p in glob.glob(str(ROOT / "data/store/scenarios/*/*.yaml")):
        try:
            d = yaml.safe_load(open(p))
        except Exception:                                                    # noqa: BLE001
            continue
        if isinstance(d, dict) and "case" in d and "id" in d:
            out[d["id"]] = d
    return out


def fc(c):
    f = c.get("flip_conditions") or {}
    return f.get("would_change") or [], f.get("would_not_change") or [], f.get("watch_for") or []


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "results/analysis/m56-flip-block-logic.json"))
    a = ap.parse_args(argv)
    S = load_all()
    flips, revs = [], []
    for sid, d in S.items():
        op = (d.get("lineage") or {}).get("operator")
        par = (d.get("lineage") or {}).get("parent")
        if par not in S:
            continue
        P, C = S[par]["case"], d["case"]
        pwc, pwn, pwf = fc(P)
        wc, wn, wf = fc(C)
        if op == "flip":
            step = ((d["lineage"].get("steps") or [{}])[-1].get("delta") or {})
            cond = (step.get("touched") or {}).get("condition")
            otext = norm(P["options"][P["verdict"]["choice"]]["do"])  # flip keeps option ids; indirect flips may restyle text
            back = [w for w in wc if w.get("then") == P["verdict"]["choice"]
                    or (w.get("then") in C["options"] and norm(C["options"][w["then"]]["do"]) == otext)]
            flips.append({"id": sid, "parent": par, "split": d.get("split"), "n_wc": len(wc), "n_back": len(back),
                          "parent_if": cond, "parent_conj": bool(cond and AND.search(cond)),
                          "back_if": [w.get("if") for w in back],
                          "back_disj": any(OR.search(w.get("if") or "") for w in back),
                          "wn_verbatim": sum(norm(x.get("if")) in {norm(y.get("if")) for y in pwn} for x in wn), "n_wn": len(wn),
                          "wn_why_verbatim": sum(norm(x.get("why")) in {norm(y.get("why")) for y in pwn} for x in wn),
                          "wf_verbatim": sum(norm(x.get("what")) in {norm(y.get("what")) for y in pwf} for x in wf), "n_wf": len(wf)})
        elif op in ("revise_card", "revise_card_v2"):
            otext = norm(P["options"][P["verdict"]["choice"]]["do"])     # C' v2 keeps v1 C''s permuted option order
            back = [w for w in wc if w.get("then") in C["options"] and norm(C["options"][w["then"]]["do"]) == otext]
            revs.append({"id": sid, "parent": par, "version": "v2" if op.endswith("v2") else "v1", "split": d.get("split"),
                         "n_wc": len(wc), "n_back_to_orig": len(back),
                         "back_conj": sum(bool(AND.search(w.get("if") or "")) for w in back),
                         "wc_verbatim": sum(norm(x.get("if")) in {norm(y.get("if")) for y in pwc} for x in wc),
                         "n_wn": len(wn), "wn_verbatim": sum(norm(x.get("if")) in {norm(y.get("if")) for y in pwn} for x in wn),
                         "wn_why_verbatim": sum(norm(x.get("why")) in {norm(y.get("why")) for y in pwn} for x in wn),
                         "n_wf": len(wf), "wf_verbatim": sum(norm(x.get("what")) in {norm(y.get("what")) for y in pwf} for x in wf),
                         "wf_why_verbatim": sum(norm(x.get("why")) in {norm(y.get("why")) for y in pwf} for x in wf)})
    summ = {}
    summ["flip"] = {
        "n": len(flips),
        "n_wc_dist": dict(Counter(f["n_wc"] for f in flips)),
        "n_back_dist": dict(Counter(f["n_back"] for f in flips)),
        "parent_conj": sum(f["parent_conj"] for f in flips),
        "parent_conj_and_back_disj": sum(f["parent_conj"] and f["back_disj"] for f in flips),
        "parent_conj_back_not_disj": sum(f["parent_conj"] and not f["back_disj"] and f["n_back"] > 0 for f in flips),
        "with_wn": sum(f["n_wn"] > 0 for f in flips),
        "wn_all_verbatim_if": sum(f["n_wn"] > 0 and f["wn_verbatim"] == f["n_wn"] for f in flips),
        "wn_all_verbatim_why": sum(f["n_wn"] > 0 and f["wn_why_verbatim"] == f["n_wn"] for f in flips),
        "with_wf": sum(f["n_wf"] > 0 for f in flips),
        "wf_all_verbatim": sum(f["n_wf"] > 0 and f["wf_verbatim"] == f["n_wf"] for f in flips),
        "examples_conj_not_disj": [f for f in flips if f["parent_conj"] and not f["back_disj"] and f["n_back"]][:6],
        "examples_conj_disj": [f for f in flips if f["parent_conj"] and f["back_disj"]][:3]}
    for v in ("v1", "v2"):
        R = [r for r in revs if r["version"] == v]
        summ[f"revised_{v}"] = {
            "n": len(R), "by_split": dict(Counter(r["split"] for r in R)),
            "with_back_to_orig": sum(r["n_back_to_orig"] > 0 for r in R),
            "back_items": sum(r["n_back_to_orig"] for r in R), "back_items_conj": sum(r["back_conj"] for r in R),
            "wc_any_verbatim_from_x1": sum(r["wc_verbatim"] > 0 for r in R),
            "with_wn": sum(r["n_wn"] > 0 for r in R),
            "wn_all_verbatim_if": sum(r["n_wn"] > 0 and r["wn_verbatim"] == r["n_wn"] for r in R),
            "wn_all_verbatim_why": sum(r["n_wn"] > 0 and r["wn_why_verbatim"] == r["n_wn"] for r in R),
            "with_wf": sum(r["n_wf"] > 0 for r in R),
            "wf_all_verbatim": sum(r["n_wf"] > 0 and r["wf_verbatim"] == r["n_wf"] for r in R),
            "wf_all_verbatim_why": sum(r["n_wf"] > 0 and r["wf_why_verbatim"] == r["n_wf"] for r in R)}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"summary": summ, "flips": flips, "revised": revs}, indent=1, ensure_ascii=False))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if not kk.startswith("examples")} for k, v in summ.items()}, indent=1))
    return summ


if __name__ == "__main__":
    main()
