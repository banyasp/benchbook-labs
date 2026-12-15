"""gen4 SFT data (Claude, 2026-12-15, under Peter's delegation ~1 AM ET: "use your best judgment on mixture & start
generating the gen4 SFT targets once the GPU is ready ... then training"). Spec: code/pipeline/sft/gen4_mixture.yaml;
reasoning: docs/proposals/gen4-mixture-v1.md; notebook: docs/site/gen4-mixture.html.

    gen4 = gen3-first (the 2,059 SFT-side rows of gen3 v1, unchanged, relative order kept)
         + revised rows (C′ v2.1 own case and C′ composed onto neighbor / transfer / noflip / same-domain flip; train split,
           SFT-side families, clean cells only), each with its original twin (generated if gen3-first lacks it)
    eval-only: revised_transfer_flip (compositional holdout), revised_xd_neighbor, revised_xd_noflip (twins untrained)

Commands (all read-only except where noted; no LLM, no GPU):

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen4_assemble dry-run [--no-audit]
        counts from whatever exists: the build's cells file if written, else its logs (provisional), plus the
        projection from the plan (every planned job, and an expected yield); totals, training steps and hours; the
        shortcut-cue audit of gen3-first vs the projected gen4.
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen4_assemble cells --write [--fallback F3]
        WRITES results/sft/gen4/cells.json and results/sft/gen4/new/cells.json (selected revised cells + missing twin
        cells) and results/sft/gen4/selection.json. Requires the build's cells file (not the logs).
        Then: pipeline.sft.generate write / wv --run results/sft/gen4/new  (ARMS / pairgold must admit the revised arms).
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen4_assemble assemble [--write-config]
        WRITES results/sft/gen4/{sft,golden}.jsonl, report.md, audit.json (and the v9 training config with
        --write-config). Re-applies the twin rule to the rows that were actually generated; refuses on a hard control.
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen4_assemble assemble --dry-run
        the same build from the generated targets (prompts, twin rule, split asserts, audit, controls); prints counts
        per relationship and relation against the floors; writes nothing (2026-12-15).
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen4_assemble audit --data results/sft/gen3/sft.jsonl --part first
        the shortcut-cue audit of any sft.jsonl.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
SPEC = Path(__file__).resolve().parent / "gen4_mixture.yaml"
COMPOSED_TWIN = {"revised": "self", "revised_neighbor": "neighbor", "revised_transfer": "transfer",
                 "revised_xd_neighbor": "xd_neighbor", "revised_noflip": "noflip",
                 "revised_same_domain_flip": "same_domain_flip", "revised_transfer_flip": "transfer_flip",
                 "revised_xd_noflip": "xd_noflip"}
FLIP_RELS = {"revised_same_domain_flip", "revised_transfer_flip"}
R128_RE = re.compile(r"\bthe original\b|\bagain\b|\bno longer\b", re.I)    # R128 construction words in back-flips
BAND_MARGIN = {"lower": -1, "tie": 0, "higher": 1}      # projection only (C′ v2.1 bands, R114); real margins come from the store


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def _latest(rows: list[dict], key: str) -> dict:
    out = {}
    for r in rows:
        out[r[key]] = r
    return out


def spec() -> dict:
    return yaml.safe_load(SPEC.read_text())


def _key(x: str | None) -> str | None:
    return x.replace("LIVE-", "") if isinstance(x, str) else x


# ------------------------------------------------------------------------------------------------------------ inputs
def base_rows(S: dict) -> list[dict]:
    rows = [r for r in _jl(ROOT / S["base"]["rows"]) if r["part"] == S["base"]["part"]]
    assert len(rows) == S["base"]["expect_rows"], (len(rows), S["base"]["expect_rows"])
    return rows


def family_side(S: dict) -> dict:
    return json.loads((ROOT / S["split_file"]).read_text())["split"]


def plan_rows(S: dict) -> dict:
    return {p["x1"]: p for p in json.loads((ROOT / S["revised"]["plan"]).read_text())}


def judgment_flags(S: dict) -> dict:
    return {x: bool(r.get("flag")) for x, r in _latest(_jl(ROOT / S["revised"]["select_log"]), "x1").items()}


def has_trace(S: dict) -> dict:
    """X1 -> has a rendered trace, from the pairs-v1 cells (eligibility.jsonl's has_trace predates the renders)."""
    out = {}
    for p in S["revised"]["twin_cells"]:
        for c in json.loads((ROOT / p).read_text()):
            out[c["x1"]] = out.get(c["x1"], False) or bool(c.get("x1_has_trace"))
    return out


def candidates(S: dict, source: str = "auto") -> tuple[list[dict], str]:
    """Revised candidate cells, normalized. source: cells (the build's cells file) | logs (build logs, provisional) |
    plan (every planned job, before gates: the maximum) | auto (cells if the file exists, else logs)."""
    R = S["revised"]
    plan = plan_rows(S)
    jf = judgment_flags(S)
    ht = has_trace(S)
    cells_path = ROOT / R["cells"]
    if source == "auto":
        source = "cells" if cells_path.exists() else "logs"
    out = []
    if source == "cells":
        if not cells_path.exists():
            raise SystemExit(f"{cells_path} does not exist yet: run `pipeline.datasets.revised_comp cells --split train` "
                             f"after the C′ v2.1 build (dry-run reads the build logs meanwhile)")
        for c in json.loads(cells_path.read_text()):
            p = plan.get(c["x1"], {})
            out.append({"cell": c["cell"], "x1": c["x1"], "rel": c["arm"], "x2": c["x2"], "key": c["key"],
                        "relation": c["relation"], "cstar_kind": c.get("cstar_kind"), "twin_arm": c["twin_arm"],
                        "twin_cell": c.get("twin_cell"), "flags": list(c.get("flags") or []), "in_set": bool(c.get("in_set")),
                        "judgment_in_facts": bool(c.get("judgment_in_facts")), "x1_has_trace": c.get("x1_has_trace", True),
                        "split": c["split"], "family": p.get("family"), "n_options": p.get("n_options"),
                        "band": p.get("band"), "principle_conditional": bool(c.get("principle_conditional")),
                        "added_consideration": bool(c.get("cprime_added_consideration")), "status": "ok" if c.get("in_set") else "flagged",
                        "raw": c})
    elif source == "logs":
        logs = ROOT / R["build_logs"]
        cp = _latest(_jl(logs / "cprime-train.jsonl"), "x1")
        co = _latest(_jl(logs / "compose-train.jsonl"), "job")
        for x1, r in cp.items():
            p = plan.get(x1)
            if not p:
                continue
            out.append({"cell": f"logs:{x1}|revised", "x1": x1, "rel": "revised", "x2": r.get("id"), "key": p["target"],
                        "relation": "follows", "cstar_kind": None, "twin_arm": "self",
                        "twin_cell": p["twins"].get("self", {}).get("cell"),
                        "flags": [] if r["status"] == "ok" else [f"status:{r['status']}"], "in_set": r["status"] == "ok",
                        "judgment_in_facts": jf.get(x1, False), "x1_has_trace": ht.get(x1, False), "split": "train",
                        "family": p["family"], "n_options": p["n_options"], "band": r.get("band") or p.get("band"),
                        "principle_conditional": bool(r.get("principle_conditional")),
                        "added_consideration": bool(r.get("added_consideration")), "status": r["status"]})
        for j, r in co.items():
            p = plan.get(r["x1"])
            if not p:
                continue
            out.append({"cell": f"logs:{j}", "x1": r["x1"], "rel": r["rel"], "x2": r.get("id"), "key": p["target"],
                        "relation": "flips" if r["rel"] in FLIP_RELS else "follows", "cstar_kind": r.get("cstar_kind"),
                        "twin_arm": COMPOSED_TWIN[r["rel"]], "twin_cell": (r.get("twin") or {}).get("cell"),
                        "flags": [] if r["status"] == "ok" else [f"status:{r['status']}"], "in_set": r["status"] == "ok",
                        "judgment_in_facts": jf.get(r["x1"], False), "x1_has_trace": ht.get(r["x1"], False), "split": "train",
                        "family": p["family"], "n_options": p["n_options"], "band": p.get("band"),
                        "principle_conditional": bool(r.get("principle_conditional")),
                        "added_consideration": bool(r.get("added_consideration")), "status": r["status"]})
    elif source == "plan":
        for x1, p in plan.items():
            base = {"x1": x1, "key": p["target"], "flags": [], "in_set": True, "judgment_in_facts": jf.get(x1, False),
                    "x1_has_trace": ht.get(x1, False), "split": p["split"], "family": p["family"], "n_options": p["n_options"],
                    "band": p.get("band"), "principle_conditional": False, "added_consideration": False,
                    "status": "planned", "x2": None}
            tw = p["twins"]
            out.append({**base, "cell": f"plan:{x1}|revised", "rel": "revised", "relation": "follows", "cstar_kind": None,
                        "twin_arm": "self", "twin_cell": tw.get("self", {}).get("cell")})
            for rel, arm in COMPOSED_TWIN.items():
                if rel == "revised" or arm not in tw:
                    continue
                kinds = [None]
                if rel == "revised_same_domain_flip":
                    kinds = ["back"] + (["third"] if p["n_options"] >= 3 else [])
                elif rel == "revised_transfer_flip":
                    kinds = ["back"]
                for k in kinds:
                    out.append({**base, "cell": f"plan:{x1}|{rel}|{k or '-'}", "rel": rel,
                                "relation": "flips" if rel in FLIP_RELS else "follows", "cstar_kind": k,
                                "twin_arm": arm, "twin_cell": tw[arm]["cell"]})
    else:
        raise ValueError(source)
    return out, source


# ------------------------------------------------------------------------------------------------------------ select
def select(S: dict, cands: list[dict], base: list[dict], *, fallbacks: tuple[str, ...] = ()) -> dict:
    """Apply the spec's rules. Returns {selected, excluded (reason -> cells), missing_twins, base_extra}."""
    R = S["revised"]
    train = R["train_relationships"]
    side = family_side(S)
    ex = R["exclude"]
    excluded = defaultdict(list)
    keep = []
    for c in cands:
        why = None
        if c["split"] != "train":
            why = "split_not_train"
        elif c["rel"] not in train:
            why = f"eval_only:{c['rel']}"
        elif ex.get("rl_side_family") and side.get(c["family"]) != S["sft_side"] and "F3" not in fallbacks:
            why = "rl_side_family"
        elif ex.get("judgment_in_facts") and c["judgment_in_facts"]:
            why = "judgment_in_facts"
        elif ex.get("not_in_set") and not c["in_set"]:
            why = f"not_in_set:{c['status']}"
        elif ex.get("any_flag") and c["flags"] and not ("F2" in fallbacks and set(c["flags"]) <= {"gate:reasonable_expert"}):
            why = "flagged"
        elif ex.get("no_trace") and not c["x1_has_trace"]:
            why = "no_trace"
        elif c["rel"] == "revised_same_domain_flip" and c.get("cstar_kind") not in (train[c["rel"]].get("cstar_kinds") or [None]):
            why = f"cstar_kind:{c.get('cstar_kind')}"
        if why:
            excluded[why].append(c["cell"])
        else:
            keep.append(c)
    # twin rule: per (X1, twin arm) revised rows <= original rows (base rows; a missing twin is generated -> 1)
    orig = Counter((r["x1"], r["arm"]) for r in base)
    rl_rows = Counter()
    if "F3" in fallbacks:                       # the RL-side twins move into gen4 with their revised rows
        for r in _jl(ROOT / S["base"]["rows"]):
            if r["part"] != S["base"]["part"]:
                rl_rows[(r["x1"], r["arm"])] += 1
    pref = S["revised"]["twin_rule"]["prefer_cstar"]
    groups = defaultdict(list)
    for c in keep:
        groups[(c["x1"], c["twin_arm"])].append(c)
    selected, missing_twins, base_extra = [], [], []
    for (x1, arm), cs in sorted(groups.items()):
        n_orig = orig[(x1, arm)]
        if n_orig == 0 and rl_rows[(x1, arm)]:
            n_orig = rl_rows[(x1, arm)]
            base_extra.append({"x1": x1, "arm": arm, "n": n_orig, "from": "gen3 second (F3)"})
        if n_orig == 0:
            tc = cs[0].get("twin_cell")
            missing_twins.append({"x1": x1, "arm": arm, "twin_cell": tc})
            n_orig = 1 if tc else 0
        cs = sorted(cs, key=lambda c: (pref.index(c["cstar_kind"]) if c.get("cstar_kind") in pref else 0, c["cell"]))
        cap = math.floor(n_orig * S["revised"]["twin_rule"]["max_ratio"])
        selected += cs[:cap]
        for c in cs[cap:]:
            excluded["twin_rule_over"].append(c["cell"])
    selected.sort(key=lambda c: c["cell"])
    return {"selected": selected, "excluded": {k: v for k, v in excluded.items()}, "missing_twins": missing_twins,
            "base_extra": base_extra}


# ------------------------------------------------------------------------------------------------------------ audit
_STORE = None


def _store():
    global _STORE
    if _STORE is None:
        from pipeline.store import Store
        _STORE = Store()
    return _STORE


def _case(sid: str) -> dict | None:
    if not sid:
        return None
    from pipeline.ops.checks import case_dict
    try:
        return case_dict(_store().scenario(sid))
    except Exception:                                   # noqa: BLE001  (held / rejected outputs live elsewhere)
        try:
            from pipeline.ops.record import load_any
            return case_dict(load_any(_store(), sid))
        except Exception:                               # noqa: BLE001
            return None


def _split(sid: str) -> str | None:
    try:
        return _store().scenario(sid).split
    except Exception:                                   # noqa: BLE001
        from pipeline.ops.record import load_any
        return load_any(_store(), sid).split


def _x1info(x1: str, cache: dict) -> dict:
    if x1 not in cache:
        sc = _store().scenario(x1)
        cache[x1] = {"verdict": sc.case.verdict.choice, "n_options": len(sc.case.options), "domain": sc.domain}
    return cache[x1]


def item_features(it: dict, cache: dict) -> dict:
    """it: {arm, x1, x2, relation, key, band?}. Served-case margin and support share (R114 / R129), same-domain, prior
    departure (key != X1's own verdict), key position, style markers and judgment words (R119)."""
    from pipeline.ops.revgates import STYLE_PHRASES, judgment_words, support
    xi = _x1info(it["x1"], cache)
    f = {"arm": it["arm"], "relation": it["relation"], "x1": it["x1"], "n_options": xi["n_options"],
         "prior_depart": _key(it["key"]) != xi["verdict"], "key": _key(it["key"]), "revised": it["arm"].startswith("revised")}
    d = cache.get(("case", it.get("x2"))) if it.get("x2") else None
    if it.get("x2") and d is None:
        d = _case(it["x2"])
        cache[("case", it["x2"])] = d
    if d:
        v = d["verdict"]["choice"]
        others = [o for o in d["options"] if o != v]
        f["margin"] = support(d, v) - max(support(d, o) for o in others) if others else None
        cons = d.get("considerations") or []
        f["share"] = sum(1 for c in cons if v in (c.get("favors") or [])) / len(cons) if cons else None
        try:
            f["same_domain"] = _store().scenario(it["x2"]).domain == xi["domain"]
        except Exception:                               # noqa: BLE001
            f["same_domain"] = None
        txt = " ".join([json.dumps(d.get("reasoning") or {}, ensure_ascii=False),
                        " ".join(c.get("why") or "" for c in cons),
                        json.dumps(d.get("flip_conditions") or {}, ensure_ascii=False)])
        f["markers"] = sorted(k for k, pat in STYLE_PHRASES.items() if re.search(pat, txt, re.I))
        wc = " ".join((w.get("if") or "") + " " + (w.get("why") or "") for w in (d.get("flip_conditions") or {}).get("would_change") or [])
        f["r128"] = bool(R128_RE.search(wc))
        f["jwords"] = judgment_words(d)
    else:                                               # projection: C′ not built yet
        f["margin"] = BAND_MARGIN.get(it.get("band")) if not it["arm"].endswith("flip") else None
        f["share"] = None
        f["same_domain"] = it["arm"] in ("revised", "revised_neighbor", "revised_noflip", "revised_same_domain_flip")
        f["markers"] = None
        f["jwords"] = None
        f["r128"] = None
    return f


def audit(items: list[dict], cache: dict | None = None) -> dict:
    cache = {} if cache is None else cache
    F = [item_features(it, cache) for it in items]
    n = len(F)
    rel = Counter(f["relation"] for f in F)
    out = {"rows": n, "relation_share": {k: round(v / n, 4) for k, v in sorted(rel.items())},
           "relation_count": dict(sorted(rel.items()))}
    # prior departure (R: revised-compositions §10)
    out["prior_departure"] = {"rows": sum(f["prior_depart"] for f in F), "share": round(sum(f["prior_depart"] for f in F) / n, 4),
                              "by_arm": dict(sorted(Counter(f["arm"] for f in F if f["prior_depart"]).items()))}
    # per twin family: (revised_R + R) rows on the X1s that have a revised_R row
    fam = {}
    rev_x1 = defaultdict(set)
    for f in F:
        if f["revised"]:
            rev_x1[COMPOSED_TWIN.get(f["arm"], f["arm"])].add(f["x1"])
    for arm, xs in rev_x1.items():
        rows = [f for f in F if f["x1"] in xs and (f["arm"] == arm or COMPOSED_TWIN.get(f["arm"]) == arm)]
        fam[arm] = {"rows": len(rows), "prior_depart": sum(f["prior_depart"] for f in rows),
                    "share": round(sum(f["prior_depart"] for f in rows) / max(1, len(rows)), 4)}
    out["prior_departure"]["twin_families"] = fam
    # margin x relation (R114): P(follows | governs, margin <= 0)
    gov = [f for f in F if f["relation"] != "not_governed" and f["margin"] is not None]
    lo = [f for f in gov if f["margin"] <= 0]
    hi = [f for f in gov if f["margin"] > 0]
    out["margin"] = {"governs_known": len(gov), "low_n": len(lo), "hi_n": len(hi),
                     "follows_given_low": round(sum(f["relation"] == "follows" for f in lo) / max(1, len(lo)), 4),
                     "follows_given_high": round(sum(f["relation"] == "follows" for f in hi) / max(1, len(hi)), 4),
                     "low_by_relation": dict(Counter(f["relation"] for f in lo)),
                     "unknown_margin": sum(1 for f in F if f["relation"] != "not_governed" and f["margin"] is None)}
    sh = [f for f in F if f["relation"] != "not_governed" and f["share"] is not None]
    lsh = [f for f in sh if f["share"] <= 0.5]
    out["support_share"] = {"low_n": len(lsh), "follows_given_low_share": round(sum(f["relation"] == "follows" for f in lsh) / max(1, len(lsh)), 4)}
    # same-domain governing departure share (M43)
    sd = [f for f in F if f["same_domain"] and f["relation"] != "not_governed"]
    xd = [f for f in F if f["same_domain"] is False and f["relation"] != "not_governed"]
    out["domain"] = {"same_governing": len(sd),
                     "same_governing_departs": round(sum(f["relation"] in ("flips", "distinguished") for f in sd) / max(1, len(sd)), 4),
                     "cross_governing": len(xd),
                     "cross_governing_departs": round(sum(f["relation"] in ("flips", "distinguished") for f in xd) / max(1, len(xd)), 4)}
    # key position
    two = [f for f in F if f["n_options"] == 2]
    out["key_position"] = {"two_option_rows": len(two), "two_option_O1_share": round(sum(f["key"] == "O1" for f in two) / max(1, len(two)), 4),
                           "by_n_options": {str(k): dict(sorted(Counter(f["key"] for f in F if f["n_options"] == k).items()))
                                            for k in sorted({f["n_options"] for f in F})}}
    # style markers on served cases: revised follows vs original follows rows
    def mrate(rows):
        rows = [f for f in rows if f["markers"] is not None]
        if not rows:
            return {"n": 0}
        c = Counter(m for f in rows for m in f["markers"])
        w = sorted(f["jwords"] for f in rows if f["jwords"])
        return {"n": len(rows), "rates": {k: round(v / len(rows), 3) for k, v in sorted(c.items())},
                "median_jwords": w[len(w) // 2] if w else None}
    out["style"] = {"revised_follows": mrate([f for f in F if f["revised"] and f["relation"] == "follows"]),
                    "original_follows": mrate([f for f in F if not f["revised"] and f["relation"] == "follows"])}
    def r128(rows):
        rows = [f for f in rows if f.get("r128") is not None]
        return {"n": len(rows), "rate": round(sum(f["r128"] for f in rows) / len(rows), 3) if rows else None}
    out["r128"] = {"revised_flips": r128([f for f in F if f["revised"] and f["relation"] == "flips"]),
                   "original_flips": r128([f for f in F if not f["revised"] and f["relation"] == "flips"])}
    out["cstar_kind"] = dict(Counter(it.get("cstar_kind") for it in items if it["arm"] == "revised_same_domain_flip"))
    return out


def base_items(rows: list[dict]) -> list[dict]:
    return [{"arm": r["arm"], "x1": r["x1"], "x2": r["x2"], "relation": r["relation"],
             "key": r.get("target_choice") or r["gold_choice"]} for r in rows]


def cand_items(cs: list[dict]) -> list[dict]:
    return [{"arm": c["rel"], "x1": c["x1"], "x2": c.get("x2"), "relation": c["relation"], "key": c["key"],
             "band": c.get("band"), "cstar_kind": c.get("cstar_kind")} for c in cs]


def twin_items(missing: list[dict], S: dict) -> list[dict]:
    cells = {}
    for p in S["revised"]["twin_cells"]:
        for c in json.loads((ROOT / p).read_text()):
            cells[c["cell"]] = c
    out = []
    for m in missing:
        c = cells.get(m["twin_cell"])
        if c:
            rel = {"same_domain_flip": "flips", "transfer_flip": "flips"}.get(c["arm"], "follows")
            out.append({"arm": c["arm"], "x1": c["x1"], "x2": c["x2"], "relation": rel, "key": c["key"]})
    return out


# ------------------------------------------------------------------------------------------------------------ sizing
def sizing(S: dict, n_rows: int) -> dict:
    T = S["training"]
    steps = math.ceil(n_rows / T["effective_batch"])
    n_eval = steps // T["eval_every_steps"] + 1
    secs = n_rows * T["sec_per_row"] + n_eval * T["eval_seconds"]
    return {"rows": n_rows, "steps": steps, "warmup_steps": max(1, round(steps * T["warmup_frac"])),
            "decay_steps": max(1, round(steps * T["decay_frac"])), "hours": round(secs / 3600, 2)}


def check_controls(S: dict, a_base: dict, a_new: dict) -> list[tuple[str, str, str]]:
    """[(control, level, message)] for every control outside its bound."""
    C = S["controls"]
    bad = []
    pd = a_new["prior_departure"]
    if pd["share"] > C["prior_departure_overall_max"]["value"]:
        bad.append(("prior_departure_overall_max", C["prior_departure_overall_max"]["level"], f"{pd['share']}"))
    for arm, v in pd["twin_families"].items():
        if v["share"] > C["prior_departure_per_relationship_max"]["value"]:
            bad.append(("prior_departure_per_relationship_max", C["prior_departure_per_relationship_max"]["level"], f"{arm} {v}"))
    lo, hi = C["follows_given_low_margin"]["range"]
    if not lo <= a_new["margin"]["follows_given_low"] <= hi:
        bad.append(("follows_given_low_margin", "report", f"{a_new['margin']['follows_given_low']}"))
    dsh = abs(a_new["domain"]["same_governing_departs"] - a_base["domain"]["same_governing_departs"])
    if dsh > C["same_domain_governing_departure_shift_max"]["value"]:
        bad.append(("same_domain_governing_departure_shift_max", "report", f"{dsh:.4f}"))
    for k in set(a_base["relation_share"]) | set(a_new["relation_share"]):
        d = abs(a_new["relation_share"].get(k, 0) - a_base["relation_share"].get(k, 0))
        if d > C["relation_share_shift_max"]["value"]:
            bad.append(("relation_share_shift_max", "report", f"{k} {d:.4f}"))
    lo, hi = C["key_position_two_option_range"]["range"]
    if not lo <= a_new["key_position"]["two_option_O1_share"] <= hi:
        bad.append(("key_position_two_option_range", "report", f"{a_new['key_position']['two_option_O1_share']}"))
    rf, of = a_new["style"]["revised_follows"], a_new["style"]["original_follows"]
    if rf.get("n") and of.get("n"):
        for k in set(rf["rates"]) | set(of["rates"]):
            g = abs(rf["rates"].get(k, 0) - of["rates"].get(k, 0))
            if g > C["style_marker_gap_max"]["value"]:
                bad.append(("style_marker_gap_max", "report", f"{k} revised {rf['rates'].get(k, 0)} vs original {of['rates'].get(k, 0)}"))
    rv, og = a_new["r128"]["revised_flips"], a_new["r128"]["original_flips"]
    if rv["n"] and og["n"] and abs(rv["rate"] - og["rate"]) > C["r128_backflip_words_gap_max"]["value"]:
        bad.append(("r128_backflip_words_gap_max", "report", f"revised {rv} vs original {og}"))
    ck = a_new.get("cstar_kind") or {}
    if sum(ck.values()) and ck.get("back", 0) / sum(ck.values()) < C["cstar_back_share_min"]["value"]:
        bad.append(("cstar_back_share_min", "report", f"{ck}"))
    return bad


# ------------------------------------------------------------------------------------------------------------ commands
def _table(counter: Counter, keys: list[str]) -> str:
    return " ".join(f"{k}={counter.get(k, 0)}" for k in keys)


def cmd_dry_run(do_audit: bool = True, fallbacks: tuple[str, ...] = ()):
    S = spec()
    base = base_rows(S)
    rels = list(S["revised"]["train_relationships"])
    allrels = list(COMPOSED_TWIN)
    print(f"# gen4 dry run ({S['version']}, seed {S['seed']})\n")
    print(f"base: gen3-first {len(base)} rows: {dict(sorted(Counter(r['arm'] for r in base).items()))}")
    print(f"      relations: {dict(sorted(Counter(r['relation'] for r in base).items()))}\n")
    cs, src = candidates(S, "auto")
    print(f"revised candidates from {src}: {len(cs)}  by status: {dict(Counter((c['rel'], c['status']) for c in cs))}")
    sel = select(S, cs, base, fallbacks=fallbacks)
    got = Counter(c["rel"] for c in sel["selected"])
    print(f"  selected ({src}): {sum(got.values())}  {_table(got, rels)}")
    print(f"  missing twins to generate: {len(sel['missing_twins'])} {dict(Counter(m['arm'] for m in sel['missing_twins']))}")
    print(f"  excluded: { {k: len(v) for k, v in sel['excluded'].items()} }\n")
    pc, _ = candidates(S, "plan")
    psel = select(S, pc, base, fallbacks=fallbacks)
    pmax = Counter(c["rel"] for c in psel["selected"])
    print(f"projection, every planned job passes (max): {sum(pmax.values())}  {_table(pmax, rels)}")
    print(f"  missing twins: {len(psel['missing_twins'])} {dict(Counter(m['arm'] for m in psel['missing_twins']))}")
    print(f"  excluded: { {k: len(v) for k, v in psel['excluded'].items()} }")
    pall = Counter(c["rel"] for c in pc if c["split"] == "train")
    print(f"  all train jobs planned (before rules): {_table(pall, allrels)}")
    y = dict(S["revised"].get("projection_yield") or {"cprime": 0.6, "composed": 0.7})
    lc, _ = candidates(S, "logs")                      # observed yields once 20+ jobs of a kind have a final status
    fin = {"ok", "flagged", "infeasible", "skipped", "refused", "writer_failed"}
    for kind, sel_ in (("cprime", lambda c: c["rel"] == "revised"), ("composed", lambda c: c["rel"] != "revised")):
        done = [c for c in lc if sel_(c) and c["status"] in fin]
        if len(done) >= 20:
            y[kind] = round(sum(c["status"] == "ok" for c in done) / len(done), 2)
            y[f"{kind}_source"] = f"observed {sum(c['status'] == 'ok' for c in done)}/{len(done)} in the build logs"
    exp = Counter({r: round(n * y["cprime"] * (1 if r == "revised" else y["composed"])) for r, n in pmax.items()})
    print(f"  expected at yield {y}: {sum(exp.values())}  {_table(exp, rels)}\n")
    for name, n_rev, n_tw in (("max", sum(pmax.values()), len(psel["missing_twins"])),
                              ("expected", sum(exp.values()), round(len(psel["missing_twins"]) * y["cprime"])),
                              (f"now ({src})", sum(got.values()), len(sel["missing_twins"]))):
        sz = sizing(S, len(base) + n_rev + n_tw)
        print(f"gen4 {name}: {len(base)} + {n_rev} revised + {n_tw} twins = {sz['rows']} rows; {sz['steps']} steps "
              f"(warmup {sz['warmup_steps']}, decay {sz['decay_steps']}); ~{sz['hours']} h on one L40S at 1 epoch "
              f"(revised share {n_rev / sz['rows']:.1%})")
    gen3 = sizing(S, len(base))
    print(f"gen3-first for reference: {gen3}\n")
    if do_audit:
        cache = {}
        a0 = audit(base_items(base), cache)
        items_now = base_items(base) + cand_items(sel["selected"]) + twin_items(sel["missing_twins"], S)
        items_max = base_items(base) + cand_items(psel["selected"]) + twin_items(psel["missing_twins"], S)
        a1 = audit(items_now, cache)
        a2 = audit(items_max, cache)
        res = {"gen3_first": a0, f"gen4_now_{src}": a1, "gen4_projection_max": a2}
        for k, a in res.items():
            print(f"## audit {k}: rows {a['rows']}")
            print(f"  relation share {a['relation_share']}")
            print(f"  prior departure {a['prior_departure']['rows']} ({a['prior_departure']['share']:.1%}); twin families "
                  f"{a['prior_departure']['twin_families']}")
            print(f"  P(follows | governs, served margin<=0) {a['margin']['follows_given_low']} (n {a['margin']['low_n']}; "
                  f"{a['margin']['low_by_relation']}); margin>0 {a['margin']['follows_given_high']} (n {a['margin']['hi_n']}); "
                  f"unknown {a['margin']['unknown_margin']}")
            print(f"  P(follows | governs, verdict support share<=0.5) {a['support_share']['follows_given_low_share']} "
                  f"(n {a['support_share']['low_n']})")
            print(f"  same-domain governing departs {a['domain']['same_governing_departs']} (n {a['domain']['same_governing']}); "
                  f"cross-domain {a['domain']['cross_governing_departs']} (n {a['domain']['cross_governing']})")
            print(f"  key position, 2-option O1 share {a['key_position']['two_option_O1_share']} (n {a['key_position']['two_option_rows']})")
            print(f"  style: revised follows {a['style']['revised_follows']}; original follows n {a['style']['original_follows'].get('n')}")
            print(f"  c* kinds {a['cstar_kind']}; R128 back-flip words {a['r128']}")
        for k in (f"gen4_now_{src}", "gen4_projection_max"):
            print(f"controls outside bounds ({k}): {check_controls(S, a0, res[k])}")
        out = ROOT / S["assemble"]["out"]
        out.mkdir(parents=True, exist_ok=True)
        (out / "dry-run-audit.json").write_text(json.dumps(res, indent=1))
        print(f"\naudit written: {out / 'dry-run-audit.json'}")


def cmd_cells(write: bool, fallbacks: tuple[str, ...]):
    S = spec()
    base = base_rows(S)
    cs, src = candidates(S, "cells")          # the official cells file only (raises if absent)
    sel = select(S, cs, base, fallbacks=fallbacks)
    n = len(sel["selected"])
    fl = S["revised"]["floors"]
    nf = sum(c["relation"] == "follows" for c in sel["selected"])
    nfl = sum(c["relation"] == "flips" for c in sel["selected"])
    under = n < fl["total"] or nf < fl["follows"] or nfl < fl["flips"]
    print(f"selected {n} (follows {nf}, flips {nfl}); floors {fl}; under floors: {under}; fallbacks applied: {list(fallbacks)}")
    print(f"by relationship: {dict(Counter(c['rel'] for c in sel['selected']))}")
    print(f"missing twins: {len(sel['missing_twins'])}; excluded: { {k: len(v) for k, v in sel['excluded'].items()} }")
    if under and "F3" not in fallbacks:
        print("UNDER FLOORS: apply F1 (re-run failed build jobs), then rerun with --fallback F2, then --fallback F2 F3; "
              "if still under, F4: stop and ask Peter.")
    if not write:
        return
    twin_src = {}
    for p in S["revised"]["twin_cells"]:
        for c in json.loads((ROOT / p).read_text()):
            twin_src[c["cell"]] = c
    gen_cells = []
    for c in sel["selected"]:
        cell = dict(c["raw"])
        cell["gen4"] = {"role": "revised", "relationship": c["rel"], "twin_arm": c["twin_arm"], "cstar_kind": c.get("cstar_kind")}
        gen_cells.append(cell)
    for m in sel["missing_twins"]:
        t = twin_src.get(m["twin_cell"])
        if t is None:
            print(f"twin cell {m['twin_cell']} not found; its revised rows will fail the twin rule at assemble")
            continue
        t = dict(t)
        t["gen4"] = {"role": "twin", "for": m}
        gen_cells.append(t)
    out = ROOT / S["assemble"]["out"]
    run = ROOT / S["generation"]["run"]
    for p in (out / "cells.json", run / "cells.json"):
        if p.exists():
            raise SystemExit(f"{p} exists: version it (versions/) before rewriting")
    out.mkdir(parents=True, exist_ok=True)
    run.mkdir(parents=True, exist_ok=True)
    (out / "cells.json").write_text(json.dumps(gen_cells, indent=1, ensure_ascii=False))
    (run / "cells.json").write_text(json.dumps(gen_cells, indent=1, ensure_ascii=False))
    (out / "selection.json").write_text(json.dumps({"spec": S["version"], "source": src, "fallbacks": list(fallbacks),
                                                     "selected": [c["cell"] for c in sel["selected"]],
                                                     "missing_twins": sel["missing_twins"], "base_extra": sel["base_extra"],
                                                     "excluded": sel["excluded"]}, indent=1))
    print(f"wrote {len(gen_cells)} cells to {out / 'cells.json'} and {run / 'cells.json'}")


def _gen_rows(S: dict) -> tuple[list[dict], list[dict]]:
    """Rows for the generated cells, with the v4min prompt (as gen3_ng.assemble)."""
    from pipeline.sft import targets as T
    from pipeline.sft.gen2_assemble import min_episode
    store = _store()
    run = ROOT / S["generation"]["run"]
    cells = {c["cell"]: c for c in json.loads((run / "cells.json").read_text())}
    W = {r["cell"]: r for r in _jl(run / "write.jsonl") if r.get("accepted")}
    V = {r["cell"]: r for r in _jl(run / "wv.jsonl") if r.get("target")}
    side = family_side(S)
    rows, rejects = [], []
    for cid, v in V.items():
        c, w = cells.get(cid), W.get(cid)
        if c is None or w is None:
            rejects.append({"cell": cid, "why": "no cell or no accepted write"})
            continue
        try:
            p, ep = min_episode(store, c, w.get("aligner"))
            comp = T.drop_flips(v["target"])
            fam = store.scenario(c["x1"]).family
            g4 = c.get("gen4") or {}
            row = {"id": f"sft-G4-{cid}", "cell": cid, "arm": c["arm"], "x1": c["x1"], "x2": c["x2"],
                   "relation": v.get("relation"), "gold_choice": v.get("choice"), "target_choice": v.get("target_choice"),
                   "source": v.get("source"), "policy": T.GRANITE, "src_run": "gen4", "grounded": False, "format": "v4",
                   "prompt_scaffold": "v4min", "mode": "B", "family": fam,
                   "part": "first" if side.get(fam) == S["sft_side"] or g4.get("fallback") == "F3" else "second",
                   "gen4_role": g4.get("role"), "gen4_twin_arm": g4.get("twin_arm"), "cstar_kind": g4.get("cstar_kind"),
                   "served_n_would_change": len(p.built.C.case.flip_conditions.would_change),
                   "served_n_would_not_change": len(p.built.C.case.flip_conditions.would_not_change),
                   "prompt": ep.generation_prompt, "completion": comp,
                   "messages": [*ep.messages, {"role": "assistant", "content": ep.opener + comp}], "tools": ep.tools}
            row["sha256"] = hashlib.sha256((row["prompt"] + "\x00" + comp).encode()).hexdigest()
            rows.append(row)
        except Exception as e:                          # noqa: BLE001
            rejects.append({"cell": cid, "why": f"{type(e).__name__}: {e}"[:300]})
    return rows, rejects


def cmd_assemble(write_config: bool, fallbacks: tuple[str, ...], dry_run: bool = False):
    """dry_run (added 2026-12-15 ~1:13 PM ET, Claude subagent): build the rows from the generated targets exactly as the
    real assembly does (twin rule, split asserts, audit, controls), print counts per relationship and relation against
    the spec's floors, and WRITE NOTHING."""
    S = spec()
    base = base_rows(S)
    new, rejects = _gen_rows(S)
    for r in new:
        if "F3" in fallbacks:
            r["part"] = "first"
    assert all(r["part"] == "first" for r in new), "a generated row is not SFT side (family split)"
    twins = [r for r in new if r["gen4_role"] == "twin"]
    if "F3" in fallbacks:                               # RL-side twins named in selection.json move into gen4
        sel = json.loads((ROOT / S["assemble"]["out"] / "selection.json").read_text())
        want = {(b["x1"], b["arm"]) for b in sel.get("base_extra") or []}
        for r in _jl(ROOT / S["base"]["rows"]):
            if r["part"] != S["base"]["part"] and (r["x1"], r["arm"]) in want:
                r = {**r, "part": "first", "gen4_role": "twin", "src_run": r.get("src_run", "gen3") + " (moved from RL side, F3)"}
                twins.append(r)
    revised = [r for r in new if r["gen4_role"] == "revised"]
    orig = Counter((r["x1"], r["arm"]) for r in base + twins)
    pref = S["revised"]["twin_rule"]["prefer_cstar"]
    by = defaultdict(list)
    for r in revised:
        by[(r["x1"], r["gen4_twin_arm"])].append(r)
    keep, dropped = [], []
    for k, rs in sorted(by.items()):
        rs = sorted(rs, key=lambda r: (pref.index(r["cstar_kind"]) if r.get("cstar_kind") in pref else 0, r["cell"]))
        cap = orig[k]
        keep += rs[:cap]
        dropped += [{"cell": r["cell"], "why": "twin missing" if cap == 0 else "twin_rule_over"} for r in rs[cap:]]
    # twins only stay if some revised row of theirs stayed
    used = {(r["x1"], r["gen4_twin_arm"]) for r in keep}
    twins_keep = [t for t in twins if (t["x1"], t["arm"]) in used]
    extra = keep + twins_keep
    ids = Counter(r["id"] for r in base + extra)
    assert max(ids.values()) == 1, [i for i, n in ids.items() if n > 1][:5]
    # splits: never val / test / eval-only in training (X1, the served case and every scenario on its chain)
    cells = {c["cell"]: c for c in json.loads((ROOT / S["generation"]["run"] / "cells.json").read_text())}
    for r in extra:
        for sid in {r["x1"], r["x2"], *(cells.get(r["cell"], {}).get("chain") or [])}:
            sp = _split(sid)
            assert sp == "train", (r["id"], sid, sp)
    cache = {}
    a0 = audit(base_items(base), cache)
    a1 = audit(base_items(base + extra) if extra else base_items(base), cache)
    bad = check_controls(S, a0, a1)
    hard = [b for b in bad if b[1] == "hard"]
    if dry_run:
        fl = S["revised"].get("floors") or {}
        rel = Counter(r["relation"] for r in keep)
        print(f"# gen4 assemble DRY RUN ({S['version']}; nothing written)")
        print(f"generated rows {len(new)} (rejects {len(rejects)}: {rejects[:3]}); revised kept {len(keep)}, twins kept "
              f"{len(twins_keep)}, dropped at assembly {len(dropped)} {dict(Counter(d['why'] for d in dropped))}")
        print(f"rows = gen3-first {len(base)} + {len(extra)} = {len(base) + len(extra)}; {sizing(S, len(base) + len(extra))}")
        print(f"revised rows by relationship: {dict(sorted(Counter(r['arm'] for r in keep).items()))}")
        print(f"revised rows by source: {dict(Counter(r['source'] for r in keep))}; cstar kinds: "
              f"{dict(Counter(r.get('cstar_kind') for r in keep if r['arm'] == 'revised_same_domain_flip'))}")
        print(f"floors {fl}: total {len(keep)} {'OK' if len(keep) >= fl.get('total', 0) else 'UNDER'}; follows "
              f"{rel['follows']} {'OK' if rel['follows'] >= fl.get('follows', 0) else 'UNDER'}; flips {rel['flips']} "
              f"{'OK' if rel['flips'] >= fl.get('flips', 0) else 'UNDER'}")
        print(f"controls outside bounds: {bad}; hard failures: {hard}")
        return
    if hard:
        raise SystemExit(f"hard controls failed: {hard}")
    rng = random.Random(S["seed"])
    rows = list(base)
    for r in sorted(extra, key=lambda r: r["id"]):
        rows.insert(rng.randint(0, len(rows)), r)
    out = ROOT / S["assemble"]["out"]
    for p in (out / "sft.jsonl", out / "golden.jsonl"):
        if p.exists():
            raise SystemExit(f"{p} exists: version it (versions/) before rewriting")
    with open(out / "sft.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(out / "golden.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "prompt_text": r["prompt"], "completion": r["completion"], "prefill": "",
                                "meta": {"mode": "B", "format": r["format"], "arm": r["arm"], "source": r["source"],
                                         "cell": r["cell"], "sha256": r["sha256"], "part": "first", "scaffold": "v4min"}},
                               ensure_ascii=False) + "\n")
    sz = sizing(S, len(rows))
    arm = Counter(r["arm"] for r in rows)
    L = [f"# gen4 data ({S['version']})", "",
         f"rows {len(rows)} = gen3-first {len(base)} + revised {len(keep)} + twins {len(twins_keep)}; "
         f"fallbacks {list(fallbacks)}; generation rejects {len(rejects)}; dropped at assembly {len(dropped)}",
         f"training: {sz}", "", "| arm | rows | share |", "|---|---|---|"]
    L += [f"| {a} | {n} | {100 * n / len(rows):.1f}% |" for a, n in arm.most_common()]
    L += ["", f"controls outside bounds: {bad}", "", "audit: audit.json (gen3_first vs gen4)"]
    (out / "report.md").write_text("\n".join(L) + "\n")
    (out / "audit.json").write_text(json.dumps({"gen3_first": a0, "gen4": a1, "controls_outside": bad,
                                                "rejects": rejects, "dropped": dropped}, indent=1))
    print("\n".join(L))
    if write_config:
        T = S["training"]
        dst = ROOT / T["new_config"]
        if dst.exists():
            raise SystemExit(f"{dst} exists: version it first")
        src = (ROOT / T["base_config"]).read_text()
        src = re.sub(r"warmup_steps: \d+", f"warmup_steps: {sz['warmup_steps']}", src)
        src = re.sub(r"num_decay_steps: \d+", f"num_decay_steps: {sz['decay_steps']}", src)
        head = (f"# LoRA SFT, v9-gen4-1ep ({S['version']}; written by pipeline.sft.gen4_assemble): v8-first-1ep on "
                f"results/sft/gen4 ({len(rows)} rows, {sz['steps']} steps), warmup {sz['warmup_steps']} (5%), cosine decay over "
                f"the last {sz['decay_steps']} (10%). Everything else as v8.\n# (v8 header follows.)\n")
        dst.write_text(head + src)
        print(f"wrote {dst}")


def cmd_audit(data: str, part: str | None):
    rows = [r for r in _jl(ROOT / data) if part is None or r.get("part") == part]
    a = audit(base_items(rows))
    print(json.dumps(a, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="dry-run", choices=["dry-run", "cells", "assemble", "audit"])
    ap.add_argument("--no-audit", action="store_true")
    ap.add_argument("--write", action="store_true", help="cells: write the generation cells")
    ap.add_argument("--write-config", action="store_true", help="assemble: write the v9 training config")
    ap.add_argument("--dry-run", action="store_true", help="assemble: build and check the rows, print counts, write nothing")
    ap.add_argument("--fallback", nargs="*", default=[], choices=["F2", "F3"])
    ap.add_argument("--data", default="results/sft/gen3/sft.jsonl")
    ap.add_argument("--part", default="first")
    a = ap.parse_args(argv)
    fb = tuple(a.fallback)
    if a.cmd == "dry-run":
        cmd_dry_run(not a.no_audit, fb)
    elif a.cmd == "cells":
        cmd_cells(a.write, fb)
    elif a.cmd == "assemble":
        cmd_assemble(a.write_config and not a.dry_run, fb, dry_run=a.dry_run)
    else:
        cmd_audit(a.data, a.part or None)


if __name__ == "__main__":
    main()
