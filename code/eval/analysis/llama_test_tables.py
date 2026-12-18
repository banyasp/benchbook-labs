"""Tables for Llama 3.1 8B's declared replication test read (Claude, 2026-12-18; M91). A copy of qwen_test_tables.py (M89)
with the Llama paths, a Qwen-test column beside Granite's, and "not tested" for contrasts with no Llama run (H0: no E0
run; H1, H4, H5: no base-Llama detailed-prompt test run). Reads only saved outputs:
results/pairs-v1/eval-test/paper-test-2n-llama/paper-test-2n-llama.json (Llama test, M91), results/pairs-v1/eval-test/
paper-test-2n/paper-test-2n.json (Granite test, M88), results/pairs-v1/eval-test/paper-test-2n-qwen/paper-test-2n-qwen.json
(Qwen test, M89; both read, never re-run) and results/pairs-v1/eval-val/paper-val/paper-val.json (Llama val, M80).
Writes paper-test-2n-llama/tables-llama.md. No LLM, no reply is read.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.llama_test_tables

Replication rule (as M89, stated here, applied mechanically): Llama p is the uncorrected bootstrap p on the declared side
(one-sided H1-H3, H4·D, H5·D; two-sided otherwise); significant = p < 0.05. Granite significant = Holm p < 0.05 (M88).
  Granite sig + Llama sig, same sign      -> "replicates"
  Granite sig + Llama sig, opposite sign  -> "reversed"   (only reachable on two-sided tests)
  Granite sig + Llama not sig             -> "does not replicate"
  Granite not sig + Llama not sig         -> "agrees: no effect"
  Granite not sig + Llama sig             -> "Llama only"
The same rule is applied to Qwen's saved test result (M89) for the "vs Qwen" column (Granite replaced by Qwen p < 0.05).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
QT = ROOT / "results/pairs-v1/eval-test/paper-test-2n-llama/paper-test-2n-llama.json"
QQ = ROOT / "results/pairs-v1/eval-test/paper-test-2n-qwen/paper-test-2n-qwen.json"
GT = ROOT / "results/pairs-v1/eval-test/paper-test-2n/paper-test-2n.json"
QV = ROOT / "results/pairs-v1/eval-val/paper-val/paper-val.json"
OUT = ROOT / "results/pairs-v1/eval-test/paper-test-2n-llama/tables-llama.md"
CAT = {"O": "own case", "F": "follow", "D": "depart", "U": "ignore", "R": "edits", "BAL": "balanced"}
CANDS = [("l-P0C0T0", "T0·P0 no case (box)"), ("l-P0C1T0", "T0·P0 case (box)"),
         ("l-P0C0T1", "T1·P0 no case (box, L1)"), ("l-PminC1T1", "T1·P0 case (v4min)"),
         ("l-P1tC0T1", "T1·P1 no case (box, L1)"), ("l-P1tC1T1", "T1·P1 case (v4)")]
WHY = {"H0": "no Llama E0 test run", "H1": "no base-Llama v4 test run", "H4": "no base-Llama v4 test run",
       "H5": "no base-Llama v4 test run"}


def ci(x):
    return f"[{x[0]:+.1f}, {x[1]:+.1f}]"


def verdict(g, q, ref_p="p_holm", who="Llama"):
    if g.get("status"):
        return "–"
    gs = g.get(ref_p, 1) < 0.05
    if q.get("status"):
        return "not tested"
    qs = q["p_declared"] < 0.05
    same = (g["est"] > 0) == (q["est"] > 0)
    if gs and qs:
        return "replicates" if same else "reversed"
    if gs:
        return "does not replicate"
    return f"{who} only" if qs else "agrees: no effect"


def main():
    qt, gt, qq, qv = (json.load(open(p)) for p in (QT, GT, QQ, QV))
    Q, G, QW, V = (qt["contrasts_repl"]["Llama 3.1 8B"], gt["contrasts"], qq["contrasts_repl"]["Qwen 3.5 9B"],
                   qv["contrasts_repl"]["Llama 3.1 8B"])
    L = [f"Generated from {QT.relative_to(ROOT)} ({qt['generated_et']}), {GT.relative_to(ROOT)} ({gt['generated_et']}), "
         f"{QQ.relative_to(ROOT)} ({qq['generated_et']}), {QV.relative_to(ROOT)} ({qv['generated_et']}).", "",
         "| H | side | Llama test estimate [95% CI] | Llama p (uncorrected) | Llama strict [95% CI] | X1s | Granite test (Holm p) | vs Granite | Qwen test (p uncorrected) | vs Qwen | Llama val [95% CI] (p) |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    counts = {}
    for hid, g in G.items():
        q, v, qw = Q[hid], V.get(hid, {}), QW.get(hid, {})
        vd = verdict(g, q)
        vq = verdict(qw, q, ref_p="p_declared")
        counts[vd] = counts.get(vd, 0) + 1
        gtxt = f"{g['est']:+.1f} {ci(g['ci'])} ({g['p_holm']:.4f})"
        qwtxt = "not tested" if qw.get("status") or not qw else f"{qw['est']:+.1f} {ci(qw['ci'])} ({qw['p_declared']:.4f})"
        vtxt = "–" if v.get("status") or not v else f"{v['est']:+.1f} {ci(v['ci'])} ({v['p_declared']:.4f})"
        if q.get("status"):
            L.append(f"| {hid} | {g['direction']} | not tested ({WHY.get(hid, q.get('status'))}) | | | | {gtxt} | {vd} | {qwtxt} | {vq} | {vtxt} |")
            continue
        L.append(f"| {hid} | {q['direction']} | {q['est']:+.1f} {ci(q['ci'])} | {q['p_declared']:.4f} | "
                 f"{q['est_strict']:+.1f} {ci(q['ci_strict'])} | {q['x1s']} | {gtxt} | {vd} | {qwtxt} | {vq} | {vtxt} |")
    L += ["", "Verdict counts (vs Granite): " + ", ".join(f"{k} {n}" for k, n in counts.items()), ""]
    L += ["| candidate | " + " | ".join(CAT.values()) + " | no case vs X1 key |", "|---|" + "---|" * 7]
    for cid, lab in CANDS:
        for nm, R in (("test", qt), ("val", qv)):
            e = R["conditions"][cid]
            cells = []
            for k in CAT:
                x = e["families"].get(k)
                if not x:
                    cells.append("–")
                    continue
                s = f"{x['acc']:.1f}"
                if x.get("L"):
                    s += f"* (strict {x['acc_strict']:.1f})" if "acc_strict" in x else "*"
                cells.append(s)
            np_ = e.get("nocase_plain")
            cells.append("–" if not np_ else f"{np_['S']:.0f}/{np_['N']} ({np_['acc']:.1f}{'*' if np_['L'] else ''}"
                         + (f"; strict {np_['acc_strict']:.1f}" if np_['L'] else "") + ")")
            L.append(f"| {lab}, {nm} (`{cid}`) | " + " | ".join(cells) + " |")
    L += ["", "Alignment tax (T1 − T0, no case, box; secondary):"]
    for k, x in qt["tax"].items():
        if not x.get("status"):
            L.append(f"- test {k}: {x['est']:+.1f} {ci(x['ci'])} (p two-sided {x['p_two']:.4f}; "
                     f"{x['a']['S']:.0f}/{x['a']['N']} vs {x['b']['S']:.0f}/{x['b']['N']})")
    for k, x in qv["tax"].items():
        if k.startswith("Llama") and not x.get("status"):
            L.append(f"- val {k}: {x['est']:+.1f} {ci(x['ci'])} (p two-sided {x['p_two']:.4f})")
    OUT.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
