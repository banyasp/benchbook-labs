"""Count replies that write the verdict's fields inside the `kind: reasoning` document instead of opening a separate
`kind: verdict` document (Olmo 3 7B Instruct smoke, 2026-12-16; main asked for the count per Olmo run so a later
cache-only parser leniency can be sized). Reads raw replies only; changes nothing; no LLM.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.verdict_in_reasoning <run dir> [--out f.json]

Per run (all replies of samples.jsonl):
  n                              replies
  no_parsed_choice               samples with an empty parsed_choice (the eval found no verdict choice)
  no_kind_verdict                raw text has no `kind: verdict` line
  verdict_fields_in_reasoning    no `kind: verdict`, and after the last `kind: reasoning` line there is a `choice:` line
                                 and no further `kind:` (the leniency's target)
  ...and_no_parsed_choice        the subset of the above the eval scored as having no verdict
Known answer (written before use): the Olmo smoke run olmoraw-v4B-smoke20-r69g, counted by hand the same way on
2026-12-16 7:47 PM ET: 12 replies without a parsed choice, 9 of them with the verdict fields inside reasoning.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

CHOICE = re.compile(r"^\s*choice:", re.M)
KIND_VERDICT = re.compile(r"kind:\s*verdict")


def raw_path(run: Path, sid: str) -> Path:
    return run / "raw" / (sid.replace("|", "_").replace("@", "_") + ".txt")


def in_reasoning(text: str) -> bool:
    if KIND_VERDICT.search(text) or "kind: reasoning" not in text:
        return False
    tail = text.rsplit("kind: reasoning", 1)[1]
    return bool(CHOICE.search(tail)) and "kind:" not in tail


def count(run: Path) -> dict:
    S = [json.loads(l) for l in open(run / "samples.jsonl") if l.strip()]
    out = {"run": str(run), "n": len(S), "raw_missing": 0, "no_parsed_choice": 0, "no_kind_verdict": 0,
           "verdict_fields_in_reasoning": 0, "verdict_fields_in_reasoning_and_no_parsed_choice": 0, "examples": []}
    for s in S:
        p = raw_path(run, s["sample_id"])
        if not p.exists():
            out["raw_missing"] += 1
            continue
        t = p.read_text(errors="replace")
        npc = not s.get("parsed_choice")
        out["no_parsed_choice"] += npc
        out["no_kind_verdict"] += not KIND_VERDICT.search(t)
        if in_reasoning(t):
            out["verdict_fields_in_reasoning"] += 1
            out["verdict_fields_in_reasoning_and_no_parsed_choice"] += npc
            if len(out["examples"]) < 5:
                out["examples"].append(s["sample_id"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    r = count(Path(a.run))
    if a.out:
        Path(a.out).write_text(json.dumps(r, indent=1))
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
