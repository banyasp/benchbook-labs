"""Per-arm (phase) val accuracy for the Qwen SFT run next to base Qwen and the Granite gen3 runs (Claude, 2026-12-15).

Reads each run's samples.jsonl as scored (allpairs-scoring-v5.1). `correct` includes the LOOSENED omitted-list course
fallback (*); `strict` is `correct_without_loosened`. Also: off-menu share, no-verdict share (offmenu_cause).
Usage: PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.qwensft_by_arm [--out path.md]
"""
import argparse, collections, json, pathlib

RUNS = ["qwenraw-v4B", "qwensft-v4minB", "sft-gen3-v4minB", "sft-gen3first1ep-v4minB"]
D = pathlib.Path("results/pairs-v1/eval-val")


def load(run):
    out = collections.defaultdict(list)
    for l in open(D / run / "samples.jsonl"):
        if l.strip():
            r = json.loads(l)
            out[r["phase"]].append(r)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/pairs-v1/eval-val/qwensft-v4minB/by-arm.md")
    a = ap.parse_args()
    data = {r: load(r) for r in RUNS}
    phases = sorted(set().union(*[set(d) for d in data.values()]))
    lines = ["# Val accuracy by arm (allpairs-scoring-v5.1; * = includes loosened omitted-list fallback)", "",
             "**`random` row: scored against X1's answer key (cells carry key_source x1_gold), NOT the base no-case "
             "reference the rule requires (R137). Use eval.analysis.qwensft_vs_gen3_paired / m50_gen3_compare for the "
             "unrelated arm.**", "",
             "| arm | " + " | ".join(RUNS) + " |", "|---|" + "---|" * len(RUNS)]
    for ph in phases:
        row = [ph]
        for r in RUNS:
            xs = data[r].get(ph, [])
            if not xs:
                row.append("—"); continue
            n = len(xs); c = sum(x["correct"] or 0 for x in xs); s = sum(x.get("correct_without_loosened", x["correct"]) or 0 for x in xs)
            om = sum(bool(x.get("off_menu")) for x in xs); nv = sum(x.get("offmenu_cause") == "no_verdict" for x in xs)
            star = "*" if c != s else ""
            row.append(f"{c:.0f}/{n} ({100*c/n:.1f}%){star} strict {100*s/n:.1f}% · off-menu {om} · no verdict {nv}")
        lines.append("| " + " | ".join(row) + " |")
    pathlib.Path(a.out).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
