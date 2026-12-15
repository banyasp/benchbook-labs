"""Mine the stock phrases of the C′ v2.1 served cases (R136; recipe §1.3 step G): log-odds (informative Dirichlet prior)
of train in-set served cases (all revised arms) against train corpus X1s of other families; keep n-grams with z > 3,
card df >= 0.20 among served cases and <= 0.10 among X1s. Read-only; writes results/revcomp/v22-pilot/mined-tics.json.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.revcomp_mine_tics
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/revcomp/v22-pilot"


def main(z_min: float = 3.0, df_served: float = 0.20, df_x1: float = 0.10) -> list[dict]:
    from eval.analysis import style_diversity as sd
    from pipeline.ops.checks import case_dict
    from pipeline.ops.record import load_any
    from pipeline.store import Store
    st = Store()
    cells = [c for c in json.loads((ROOT / "data/datasets/pairs-v1/cells-revised-comp-train.json").read_text()) if c["in_set"]]
    fams = {st.scenario(c["x1"]).family for c in cells}
    pool = [x for x in sd.corpus_x1_ids(("train",)) if sd.load(x).get("family") not in fams]
    a = [sd.card_text(case_dict(load_any(st, c["x2"]))) for c in cells]
    b = [sd.card_text(sd.load(x)["case"]) for x in pool]
    lo = sd.log_odds(a, b, top=400)
    keep = [r for r in lo["over_a"] if r["z"] > z_min and r["df_a"] >= df_served and r["df_b"] <= df_x1]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mined-tics.json").write_text(json.dumps({"served": len(a), "x1_pool": len(b), "z_min": z_min, "df_served": df_served,
                                                     "df_x1": df_x1, "tics": keep}, indent=1))
    for r in keep:
        print(f"{r['gram']!r:35s} z {r['z']:.1f} df served {r['df_a']:.2f} x1 {r['df_b']:.2f}")
    return keep


if __name__ == "__main__":
    main()
