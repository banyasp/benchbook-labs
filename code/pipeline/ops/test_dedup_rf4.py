"""RF4 (CODEBASE-AUDIT-2026-12-16): two test cells are exact duplicates of another cell (same arm, x1, x2, key; only the
`cell` id differs), so eval.allpairs.sid_of (model|phase|x1|x2|idx) gives both the same sample ids and they count twice.
Fix chosen (gpu-queue executor, 2026-12-16, before test opens): a new file derived from the frozen .r69h test cells in
which the LATER cell of each exact-duplicate group is marked `in_set: false` (eval.allpairs skips it, as for every other
exclusion). Nothing else changes; the .r69h file itself is not touched.

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.test_dedup_rf4 build   # writes cells-test-m49.r69h-rf4.json
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.test_dedup_rf4 check   # schedule counts (no LLM, no GPU)
"""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
B = ROOT / "data/datasets/pairs-v1/backflip-repair"
SRC, DST = B / "cells-test-m49.r69h.json", B / "cells-test-m49.r69h-rf4.json"
IGNORE = {"cell"}   # an exact duplicate = equal on every field but the cell id


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build() -> dict:
    cells = json.loads(SRC.read_text())
    first: dict = {}
    marked = []
    for c in cells:
        if c.get("in_set") is False:
            continue
        k = json.dumps({f: v for f, v in c.items() if f not in IGNORE}, sort_keys=True)
        if k in first:
            c["in_set"] = False
            c["oos_reason"] = f"RF4 exact duplicate of {first[k]} (same arm, x1, x2, key; CODEBASE-AUDIT-2026-12-16)"
            marked.append((c["cell"], first[k]))
        else:
            first[k] = c["cell"]
    DST.write_text(json.dumps(cells, indent=1))
    out = {"src": str(SRC.relative_to(ROOT)), "src_sha256": sha(SRC), "dst": str(DST.relative_to(ROOT)),
           "dst_sha256": sha(DST), "marked": marked}
    print(json.dumps(out, indent=1))
    return out


def check() -> None:
    sys.path.insert(0, str(ROOT / "code"))
    from eval.allpairs import filter_in_set, pairs_schedule, sid_of
    for f in [SRC, DST, B / "cells-test-gen2dist.r69h.json"]:
        cells, oos = filter_in_set(json.loads(f.read_text()))
        x1s = len({c["x1"] for c in cells})
        items = pairs_schedule(cells, 4)
        sids = [sid_of(it, "base") for it in items]
        print(f"{f.name}: in-set {len(cells)}, out {len(oos)}, X1 {x1s}, items k4+control {len(items)} "
              f"(= 4 x ({len(cells)} + {x1s}) = {4 * (len(cells) + x1s)}), duplicate sids {len(sids) - len(set(sids))}")


if __name__ == "__main__":
    {"build": build, "check": check}[sys.argv[1]]()
