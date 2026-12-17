"""Diff of two paper-val.json files at the level of displayed cells (Claude, 2026-12-17; used by refresh_results.sh).
Prints one line per change: new / removed / changed condition values (families, plain no-case, relationships, coverage
state), contrasts and the tax rows, as old -> new (points, 1 decimal). VAL only.

    python3 docs/site/refresh_diff.py OLD.json NEW.json
"""
import json
import sys


def f1(v):
    return "–" if v is None else f"{v:.1f}"


def cells(r):
    out = {}
    for cid, c in r.get("conditions", {}).items():
        tag = cid + (" [partial]" if c.get("partial") else "") + (" [records only]" if c.get("records_only") else "")
        for k, x in c.get("families", {}).items():
            out[(cid, "family " + k)] = (x.get("acc"), tag)
        if c.get("nocase_plain"):
            out[(cid, "no case")] = (c["nocase_plain"]["acc"], tag)
        for k, x in c.get("rels", {}).items():
            out[(cid, k)] = (x.get("acc"), tag)
    for k, x in r.get("contrasts", {}).items():
        out[("contrast", k)] = (x.get("est"), "status " + x["status"] if x.get("status") else "")
    for lab, hs in r.get("contrasts_repl", {}).items():
        for k, x in hs.items():
            out[("contrast " + lab, k)] = (x.get("est"), "status " + x["status"] if x.get("status") else "")
    for k, x in r.get("tax", {}).items():
        out[("tax", k)] = (x.get("est"), "status " + x["status"] if x.get("status") else "")
    return out


def main(a, b):
    A, Bn = json.load(open(a)), json.load(open(b))
    ca, cb = cells(A), cells(Bn)
    new_conds = sorted(set(Bn.get("conditions", {})) - set(A.get("conditions", {})))
    gone = sorted(set(A.get("conditions", {})) - set(Bn.get("conditions", {})))
    lines = []
    for cid in new_conds:
        c = Bn["conditions"][cid]
        lines.append(f"NEW condition {cid} ({c['label']}){' PARTIAL' if c.get('partial') else ''}: families "
                     + ", ".join(f"{k} {f1(x['acc'])}" for k, x in c.get("families", {}).items())
                     + (f"; no case {f1(c['nocase_plain']['acc'])}" if c.get("nocase_plain") else ""))
    for cid in gone:
        lines.append(f"REMOVED condition {cid}")
    for k in sorted(set(ca) | set(cb), key=str):
        if k[0] in new_conds or k[0] in gone:
            continue
        va, vb = ca.get(k, (None, "")), cb.get(k, (None, ""))
        same = (va[0] is None and vb[0] is None) or (va[0] is not None and vb[0] is not None and abs(va[0] - vb[0]) < 1e-9)
        if not same or va[1] != vb[1]:
            lines.append(f"CHANGED {k[0]} · {k[1]}: {f1(va[0])} → {f1(vb[0])}" + (f"  ({va[1]} → {vb[1]})" if va[1] != vb[1] else ""))
    print(f"diff {A.get('generated_et')} → {Bn.get('generated_et')}: {len(new_conds)} new conditions, {len(gone)} removed, "
          f"{sum(1 for l in lines if l.startswith('CHANGED'))} changed values")
    for l in lines:
        print("  " + l)


if __name__ == "__main__":
    main(*sys.argv[1:3])
