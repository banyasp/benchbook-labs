"""Pre-analysis input check for the declared Granite test read (Claude, 2026-12-17; M81). Reads ONLY counts, sample ids,
scoring version, score_error fields and file hashes of the declared test runs (no score, choice or correctness field is
read or printed), so it can run before the analysis. Writes results/pairs-v1/eval-test/paper-test-2n/inputs.json
(amendment 2n, 2026-12-17: the 2n cell files; the runs were generated on the original set, so they must cover a SUPERSET
of the 2n in-set cells; the extra cells are counted. The original-set inputs.json (M85) stays in paper-test/.)

    PYTHONPATH=code .venv/bin/python -m eval.analysis.test_read_inputs
    PYTHONPATH=code .venv/bin/python -m eval.analysis.test_read_inputs --model qwen
        # v3 (2026-12-17 ~11 PM ET): Qwen 3.5 9B's declared replication test runs (amendments 2, 2e, 2h-2j, 2m, 2n)
        # -> results/pairs-v1/eval-test/paper-test-2n-qwen/inputs.json. Also counts errors.jsonl lines per part.
    PYTHONPATH=code .venv/bin/python -m eval.analysis.test_read_inputs --model llama
        # v5 (2026-12-18 ~2:30 AM ET): Llama 3.1 8B's declared replication test runs (amendments 2e, 2h-2j, 2m, 2n, 2o)
        # -> results/pairs-v1/eval-test/paper-test-2n-llama/inputs.json. v4 in versions/. Also records, per part, a
        # REFILL-DONE marker and the quarantine file's line count (2o), and refuses a part with a REFILL-PENDING marker.
    PYTHONPATH=code .venv/bin/python -m eval.analysis.test_read_inputs --model llama-v2
        # v6 (2026-12-18 ~6:20 AM ET): the Llama replication read re-run once after amendments 2p (base Llama + detailed v4
        # prompt, case + no case + gen2dist) and 2r (base Llama, box, no equities, no case) -> results/pairs-v1/eval-test/
        # paper-test-2n-llama-v2/inputs.json. The v1 read (M91, paper-test-2n-llama/) is kept unchanged. v5 in versions/.
    PYTHONPATH=code .venv/bin/python -m eval.analysis.test_read_inputs --model olmo
        # v7 (2026-12-18 ~6:30 AM ET): Olmo 3 7B Instruct's declared replication test runs (amendments 2e + note, 2h-2j,
        # 2m, 2n, 2o, 2q, 2r) -> results/pairs-v1/eval-test/paper-test-2n-olmo/inputs.json. v6 in versions/.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-test"
BF = ROOT / "data/datasets/pairs-v1/backflip-repair"
CELLS = {"m49": BF / "cells-test-m49.r69h-rf4-2n.json", "gen2dist": BF / "cells-test-gen2dist.r69h-2n.json"}  # amendment 2n
OUT_DIR = "paper-test-2n"                     # was "paper-test" (M85, original set; kept unchanged)
RUNS = {  # declared Granite test runs (amendments 1a, 2, 2b, 2d, 2h-2m) -> which cell file they cover
    "base-v4boxB-noeq-nocase-r69h": "m49", "base-v4boxB-r69h": "m49", "base-v4boxB-r69h-gen2dist": "gen2dist",
    "base-v4B-r69h": "m49", "base-v4B-r69h-gen2dist": "gen2dist",
    "base-v4boxB-noeq-r69h": "m49", "base-v4boxB-noeq-r69h-gen2dist": "gen2dist",
    "sft-gen5-v4minB-r69h": "m49", "sft-gen5-v4minB-r69h-gen2dist": "gen2dist",
    "sft-gen5-v4boxB-nocase-r69h": "m49",
    "sft-gen5p1-v4B-r69h": "m49", "sft-gen5p1-v4B-r69h-gen2dist": "gen2dist",
    "sft-gen5p1-v4boxB-nocase-r69h": "m49"}
QWEN_RUNS = {  # Qwen 3.5 9B replication test runs (amendments 2, 2e, 2h-2j; crossed read not run, 2m; E0 not declared for Qwen)
    "qwenraw-v4boxB-r69h": "m49", "qwenraw-v4boxB-r69h-gen2dist": "gen2dist",      # base, P0 (box), case + no case
    "qwenraw-v4B-r69h": "m49", "qwenraw-v4B-r69h-gen2dist": "gen2dist",            # base, P1 (v4), case + no case
    "qwensft-v4minB-r69h": "m49", "qwensft-v4minB-r69h-gen2dist": "gen2dist",      # gen5-qwen35, v4min (T1·P0), case
    "qwensft-v4boxB-nocase-r69h": "m49",                                            # gen5-qwen35, no case with box (2j)
    "qwensft-gen5p1-v4B-r69h": "m49", "qwensft-gen5p1-v4B-r69h-gen2dist": "gen2dist",  # gen5-qwen35-p1, v4, case
    "qwensft-gen5p1-v4boxB-nocase-r69h": "m49"}                                     # gen5-qwen35-p1, no case with box (2j)
QWEN_EXCLUDED = {"qwensft-v4boxB-r69h": "amendment 2i: trained model + box prompt on case cells (not run on test)",
                 "qwensft-v4B-r69h": "amendment 2m: crossed read, not run",
                 "qwenraw-v4boxB-noeq-nocase-r69h": "E0 rung: declared for Granite only (2d); no Qwen test run, H0 not tested for Qwen"}
LLAMA_RUNS = {  # Llama 3.1 8B replication test runs (amendments 2e, 2h-2j, 2m, 2n). Base Llama has NO detailed-prompt (v4)
    # test run (2e declares box only), so P1·T0 is absent; no E0 run (2d is Granite only).
    "llamaraw-v4boxB-r69h": "m49", "llamaraw-v4boxB-r69h-gen2dist": "gen2dist",                  # base, P0 (box), case + no case
    "llamasft-gen5-v4minB-r69h": "m49", "llamasft-gen5-v4minB-r69h-gen2dist": "gen2dist",        # run-gen5-llama31, v4min (T1·P0)
    "llamasft-gen5-v4boxB-nocase-r69h": "m49",                                                  # run-gen5-llama31, no case, box (2j)
    "llamasft-gen5p1-v4B-r69h": "m49", "llamasft-gen5p1-v4B-r69h-gen2dist": "gen2dist",          # run-gen5-llama31-p1, v4, case
    "llamasft-gen5p1-v4boxB-nocase-r69h": "m49"}                                                # run-gen5-llama31-p1, no case, box (2j)
LLAMA_EXCLUDED = {"llamasft-gen5-v4boxB-r69h": "amendment 2i: trained model + box prompt on case cells (test jobs cancelled, no folder)",
                  "llamaraw-v4B-r69h": "not declared on test (2e: base Llama with the box prompt only); H1, H4, H5 not testable for Llama",
                  "llamaraw-v4boxB-noeq-nocase-r69h": "E0 rung: declared for Granite only (2d); H0 not tested for Llama"}
LLAMA_V2_RUNS = {**LLAMA_RUNS,   # v6: amendments 2p (T0·P1) and 2r (E0 rung)
                 "llamaraw-v4B-r69h": "m49", "llamaraw-v4B-r69h-gen2dist": "gen2dist",          # base, P1 (v4), case + no case (2p)
                 "llamaraw-v4boxB-noeq-nocase-r69h": "m49"}                                     # base, box, no equities, no case (2r)
LLAMA_V2_EXCLUDED = {k: v for k, v in LLAMA_EXCLUDED.items() if k not in LLAMA_V2_RUNS}
OLMO_RUNS = {  # Olmo 3 7B Instruct replication test runs (amendments 2e + 9:04 AM note: SFT = run-gen5-olmo3b; 2h: SFT at
    # v4min; 2j: SFT no case with box; 2q: base + detailed v4; 2r: base, box, no equities, no case). No detailed-prompt Olmo
    # adapter exists (results/sft has no run-gen5-olmo3*-p1), so T1[P1-trained]·P1 is absent and H6 is not testable.
    "olmoraw-v4boxB-r69h": "m49", "olmoraw-v4boxB-r69h-gen2dist": "gen2dist",                    # base, P0 (box), case + no case
    "olmoraw-v4B-r69h": "m49", "olmoraw-v4B-r69h-gen2dist": "gen2dist",                          # base, P1 (v4), case + no case (2q)
    "olmoraw-v4boxB-noeq-nocase-r69h": "m49",                                                   # base, box, no equities, no case (2r)
    "olmosft3b-gen5-v4minB-r69h": "m49", "olmosft3b-gen5-v4minB-r69h-gen2dist": "gen2dist",      # run-gen5-olmo3b, v4min (T1·P0)
    "olmosft3b-gen5-v4boxB-nocase-r69h": "m49"}                                                 # run-gen5-olmo3b, no case, box (2j)
OLMO_EXCLUDED = {"olmosft3b-gen5-v4boxB-r69h": "amendment 2i: trained model + box prompt on case cells (test jobs cancelled, no folder)",
                 "olmosft-*": "the first Olmo adapter run-gen5-olmo3 (O92), replaced by run-gen5-olmo3b (amendment 2e note); no test folder",
                 "olmosft3b-gen5p1-*": "no detailed-prompt-trained Olmo adapter exists (never trained or declared): H6 not testable for Olmo"}
EXCLUDED = {"sft-gen5-v4boxB-r69h": "amendment 2i: trained model + box prompt on case cells, records only (7 partial parts)"}
REFS = ROOT / "results/nocase-ref/granite-4.2-8b/refs.jsonl"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def parts(run):
    out = {}
    for d in EV.glob(f"{run}-p*of*"):
        m = re.fullmatch(re.escape(run) + r"-p(\d+)of(\d+)", d.name)
        if m:
            if (d / "REFILL-PENDING-revert-20261218.json").exists():   # v4 (2026-12-18): revert-recovery refill pending
                raise SystemExit(f"refill pending (revert 2026-12-18) in {d}: not read until regenerated")
            out[int(m.group(1))] = (int(m.group(2)), d)
    return out


def main():
    global OUT_DIR, RUNS, EXCLUDED, REFS
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["granite", "qwen", "llama", "llama-v2", "olmo"], default="granite")
    model = ap.parse_args().model
    if model == "qwen":
        OUT_DIR, RUNS, EXCLUDED = "paper-test-2n-qwen", QWEN_RUNS, QWEN_EXCLUDED
        REFS = ROOT / "results/nocase-ref/qwen3.5-9b/refs.jsonl"
    elif model == "llama":
        OUT_DIR, RUNS, EXCLUDED = "paper-test-2n-llama", LLAMA_RUNS, LLAMA_EXCLUDED
        REFS = ROOT / "results/nocase-ref/llama-3.1-8b-instruct/refs.jsonl"
    elif model == "llama-v2":
        OUT_DIR, RUNS, EXCLUDED = "paper-test-2n-llama-v2", LLAMA_V2_RUNS, LLAMA_V2_EXCLUDED
        REFS = ROOT / "results/nocase-ref/llama-3.1-8b-instruct/refs.jsonl"
    elif model == "olmo":
        OUT_DIR, RUNS, EXCLUDED = "paper-test-2n-olmo", OLMO_RUNS, OLMO_EXCLUDED
        REFS = ROOT / "results/nocase-ref/olmo-3-7b-instruct/refs.jsonl"
    inset = {k: [c for c in json.load(open(f)) if c.get("in_set") is not False] for k, f in CELLS.items()}
    res = {"cells": {k: {"path": str(f.relative_to(ROOT)), "sha256": sha(f), "in_set": len(inset[k]),
                         "x1s": len({c["x1"] for c in inset[k]})} for k, f in CELLS.items()},
           "refs": {"path": str(REFS.relative_to(ROOT)), "sha256": sha(REFS)}, "runs": {}, "excluded": EXCLUDED, "ok": True}
    test_x1 = {c["x1"] for c in inset["m49"]}
    refs = {json.loads(l)["x1"] for l in open(REFS) if json.loads(l).get("ref")}
    res["refs"]["test_x1s_with_ref"] = len(test_x1 & refs)
    res["refs"]["test_x1s"] = len(test_x1)
    for run, which in RUNS.items():
        P = parts(run)
        e = {"parts": len(P), "parts_declared": None, "problems": []}
        if not P:
            e["problems"].append("no parts found")
        else:
            ns = {v[0] for v in P.values()}
            n = ns.pop() if len(ns) == 1 else None
            e["parts_declared"] = n
            if n is None or set(P) != set(range(1, n + 1)):
                e["problems"].append(f"part set incomplete or mixed: {sorted(P)} of {ns or n}")
        cells_cov, x1_cov, ids, n_samples, n_exp, serr, ver = set(), set(), Counter(), 0, 0, 0, Counter()
        e["files"] = {}
        for i in sorted(P):
            d = P[i][1]
            cfg = json.load(open(d / "config.json"))
            cells = [c for c in cfg["cells"] if c.get("in_set") is not False]
            x1 = {c["x1"] for c in cells}
            k = cfg["k"]
            exp = (0 if cfg.get("control_only") else k * len(cells)) + (0 if cfg.get("no_control") else k * len(x1))
            sp = d / "samples.jsonl"
            got = 0
            if sp.exists():
                for l in open(sp):
                    if not l.strip():
                        continue
                    s = json.loads(l)
                    got += 1
                    ids[s["sample_id"]] += 1
                    serr += bool(s.get("score_error"))
                    ver[(s.get("scoring") or {}).get("version")] += 1
                e["files"][d.name] = {"samples_sha256": sha(sp), "samples": got, "expected": exp,
                                      "config": {kk: cfg.get(kk) for kk in ("model", "scaffold", "mode", "equities", "k", "control_only", "no_control")}}
            else:
                e["files"][d.name] = {"samples": 0, "expected": exp}
            qf = d / "samples.quarantine-revert-20261218.jsonl"           # v5: amendment 2o bookkeeping (read-only)
            e["files"][d.name]["refill_done_marker"] = (d / "REFILL-DONE-revert-20261218.json").exists()
            e["files"][d.name]["quarantined_lines"] = sum(1 for l in open(qf) if l.strip()) if qf.exists() else 0
            ep = d / "errors.jsonl"
            nerr = sum(1 for l in open(ep) if l.strip()) if ep.exists() else 0
            e["files"][d.name]["errors_jsonl"] = nerr
            if nerr:
                e["problems"].append(f"{d.name}: {nerr} lines in errors.jsonl")
            if got != exp:
                e["problems"].append(f"{d.name}: {got} samples, expected {exp}")
            n_samples += got
            n_exp += exp
            cells_cov |= {(c["arm"], c["x1"], c["x2"]) for c in cells}
            x1_cov |= x1
        want = {(c["arm"], c["x1"], c["x2"]) for c in inset[which]}
        if not (P and next(iter(e["files"].values()))["config"].get("control_only")):
            if not want <= cells_cov:
                e["problems"].append(f"{len(want - cells_cov)} of {len(want)} 2n cells not covered")
            e["cells_beyond_2n"] = len(cells_cov - want)        # amendment-2n exclusions (and none else expected)
        e.update(samples=n_samples, expected=n_exp, duplicate_ids=sum(1 for v in ids.values() if v > 1), score_errors=serr,
                 scoring=dict(ver), x1s=len(x1_cov))
        if e["duplicate_ids"]:
            e["problems"].append(f"{e['duplicate_ids']} duplicate sample ids")
        if serr:
            e["problems"].append(f"{serr} score errors")
        if set(ver) != {"allpairs-scoring-v5.3"}:
            e["problems"].append(f"scoring versions {dict(ver)}")
        res["runs"][run] = e
        res["ok"] &= not e["problems"]
    out = EV / OUT_DIR
    out.mkdir(exist_ok=True)
    (out / "inputs.json").write_text(json.dumps(res, indent=1))
    for run, e in res["runs"].items():
        print(f"{run}: parts {e['parts']}/{e['parts_declared']}, samples {e['samples']}/{e['expected']}, score_errors {e['score_errors']}, "
              f"dups {e['duplicate_ids']}, x1s {e['x1s']}, scoring {e['scoring']}" + (f"  PROBLEMS {e['problems']}" if e["problems"] else ""))
    print("cells", json.dumps(res["cells"]), "refs", json.dumps(res["refs"]))
    print("ALL OK" if res["ok"] else "NOT OK")


if __name__ == "__main__":
    main()
