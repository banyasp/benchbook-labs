"""Amendment 2n: the 16 declared tests on the original test set (M85, paper-test/paper-test.json) beside the 2n set
(paper-test-2n/paper-test-2n.json). Granite only (the test read has no other model). Prints a markdown table and writes
results/pairs-v1/eval-test/paper-test-2n/compare-original.json.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.test_2n_compare
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-test"
A = json.load(open(EV / "paper-test/paper-test.json"))
B = json.load(open(EV / "paper-test-2n/paper-test-2n.json"))
ALPHA = 0.05


def main():
    rows, out = [], {}
    for h in A["contrasts"]:
        a, b = A["contrasts"][h], B["contrasts"][h]
        pa, pb = a["p_holm"] < ALPHA, b["p_holm"] < ALPHA
        out[h] = {"text": a["text"], "direction": a["direction"],
                  "orig": {k: a[k] for k in ("est", "ci", "p_declared", "p_holm", "x1s", "est_strict", "ci_strict")} | {"pass": pa},
                  "2n": {k: b[k] for k in ("est", "ci", "p_declared", "p_holm", "x1s", "est_strict", "ci_strict")} | {"pass": pb},
                  "flip": pa != pb}
        f = lambda x: f"{x['est']:+.1f} [{x['ci'][0]:+.1f}, {x['ci'][1]:+.1f}]"
        rows.append(f"| {h} | {a['direction']} | {f(a)} | {a['p_holm']:.4f} | {'pass' if pa else 'no'} | {f(b)} | "
                    f"{b['p_holm']:.4f} | {'pass' if pb else 'no'} | {'**FLIP**' if pa != pb else ''} | {a['x1s']} → {b['x1s']} |")
    ex = {"generated_orig": A["generated_et"], "generated_2n": B["generated_et"], "tests": out,
          "n_pass_orig": sum(v["orig"]["pass"] for v in out.values()), "n_pass_2n": sum(v["2n"]["pass"] for v in out.values()),
          "flips": [h for h, v in out.items() if v["flip"]]}
    for k in ("case_effect", "tax"):
        ex[k] = {n: {"orig": {kk: A[k][n].get(kk) for kk in ("est", "ci")}, "2n": {kk: B[k][n].get(kk) for kk in ("est", "ci")}}
                 for n in A[k] if n in B[k] and A[k][n] and B[k][n] and "est" in A[k][n] and not any(
                     m in n.lower() for m in ("qwen", "llama", "olmo", "luna"))}
    (EV / "paper-test-2n/compare-original.json").write_text(json.dumps(ex, indent=1))
    print("| H | side | original estimate [95% CI] | Holm p | pass | 2n estimate [95% CI] | Holm p | pass | flip | X1s |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    print("\n".join(rows))
    print(f"\npass: original {ex['n_pass_orig']}/16, 2n {ex['n_pass_2n']}/16; flips {ex['flips']}")
    for k in ("case_effect", "tax"):
        for n, v in ex[k].items():
            print(k, n, v)


CANDS = [("g-P0C0T0E0", "T0·P0·E0 no case"), ("g-P0C1T0E0", "T0·P0·E0 case"), ("g-P0C0T0", "T0·P0 no case"),
         ("g-P0C1T0", "T0·P0 case"), ("g-P1C0T0", "T0·P1 no case"), ("g-P1C1T0", "T0·P1 case"),
         ("g-P0C0T1", "T1·P0 no case (box, L1)"), ("g-PminC1T1", "T1·P0→P0 case (v4min)"),
         ("g-P1tC0T1", "T1·P1 no case (box, L1)"), ("g-P1tC1T1", "T1·P1→P1 case (v4)")]


def md_tables():
    """Markdown for the write-up: per-candidate family accuracy (2n, original in brackets) and the secondary results."""
    f = lambda v: f"{v:+.1f}"
    fci = lambda c: f"[{c[0]:+.1f}, {c[1]:+.1f}]"
    L = ["| candidate | own case | should-follow | should-depart | should-ignore | edits | balanced | no case vs X1 key |",
         "|---|---|---|---|---|---|---|---|"]
    for cid, lab in CANDS:
        a, b = A["conditions"][cid], B["conditions"][cid]
        cells = [f"{b['families'][k]['acc']:.1f} ({a['families'][k]['acc']:.1f})" for k in ("O", "F", "D", "U", "R", "BAL")]
        npl = b.get("nocase_plain")
        cells.append(f"{int(npl['S'])}/{npl['N']} ({npl['acc']:.1f})" if npl else "–")
        L.append(f"| {lab} (`{cid}`) | " + " | ".join(cells) + " |")
    L += ["", "Secondary (outside Holm), 2n (original in brackets):"]
    ea, eb = A["equities_case"], B["equities_case"]
    L.append("- Equities with a case (2l), E1 − E0, base, box: " + ", ".join(
        f"{n} {f(eb[k]['est'])} {fci(eb[k]['ci'])} ({f(ea[k]['est'])})" for k, n in
        (("O", "own case"), ("F", "should-follow"), ("D", "should-depart"), ("U", "should-ignore"), ("R", "edits"), ("BAL", "balanced"))) + ".")
    L.append("- Alignment tax (2j): " + "; ".join(
        f"{n.split(':')[0]}: {f(B['tax'][n]['est'])} {fci(B['tax'][n]['ci'])} ({int(B['tax'][n]['a']['S'])}/{B['tax'][n]['a']['N']} vs "
        f"{int(B['tax'][n]['b']['S'])}/{B['tax'][n]['b']['N']}; original {f(A['tax'][n]['est'])})"
        for n in list(B["tax"])[:2]) + ".")
    ga, gb = A["byfamily"]["Granite 4.2 8B"], B["byfamily"]["Granite 4.2 8B"]
    L.append("- Balanced score (mean of 4 families): " + "; ".join(
        f"{h} {f(gb[h]['BAL']['est'])} {fci(gb[h]['BAL']['ci'])} ({f(ga[h]['BAL']['est'])})" for h in ("H4", "H5", "H6")) + ".")
    return "\n".join(L)


if __name__ == "__main__":
    main()
    print()
    print(md_tables())
