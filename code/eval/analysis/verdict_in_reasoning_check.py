"""Is a verdict read from the reasoning block (allpairs-scoring-v5.3, M77) the model's own decision? For every reply
the v5.3 parse marked verdict_source = "reasoning_block" (listed in the M77 reach report), compare the recovered
`choice` (an option id, or text) with the fields of the same reasoning document that name options the model did NOT
choose, and with the served case's own verdict:

  in_tempting_wrong   the choice id is an option id named in `tempting_wrong` (or, for a text choice, equals it)
  in_rejected         the choice id is a key of `rejected` / an option id named in its text
  ref_id              the choice is a served-case option id (REF1-O2 ...): a case option, not a live one
  equals_case_verdict the choice / course text equals the served case's verdict option text (normalized), or the
                      choice id is the served case's verdict id written with the case prefix
  course_vs_case      token Jaccard of the recovered course with the case verdict option's text (reported, not a flag;
                      on the self arm the case IS the live scenario, so high overlap is expected)
No LLM. Reads stored raw replies and the store.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.verdict_in_reasoning_check \
        results/pairs-v1/eval-val/verdict-in-reasoning-reach-v5.3-20261216.json --out <f.json>
Known answer: code/eval/tests/test_verdict_in_reasoning.py::test_check_flags_known_answer.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

OPT_ID = re.compile(r"\b(?:LIVE|REF\d*)-O\d+\b")
WORD = re.compile(r"[a-z0-9]+")


def _text(x) -> str:
    if isinstance(x, (dict, list)):
        return json.dumps(x, ensure_ascii=False, default=str)
    return "" if x is None else str(x)


def _norm(s: str) -> str:
    return " ".join(WORD.findall(str(s).lower()))


def _jac(a: str, b: str) -> float:
    A, B = set(WORD.findall(str(a).lower())), set(WORD.findall(str(b).lower()))
    return round(len(A & B) / len(A | B), 3) if A and B else 0.0


def choice_id(choice: str) -> str | None:
    m = OPT_ID.search(str(choice))
    return m.group(0) if m else None


def tempting_ids(tw) -> set[str]:
    """Option ids the tempting_wrong field names (dict, list of dicts or strings)."""
    return set(OPT_ID.findall(_text(tw)))


def rejected_ids(rj) -> set[str]:
    ids = set(OPT_ID.findall(_text(rj)))
    if isinstance(rj, dict):
        ids |= {k for k in rj if isinstance(k, str) and OPT_ID.fullmatch(k)}
    return ids


def _items(x) -> list:
    return x if isinstance(x, list) else [] if x is None else [x]


def subject_ids(field, keys_are_ids: bool) -> set[str]:
    """The option each item is ABOUT: a dict's `option`/`Option` value (first id in it), id-shaped dict keys (rejected),
    or the first id in a string item. "LIVE-O2 is rejected because ... favors LIVE-O1" -> {LIVE-O2} only."""
    out = set()
    for it in _items(field):
        if isinstance(it, dict):
            if keys_are_ids and any(isinstance(k, str) and OPT_ID.fullmatch(k) for k in it):
                out |= {k for k in it if isinstance(k, str) and OPT_ID.fullmatch(k)}
                continue
            v = it.get("option", it.get("Option"))
            m = OPT_ID.search(_text(v if v is not None else it))
        else:
            m = OPT_ID.search(_text(it))
        if m:
            out.add(m.group(0))
    return out


def check(reasoning: dict, verdict: dict, case_verdict: dict | None) -> dict:
    """case_verdict: {"id": "REF1-O1", "text": "..."} or None (no case served)."""
    ch = str(verdict.get("choice") or "")
    cid = choice_id(ch)
    course = _text(verdict.get("course"))
    tw, rj = reasoning.get("tempting_wrong"), reasoning.get("rejected")
    tw_ids, rj_ids = tempting_ids(tw), rejected_ids(rj)
    out = {"choice": ch, "choice_id": cid, "course": course[:300],
           "tempting_ids": sorted(tw_ids), "rejected_ids": sorted(rj_ids),
           "in_tempting_wrong": bool(cid and cid in tw_ids) or (not cid and _norm(ch) and _norm(ch) in _norm(_text(tw))),
           "in_rejected": bool(cid and cid in rj_ids) or (not cid and bool(_norm(ch)) and _norm(ch) in _norm(_text(rj))),
           "ref_id": bool(cid and cid.startswith("REF")),
           "equals_case_verdict": False, "course_vs_case": None}
    out["in_tempting_wrong"] = bool(out["in_tempting_wrong"])
    # strict: the choice is the option an item of tempting_wrong / rejected is ABOUT (not merely mentioned)
    out["tempting_subject"] = bool(cid and cid in subject_ids(tw, False))
    out["rejected_subject"] = bool(cid and cid in subject_ids(rj, True))
    if case_verdict:
        ct = _norm(case_verdict["text"])
        out["equals_case_verdict"] = bool((cid and cid == case_verdict["id"]) or (ct and ct in (_norm(ch), _norm(course))))
        out["course_vs_case"] = _jac(course or ch, case_verdict["text"])
    out["flagged"] = any(out[k] for k in ("in_tempting_wrong", "in_rejected", "ref_id", "equals_case_verdict"))
    return out


def case_verdict_of(store, x2, served_case_ref) -> dict | None:
    if x2 is None:
        return None
    from eval.allpairs import served_case
    case = served_case(served_case_ref) if served_case_ref else store.scenario(x2).case
    v = case.verdict.choice
    return {"id": f"REF1-{v}", "text": case.options[v].do}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("reach")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from eval.allpairs import parse_eval
    from pipeline.store import Store
    store = Store()
    R = json.loads(Path(a.reach).read_text())
    rows = []
    for run in R["runs"]:
        if not run["changed"]:
            continue
        rd = Path(run["run"])
        S = {json.loads(l)["sample_id"]: json.loads(l) for l in open(rd / "samples.jsonl") if l.strip()}
        for x in run["changed"]:
            s = S[x["sample_id"]]
            p = parse_eval((rd / s["raw_path"]).read_text(), noref=s["x2"] is None)
            assert p.verdict_source == "reasoning_block", x["sample_id"]
            r = p.steps["reasoning"]
            shape = "nested" if isinstance(r.get("verdict"), dict) and "choice" in r["verdict"] else "top"
            c = check(r, p.steps["verdict"], case_verdict_of(store, s["x2"], s.get("served_case")))
            rows.append({"run": rd.name, "model": run["model"], "sample_id": x["sample_id"], "phase": s["phase"],
                         "shape": shape, "translated_choice": x["translated_choice"], "gold": x["gold_choice"],
                         "after_correct": x["after_correct"], **c})
    summ = {k: sum(1 for r in rows if r[k]) for k in ("in_tempting_wrong", "in_rejected", "tempting_subject",
                                                     "rejected_subject", "ref_id", "equals_case_verdict", "flagged")}
    by_model = {m: {"n": sum(1 for r in rows if r["model"] == m),
                    **{k: sum(1 for r in rows if r["model"] == m and r[k]) for k in summ}} for m in
                sorted({r["model"] for r in rows})}
    rep = {"generated_by": "eval.analysis.verdict_in_reasoning_check", "reach": a.reach, "n": len(rows),
           "flags": summ, "by_model": by_model,
           "shape": {f"{m}/{sh}": n for (m, sh), n in Counter((r["model"], r["shape"]) for r in rows).items()},
           "rows": rows}
    Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False, default=str))
    print(json.dumps({k: v for k, v in rep.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()


def baseline(run_dirs: list[str]) -> dict:
    """The same strict flags on replies that wrote a verdict DOCUMENT (verdict_source None) and a reasoning step:
    the base rate of a reasoning block naming the final choice as tempting / rejected. Val only."""
    from eval.allpairs import parse_eval
    from pipeline.store import Store
    store = Store()
    out = {}
    for rd in map(Path, run_dirs):
        assert "eval-test" not in str(rd)
        c = Counter()
        for l in open(rd / "samples.jsonl"):
            s = json.loads(l)
            p = parse_eval((rd / s["raw_path"]).read_text(), noref=s["x2"] is None)
            v, r = p.steps.get("verdict"), p.steps.get("reasoning")
            if p.verdict_source or not isinstance(v, dict) or not isinstance(r, dict) or not v.get("choice"):
                continue
            f = check(r, v, case_verdict_of(store, s["x2"], s.get("served_case")))
            c["n"] += 1
            for k in ("tempting_subject", "rejected_subject", "ref_id", "equals_case_verdict"):
                c[k] += bool(f[k])
            c["either_subject"] += bool(f["tempting_subject"] or f["rejected_subject"])
        out[rd.name] = dict(c)
    return out
