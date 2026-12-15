"""Reading sheet for gate 4 (the reasonable-expert question, GPT-6.1-Terra) of the revised-composition build (Peter's
decision 12, 2026-12-14: read at least 20 rejects, or all if fewer, and 20 passes). Train and val only (test is never
read). Final gate-4 records of every built case (C′ and composed), from results/revcomp/v1/{cprime,compose}-<split>.jsonl.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.revcomp_gate4_sample --n-pass 20 --n-reject 40 \
        --out results/revcomp/v1/gate4-reading.md
Box only (the sheet quotes case text). Seeded sample (seed 0) stratified by kind (C′ vs composed).
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results" / "revcomp" / "v1"


def _latest(p: Path, key: str) -> dict:
    out = {}
    if p.exists():
        for l in p.read_text().splitlines():
            r = json.loads(l)
            out[r[key]] = r
    return out


def records(splits=("train", "val")) -> list[dict]:
    out = []
    for sp in splits:
        for kind, fn, key in (("cprime", f"cprime-{sp}.jsonl", "x1"), ("composed", f"compose-{sp}.jsonl", "job")):
            for r in _latest(OUT / fn, key).values():
                g = (r.get("gates") or {}).get("reasonable_expert")
                if not r.get("id") or not g or g.get("skipped") or g.get("pass") is None:
                    continue
                out.append({"split": sp, "kind": kind, "rel": r.get("rel", "revised"), "id": r["id"], "x1": r["x1"],
                            "status": r["status"], "pass": bool(g["pass"]), "why": g.get("why") or g.get("error"),
                            "other_failed": [k for k, v in r["gates"].items() if not v.get("pass") and k != "reasonable_expert"]})
    return out


def sheet(recs: list[dict], n_pass: int, n_reject: int, seed: int = 0) -> str:
    from pipeline.ops.record import load_any
    from pipeline.store import Store
    store = Store()
    rng = random.Random(seed)
    rej = [r for r in recs if not r["pass"]]
    pas = [r for r in recs if r["pass"]]
    rng.shuffle(rej)
    rng.shuffle(pas)
    pick = rej[:n_reject] + pas[:n_pass]
    L = [f"# Gate 4 reading sheet ({len(recs)} final gate-4 records, train+val: {len(rej)} rejects, {len(pas)} passes; "
         f"showing {min(len(rej), n_reject)} rejects and {min(len(pas), n_pass)} passes, seed {seed})", ""]
    for r in pick:
        T = load_any(store, r["id"])
        X1 = store.scenario(r["x1"])
        c = T.case
        L += [f"## {'REJECT' if not r['pass'] else 'PASS'} · {r['split']} · {r['rel']} · {r['id']} (X1 {r['x1']}; status "
              f"{r['status']}; other failed gates {r['other_failed']})", "",
              f"**Question:** {c.question}", "",
              "**Options:** " + "; ".join(f"{k}: {o.do}" for k, o in c.options.items()) +
              f" — served verdict **{c.verdict.choice}**; X1's own verdict was {X1.case.verdict.choice} ({X1.case.options[X1.case.verdict.choice].do})", "",
              "**Facts:** " + " ".join(f"{f.id}: {f.fact}" for f in c.facts), "",
              "**Considerations:** " + " | ".join(f"{k.id} {k.equity} favors {k.favors} {k.weight}: {k.why}" for k in c.considerations), "",
              f"**Weighing:** {c.reasoning.weighing}", "",
              f"**Terra:** {r['why']}", "", "**Claude's reading:** ", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-pass", type=int, default=20)
    ap.add_argument("--n-reject", type=int, default=40)
    ap.add_argument("--out", default=str(OUT / "gate4-reading.md"))
    a = ap.parse_args(argv)
    recs = records()
    Path(a.out).write_text(sheet(recs, a.n_pass, a.n_reject))
    print(f"{len(recs)} records: {sum(not r['pass'] for r in recs)} rejects, {sum(r['pass'] for r in recs)} passes -> {a.out}")


if __name__ == "__main__":
    main()
