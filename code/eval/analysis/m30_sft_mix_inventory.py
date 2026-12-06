"""M30 (2026-12-06, Claude; Peter: "how much do we have of each category, of each type of problem, of each relationship
between scenario, for cases and traces?"). Inventory of the SFT gen1 training mix (results/sft/gen1/golden.jsonl,
the rows the gen1 adapter trained on) and, for comparison, of what the pairs-v1 builds offer (cells-full.json +
cells-full-ext.json) in every split.

Code only, no LLM. Reads the scenario store for X1 (the trace scenario) and X2 (the served case).

    PYTHONPATH=code .venv/bin/python -m eval.analysis.m30_sft_mix_inventory
writes results/sft/gen1/m30-inventory.{json,md}
"""
from __future__ import annotations

import glob
import json
import re
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

import yaml

OUT = Path("results/sft/gen1")
RELATION = {"self": "follows", "transfer": "follows", "noflip": "follows", "neighbor": "follows", "revised": "follows",
            "xd_neighbor": "follows", "xd_noflip": "follows", "same_domain_flip": "flips", "transfer_flip": "flips",
            "flip_neighbor": "flips", "random": "not_governed"}
# Peter's axes: is X2's domain the same as X1's (D), did a decisive condition flip (P), how far is the surface (S)
AXES = {"self": ("same", "none", "identical"), "neighbor": ("same", "none", "small"), "noflip": ("same", "non-decisive edit", "small"),
        "revised": ("same", "case re-argued", "restyled"), "transfer": ("cross", "none", "domain shift"),
        "xd_neighbor": ("cross", "none", "domain shift + small"), "xd_noflip": ("cross", "non-decisive edit", "domain shift"),
        "same_domain_flip": ("same", "decisive flip", "small"), "flip_neighbor": ("same", "decisive flip", "small + small"),
        "transfer_flip": ("cross", "decisive flip", "domain shift"), "random": ("unrelated", "n/a", "unrelated")}


def tok_len(s: str) -> int:  # cheap proxy: whitespace words; the M15 token counts are the authoritative ones
    return len(s.split())


def main():
    idx = {p.rsplit("/", 1)[1][:-5]: p for p in glob.glob("data/store/scenarios/*/*.yaml")}
    cache: dict[str, dict] = {}

    def scen(i):
        if i not in cache:
            cache[i] = yaml.safe_load(open(idx[i]))
        return cache[i]

    cells = {c["cell"]: c for c in json.load(open("results/sft/gen1/cells.json"))}
    rows = [json.loads(l) for l in open("results/sft/gen1/golden.jsonl")]
    recs = []
    for r in rows:
        m = r["meta"] if isinstance(r["meta"], dict) else eval(r["meta"])  # noqa: S307 (our own repr)
        c = cells[m["cell"]]
        x1, x2 = scen(c["x1"]), scen(c["x2"])
        k1 = x1["case"]
        tags = x1.get("tags") or []
        gm = next((t.split(":", 1)[1] for t in tags if t.startswith("gold-move:")), None)
        comp = r["completion"]
        rel_m = re.search(r"^\s*relation:\s*(\w+)", comp, re.M)
        recs.append({
            "cell": m["cell"], "arm": c["arm"], "source": m["source"], "relation_gold": RELATION.get(c["arm"]),
            "relation_written": rel_m.group(1) if rel_m else None,
            "x1": c["x1"], "x2": c["x2"], "family": x1["family"], "x2_family": x2["family"],
            "domain": x1["domain"], "content_domain": x1.get("content_domain"), "x2_domain": x2["domain"],
            "same_domain": x1["domain"] == x2["domain"], "x2_operator": (x2.get("lineage") or {}).get("operator"),
            "verdict_tier": x1.get("verdict_tier"), "gold_move": gm,
            "n_options": len(k1.get("options") or []), "n_facts": len(k1.get("facts") or []),
            "n_considerations": len(k1.get("considerations") or []), "n_flip_conditions": len(k1.get("flip_conditions") or []),
            "decider": (k1.get("decider") or {}).get("role") if isinstance(k1.get("decider"), dict) else k1.get("decider"),
            "refusal_sensitivity": x1.get("refusal_sensitivity"),
            "words_completion": tok_len(comp), "words_prompt": tok_len(r["prompt_text"]),
        })

    def tab(key, by="arm"):
        t = defaultdict(Counter)
        for x in recs:
            t[x[by]][x[key]] += 1
        return {k: dict(v) for k, v in t.items()}

    arms = Counter(x["arm"] for x in recs)
    n = len(recs)
    summary = {
        "rows": n, "x1_anchors": len({x["x1"] for x in recs}), "families": len({x["family"] for x in recs}),
        "arms": {a: [k, round(100 * k / n, 1)] for a, k in arms.most_common()},
        "relation_gold": dict(Counter(x["relation_gold"] for x in recs)),
        "relation_written": dict(Counter(x["relation_written"] for x in recs)),
        "relation_written_by_arm": tab("relation_written"),
        "source_by_arm": tab("source"),
        "domain": dict(Counter(x["domain"] for x in recs).most_common()),
        "content_domain": dict(Counter(x["content_domain"] for x in recs).most_common()),
        "same_domain_by_arm": tab("same_domain"),
        "x2_operator_by_arm": tab("x2_operator"),
        "gold_move": dict(Counter(x["gold_move"] for x in recs)),
        "verdict_tier": dict(Counter(x["verdict_tier"] for x in recs)),
        "n_options": dict(sorted(Counter(x["n_options"] for x in recs).items())),
        "n_flip_conditions": dict(sorted(Counter(x["n_flip_conditions"] for x in recs).items())),
        "refusal_sensitivity": dict(Counter(x["refusal_sensitivity"] for x in recs)),
        "rows_per_x1": dict(sorted(Counter(Counter(x["x1"] for x in recs).values()).items())),
        "arms_per_x1": dict(sorted(Counter(len({y["arm"] for y in recs if y["x1"] == a}) for a in {x["x1"] for x in recs}).items())),
        "words_completion_median_by_arm": {a: st.median([x["words_completion"] for x in recs if x["arm"] == a]) for a in arms},
        "axes": {a: AXES.get(a) for a in arms},
    }
    # what the builds offer, all splits (pairs-v1 + extension arms)
    avail = defaultdict(Counter)
    for f in ("data/datasets/pairs-v1/cells-full.json", "data/datasets/pairs-v1/cells-full-ext.json"):
        for c in json.load(open(f)):
            if c["x1"] in idx:
                avail[c["arm"]][scen(c["x1"])["split"]] += 1
    summary["available_cells_by_arm_split"] = {a: dict(v) for a, v in avail.items()}
    OUT.joinpath("m30-inventory.json").write_text(json.dumps({"summary": summary, "rows": recs}, indent=1, default=str))
    md = ["# M30 inventory of SFT gen1 (code only)", "", f"rows {n}, X1 anchors {summary['x1_anchors']}, families {summary['families']}", ""]
    for k, v in summary.items():
        if k in ("rows", "x1_anchors", "families"):
            continue
        md += [f"## {k}", "", "```", json.dumps(v, indent=1, default=str), "```", ""]
    OUT.joinpath("m30-inventory.md").write_text("\n".join(md))
    print(json.dumps({k: summary[k] for k in ("rows", "x1_anchors", "families", "arms", "relation_gold", "relation_written")}, indent=1))


if __name__ == "__main__":
    main()
