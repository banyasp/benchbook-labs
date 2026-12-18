"""Tables for Qwen 3.5 9B's declared replication test read (Claude, 2026-12-17; M89). Reads only saved outputs:
results/pairs-v1/eval-test/paper-test-2n-qwen/paper-test-2n-qwen.json (Qwen test, M89), results/pairs-v1/eval-test/
paper-test-2n/paper-test-2n.json (Granite test, M88; read, never re-run) and results/pairs-v1/eval-val/paper-val/
paper-val.json (Qwen val, M80). Writes paper-test-2n-qwen/tables-qwen.md. No LLM, no reply is read.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.qwen_test_tables

Replication rule (stated here, applied mechanically): Qwen p is the uncorrected bootstrap p on the declared side
(one-sided H1-H3, H4·D, H5·D; two-sided otherwise); significant = p < 0.05. Granite significant = Holm p < 0.05 (M88).
  Granite sig + Qwen sig, same sign      -> "replicates"
  Granite sig + Qwen sig, opposite sign  -> "reversed"   (only reachable on two-sided tests)
  Granite sig + Qwen not sig             -> "does not replicate"
  Granite not sig + Qwen not sig         -> "agrees: no effect"
  Granite not sig + Qwen sig             -> "Qwen only"
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
QT = ROOT / "results/pairs-v1/eval-test/paper-test-2n-qwen/paper-test-2n-qwen.json"
GT = ROOT / "results/pairs-v1/eval-test/paper-test-2n/paper-test-2n.json"
QV = ROOT / "results/pairs-v1/eval-val/paper-val/paper-val.json"
OUT = ROOT / "results/pairs-v1/eval-test/paper-test-2n-qwen/tables-qwen.md"
CAT = {"O": "own case", "F": "follow", "D": "depart", "U": "ignore", "R": "edits", "BAL": "balanced"}
CANDS = [("q-P0C0T0", "T0·P0 no case (box)"), ("q-P0C1T0", "T0·P0 case (box)"),
         ("q-P1C0T0", "T0·P1 no case (v4) *"), ("q-P1C1T0", "T0·P1 case (v4) *"),
         ("q-P0C0T1", "T1·P0 no case (box, L1)"), ("q-PminC1T1", "T1·P0 case (v4min)"),
         ("q-P1tC0T1", "T1·P1 no case (box, L1)"), ("q-P1tC1T1", "T1·P1 case (v4)")]


def ci(x):
    return f"[{x[0]:+.1f}, {x[1]:+.1f}]"


def verdict(g, q):
    gs = g.get("p_holm", 1) < 0.05
    if q.get("status"):
        return "not tested"
    qs = q["p_declared"] < 0.05
    same = (g["est"] > 0) == (q["est"] > 0)
    if gs and qs:
        return "replicates" if same else "reversed"
    if gs:
        return "does not replicate"
    return "Qwen only" if qs else "agrees: no effect"


def main():
    qt, gt, qv = (json.load(open(p)) for p in (QT, GT, QV))
    Q, G, V = qt["contrasts_repl"]["Qwen 3.5 9B"], gt["contrasts"], qv["contrasts_repl"]["Qwen 3.5 9B"]
    L = [f"Generated from {QT.relative_to(ROOT)} ({qt['generated_et']}), {GT.relative_to(ROOT)} ({gt['generated_et']}), "
         f"{QV.relative_to(ROOT)} ({qv['generated_et']}).", "",
         "| H | side | Qwen test estimate [95% CI] | Qwen p (uncorrected) | Qwen strict [95% CI] | X1s | Granite test (Holm p) | verdict | Qwen val [95% CI] (p) |",
         "|---|---|---|---|---|---|---|---|---|"]
    counts = {}
    for hid, g in G.items():
        q, v = Q[hid], V.get(hid, {})
        vd = verdict(g, q)
        counts[vd] = counts.get(vd, 0) + 1
        gtxt = f"{g['est']:+.1f} {ci(g['ci'])} ({g['p_holm']:.4f})"
        vtxt = "–" if v.get("status") or not v else f"{v['est']:+.1f} {ci(v['ci'])} ({v['p_declared']:.4f})"
        if q.get("status"):
            L.append(f"| {hid} | {g['direction']} | not tested (no Qwen E0 test run) | | | | {gtxt} | {vd} | {vtxt} |")
            continue
        L.append(f"| {hid} | {q['direction']} | {q['est']:+.1f} {ci(q['ci'])} | {q['p_declared']:.4f} | "
                 f"{q['est_strict']:+.1f} {ci(q['ci_strict'])} | {q['x1s']} | {gtxt} | {vd} | {vtxt} |")
    L += ["", "Verdict counts: " + ", ".join(f"{k} {n}" for k, n in counts.items()), ""]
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
        if k.startswith("Qwen") and not x.get("status"):
            L.append(f"- val {k}: {x['est']:+.1f} {ci(x['ci'])} (p two-sided {x['p_two']:.4f})")
    OUT.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
