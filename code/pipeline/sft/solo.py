"""The "trained alone" model (Peter, 2026-12-12): the same reasoning record minus the reference case and the mapping
steps. Trains and evaluates with NO case served, so the thesis comparison (trained + served vs trained alone vs served
alone) has its middle arm.

Rows: gen2's no-case rows (one per train X1, 429 X1s), plus extra distinct targets per X1 so the run sees about as many
rows as gen3-ng (2,596): N_PER_X1 = 6 in all.
  prompt      the v4min no-case prompt, exactly gen2's no-case rows': trace + equities + "Reason through this decision.
              Write your structured decision record as your reply." No case, no "reason analogically".
  completion  fact_enumeration, consideration_enumeration (X1's gold F and K), reasoning, verdict (no relation / via).
  target      the ANSWER KEY (CLAUDE.md general rule 2026-11-13: SFT targets use the correct answer key; the no-case
              exception of 2026-12-12 is about the analogical model's not_governed rows). Made as gen2's: base Granite
              on the no-case prompt with Luna's no-case reasoning + verdict as notes, F + K prefilled
              (targets.guided_nocase), kept iff check_reply passes with the gold choice AND both Jev gates pass
              (supports the gold choice; same argument as Luna's). New samples use seeds 2000+; duplicates of a kept
              text are dropped.

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.solo gen --workers 6
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.solo assemble
Outputs (box only): results/sft/solo/{gen.jsonl, sft.jsonl, golden.jsonl, report.md}. Resumable.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import time
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "results/sft/solo"
GEN2 = ROOT / "results/sft/gen2"
SRC_RUNS = [ROOT / "results/sft/gen1", ROOT / "results/sft/gen2/new"]
N_PER_X1, K = 6, 8


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def _src():
    cells, W = {}, {}
    for run in SRC_RUNS:
        for c in json.load(open(run / "cells.json")):
            cells.setdefault(c["cell"], c)
        for w in _jl(run / "write.jsonl"):
            if w.get("accepted"):
                W.setdefault(w["cell"], w)
    return cells, W


def _base_rows():
    return [r for r in _jl(GEN2 / "sft.jsonl") if r["arm"] == "nocase"]


def gen_stage(workers: int):
    from eval.core import default_judge
    from pipeline.sft import targets as T
    from pipeline.sft.gen2_assemble import nocase_completion
    from pipeline.store import Store
    store, judge = Store(), default_judge()
    cells, W = _src()
    RUN.mkdir(parents=True, exist_ok=True)
    out = RUN / "gen.jsonl"
    done = {r["x1"] for r in _jl(out)}
    rows = [r for r in _base_rows() if r["x1"] not in done]

    def one(r):
        t0 = time.time()
        rec = {"x1": r["x1"], "src_row": r["id"], "cell": r["cell"], "gold_choice": r["gold_choice"]}
        try:
            c, w = cells[r["cell"]], W[r["cell"]]
            p = T.prepare(store, c, aligned=w.get("aligner"))
            ss = T.guided_nocase(store, p, w["text"], k=K, seed0=2000)
            kept, seen = [], {r["completion"]}
            for s in ss:
                s.pop("raw", None)
                if not s["accepted"] or len(kept) >= N_PER_X1 - 1:   # gate only until enough are kept (speed)
                    continue
                s["gate"] = T.gate(p, s["text"], judge, reference=w["text"])
                if not (s["gate"].get("supports") and s["gate"].get("same_argument")):
                    continue
                comp = nocase_completion(p, s["text"], r["gold_choice"])
                if comp and comp not in seen:
                    seen.add(comp)
                    kept.append(comp)
            rec.update(samples=[{k: v for k, v in s.items() if k != "text"} for s in ss], completions=kept)
        except Exception as e:                                  # noqa: BLE001
            rec.update(error=f"{type(e).__name__}: {e}", tb=traceback.format_exc()[-1500:])
        rec["seconds"] = round(time.time() - t0, 1)
        with open(out, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print("solo", r["x1"], len(rec.get("completions") or []), rec.get("error", "")[:100], flush=True)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, rows))


def assemble(seed: int = 3):
    G = {g["x1"]: g for g in _jl(RUN / "gen.jsonl")}
    rows, n_new = [], Counter()
    for r in _base_rows():
        rows.append(dict(r, src_run="gen2", solo_variant=0))
        last = r["messages"][-1]["content"]
        opener = last[: len(last) - len(r["completion"])] if last.endswith(r["completion"]) else ""
        for i, comp in enumerate((G.get(r["x1"]) or {}).get("completions", [])[: N_PER_X1 - 1], start=1):
            msgs = [*r["messages"][:-1], {"role": "assistant", "content": opener + comp}]
            new = dict(r, id=f"{r['id']}-v{i}", completion=comp, messages=msgs, source="granite_nocase_solo",
                       src_run="solo", solo_variant=i)
            new["sha256"] = hashlib.sha256((r["prompt"] + "\x00" + comp).encode()).hexdigest()
            rows.append(new)
            n_new[r["x1"]] += 1
    rng = random.Random(seed)
    first = [r for r in rows if r["part"] == "first"]
    second = [r for r in rows if r["part"] == "second"]
    rng.shuffle(first)
    rng.shuffle(second)
    rows = first + second
    with open(RUN / "sft.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(RUN / "golden.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "prompt_text": r["prompt"], "completion": r["completion"], "prefill": "",
                                "meta": {"mode": "B", "format": r["format"], "arm": "nocase", "source": r["source"],
                                         "cell": r["cell"], "sha256": r["sha256"], "part": r["part"],
                                         "scaffold": "v4min"}}, ensure_ascii=False) + "\n")
    per = Counter(1 + n_new[x] for x in {r["x1"] for r in rows})
    rep = [f"# solo (trained alone) SFT data", "",
           f"- rows: {len(rows)} ({len(first)} first, {len(second)} second); X1s: {len({r['x1'] for r in rows})}",
           f"- rows per X1: {dict(sorted(per.items()))}",
           f"- gen errors: {sum('error' in g for g in G.values())}"]
    (RUN / "report.md").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["gen", "assemble"])
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    gen_stage(a.workers) if a.cmd == "gen" else assemble()


if __name__ == "__main__":
    main()
