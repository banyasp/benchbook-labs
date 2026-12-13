"""Per-reply no-case reference for not_governed cells (Peter, 2026-12-13, M52).

The gold-prefilled reference (eval.nocase_ref) gives base Granite X1's trace, the equities and the v4 no-case
instructions, prefilled with X1's GOLD fact and consideration enumerations, and keeps its verdict. Eval replies write
their OWN F and K, so a mismatch with that reference mixes two things: what the served case did to the verdict, and how
the reply's F and K differ from gold.

This reference holds F and K fixed at the reply's own: the same prompt and procedure (no case, no mappings), prefilled
with the reply's own `fact_enumeration` and `consideration_enumeration` documents, verbatim as the model typed them. Base Granite writes reasoning + verdict, k samples, modal choice. The reply is correct iff its own choice
equals that mode; both choices are ids in the reply's own option list, so no option alignment is needed.

What it measures: whether the served case changed the verdict GIVEN the F and K the model wrote. What it misses
(Peter's caveat): the reply wrote F and K after seeing the case, so influence that went through F and K is not caught.
The gold-prefilled reference catches both, mixed with F/K extraction differences. Report both.

    PYTHONPATH=code .venv/bin/python -m eval.nocase_ref_reply run [--k 5] [--workers 24]
    PYTHONPATH=code .venv/bin/python -m eval.nocase_ref_reply score
Replies: the M48-far val random cells of base-v4B, sft-final-v4B (gen1), sft-gen2-v4minB, sft-gen3-v4minB (main run +
-randfix + -m48rand, as eval.analysis.m50_gen3_compare). Output (box only): results/nocase-ref/per-reply/refs.jsonl.
Resumable.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import time
import traceback
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/nocase-ref/per-reply/refs.jsonl"
GOLD = ROOT / "results/nocase-ref/granite-4.2-8b/refs.jsonl"
MODELS = [("base + case", "base-v4B"), ("gen1", "sft-final-v4B"), ("gen2", "sft-gen2-v4minB"), ("gen3", "sft-gen3-v4minB")]


def _replies():
    from eval.analysis.m50_gen3_compare import samples
    out = []
    for label, run in MODELS:
        for s in samples(run):
            if s["phase"] == "random":
                out.append({"model": label, "run": run, "sample_id": s["sample_id"], "x1": s["x1"], "x2": s["x2"],
                            "raw_path": s.get("raw_path"), "choice": s.get("parsed_choice"),
                            "gold_ref_correct": s["correct"], "relation": s.get("model_relation")})
    return out


def _raw(r):
    """raw_path is relative to its run folder: the main run, -randfix or -m48rand."""
    p = Path(r["raw_path"])
    if p.is_absolute():
        return p.read_text()
    for suf in ("", "-randfix", "-m48rand"):
        q = ROOT / "results/pairs-v1/eval-val" / (r["run"] + suf) / p
        if q.exists():
            return q.read_text()
    raise FileNotFoundError(p)


def _doc_text(body: str, kind: str) -> str | None:
    """The reply's own document of this kind, verbatim (from its `kind:` line to the next `---`). Verbatim, not parsed
    and re-emitted: base Granite's YAML is often slightly malformed, and the prefill should be what the model typed."""
    m = re.search(rf"^kind:\s*{kind}\s*$", body, re.M)
    if not m:
        return None
    end = re.search(r"^(---\s*|kind:.*)$", body[m.end():], re.M)          # next separator or next document
    return body[m.start(): m.end() + end.start()].rstrip() if end else body[m.start():].rstrip()


def one(store, selfc, r, k, model, seed0=700):
    from eval.allpairs import none_pair
    from harness.client import continue_episode
    from pipeline.sft import targets as T
    body = _raw(r).split("</think>", 1)[-1]
    fe_txt, ce_txt = _doc_text(body, "fact_enumeration"), _doc_text(body, "consideration_enumeration")
    if not fe_txt or not ce_txt:
        return {**r, "error": "reply has no fact_enumeration or consideration_enumeration"}
    opts = set(re.findall(r"\bLIVE-O\d+\b", fe_txt))
    p = T.prepare(store, selfc[r["x1"]])
    st = p.settings.with_(model=model, format_spec="v4")
    ep = T.student_episode(none_pair(store, r["x1"], p.built.pair.equities), store, settings=st)
    partial = fe_txt.rstrip() + "\n---\n" + ce_txt.rstrip() + "\n---\nkind: reasoning\n"
    with ThreadPoolExecutor(k) as ex:
        comps = list(ex.map(lambda i: continue_episode(ep, st.with_(seed=seed0 + i), partial, role="policy",
                                                       seed=seed0 + i), range(k)))
    sm = []
    for i, c in enumerate(comps):
        v = (T.parse_docs(c.raw_text.split("</think>", 1)[-1]).get("verdict") or {})
        ch = v.get("choice")
        sm.append({"i": i, "choice": str(ch) if ch is not None and (not opts or str(ch) in opts) else None,
                   "raw_choice": ch, "finish": c.finish_reason})
    votes = Counter(s["choice"] for s in sm if s["choice"])
    top = votes.most_common()
    ref = top[0][0] if top else None
    tie = len(top) > 1 and top[0][1] == top[1][1]
    if tie:
        ref = next(s["choice"] for s in sm if s["choice"] in {c for c, n in top if n == top[0][1]})
    return {**r, "reply_options": sorted(opts), "samples": sm, "votes": dict(votes), "ref": ref, "tie": tie,
            "n_valid": sum(votes.values()),
            "self_agreement": votes.get(ref, 0) / sum(votes.values()) if votes else None,
            "correct": (str(r["choice"]) == ref) if ref and r["choice"] else None}


def run(k, workers, model):
    from eval.nocase_ref import _self_cells
    from pipeline.store import Store
    store, selfc = Store(), _self_cells()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["sample_id"] + "|" + json.loads(l)["model"] for l in open(OUT)} if OUT.exists() else set()
    todo = [r for r in _replies() if r["sample_id"] + "|" + r["model"] not in done]
    print(f"{len(todo)} replies to do -> {OUT}", flush=True)

    def go(r):
        t0 = time.time()
        try:
            rec = one(store, selfc, r, k, model)
        except Exception as e:                                  # noqa: BLE001
            rec = {**r, "error": f"{type(e).__name__}: {e}", "tb": traceback.format_exc()[-1200:]}
        rec["seconds"] = round(time.time() - t0, 1)
        with open(OUT, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(r["model"], r["x1"][-30:], r["choice"], rec.get("ref"), rec.get("votes"), rec.get("error", "")[:80], flush=True)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(go, todo))


def score():
    import random
    R = [json.loads(l) for l in open(OUT)]
    gold = {r["x1"]: r for r in map(json.loads, open(GOLD))}
    res = {}
    print("| model | replies | matches gold-F/K reference | matches own-F/K reference | own-F/K ref = gold-F/K ref | "
          "unscored (no F/K, no ref, no choice) | own-F/K ref self-agreement |")
    print("|---|---|---|---|---|---|---|")
    for label, _ in MODELS:
        M = [r for r in R if r["model"] == label]
        ok = [r for r in M if r.get("correct") is not None]
        g = sum(r["gold_ref_correct"] for r in M) / len(M)
        o = sum(r["correct"] for r in ok) / len(ok) if ok else float("nan")
        sa = [r["self_agreement"] for r in ok]
        # do the two references name the same course? (own ref is in the reply's option space; compare via the
        # reply's own choice only where the reply chose it: same as asking whether the reply matched both)
        both = sum(1 for r in ok if r["correct"] and r["gold_ref_correct"])
        res[label] = {"n": len(M), "gold": g, "own": o, "n_scored": len(ok), "both": both,
                      "self_agreement": sum(sa) / len(sa) if sa else None}
        print(f"| {label} | {len(M)} | {100 * g:.1f}% | {100 * o:.1f}% ({len(ok)}) | — | {len(M) - len(ok)} | "
              f"{100 * res[label]['self_agreement']:.1f}% |")
    # bootstrap over X1 for own-ref accuracy, and paired differences vs base + case
    by = defaultdict(lambda: defaultdict(list))
    for r in R:
        if r.get("correct") is not None:
            by[r["model"]][r["x1"]].append(float(r["correct"]))
    rng = random.Random(0)
    xs = sorted(set.intersection(*[set(by[m]) for m, _ in MODELS]))
    print(f"\nown-F/K reference, paired over {len(xs)} X1s scored for every model (bootstrap over X1, 4,000, seed 0):")
    mean = lambda m, S: sum(sum(by[m][x]) / len(by[m][x]) for x in S) / len(S)
    for label, _ in MODELS:
        bs = sorted(mean(label, [rng.choice(xs) for _ in xs]) for _ in range(4000))
        print(f"  {label}: {100 * mean(label, xs):.1f} [{100 * bs[100]:.1f}, {100 * bs[3899]:.1f}]")
    for label, _ in MODELS[1:]:
        d = sorted((lambda S: mean(label, S) - mean("base + case", S))([rng.choice(xs) for _ in xs]) for _ in range(4000))
        print(f"  {label} − base + case: {100 * (mean(label, xs) - mean('base + case', xs)):+.1f} [{100 * d[100]:+.1f}, {100 * d[3899]:+.1f}]")
    d = sorted((lambda S: mean("gen3", S) - mean("gen2", S))([rng.choice(xs) for _ in xs]) for _ in range(4000))
    print(f"  gen3 − gen2: {100 * (mean('gen3', xs) - mean('gen2', xs)):+.1f} [{100 * d[100]:+.1f}, {100 * d[3899]:+.1f}]")
    # split by whether the reply said not_governed
    for label, _ in MODELS:
        for rel in ("not_governed", "other"):
            S = [r for r in R if r["model"] == label and r.get("correct") is not None and
                 ((r.get("relation") == "not_governed") == (rel == "not_governed"))]
            if S:
                print(f"  {label} said {rel}: own-ref {100 * sum(r['correct'] for r in S) / len(S):.1f}% ({len(S)})")
    Path(OUT.parent / "score.json").write_text(json.dumps(res, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["run", "score"])
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--model", default="granite-4.2-8b")
    a = ap.parse_args(argv)
    run(a.k, a.workers, a.model) if a.cmd == "run" else score()


if __name__ == "__main__":
    main()
