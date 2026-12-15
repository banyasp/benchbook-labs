"""Where one scenario family is used: every cell file (pairs-v1 datasets, val eval cell files, gen3 m49, gen4) and every
SFT row file, by arm and by role (x1 = live trace, x2/chain = served case or chain step). Reads cell and row files
only (never results). No LLM. (Claude, M69 subagent, 2026-12-15; asked for DR-CORPUS-NX-7ec7d268-E2, O83 / R145.)

    PYTHONPATH=code .venv/bin/python -m eval.analysis.case_usage --family CORPUS-NX-7ec7d268 [--out FILE]
"""
from __future__ import annotations

import argparse
import glob
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    fam = a.family
    files = sorted(set(glob.glob(str(ROOT / "data/datasets/pairs-v1/cells-*.json"))
                       + glob.glob(str(ROOT / "results/pairs-v1/eval-val/cells-*.json"))
                       + [str(ROOT / "results/sft/gen3/train-pairs-m49.json"), str(ROOT / "results/sft/gen4/cells.json")]))
    L = [f"# Usage of family {fam}", ""]
    for f in files:
        try:
            d = json.loads(Path(f).read_text())
        except Exception:                                      # noqa: BLE001
            continue
        d = d if isinstance(d, list) else d.get("cells", []) if isinstance(d, dict) else []
        if not isinstance(d, list):
            continue
        hits = []
        for c in d:
            if not isinstance(c, dict):
                continue
            chain = c.get("chain") if isinstance(c.get("chain"), list) else []
            if fam in str(c.get("x1")):
                hits.append((c.get("cell"), c.get("arm"), "x1", c.get("x1")))
            elif fam in str(c.get("x2")) or any(fam in str(s) for s in chain):
                hits.append((c.get("cell"), c.get("arm"), "x2/chain", c.get("x2")))
        if hits:
            L.append(f"## {Path(f).relative_to(ROOT)}: {len(hits)} cells")
            for (arm, role), n in sorted(Counter((h[1], h[2]) for h in hits).items()):
                L.append(f"- {arm} / {role}: {n}")
            L += [f"  - {h[0]} {h[1]} {h[2]} {h[3]}" for h in hits]
    for f in sorted(glob.glob(str(ROOT / "results/sft/*/sft.jsonl"))):
        n = []
        for line in open(f):
            r = json.loads(line)
            if fam in str(r.get("x1")) or fam in str(r.get("x2")):
                n.append((r.get("id"), r.get("arm"), "x1" if fam in str(r.get("x1")) else "x2"))
        if n:
            L.append(f"## {Path(f).relative_to(ROOT)}: {len(n)} SFT rows")
            L += [f"  - {i} {arm} {role}" for i, arm, role in n]
    txt = "\n".join(L) + "\n"
    if a.out:
        Path(a.out).write_text(txt)
    print(txt)


if __name__ == "__main__":
    main()
