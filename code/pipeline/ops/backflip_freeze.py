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
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_freeze build-h    # .r69g -> .r69h (distinguished = flip family)
"""
from __future__ import annotations

import argparse
import copy
import json
from collections import Counter, defaultdict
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


DIST_REASON = "distinguished: decisive fact not stated in X1 (Peter 2026-12-16)"


def dist_units(c: dict, by_xf: dict) -> list[dict]:
    """The flagged units (M69 units.json, repaired or not) whose back-flip a distinguished cell's served case was
    stripped of. Same rule as pipeline.sft.gen5_assemble.cmd_unrepaired: units on the cell's chain or x2; when the served
    case is the flip itself, its stripped ids must contain the back item, otherwise the strip condition must equal the
    unit's back_if (normalized). Chain / stripped / strip_cond fall back to the gen2 cells file for G2D ids."""
    import re
    from .backflip_repair_cells import chain_of, gen2_of
    g2 = gen2_of(c.get("cell") and orig_id(c))
    chain = c.get("chain") or chain_of(dict(c, cell=orig_id(c))) or g2.get("chain") or []
    stripped, cond = c.get("stripped") or g2.get("stripped") or [], c.get("strip_cond") or g2.get("strip_cond")
    norm = lambda t: re.sub(r"\W+", " ", (t or "").lower()).strip()
    hit = list({(u["xf"], u["phi"]): u for x in [*chain, c.get("x2")] for u in by_xf.get(x, [])}.values())
    # x2 == xf with stripped ids known: by id; otherwise (or val / test cells, which carry no `stripped`) by text
    return [u for u in hit if (u["back_item"] in stripped if (c.get("x2") == u["xf"] and stripped)
                                else norm(cond) == norm(u["back_if"]))]


def build_h() -> dict:
    """.r69g -> .r69h (Peter, 2026-12-16 ~6:30 PM ET, relayed by main): distinguished cells are flip family. A distinguished
    cell whose stripped back-flip was repaired in its X1 itself goes to its .r69f version (X1@vN, inline strip exactly
    as .r69f has it); one whose back-flip was repaired only in a transfer parent, or not at all, or whose .r69f version
    kept X1@v1 (re-render rejected), goes out of set (DIST_REASON). Every other cell is identical to .r69g."""
    from pipeline.store import write_json
    from .backflip_repair import load_units
    from .backflip_repair_cells import unrepaired_units
    summary = {}
    for split, stem, path, complete in files():
        g = json.loads((NEW / f"{stem}.r69g.json").read_text())
        fmap = {orig_id(c): c for c in json.loads((NEW / f"{stem}.r69f.json").read_text())}
        src = src_index(stem, split, path)
        units = load_units(split, None)
        by_xf = defaultdict(list)
        for u in units:
            by_xf[u["xf"]].append(u)
        unrep = {(u["P"], u["phi"]) for u in unrepaired_units(split, "current")}
        gmap = {orig_id(c): c for c in g}
        dist_ids = [oid for oid, c in (src.items() if not complete else gmap.items()) if c.get("arm") == "distinguished"]
        out = {oid: c for oid, c in gmap.items()}
        order = [orig_id(c) for c in g]
        cats, moved, newly, maps = Counter(), 0, 0, []
        for oid in dist_ids:
            base = gmap.get(oid) or src[oid]
            if src.get(oid, {}).get("x1") is None and base.get("x1") is None:
                continue
            us = dist_units(dict(base, cell=oid), by_xf)
            if not us:
                cats["not affected"] += 1
                continue
            x1v1 = src[oid]["x1"]
            in_x1 = all(u["P"] == x1v1 and (u["P"], u["phi"]) not in unrep for u in us)
            f = fmap.get(oid)
            if in_x1 and f is not None and not str(f.get("x1", "")).endswith("@v1"):
                n = copy.deepcopy(f)
                for k in MARK_FIELDS:                     # existing marks of .r69g stay
                    if k in base:
                        n[k] = base[k]
                if base.get("in_set") is False:
                    n["in_set"] = False
                cats["repaired in X1 -> .r69f (X1@vN)"] += 1
                moved += 1
                maps.append({"orig": oid, "to": "r69f", "cell": n.get("cell"), "x1": n.get("x1"), "units": [(u["xf"], u["phi"]) for u in us]})
            else:
                why = ("not repaired" if any((u["P"], u["phi"]) in unrep for u in us) else
                       "repaired only in a transfer parent" if any(u["P"] != x1v1 for u in us) else
                       "repaired in X1 but .r69f kept X1@v1 (re-render rejected)")
                cats[why] += 1
                n = copy.deepcopy(base)
                if n.get("in_set") is False and (n.get("oos_reason") or n.get("in_set_reason")):
                    n["dist_oos_reason"] = DIST_REASON
                else:
                    n["oos_reason"] = DIST_REASON
                n["in_set"] = False
                n["dist_oos_units"] = [{"P": u["P"], "phi": u["phi"], "xf": u["xf"], "back_item": u["back_item"], "why": why} for u in us]
                if base.get("in_set") is not False:
                    newly += 1
                maps.append({"orig": oid, "to": "out of set", "cell": n.get("cell"), "why": why, "units": [(u["xf"], u["phi"]) for u in us]})
            out[oid] = n
            if oid not in order:
                order.append(oid)
        rows = [out[o] for o in order]
        # checks
        gnd = {orig_id(c): json.dumps(c, sort_keys=True) for c in g if c.get("arm") != "distinguished"}
        hnd = {orig_id(c): json.dumps(c, sort_keys=True) for c in rows if c.get("arm") != "distinguished"}
        lost = {orig_id(c) for c in g if c.get("in_set") is False} - {orig_id(c) for c in rows if c.get("in_set") is False}
        if gnd != hnd or lost:
            raise AssertionError(f"{stem}: non-distinguished differ {len(set(gnd.items()) ^ set(hnd.items()))}; marks lost {sorted(lost)[:3]}")
        write_json(NEW / f"{stem}.r69h.json", rows)
        (NEW / f"mapping-{stem.removeprefix('cells-')}.r69h.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in maps))
        summary[f"{stem}.r69h.json"] = {"split": split, "complete": complete, "cells": len(rows), "moved_to_v2": moved,
                                        "newly_out_of_set": newly, "out_of_set": sum(1 for r in rows if r.get("in_set") is False),
                                        "distinguished": len(dist_ids), "categories": dict(cats),
                                        "check_nondistinguished_identical": True, "check_marks_lost": 0}
    write_json(NEW / "summary.r69h.json", summary)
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
    ap.add_argument("cmd", choices=["build", "build-g", "build-h", "withdraw-carry"])
    a = ap.parse_args(argv)
    if a.cmd == "build":
        print(json.dumps(build(), indent=1))
    elif a.cmd == "build-h":
        print(json.dumps(build_h(), indent=1))
    elif a.cmd == "build-g":
        print(json.dumps(build_g(), indent=1))
    else:
        rs = withdraw_carry()
        print(json.dumps({"withdrawn": len(rs)}))


if __name__ == "__main__":
    main()
