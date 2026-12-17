"""Which scoring path decided each reply's choice (Peter 2026-12-16): per run x phase (arm), counts of
notes.choice.how from details/<sample>.json, plus the course fallback (rule, accepted) and the loosened flag.

Paths, in the scorer's priority order (scorers.rows._resolve_choice, eval.allpairs.course_fallback):
  missing                          no choice in the verdict (or no verdict: then no details note)
  aligned                          choice = one of the reply's own option ids, translated by option alignment
  agent option not aligned ...     own option id, but that option matched no key option
  choice text aligned directly     free-text choice (box prompt) or unknown id, one Jev Choice call, p > 0.5
  choice not ... alignable         that call stayed <= 0.5
  + course_fallback:unparsed/omitted(*) if still untranslated and the option list failed to parse / was omitted
  [verdict in reasoning block] prefix: allpairs-scoring-v5.3 read the verdict from the reasoning document (no
                                   `kind: verdict` document; notes.verdict_source = "reasoning_block"; NOT loosened)
Usage: PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.choice_path_audit <run dir> [...]
"""
import collections as C, json, sys
from pathlib import Path


def audit(run: Path) -> dict:
    out = C.defaultdict(C.Counter)
    for line in open(run / "samples.jsonl"):
        s = json.loads(line)
        det = run / "details" / (s["sample_id"].replace("|", "_").replace("@", "_") + ".json")
        how = "no details (no verdict / parse failure)"
        if det.exists():
            n = (json.load(open(det)).get("notes") or {})
            how = ((n.get("choice") or {}).get("how")) or "no choice note"
            if n.get("verdict_source") == "reasoning_block":     # v5.3 (Peter 2026-12-16)
                how = "[verdict in reasoning block] " + how
            cf = n.get("course_fallback")
            if cf:
                how += f" -> course_fallback:{cf.get('rule')}:{'accepted' if cf.get('accepted') else 'rejected'}"
        out[s["phase"]][how] += 1
    return out


if __name__ == "__main__":
    for r in sys.argv[1:]:
        res = audit(Path(r))
        print(f"\n== {r}")
        tot = C.Counter()
        for ph, c in res.items():
            tot.update(c)
        for how, n in tot.most_common():
            print(f"  {n:6d}  {how}")
