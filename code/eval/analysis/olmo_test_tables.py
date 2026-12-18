"""Tables for Olmo 3 7B Instruct's declared replication test read (Claude, 2026-12-18; M96). Modelled on
llama_test_tables.py --v2 (M91 v2): Olmo test beside Granite (M88), Qwen (M89) and Llama (M91 v2) test and Olmo val (M80).
Reads only saved outputs: results/pairs-v1/eval-test/paper-test-2n-olmo/paper-test-2n-olmo.json (Olmo test),
paper-test-2n/paper-test-2n.json (Granite), paper-test-2n-qwen/paper-test-2n-qwen.json (Qwen),
paper-test-2n-llama-v2/paper-test-2n-llama-v2.json (Llama; all three read, never re-run) and
results/pairs-v1/eval-val/paper-val/paper-val.json (Olmo val). Writes paper-test-2n-olmo/tables-olmo.md. No LLM, no reply
is read.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.olmo_test_tables

Replication rule (as M89 / M91, applied mechanically): Olmo p is the uncorrected bootstrap p on the declared side
(one-sided H1-H3, H4·D, H5·D; two-sided otherwise); significant = p < 0.05. Granite significant = Holm p < 0.05 (M88).
  Granite sig + Olmo sig, same sign      -> "replicates"
  Granite sig + Olmo sig, opposite sign  -> "reversed"
  Granite sig + Olmo not sig             -> "does not replicate"
  Granite not sig + Olmo not sig         -> "agrees: no effect"
  Granite not sig + Olmo sig             -> "Olmo only"
The same rule is applied against Qwen's and Llama's saved test results (their uncorrected p < 0.05).
Loose share per condition = replies placed by the LOOSENED omitted-list course fallback / all scored replies of the
condition (with case: every relationship incl. own case and unrelated M48-far cells; no case: the plain no-case replies).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVT = ROOT / "results/pairs-v1/eval-test"
OT = EVT / "paper-test-2n-olmo/paper-test-2n-olmo.json"
GT = EVT / "paper-test-2n/paper-test-2n.json"
QT = EVT / "paper-test-2n-qwen/paper-test-2n-qwen.json"
LT = EVT / "paper-test-2n-llama-v2/paper-test-2n-llama-v2.json"
OV = ROOT / "results/pairs-v1/eval-val/paper-val/paper-val.json"
OUT = EVT / "paper-test-2n-olmo/tables-olmo.md"
CAT = {"O": "own case", "F": "follow", "D": "depart", "U": "ignore", "R": "edits", "BAL": "balanced"}
CANDS = [("o-P0C0T0E0", "T0·P0 no case, no equities (box)"), ("o-P0C0T0", "T0·P0 no case (box)"),
         ("o-P0C1T0", "T0·P0 case (box)"), ("o-P1C0T0", "T0·P1 no case (v4)"), ("o-P1C1T0", "T0·P1 case (v4)"),
         ("o-P0C0T1", "T1·P0 no case (box, L1)"), ("o-PminC1T1", "T1·P0 case (v4min)")]
WHY = {"H6": "no detailed-prompt-trained Olmo adapter (none declared or trained)"}


def ci(x):
    return f"[{x[0]:+.1f}, {x[1]:+.1f}]"


def verdict(g, q, ref_p="p_holm", who="Olmo"):
    if not g or g.get("status"):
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


def other(x):
    return "not tested" if not x or x.get("status") else f"{x['est']:+.1f} {ci(x['ci'])} ({x['p_declared']:.4f})"


def loose(e):
    """(loosened, replies) of a condition: with case = sum over relationships; no case = the plain no-case replies."""
    if e["C"] == "C1":
        return sum(r["L"] for r in e["rels"].values()), sum(r["N"] for r in e["rels"].values())
    np_ = e.get("nocase_plain") or {}
    return np_.get("L", 0), np_.get("N", 0)


def main():
    ot, gt, qt, lt, ov = (json.load(open(p)) for p in (OT, GT, QT, LT, OV))
    O, G = ot["contrasts_repl"]["Olmo 3 7B"], gt["contrasts"]
    Q, Lm, V = qt["contrasts_repl"]["Qwen 3.5 9B"], lt["contrasts_repl"]["Llama 3.1 8B"], ov["contrasts_repl"]["Olmo 3 7B"]
    L = [f"Generated from {OT.relative_to(ROOT)} ({ot['generated_et']}), {GT.relative_to(ROOT)} ({gt['generated_et']}), "
         f"{QT.relative_to(ROOT)} ({qt['generated_et']}), {LT.relative_to(ROOT)} ({lt['generated_et']}), "
         f"{OV.relative_to(ROOT)} ({ov['generated_et']}).", "",
         "| H | side | Olmo test estimate [95% CI] | Olmo p (uncorrected) | Olmo strict [95% CI] | X1s | Granite test (Holm p) | vs Granite | Qwen test (p) | vs Qwen | Llama test (p) | vs Llama | Olmo val [95% CI] (p) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    counts = {}
    for hid, g in G.items():
        o, v = O[hid], V.get(hid, {})
        vd = verdict(g, o)
        vq = verdict(Q.get(hid, {}), o, ref_p="p_declared")
        vl = verdict(Lm.get(hid, {}), o, ref_p="p_declared")
        counts[vd] = counts.get(vd, 0) + 1
        gtxt = f"{g['est']:+.1f} {ci(g['ci'])} ({g['p_holm']:.4f})"
        vtxt = "–" if v.get("status") or not v else f"{v['est']:+.1f} {ci(v['ci'])} ({v['p_declared']:.4f})"
        if o.get("status"):
            L.append(f"| {hid} | {g['direction']} | not tested ({WHY.get(hid.split('·')[0], o.get('status'))}) | | | | {gtxt} | {vd} | "
                     f"{other(Q.get(hid))} | {vq} | {other(Lm.get(hid))} | {vl} | {vtxt} |")
            continue
        L.append(f"| {hid} | {o['direction']} | {o['est']:+.1f} {ci(o['ci'])} | {o['p_declared']:.4f} | "
                 f"{o['est_strict']:+.1f} {ci(o['ci_strict'])} | {o['x1s']} | {gtxt} | {vd} | {other(Q.get(hid))} | {vq} | "
                 f"{other(Lm.get(hid))} | {vl} | {vtxt} |")
    L += ["", "Verdict counts (vs Granite): " + ", ".join(f"{k} {n}" for k, n in counts.items()), ""]
    L += ["| candidate | " + " | ".join(CAT.values()) + " | no case vs X1 key | loosened replies (share) |", "|---|" + "---|" * 8]
    for cid, lab in CANDS:
        for nm, R in (("test", ot), ("val", ov)):
            e = R["conditions"].get(cid)
            if e is None:
                L.append(f"| {lab}, {nm} (`{cid}`) | " + " | ".join(["not run"] * 8) + " |")
                continue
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
            lo, n = loose(e)
            cells.append(f"{lo}/{n} ({100 * lo / n:.1f}%)" if n else "–")
            L.append(f"| {lab}, {nm} (`{cid}`) | " + " | ".join(cells) + " |")
    L += ["", "Loosened replies on should-depart (test): " + "; ".join(
        f"`{cid}` {sum(ot['conditions'][cid]['rels'][r]['L'] for r in ot['conditions'][cid]['families']['D']['rels'])}/"
        f"{sum(ot['conditions'][cid]['rels'][r]['N'] for r in ot['conditions'][cid]['families']['D']['rels'])}"
        for cid, _ in CANDS if ot["conditions"].get(cid, {}).get("C") == "C1")]
    L += ["", "Alignment tax (T1 − T0, no case, box; secondary):"]
    for k, x in ot["tax"].items():
        if not x.get("status"):
            L.append(f"- test {k}: {x['est']:+.1f} {ci(x['ci'])} (p two-sided {x['p_two']:.4f}; "
                     f"{x['a']['S']:.0f}/{x['a']['N']} vs {x['b']['S']:.0f}/{x['b']['N']})")
    for k, x in ov["tax"].items():
        if k.startswith("Olmo") and not x.get("status"):
            L.append(f"- val {k}: {x['est']:+.1f} {ci(x['ci'])} (p two-sided {x['p_two']:.4f})")
    L += ["", "Equities rung (box, no case, E1 − E0):"]
    for k, x in ot["equities"].items():
        if not x.get("status"):
            L.append(f"- test {k}: {x['est']:+.1f} {ci(x['ci'])} (p two-sided {x['p_two']:.4f})")
    OUT.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
