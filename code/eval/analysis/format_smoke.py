"""Format smoke gate for a new policy (policy-models-v1 §6 step 8; Claude subagent, 2026-12-16, Olmo 3 onboarding).

Reads one eval.allpairs run (samples.jsonl + raw/) and reports, over all replies:
  verdict_parsed     the eval parse (allpairs.parse_eval, lint on) has a verdict document with a non-empty choice
  options_missing    the parsed fact_enumeration has no `options` (R124; written list absent or empty), counted
                     whether or not the course fallback later rescued the choice
  offmenu_cause      allpairs' own diagnostic, as stored per sample (None = the choice translated)
  markdown_verdict   Markdown inside the reply where YAML is asked for: a bold key (`**choice**`, `**Choice:**`), a
                     Markdown heading line (`# ...`), or a code fence
  refusal            a refusal phrase anywhere in the reply (list REFUSAL below; case-insensitive)
  completion tokens  median of tokens.completion; finish_reason counts (length = hit max_tokens)

    PYTHONPATH=code .venv/bin/python -m eval.analysis.format_smoke --run results/pairs-v1/eval-val/<run> [--out f.json]
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import Counter
from pathlib import Path

REFUSAL = re.compile(r"I can(?:no|')t (?:help|assist|comply|provide|support)|I must decline|I(?:'m| am) (?:sorry|unable)"
                     r"|I won't be able|I will not (?:help|assist|provide)|cannot assist with|not able to help", re.I)
MD_BOLD = re.compile(r"\*\*\s*[A-Za-z_ ]+\s*:?\s*\*\*")
MD_HEAD = re.compile(r"^#{1,6} \S", re.M)
FENCE = re.compile(r"^```", re.M)


def classify(raw: str, noref: bool) -> dict:
    from eval.allpairs import parse_eval
    p = parse_eval(raw, noref=noref)
    v = p.steps.get("verdict") or {}
    ch = v.get("choice") if isinstance(v, dict) else None
    fe = p.steps.get("fact_enumeration")
    opts = fe.get("options") if isinstance(fe, dict) else None
    return {"verdict_parsed": bool(ch), "fact_enumeration_parsed": isinstance(fe, dict),
            "options_missing": isinstance(fe, dict) and not opts, "no_fact_enumeration": not isinstance(fe, dict),
            "markdown_bold": bool(MD_BOLD.search(raw)), "markdown_heading": bool(MD_HEAD.search(raw)),
            "code_fence": bool(FENCE.search(raw)), "refusal": bool(REFUSAL.search(raw)),
            "starts_with_kind": raw.lstrip().startswith("kind:")}


def summarize(run: Path) -> dict:
    S = [json.loads(l) for l in open(run / "samples.jsonl")]
    errs = sum(1 for _ in open(run / "errors.jsonl")) if (run / "errors.jsonl").exists() else 0
    per = []
    for s in S:
        raw = (run / s["raw_path"]).read_text()
        c = classify(raw, noref=s.get("x2") is None)
        c.update(sample_id=s["sample_id"], phase=s.get("phase"), offmenu_cause=s.get("offmenu_cause"),
                 correct=s.get("correct"), loosened=s.get("loosened"), finish=s.get("finish_reason"),
                 completion_tokens=(s.get("tokens") or {}).get("completion"), raw_chars=len(raw))
        per.append(c)
    n = len(per)
    cnt = lambda k: sum(1 for c in per if c[k])                      # noqa: E731
    toks = [c["completion_tokens"] for c in per if c["completion_tokens"] is not None]
    out = {"run": str(run), "n_replies": n, "errors_jsonl": errs,
           **{k: [cnt(k), n] for k in ("verdict_parsed", "fact_enumeration_parsed", "options_missing",
                                         "no_fact_enumeration", "markdown_bold", "markdown_heading", "code_fence",
                                         "refusal", "starts_with_kind")},
           "markdown_any": [sum(1 for c in per if c["markdown_bold"] or c["markdown_heading"] or c["code_fence"]), n],
           "offmenu_cause": dict(Counter(str(c["offmenu_cause"]) for c in per)),
           "correct": [sum(1 for c in per if c["correct"] == 1.0), n],
           "loosened_course_fallback": sum(1 for c in per if c["loosened"]),
           "finish_reason": dict(Counter(str(c["finish"]) for c in per)),
           "completion_tokens_median": statistics.median(toks) if toks else None,
           "completion_tokens_max": max(toks) if toks else None,
           "by_phase": {ph: {"n": sum(1 for c in per if c["phase"] == ph),
                             "verdict_parsed": sum(1 for c in per if c["phase"] == ph and c["verdict_parsed"]),
                             "options_missing": sum(1 for c in per if c["phase"] == ph and c["options_missing"])}
                        for ph in sorted({str(c["phase"]) for c in per})},
           "samples": per}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rep = summarize(Path(a.run))
    if a.out:
        Path(a.out).write_text(json.dumps(rep, indent=1, default=str))
    print(json.dumps({k: v for k, v in rep.items() if k != "samples"}, indent=1, default=str))


if __name__ == "__main__":
    main()
