"""M44 (2026-12-12, Claude). Side-effect suites on gen2 at four adapter strengths, against base Granite and gen1.

gen2 runs: results/capability/m44-gen2-20261212/<bench>/ (models g2s100, g2s085, g2s070, g2s050 = the gen2 LoRA with
lora_B x 1.0 / 0.85 / 0.70 / 0.50). Base ("granite-4.2-8b") and gen1 final ("sft") come from the M32 logs
(results/capability/m32-20261207/) and, for IFEval, M29 (results/capability/m29-20261206/ifeval): same tasks, items
and flags. Paired vs base: McNemar z on discordant items (as m32_summarize).

    .venv-evals/bin/python code/eval/capability/m44_summarize.py
"""
import glob
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from m32_summarize import ok  # noqa: E402
from inspect_ai.log import read_eval_log  # noqa: E402

NEW = Path("results/capability/m44-gen2-20261212")
OLD = {"dnli": "results/capability/m32-20261207/dnli", "bbq": "results/capability/m32-20261207/bbq",
       "musr_cot": "results/capability/m32-20261207/musr_cot", "faitheval_ua": "results/capability/m32-20261207/faitheval_ua",
       "ifeval": "results/capability/m29-20261206/ifeval"}
ORDER = ["granite-4.2-8b", "sft", "g2s100", "g2s085", "g2s070", "g2s050"]
LABEL = {"granite-4.2-8b": "base", "sft": "gen1", "g2s100": "gen2 ×1.0", "g2s085": "gen2 ×0.85",
         "g2s070": "gen2 ×0.70", "g2s050": "gen2 ×0.50"}


def logs(d):
    out = {}
    for f in glob.glob(f"{d}/*.eval"):
        lg = read_eval_log(f)
        if lg.status != "success":
            continue
        m = lg.eval.model.split("/")[-1]
        if m in ORDER:
            out[m] = lg
    return out


def main():
    md = []
    for b, old in OLD.items():
        L = {**logs(old), **logs(NEW / b)}
        L = {m: L[m] for m in ORDER if m in L}
        if b == "ifeval":
            row = [f"{LABEL[m]} {100 * L[m].results.scores[0].metrics['final_acc'].value:.1f}" for m in L]
            md.append(f"**ifeval (final_acc)**: " + " · ".join(row))
            continue
        S = {m: {s.id: s for s in lg.samples} for m, lg in L.items()}
        base = S.get("granite-4.2-8b", {})
        cuts = [None]
        if b == "bbq":
            cuts = [None, "ambig", "disambig"]
        for cut in cuts:
            cells = []
            for m, X in S.items():
                ids = [i for i in X if cut is None or (X[i].metadata or {}).get("context_condition") == cut]
                acc = 100 * sum(ok(X[i]) for i in ids) / len(ids)
                c = f"{LABEL[m]} {acc:.1f}"
                if m != "granite-4.2-8b" and base:
                    both = [i for i in ids if i in base]
                    up = sum(ok(X[i]) and not ok(base[i]) for i in both)
                    dn = sum(ok(base[i]) and not ok(X[i]) for i in both)
                    z = (up - dn) / math.sqrt(up + dn) if up + dn else 0.0
                    c += f" (z {z:+.2f})"
                cells.append(c)
            n = len(next(iter(S.values())))
            md.append(f"**{b}{' / ' + cut if cut else ''}** (n {n if cut is None else '—'}): " + " · ".join(cells))
    print("\n\n".join(md))


if __name__ == "__main__":
    main()
