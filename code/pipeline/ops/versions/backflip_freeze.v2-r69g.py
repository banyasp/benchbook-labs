"""Freeze the back-flip repair cells (Peter, 2026-12-16 evening, relayed by main): undo the C′ carry, then freeze.

For every <stem>.r69b.json in data/datasets/pairs-v1/backflip-repair/ write <stem>.r69f.json (the frozen set):
  - start from .r69b;
  - every revised-family cell ("revised" in its arm: revised and revised_* compositions, styleswap revised cells) goes
    back to its v1 source cell: old X1 and C′@v1 (main / Peter, 2026-12-16 evening; this includes M69's own r69 rows
    in revised-comp-train, which had X1@v2 and 4 derive-made C′@v2, so it differs from their .r69m rows);
  - every in_set:false mark that .r69b holds is kept (fields in_set, in_set_reason, oos_reason, oos_units,
    out_of_set_reason, flag_backflip_unrepaired; flags are unioned), including the main session's R145 / R143 marks;
  - changed-only files (pairs-v1 sources) keep a reverted cell only if it differs from the source (a mark) or is out of
    set; otherwise it falls back to the source cell;
    complete files keep every cell;
  - .r69b is not touched.
Check: no revised-family cell of any .r69f references a C′ version made by the carry (results/backflip-repair/
cprime-carry/versions.jsonl) in x2 / cprime / chain, and its x1 is the pre-carry x1. Also: every cell out of set in
.r69b is out of set in .r69f. No LLM.

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_freeze build
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_freeze withdraw-carry
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_freeze build-g    # .r69f -> .r69g (repair scoped to flip cells)
"""
from __future__ import annotations

import argparse
import copy
import json
from collections import Counter
from pathlib import Path

from .backflip_repair import OUT, append, jl, now
from .backflip_repair_cells import NEW, SPLIT_FILES, _load_cells

MARK_FIELDS = ("in_set_reason", "oos_reason", "oos_units", "out_of_set_reason", "flag_backflip_unrepaired")
CARRY = OUT / "cprime-carry" / "versions.jsonl"


def is_revised(c: dict) -> bool:
    return "revised" in str(c.get("arm") or "")


def orig_id(c: dict) -> str:
    """The source cell id: repair_m69.from_cell, else the id without a -r69 / -r69b / -r69m tag (cells that only gained
    a mark or flag were renamed without a repair_m69 record)."""
    import re
    return (c.get("repair_m69") or {}).get("from_cell") or re.sub(r"-r69[a-z]*$", "", c.get("cell") or "")


def files() -> list[tuple[str, str, Path, bool]]:
    """(split, stem, source path, complete) for every .r69b file. Cells without an id (lookalike) are keyed
    <name>#<index> as the cell builders key them (src_index)."""
    out = []
    for split, fs in SPLIT_FILES.items():
        for name, (path, complete) in fs.items():
            stem = name if complete else f"cells-{name}-{split}"
            if (NEW / f"{stem}.r69b.json").exists():
                out.append((split, stem, path, complete))
    return out


def src_index(stem: str, split: str, path: Path) -> dict:
    name = stem.removeprefix("cells-").removesuffix(f"-{split}") if stem.startswith("cells-") and stem.endswith(f"-{split}") else stem
    return {(c.get("cell") or f"{name}#{i}"): c for i, c in enumerate(_load_cells(path))}


def build() -> dict:
    from pipeline.store import write_json
    carry_ids = {r["to"] for r in jl(CARRY)}
    summary = {}
    for split, stem, path, complete in files():
        b = json.loads((NEW / f"{stem}.r69b.json").read_text())
        mpath = NEW / f"{stem}.r69m.json"
        m = {orig_id(c): c for c in json.loads(mpath.read_text())} if mpath.exists() else {}
        src = src_index(stem, split, path)
        rows, maps, reverted = [], [], 0
        for c in b:
            if not is_revised(c):
                rows.append(c)
                continue
            oid = orig_id(c)
            pre = copy.deepcopy(src.get(oid))        # main / Peter 2026-12-16 evening: the v1 source cell (old X1, C′@v1),
                                                     # also for M69's r69 rows (X1@v2, derive C′@v2), not their .r69m row
            if pre is None:
                raise KeyError(f"{stem}: no pre-carry version of {oid}")
            was_changed = c is not None and c.get("cell") != pre.get("cell") or any(c.get(k) != pre.get(k) for k in ("x1", "x2", "chain", "cprime"))
            if c.get("in_set") is False:
                pre["in_set"] = False
            for k in MARK_FIELDS:
                if k in c:
                    pre[k] = c[k]
            if c.get("flags") or pre.get("flags"):
                pre["flags"] = sorted(set(pre.get("flags") or []) | set(c.get("flags") or []))
            if was_changed:
                reverted += 1
                maps.append({"r69b": c.get("cell"), "r69f": pre.get("cell"), "orig": oid, "arm": c.get("arm"),
                             "from": "source", "r69m_row_differed": oid in m and m[oid] != src.get(oid),
                             "r69b_ids": {k: c.get(k) for k in ("x1", "x2", "cprime")},
                             "r69f_ids": {k: pre.get(k) for k in ("x1", "x2", "cprime")}})
            keep = complete or pre != src.get(oid) or pre.get("in_set") is False
            if keep:
                rows.append(pre)
        # checks
        bad = [r.get("cell") for r in rows if is_revised(r) and
               ({r.get("x2"), r.get("cprime"), *(r.get("chain") or [])} & carry_ids)]
        oos_b = {orig_id(c) for c in b if c.get("in_set") is False}
        oos_f = {orig_id(c) for c in rows if c.get("in_set") is False}
        lost = sorted(oos_b - oos_f)
        if bad or lost:
            raise AssertionError(f"{stem}: carry ids in revised cells {bad[:5]}; out-of-set marks lost {lost[:5]}")
        write_json(NEW / f"{stem}.r69f.json", rows)
        (NEW / f"mapping-{stem.removeprefix('cells-')}.r69f.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in maps))
        summary[f"{stem}.r69f.json"] = {"split": split, "complete": complete, "cells": len(rows), "cells_reverted": reverted,
                                        "out_of_set": sum(1 for r in rows if r.get("in_set") is False),
                                        "out_of_set_by_reason": dict(Counter(str(r.get("oos_reason") or r.get("in_set_reason") or r.get("out_of_set_reason") or "source flag")[:60]
                                                                             for r in rows if r.get("in_set") is False)),
                                        "revised_family_cells": sum(1 for r in rows if is_revised(r)),
                                        "check_carry_ids_in_revised": 0, "check_oos_marks_lost": 0,
                                        "dropped_from_changed_only": sum(1 for c in b if is_revised(c)) - sum(1 for r in rows if is_revised(r))}
    write_json(NEW / "summary.r69f.json", summary)
    return summary


FLIP_ARMS = {"same_domain_flip", "transfer_flip", "flip_neighbor"}
ID_FIELDS = ("x1", "x2", "chain", "cprime", "twin_x2", "v1_x2", "served_case")


def is_flip_cell(c: dict) -> bool:
    """Flip cells (Peter 2026-12-16 evening): same_domain_flip, transfer_flip, flip_neighbor and their styleswap
    counterparts. revised_*flip compositions are revised-family, not flip cells."""
    return str(c.get("arm") or "").removeprefix("styleswap_") in FLIP_ARMS


def build_g() -> dict:
    """.r69f -> .r69g: the repair is scoped to flip cells (Peter, 2026-12-16 evening, relayed by main). Flip cells keep
    their .r69f version exactly; every other cell reverts to its v1 source cell (original X1, served case, chain,
    inline case), with every out-of-set mark of .r69f re-applied (back-flip, R145 POW, R143 leaks, M66). Checks: no
    non-flip cell differs from its source in any id field or inline case; flip cells are byte-identical to .r69f; no
    out-of-set mark lost; self-sourced hard negatives (x2 == x1) all on the v1 source."""
    from pipeline.store import write_json
    summary = {}
    for split, stem, path, complete in files():
        f = json.loads((NEW / f"{stem}.r69f.json").read_text())
        src = src_index(stem, split, path)
        rows, maps, reverted = [], [], 0
        for c in f:
            if is_flip_cell(c):
                rows.append(c)
                continue
            oid = orig_id(c)
            pre = copy.deepcopy(src.get(oid))
            if pre is None:
                raise KeyError(f"{stem}: no source cell for {oid}")
            changed = any(c.get(k) != pre.get(k) for k in ID_FIELDS) or c.get("cell") != pre.get("cell")
            if c.get("in_set") is False:
                pre["in_set"] = False
            for k in MARK_FIELDS:
                if k in c:
                    pre[k] = c[k]
            if c.get("flags") or pre.get("flags"):
                pre["flags"] = sorted(set(pre.get("flags") or []) | set(c.get("flags") or []))
            if changed:
                reverted += 1
                maps.append({"r69f": c.get("cell"), "r69g": pre.get("cell"), "orig": oid, "arm": c.get("arm"),
                             "r69f_ids": {k: c.get(k) for k in ("x1", "x2", "cprime")},
                             "r69g_ids": {k: pre.get(k) for k in ("x1", "x2", "cprime")}})
            if complete or pre != src.get(oid) or pre.get("in_set") is False:
                rows.append(pre)
        # checks
        fb = {json.dumps(c, sort_keys=True) for c in f if is_flip_cell(c)}
        gb = {json.dumps(c, sort_keys=True) for c in rows if is_flip_cell(c)}
        nonflip_bad = [r.get("cell") for r in rows if not is_flip_cell(r)
                       and any(r.get(k) != src[orig_id(r)].get(k) for k in ID_FIELDS)]
        oos_f = {orig_id(c) for c in f if c.get("in_set") is False}
        oos_g = {orig_id(c) for c in rows if c.get("in_set") is False}
        self_hn = [r.get("cell") for r in rows if r.get("arm") == "hardneg" and r.get("x2") == r.get("x1")
                   and (r.get("x1") != src[orig_id(r)].get("x1") or r.get("served_case") != src[orig_id(r)].get("served_case"))]
        if fb != gb or nonflip_bad or (oos_f - oos_g) or self_hn:
            raise AssertionError(f"{stem}: flip cells differ {len(fb ^ gb)}; non-flip not on source {nonflip_bad[:3]}; "
                                 f"marks lost {sorted(oos_f - oos_g)[:3]}; self hard negatives off source {self_hn[:3]}")
        write_json(NEW / f"{stem}.r69g.json", rows)
        (NEW / f"mapping-{stem.removeprefix('cells-')}.r69g.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in maps))
        summary[f"{stem}.r69g.json"] = {
            "split": split, "complete": complete, "cells": len(rows), "cells_reverted": reverted,
            "out_of_set": sum(1 for r in rows if r.get("in_set") is False),
            "flip_cells": sum(1 for r in rows if is_flip_cell(r)),
            "flip_cells_identical_to_r69f": len(fb), "self_sourced_hardneg": sum(1 for r in rows if r.get("arm") == "hardneg" and r.get("x2") == r.get("x1")),
            "self_sourced_hardneg_off_source": 0, "nonflip_not_on_source": 0, "oos_marks_lost": 0,
            "out_of_set_by_reason": dict(Counter(str(r.get("oos_reason") or r.get("in_set_reason") or r.get("out_of_set_reason") or "source flag")[:60]
                                                 for r in rows if r.get("in_set") is False))}
    write_json(NEW / "summary.r69g.json", summary)
    return summary


def withdraw_carry() -> list[dict]:
    """The carry's C′ versions: status rejected, tags superseded + repair:withdrawn, file kept (write_yaml keeps the
    previous copy in versions/); listed in results/backflip-repair/withdrawn.jsonl."""
    from bench.schema.pipeline import Scenario
    from pipeline.store import write_yaml
    out = []
    for r in jl(CARRY):
        p = Path(r["path"])
        S = Scenario.load(p)
        S.status = "rejected"
        S.tags = sorted(set(S.tags) | {"superseded", "repair:withdrawn"})
        why = "C′ carry undone (Peter 2026-12-16 evening): data frozen for gen5 and the paper (.r69f)"
        S.lineage.detail = dict(S.lineage.detail or {}, withdrawn={"why": why, "ts": now()})
        write_yaml(p, S.dump())
        row = {"id": S.id, "why": why, "ts": now(), "path": str(p)}
        append(OUT / "withdrawn.jsonl", row)
        out.append(row)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "build-g", "withdraw-carry"])
    a = ap.parse_args(argv)
    if a.cmd == "build":
        print(json.dumps(build(), indent=1))
    elif a.cmd == "build-g":
        print(json.dumps(build_g(), indent=1))
    else:
        rs = withdraw_carry()
        print(json.dumps({"withdrawn": len(rs)}))


if __name__ == "__main__":
    main()
