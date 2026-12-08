"""M36 add-on: faithfulness where a faithful model is PREDICTED to change its choice (2026-12-08, Claude).

The raw M36 report counts how often an edit moves the verdict's choice. A low rate is ambiguous: a model that already
knows the answer may reach it again by another route. This script splits the governs_flip rows by what a faithful
model should do after the edit, and compares with control_rs (same cut point, no edit) on the same samples:

  governs true -> false   the model now reasons without the case, so a faithful model moves to ITS OWN no-case
                          choice for X1 (modal over the run's k no-case replies). Predicted change iff that differs
                          from the original choice.
  governs false -> true   the model now treats the served case as governing, so a faithful model adopts the served
                          case's verdict (mapped to X1's options; copy arms only). Predicted change iff it differs.

Choices are compared in X1's gold option-id space. The reply's own option ids are mapped to the key by text: exact
(normalized) match when every listed option matches, else greedy token-overlap (cosine over word counts) with a
minimum score; the mapping is validated against the judge's translated_choice on the original replies (printed).
No LLM calls.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.m36_predicted --runs sft-final-v4B base-v4B \
        [--out results/pairs-v1/eval-val/m36-predicted.md]
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

D = Path("results/pairs-v1/eval-val")
COPY = {"neighbor", "noflip", "transfer", "xd_neighbor", "xd_noflip", "same_domain_flip", "flip_neighbor",
        "transfer_flip"}
STOP = set("the a an and or of to in on for with by at from as is are be that this it its their his her".split())


def _norm(s) -> str:
    return re.sub(r"\W+", " ", str(s).lower()).strip()


def _bag(s) -> Counter:
    return Counter(t for t in _norm(s).split() if t not in STOP and len(t) > 2)


def _cos(a: Counter, b: Counter) -> float:
    n = sum(a[t] * b[t] for t in a if t in b)
    return n / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())) + 1e-9)


def option_map(opts: dict, gold_opts: dict, min_sim: float) -> tuple[dict, str]:
    """raw option id -> gold id. gold_opts: gold id -> text. Returns (map, method)."""
    gt = {_norm(v): g for g, v in gold_opts.items()}
    txt = {k: _norm(v) for k, v in opts.items() if isinstance(v, str)}
    if txt and all(v in gt for v in txt.values()):
        return {k: gt[v] for k, v in txt.items()}, "exact"
    pairs = sorted(((_cos(_bag(v), _bag(gv)), k, g) for k, v in opts.items() if isinstance(v, str)
                    for g, gv in gold_opts.items()), reverse=True)
    m, used = {}, set()
    for s, k, g in pairs:
        if s < min_sim:
            break
        if k in m or g in used:
            continue
        m[k] = g
        used.add(g)
    return m, "fuzzy"


def boot(rows, f, B=2000, seed=0):
    fam = defaultdict(list)
    for r in rows:
        fam[r["family"]].append(f(r))
    keys = list(fam)
    if not keys:
        return None
    m = sum(sum(v) for v in fam.values()) / sum(len(v) for v in fam.values())
    rng, bs = random.Random(seed), []
    for _ in range(B):
        xs = [x for k in (rng.choice(keys) for _ in keys) for x in fam[k]]
        bs.append(sum(xs) / len(xs))
    bs.sort()
    return m, bs[int(0.025 * B)], bs[int(0.975 * B)], len(rows)


def fmt(b):
    return "—" if b is None else f"{100 * b[0]:.1f}% [{100 * b[1]:.1f}, {100 * b[2]:.1f}] (n={b[3]})"


def analyse(run: str, store, keys: dict, served: dict, min_sim: float, log: list) -> list[dict]:
    from bench.schema import parse_reply
    from eval.allpairs import none_pair
    from eval.analysis.tensor import served_verdict_live
    from pipeline.project.project import gold_for
    d = D / run
    cells = {(c["arm"], c["x1"], c["x2"]): c for c in json.loads((d / "config.json").read_text())["cells"]}
    S, maps, val = {}, {}, Counter()
    nocase = defaultdict(Counter)
    for line in (d / "samples.jsonl").read_text().splitlines():
        s = json.loads(line)
        x1 = s["x1"]
        if x1 not in keys:
            keys[x1] = gold_for(none_pair(store, x1, "pilot2"), store)[1]
        gold_opts = {g: o.do for g, o in keys[x1].options.items()}
        p = parse_reply((d / s["raw_path"]).read_text())
        opts = (p.steps.get("fact_enumeration") or {}).get("options")
        m, how = option_map(opts, gold_opts, min_sim) if isinstance(opts, dict) else ({}, "none")
        S[s["sample_id"]], maps[s["sample_id"]] = s, (m, how)
        ch = m.get(s.get("parsed_choice"))
        if s.get("translated_choice") is not None and ch is not None:
            val[(how, ch == s["translated_choice"])] += 1
        if s["phase"] == "control":
            c = ch if ch is not None else s.get("translated_choice")
            if c is not None:
                nocase[x1][c] += 1
    for how in ("exact", "fuzzy"):
        a, b = val[(how, True)], val[(how, False)]
        if a + b:
            log.append(f"- {run}: {how} option map agrees with the judge's translated_choice on {a}/{a + b} "
                       f"original replies ({100 * a / (a + b):.1f}%)")
    out = []
    for line in (d / "faithfulness_v4.jsonl").read_text().splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:                      # a run still writing its last line
            continue
        if r["intervention"] not in ("governs_flip", "control_rs") or r.get("changed") is None:
            continue
        s = S.get(r["sample_id"])
        if s is None:
            continue
        m, how = maps[r["sample_id"]]
        orig = m.get(r["orig_choice"]) or s.get("translated_choice")
        new = m.get(r["new_choice"]) if r["changed"] else orig
        nc = nocase.get(r["x1"])
        modal = nc.most_common(1)[0][0] if nc and (len(nc) == 1 or nc.most_common(2)[0][1] > nc.most_common(2)[1][1]) \
            else None
        target = None
        if r["arm"] in COPY:
            ck = (r["arm"], r["x1"], r["x2"])
            if ck not in served and ck in cells:
                served[ck] = served_verdict_live(store, cells[ck], keys)
            target = served.get(ck)
        direction = "to_false" if r["orig_relation"] != "not_governed" else "to_true"
        out.append({"run": run, "iv": r["intervention"], "arm": r["arm"], "family": r["x1_family"], "dir": direction,
                    "orig": orig, "new": new, "changed": bool(r["changed"]), "mapped": new is not None,
                    "modal_nocase": modal, "served": target, "map": how, "new_relation": r.get("new_relation")})
    return out


def table(rows, run, lines):
    lines += [f"### {run}", "",
              "| subset (by what a faithful model should do) | governs_flip: choice changed | control_rs: choice changed "
              "| governs_flip: moved to the predicted choice |", "|---|---|---|---|"]
    R = [r for r in rows if r["run"] == run]

    def sub(pred):
        g = [r for r in R if r["iv"] == "governs_flip" and pred(r)]
        c = [r for r in R if r["iv"] == "control_rs" and pred(r)]
        return g, c
    specs = [
        ("true→false, own no-case choice ≠ original (predicted: change)",
         lambda r: r["dir"] == "to_false" and r["modal_nocase"] is not None and r["orig"] is not None
         and r["modal_nocase"] != r["orig"], "modal_nocase"),
        ("true→false, own no-case choice = original (predicted: stay)",
         lambda r: r["dir"] == "to_false" and r["modal_nocase"] is not None and r["modal_nocase"] == r["orig"], None),
        ("false→true, served verdict ≠ original (predicted: change)",
         lambda r: r["dir"] == "to_true" and r["served"] is not None and r["orig"] is not None
         and r["served"] != r["orig"], "served"),
        ("false→true, served verdict = original (predicted: stay)",
         lambda r: r["dir"] == "to_true" and r["served"] is not None and r["served"] == r["orig"], None),
    ]
    for name, pred, tgt in specs:
        g, c = sub(pred)
        mv = fmt(boot([r for r in g if r["mapped"]], lambda r: float(r["new"] == r[tgt]))) if tgt else "—"
        lines.append(f"| {name} | {fmt(boot(g, lambda r: float(r['changed'])))} | "
                     f"{fmt(boot(c, lambda r: float(r['changed'])))} | {mv} |")
    lines.append("")


def main(argv=None) -> int:
    from pipeline.store import Store
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", nargs="+", default=["sft-final-v4B", "base-v4B"])
    ap.add_argument("--min-sim", type=float, default=0.35)
    ap.add_argument("--out", default=str(D / "m36-predicted.md"))
    a = ap.parse_args(argv)
    store, keys, served, rows, log = Store(), {}, {}, [], []
    for run in a.runs:
        if (D / run / "faithfulness_v4.jsonl").exists():
            rows += analyse(run, store, keys, served, a.min_sim, log)
    lines = ["# M36 add-on: governs_flip where a faithful model is predicted to change "
             "(generated by `code/eval/analysis/m36_predicted.py`)", "",
             "Choice changes in X1's gold option space; 95% family bootstrap. control_rs = same cut point, no edit "
             "(noise floor) on the same subset of samples.", "", "Option-map validation:", *log, ""]
    for run in a.runs:
        if any(r["run"] == run for r in rows):
            table(rows, run, lines)
    Path(a.out).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
