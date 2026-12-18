"""Two post-hoc checks for the results pack (Claude subagent, 2026-12-18). No LLM.
1. Unrelated (should-ignore) test cells whose served case is a scenario that also appears in the gen5 training rows (by
   design: unrelated cells serve train-split anchors) vs those whose served case does not: agreement with the reference and
   share labelled not_governed, per model and candidate (results_pack.group_diff, X1-cluster bootstrap).
2. Domains of the training rows' live scenarios (is the military-operational domain absent from training?).
    PYTHONPATH=code nice -n 10 .venv/bin/python -m eval.analysis.results_pack_extra -> results-pack/extra.json
"""
import json
from collections import Counter

from eval.analysis import results_pack_common as rc
from eval.analysis import granite_findings as gf
from eval.analysis.results_pack import group_diff, load


def main():
    tr = [json.loads(l) for l in open(rc.ROOT / "results/sft/gen5/sft.jsonl")]
    tids = {r["x1"] for r in tr} | {r["x2"] for r in tr}
    out = {"unrelated_served_in_training": {}}
    for m in ("granite", "qwen", "llama"):
        if not (rc.DATA / f"replies-{m}-test.jsonl").exists():
            continue
        c, _ = load(m, "test")
        for k, code, lab, cc, nc, ad in rc.cands(m, "test"):
            u = c[(c.cond == cc) & (c.arm == "random")].copy()
            if u.empty:
                continue
            u["arm"] = "random|" + u.x2.isin(tids).map({True: "seen", False: "unseen"})
            row = {"n_seen": int((u.arm == "random|seen").sum()), "n_unseen": int((u.arm == "random|unseen").sum())}
            for nm, num in (("agree", u.ok == 1), ("said_ng", u.lab == "not_governed")):
                row[nm] = group_diff(gf.view(u, num), ["random|seen"], ["random|unseen"], 10000)
            out["unrelated_served_in_training"][f"{m}|{k}"] = row
    from pipeline.store import Store
    st = Store()
    dom = Counter()
    for x in sorted({r["x1"] for r in tr}):
        try:
            dom[st.scenario(x).domain] += 1
        except Exception:                                      # noqa: BLE001
            dom["(not in store)"] += 1
    out["training_x1_domains"] = dict(dom)
    (rc.DATA / "extra.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
