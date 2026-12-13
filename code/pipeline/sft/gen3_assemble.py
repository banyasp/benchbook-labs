"""gen3 v1 data (Claude, 2026-12-12 night; Peter: "proceed with gen3 training as appropriate, use your best judgment;
I might revise the mixture tomorrow").

    gen3 v1 = gen3-ng v2 (results/sft/gen3-ng: gen2 minus no-case rows, with 350 M48-verified not_governed rows whose
              targets are base Granite's own no-case verdicts)
            + report option B ("SFT data mixture and epochs"): gen2's 350 trimmed follows rows restored (self 150,
              noflip 100, neighbor 100), taken from gen1-min (same v4min prompt as gen2) with gen2's grounded completion
              where gen2 grounded it (results/sft/gen2/ground-map.jsonl), as gen2 would have included them.
Nothing else changes: same prompts, same targets for every other row, "first" (SFT side) rows then "second" (RL side)
rows, shuffled within each part (seed 3). gen2, gen3-ng and gen1-min are read only.

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen3_assemble      # -> results/sft/gen3/{sft,golden}.jsonl, report.md
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/sft/gen3"
TRIM = {"self": 150, "noflip": 100, "neighbor": 100}


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def main(seed: int = 3):
    ng = _jl(ROOT / "results/sft/gen3-ng/sft.jsonl")
    g2 = {r["id"] for r in _jl(ROOT / "results/sft/gen2/sft.jsonl")}
    G = {g["id"]: g["completion"] for g in _jl(ROOT / "results/sft/gen2/ground-map.jsonl")}
    restored = []
    for r in _jl(ROOT / "results/sft/gen1-min/sft.jsonl"):
        if r["arm"] in TRIM and r["id"] not in g2:
            r = dict(r)
            if r["id"] in G:
                last = r["messages"][-1]["content"]
                opener = last[: len(last) - len(r["completion"])] if last.endswith(r["completion"]) else ""
                r["completion"] = G[r["id"]]
                r["messages"] = [*r["messages"][:-1], {"role": "assistant", "content": opener + r["completion"]}]
                r["grounded"] = True
            r["sha256"] = hashlib.sha256((r["prompt"] + "\x00" + r["completion"]).encode()).hexdigest()
            r["src_run"] = "gen1 (restored trim, gen3 option B)"
            restored.append(r)
    got = Counter(r["arm"] for r in restored)
    assert got == Counter(TRIM), got
    ids = Counter(r["id"] for r in ng + restored)
    assert max(ids.values()) == 1, [i for i, n in ids.items() if n > 1][:5]
    rows = ng + restored
    rng = random.Random(seed)
    first = [r for r in rows if r["part"] == "first"]
    second = [r for r in rows if r["part"] == "second"]
    assert len(first) + len(second) == len(rows)
    rng.shuffle(first)
    rng.shuffle(second)
    rows = first + second
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "sft.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(OUT / "golden.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "prompt_text": r["prompt"], "completion": r["completion"], "prefill": "",
                                "meta": {"mode": "B", "format": r["format"], "arm": r["arm"], "source": r["source"],
                                         "cell": r["cell"], "sha256": r["sha256"], "part": r["part"],
                                         "scaffold": "v4min"}}, ensure_ascii=False) + "\n")
    rel = Counter(r["arm"] for r in rows)
    L = ["# gen3 v1 data", "", f"rows {len(rows)}: {len(first)} first (SFT side), {len(second)} second (RL side)",
         f"= gen3-ng {len(ng)} + restored follows {len(restored)} ({dict(got)}; grounded "
         f"{sum(r.get('grounded') for r in restored)})", "", "| arm | rows | share |", "|---|---|---|"]
    L += [f"| {a} | {n} | {100 * n / len(rows):.1f}% |" for a, n in rel.most_common()]
    (OUT / "report.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
