"""Build C′ v2 candidates for existing revised cells (M54, 2026-12-14, Claude). For each revised cell: same X1, same target
(the cell's key, in X1's option ids), so the answer key is unchanged and v1 / v2 replies are paired. Band (R114): the v1
C′'s support-margin class, with large negatives (≤ -2) moved to lower (= -1), so the batch keeps v1's balance and loses
only the large negatives. The new C′'s options are put in the v1 C′'s order (by text), so the gold position is paired too.

New scenario ids DR-<family>-rv2n<k>@v1 (new files only; never touches an existing store file). Lineage step op
`judgment_edit`, mode `v2`; lineage.operator `revise_card_v2`.

    PYTHONPATH=code .venv/bin/python -m pipeline.perturb.revised_v2_build \
        --cells results/pairs-v1/eval-val/cells-val-m48.json --log results/revised-v2/build.jsonl \
        --out-cells results/pairs-v1/eval-val/cells-val-revised-v2.json [--only PV1-full-04419 ...] [--workers 6]
        [--store-data <dir>]   # a scratch data dir (smoke tests): <dir>/store/scenarios/<family>/<id>.yaml

The cells file is written (atomically) only when every requested cell has a v2 candidate, unless --write-partial.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench.schema import Case

ROOT = Path(__file__).resolve().parents[3]
PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "revise_card.v2.md"
_LOCK = threading.Lock()
_RES: set[str] = set()


def new_tid(store, family: str) -> str:
    stem = f"DR-{re.sub(r'[^A-Za-z0-9-]', '-', family)}-rv2n"
    pat = re.compile(re.escape(stem) + r"(\d+)@v1")
    with _LOCK:
        used = {int(m.group(1)) for r in _RES if (m := pat.fullmatch(r))}
        for d in (store.root / "scenarios" / family, store.root / "held" / "hard", store.root / "held" / "rejected"):
            if d.exists():
                used |= {int(m.group(1)) for p in d.glob(f"{stem}*@v1.yaml") if (m := pat.fullmatch(p.stem))}
        tid = f"{stem}{max(used, default=0) + 1}@v1"
        _RES.add(tid)
        return tid


def band_of(margin: int) -> str:
    return "lower" if margin < 0 else "tie" if margin == 0 else "higher"


def build_one(store, cell: dict) -> dict:
    from eval.analysis.revised_audit import case_of, deterministic, option_by_text
    from pipeline.ops.permute import apply_order
    from pipeline.ops.record import OpResult, dump_delta, finish, llm_writer
    from pipeline.perturb.common import seed_rng
    from pipeline.perturb.revise_card_v2 import revise_card_v2
    X = store.scenario(cell["x1"])
    x1d, oldd = case_of(store, cell["x1"]), case_of(store, cell["x2"])
    target = cell["key"]
    if X.case.verdict.choice != cell["x1_gold"] or target == X.case.verdict.choice:
        raise RuntimeError(f"{cell['cell']}: X1 verdict {X.case.verdict.choice} / x1_gold {cell['x1_gold']} / key {target} inconsistent")
    old = deterministic(x1d, oldd)
    band = band_of(old["margin"])
    tid = new_tid(store, X.family)
    rng = seed_rng(X.id, "revise_card_v2", target, cell["cell"])
    T, partial, info = revise_card_v2(X, store, rng, target=target, band=band, tid=tid)
    # options in the v1 C′'s order (by text): paired gold position
    by_text = {" ".join(o.do.split()).lower(): oid for oid, o in X.case.options.items()}
    order = [by_text[" ".join(o["do"].split()).lower()] for o in oldd["options"].values()]
    mp = {o: o for o in X.case.options}
    if order != list(X.case.options):
        cd = T.case.model_dump(mode="json", by_alias=True, exclude_none=True)
        c, mp = apply_order(cd, "options", order)
        c["id"] = tid
        T.case = Case.model_validate(c)
        partial["options_map"] = {X.case.global_id(o): T.case.global_id(mp[o]) for o in X.case.options}
        partial["distance_features"]["target_option"] = T.case.global_id(mp[target])
    T.lineage.detail["option_order"] = {"note": "options renumbered to the v1 C′'s order (by text); X1 id -> C′ v2 id", "map": mp,
                                        "v1_cprime": cell["x2"]}
    a, b = x1d, T.case.model_dump(mode="json", by_alias=True, exclude_none=True)
    txt = lambda c: sorted(" ".join(o["do"].split()) for o in c["options"].values())
    eq = lambda c: {k["id"]: k["equity"] for k in c["considerations"]}
    same = (a["facts"] == b["facts"] and a["question"] == b["question"] and txt(a) == txt(b)
            and all(eq(b).get(i) == e for i, e in eq(a).items()))
    n_struct = len(T.lineage.detail["reframed"]) + len(T.lineage.detail["delta_k"]["added"])
    crit = info["critic"]
    r = OpResult("judgment_edit", "v2", {"target": target, "band": band, "v1_cell": cell["cell"], "v1_cprime": cell["x2"]}, T,
                 delta=dump_delta(partial), writer=llm_writer("perturber", PROMPT_PATH, tries=info["calls"]))
    r.gates["structure"] = {"pass": bool(same and n_struct <= 1), "fqo_unchanged": same, "structural_changes": n_struct}
    r.annotations["r113_critic"] = {"pass": crit.get("all_pass"), "failed": crit.get("failed"), "role": "data_audit",
                                    "critic_rounds_failed": info["critic_fails"], "candidates": info["candidates"]}
    r.annotations["support_margin"] = {"v1": old["margin"], "v2": info["margin"], "band": band}
    row = finish(store, X, r)
    key = option_by_text(x1d, T.case.options[T.case.verdict.choice].do)
    if key != cell["key"]:
        raise RuntimeError(f"{cell['cell']}: v2 key {key} != v1 key {cell['key']} (bug)")
    out_cell = {"arm": "revised", "x1": cell["x1"], "x2": T.id, "chain": [cell["x1"], T.id], "phi": None,
                "x1_gold": cell["x1_gold"], "x2_gold": T.case.verdict.choice, "x1_has_trace": cell.get("x1_has_trace", True),
                "key": key, "key_source": "x2_revised_gold v2 (C′ v2 verdict mapped to X1 options by text; M54 candidate)",
                "cell": cell["cell"] + "-v2", "v1_cell": cell["cell"], "v1_x2": cell["x2"], "v2_band": band,
                "v1_margin": old["margin"], "v2_margin": info["margin"], "v2_r113_pass": crit.get("all_pass"),
                "v2_failed_gates": crit.get("failed")}
    return {"cell": cell["cell"], "status": "ok", "bucket": row.get("bucket"), "path": row.get("path"), "x2_v2": T.id,
            "cell_row": out_cell, "critic_fails": info["critic_fails"], "candidates": info["candidates"], "calls": info["calls"],
            "margin": info["margin"], "band": band, "all_pass": crit.get("all_pass"), "failed": crit.get("failed")}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--out-cells", required=True)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--store-data", default=None)
    ap.add_argument("--write-partial", action="store_true")
    args = ap.parse_args(argv)
    from pipeline.perturb.common import RefusalError
    from pipeline.perturb.revise_card_v2 import Infeasible
    from pipeline.store import Store
    store = Store(args.store_data) if args.store_data else Store()
    cells = [c for c in json.load(open(args.cells)) if c.get("arm") == "revised"]
    if args.only:
        cells = [c for c in cells if c["cell"] in set(args.only)]
    log = Path(args.log)
    log.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if log.exists():
        for l in open(log):
            r = json.loads(l)
            if r.get("status") == "ok":
                done[r["cell"]] = r
    todo = [c for c in cells if c["cell"] not in done]
    print(f"{len(cells)} cells, {len(done)} already built, {len(todo)} to build", flush=True)

    def job(c):
        t0 = time.time()
        try:
            r = build_one(store, c)
        except RefusalError as e:
            r = {"cell": c["cell"], "status": "refused", "why": str(e)[:300]}
        except Infeasible as e:
            r = {"cell": c["cell"], "status": "infeasible", "why": str(e)[:600]}
        except Exception as e:                                  # noqa: BLE001
            r = {"cell": c["cell"], "status": "error", "why": f"{type(e).__name__}: {str(e)[:400]}", "trace": traceback.format_exc()[-1500:]}
        r["seconds"] = round(time.time() - t0, 1)
        r["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with _LOCK:
            with open(log, "a") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"{r['cell']} {r['status']} margin={r.get('margin')} band={r.get('band')} pass={r.get('all_pass')} "
              f"failed={r.get('failed')} rounds={r.get('critic_fails')} {r['seconds']}s {r.get('why', '')[:200]}", flush=True)
        return r

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for r in ex.map(job, todo):
            if r["status"] == "ok":
                done[r["cell"]] = r
    final = {}
    for l in open(log):
        r = json.loads(l)
        final[r["cell"]] = r
    infeasible = [c["cell"] for c in cells if final.get(c["cell"], {}).get("status") == "infeasible"]
    rows = [done[c["cell"]]["cell_row"] for c in cells if c["cell"] in done]
    print(f"built {len(rows)}; infeasible (writer, not in the cells file; v1 cell kept as is) {infeasible}")
    if len(rows) + len(infeasible) == len(cells) or args.write_partial:
        out = Path(args.out_cells)
        tmp = out.with_name(out.name + ".tmp")
        tmp.write_text(json.dumps(rows, indent=1, ensure_ascii=False))
        os.replace(tmp, out)
        print(f"wrote {out} ({len(rows)} cells)")
    else:
        print(f"NOT writing {args.out_cells}: {len(rows)}/{len(cells)} built")


if __name__ == "__main__":
    main()
