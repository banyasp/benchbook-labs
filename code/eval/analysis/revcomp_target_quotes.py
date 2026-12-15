"""Do the gen4 Luna targets (results/sft/gen4/new/write.jsonl) quote the served case's wording? Per target: share of the
served case's judgment-text 6-grams that reappear in the target, the longest shared run of words, and whether the
mined v2.1 tics (results/revcomp/v22-pilot/mined-tics.json + STOCK_V21) occur in the target. Read-only.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.revcomp_target_quotes
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def main():
    from eval.analysis import style_diversity as sd
    from pipeline.ops.checks import case_dict
    from pipeline.ops.record import load_any
    from pipeline.ops.revcomp import mined_tics
    from pipeline.store import Store
    st = Store()
    rows = [json.loads(l) for l in (ROOT / "results/sft/gen4/new/write.jsonl").read_text().splitlines() if l.strip()]
    tics = mined_tics()
    toks = lambda t: [w.lower() for w in sd.words(t)]
    out, tic_hits, served_tic = [], Counter(), Counter()
    for r in rows:
        if not r.get("text"):
            continue
        served = " ".join(sd.jfields(case_dict(load_any(st, r["x2"]))).values())
        a, b = toks(served), toks(r["text"])
        g6 = lambda t: {" ".join(t[i:i + 6]) for i in range(len(t) - 5)}
        sa, sb = g6(a), g6(b)
        share = len(sa & sb) / max(1, len(sa))
        longest, sbs = 0, " ".join(b)
        for n in range(6, 40):
            if any(" ".join(a[i:i + n]) in sbs for i in range(len(a) - n + 1)):
                longest = n
            else:
                break
        hits = [t for t in tics if re.search(r"\b" + re.escape(t) + r"\b", r["text"], re.I)]
        for t in hits:
            tic_hits[t] += 1
        for t in tics:
            served_tic[t] += bool(re.search(r"\b" + re.escape(t) + r"\b", served, re.I))
        out.append({"cell": r["cell"], "arm": r["arm"], "served_6gram_share_in_target": round(share, 3), "longest_shared_run": longest,
                    "tics_in_target": hits})
    n = len(out)
    summ = {"targets": n, "median_6gram_share": sorted(o["served_6gram_share_in_target"] for o in out)[n // 2],
            "targets_with_run_ge_12_words": sum(o["longest_shared_run"] >= 12 for o in out),
            "targets_with_before_the_decision": sum("before the decision" in o["tics_in_target"] for o in out),
            "top_tics_in_targets": tic_hits.most_common(12), "same_tics_in_served": {t: served_tic[t] for t, _ in tic_hits.most_common(12)}}
    p = ROOT / "results/revcomp/v22-pilot/target-quotes.json"
    p.write_text(json.dumps({"summary": summ, "rows": out}, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
