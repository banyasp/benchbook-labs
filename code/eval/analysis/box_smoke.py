"""v4box smoke summary (M76; Claude subagent, 2026-12-16). Reads eval.allpairs runs (samples.jsonl + details/) and
reports per run x condition (case = a served case, nocase = phase control):
  n               replies in samples.jsonl
  verdict         the reply used the block: the eval parse found a verdict document with a non-empty choice
  fenced          the verdict block sits in a ``` fence (as the prompt's template shows it)
  placeholder     the choice copies the template's placeholder (contains "<" ... ">" or the placeholder's words)
  placeholder_raw the placeholder's words appear anywhere in the reply (e.g. the template echoed back)
  scoreable       the choice translated to one of the key's options (translated_choice is not None)
  loosened        samples whose `loosened` list is non-empty (asterisked course fallback, allpairs-scoring-v5.1)
  course_fallback samples where allpairs' course fallback fired at all (accepted or not)
  how             the scorer's choice path (details notes.choice.how): "aligned" (the reply's own option id),
                  "choice text aligned directly" (free text, one Jev Choice call), "missing", ...
  offmenu_cause   allpairs' stored diagnostic (None = translated)
  tokens_median   median tokens.completion; finish_reason counts (length = hit max_tokens)
  correct         count of correct == 1.0 (key-scored; unrelated/random cells are NOT on their R118 reference here)

    PYTHONPATH=code .venv/bin/python -m eval.analysis.box_smoke RUN_DIR [RUN_DIR ...] [--out f.json]
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import Counter
from pathlib import Path


PLACEHOLDER_WORDS = "written out in full in your own words"       # format.box*.md's placeholder (v2, 2026-12-16)
FENCED = re.compile(r"^```[a-zA-Z]*\s*\n(?:[ \t]*\n)*kind:\s*['\"]?verdict", re.M)


def is_placeholder(choice) -> bool:
    """v2 (2026-12-16 ~9:00 PM ET): v1 also flagged any `<...>` span, which caught inequalities ("SpO2 <90% ... >2 L/min",
    2 false positives in base-v4boxB-r69h); now only the placeholder's own words, or a choice that is wholly `<...>`."""
    c = str(choice or "").strip()
    return (PLACEHOLDER_WORDS in c or "course of action you take in this situation" in c
            or bool(re.fullmatch(r"<[^<>]*>", c)))


def _raw(run: Path, s: dict) -> str:
    p = s.get("raw_path")
    return (run / p).read_text() if p and (run / p).is_file() else ""


def _how(run: Path, s: dict) -> str:
    p = s.get("details_path")
    if not p or not (run / p).is_file():
        return "no details"
    d = json.loads((run / p).read_text())
    return str(((d.get("notes") or {}).get("choice") or {}).get("how"))


def summarize(run: Path) -> dict:
    S = [json.loads(l) for l in open(run / "samples.jsonl") if l.strip()]
    errs = sum(1 for _ in open(run / "errors.jsonl")) if (run / "errors.jsonl").exists() else 0
    out = {"run": str(run), "errors_jsonl": errs, "conditions": {}}
    for cond in ("case", "nocase"):
        G = [s for s in S if (s.get("x2") is None) == (cond == "nocase")]
        if not G:
            continue
        toks = [(s.get("tokens") or {}).get("completion") for s in G]
        toks = [t for t in toks if t is not None]
        out["conditions"][cond] = {
            "n": len(G),
            "verdict": sum(1 for s in G if s.get("parsed_choice") not in (None, "")),
            "fenced": sum(1 for s in G if FENCED.search(_raw(run, s))),
            "placeholder": sum(1 for s in G if is_placeholder(s.get("parsed_choice"))),
            "placeholder_raw": sum(1 for s in G if PLACEHOLDER_WORDS in _raw(run, s)),
            "scoreable": sum(1 for s in G if s.get("translated_choice") is not None),
            "loosened": sum(1 for s in G if s.get("loosened")),
            "course_fallback": sum(1 for s in G if s.get("course_fallback")),
            "correct": sum(1 for s in G if s.get("correct") == 1.0),
            "how": dict(Counter(_how(run, s) for s in G)),
            "offmenu_cause": dict(Counter(str(s.get("offmenu_cause")) for s in G)),
            "tokens_median": statistics.median(toks) if toks else None,
            "tokens_max": max(toks) if toks else None,
            "finish_reason": dict(Counter(str(s.get("finish_reason")) for s in G)),
        }
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rep = [summarize(Path(r)) for r in a.runs]
    if a.out:
        Path(a.out).write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
