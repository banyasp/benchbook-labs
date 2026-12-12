"""M42 (2026-12-12, Claude). Code only, over saved eval replies. Unrelated-case (random-arm) numbers on the rebuilt cells
for every val run that had the 23 test-served cells.

For each original run: the random cells M42 left unchanged come from the original run, the 23 rebuilt cells (4 for the
sub100 run) from its `-randfix` re-run, and the no-case control replies from the original run (they serve no case).
Metrics, as in M40/M41: % answer key; % agreeing with the same model's no-case choice (reply i with the case against
reply i without it, on the same X1; a reply with no translated choice never agrees); % labelled not_governed; `u` = no
parsed choice. Also the 23 rebuilt cells alone, old served case against new.

    cd code && ../.venv-evals/bin/python -m eval.analysis.m42_randfix_all
"""
import json
import os

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "..")
EV = os.path.join(ROOT, "results/pairs-v1/eval-val")
FIXED = {(c["x1"], c["x2"]) for c in json.load(open(os.path.join(EV, "cells-val-randfix23.json")))}
FIXED_X1 = {x1 for x1, _ in FIXED}   # one random cell per val X1

RUNS = [  # label, original run, re-run
    ("base Granite (v4)", "base-v4B", "base-v4B-randfix"),
    ("SFT gen1 ckpt-100 (v4)", "sft-ckpt100-v4B", "sft-ckpt100-v4B-randfix"),
    ("SFT gen1 ckpt-300 (v4)", "sft-ckpt300-v4B", "sft-ckpt300-v4B-randfix"),
    ("SFT gen1 final (v4)", "sft-final-v4B", "sft-final-v4B-randfix"),
    ("ckpt-100 + RL (v4)", "ck100rl1-v4B", "ck100rl1-v4B-randfix"),
    ("final + RL pilot1 (v4)", "grpo-pilot1-v4B", "grpo-pilot1-v4B-randfix"),
    ("SFT gen2 (v4min)", "sft-gen2-v4minB", "sft-gen2-v4minB-randfix"),
    ("Qwen3.5-9B (guided, A)", "qwen35-guidedA", "qwen35-guidedA-randfix"),
    ("GPT-6 Luna (v4, A)", "luna-v4", "luna-v4-randfix"),
    ("Claude Haiku 5.5 (v4, A, 16k)", "haiku55-v4-16k", "haiku55-v4-16k-randfix"),
    ("GPT-6 Luna (v4defer, sub100)", "luna-v4defer-sub100", "luna-v4defer-sub100-randfix"),
]


def load(run):
    p = os.path.join(EV, run, "samples.jsonl")
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else None


def metrics(rows, nocase):
    n = len(rows)
    if not n:
        return "—"
    key = sum(r["correct"] == 1.0 for r in rows)
    agree = sum(r["translated_choice"] is not None and r["translated_choice"] == nocase.get((r["x1"], r["idx"]))
                for r in rows)
    ng = sum(r.get("model_relation") == "not_governed" for r in rows)
    u = sum(r["parsed_choice"] is None for r in rows)
    ag = f"agree {agree}/{n} {100 * agree / n:.1f}%" if nocase else "agree n/a (run has no no-case replies)"
    return (f"key {key}/{n} {100 * key / n:.1f}% · {ag} · "
            f"not_gov {100 * ng / n:.1f}% · u{u}")


def main():
    print("| model | fixed cells (corrected) | old cells (as first reported) | 23 rebuilt cells: old served case | "
          "23 rebuilt cells: new served case |")
    print("|---|---|---|---|---|")
    for label, orig, fix in RUNS:
        O, F = load(orig), load(fix)
        if O is None:
            continue
        nocase = {(s["x1"], s["idx"]): s["translated_choice"] for s in O if s["phase"] == "control"}
        rand = [s for s in O if s["phase"] == "random"]
        kept = [s for s in rand if s["x1"] not in FIXED_X1]
        old23 = [s for s in rand if s["x1"] in FIXED_X1]
        if F is None:
            new23, corrected = None, "pending"
        else:
            new23 = [s for s in F if s["phase"] == "random"]
            assert all((s["x1"], s["x2"]) in FIXED for s in new23), fix
            corrected = metrics(kept + new23, nocase)
        print(f"| {label} | {corrected} | {metrics(rand, nocase)} | {metrics(old23, nocase)} | "
              f"{metrics(new23, nocase) if new23 is not None else 'pending'} |")


if __name__ == "__main__":
    main()
