"""R136 style simulations (M60): (1) own-case C′ vs train X1 pool as built / timing clause stripped / flip block removed;
(2) revised served case vs its original twin per arm group. Read-only; prints AUCs and top features.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.revcomp_style_sims
"""
def detic_sim():
    # Simulation only (no data written): unpaired AUC of train own-case C′ vs train X1 pool, (a) as built, (b) flip items'
    # leading timing clause stripped ("Before the decision, ..." -> "..."), (c) flip block removed from the text entirely.
    import json, re, copy, sys
    from eval.analysis import style_diversity as sd
    from pipeline.store import Store
    from pipeline.ops.record import load_any
    from pipeline.ops.checks import case_dict
    st = Store()
    cells = [c for c in json.load(open("data/datasets/pairs-v1/cells-revised-comp-train.json")) if c["in_set"] and c["arm"] == "revised"]
    fams = {st.scenario(c["x1"]).family for c in cells}
    pool = [x for x in sd.corpus_x1_ids(("train",)) if sd.load(x).get("family") not in fams]
    pc = [sd.load(x)["case"] for x in pool]
    served = [case_dict(load_any(st, c["x2"])) for c in cells]
    PRE = re.compile(r"^(?:Before|After [^,]{0,80} but before) (?:the|this|any|its) [^,]{0,60},\s*", re.I)
    def strip(d):
        d = copy.deepcopy(d)
        for k in ("would_change", "would_not_change"):
            for w in d["flip_conditions"].get(k, []):
                t = PRE.sub("", w["if"]); w["if"] = t[:1].upper() + t[1:]
        return d
    def noflip(d):
        d = copy.deepcopy(d); d["flip_conditions"] = {"would_change": [], "would_not_change": [], "watch_for": []}; return d
    groups = [st.scenario(c["x1"]).family for c in cells] + [sd.load(x).get("family") or x for x in pool]
    y = [1] * len(served) + [0] * len(pc)
    for name, f in (("as built", lambda d: d), ("timing clause stripped", strip), ("flip block removed (both sides)", noflip)):
        ref = [f(d) if name.startswith("flip block") else d for d in pc]
        t = [sd.card_text(f(d)) for d in served] + [sd.card_text(d) for d in ref]
        a = sd.cv_auc(t, y, groups, seeds=(0,))
        print(name, round(a["auc"], 3), [g for g, _ in a["top_pos"][:10]])


def twin_auc():
    # Revised served case vs its original twin's served case (the comparison a trained model actually faces), per arm group.
    import json, sys
    from eval.analysis import style_diversity as sd
    from pipeline.store import Store
    from pipeline.ops.record import load_any
    from pipeline.ops.checks import case_dict
    st = Store()
    cells = [c for c in json.load(open("data/datasets/pairs-v1/cells-revised-comp-train.json")) if c["in_set"]]
    for grp, arms in (("own case vs X1 (self twin)", {"revised"}), ("ports vs twins", {"revised_neighbor", "revised_transfer", "revised_xd_neighbor"}),
                      ("noflips vs twins", {"revised_noflip", "revised_xd_noflip"}), ("flips vs twins", {"revised_same_domain_flip", "revised_transfer_flip"})):
        cs = [c for c in cells if c["arm"] in arms]
        pos = [sd.card_text(case_dict(load_any(st, c["x2"]))) for c in cs]
        neg = [sd.card_text(case_dict(load_any(st, c["twin_x2"]))) for c in cs]
        fam = [st.scenario(c["x1"]).family for c in cs]
        a = sd.cv_auc(pos + neg, [1] * len(pos) + [0] * len(neg), fam + fam, seeds=(0,))
        print(grp, len(cs), round(a["auc"], 3), [g for g, _ in a["top_pos"][:10]])


if __name__ == "__main__":
    detic_sim()
    twin_auc()
