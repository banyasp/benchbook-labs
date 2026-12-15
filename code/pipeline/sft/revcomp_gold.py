"""SFT gold structure for the revised-composition cells (data/datasets/pairs-v1/cells-revised-comp-<split>.json; C′ v2.1
own case and C′ composed onto neighbor / transfer / xd_neighbor / noflip / xd_noflip / same-domain flip / transfer flip).
Called from pipeline.sft.pairgold.pair_gold for any cell that carries a `cprime` field (gen4, 2026-12-15).

The live side T is X1 with C′'s judgment (considerations with C′'s weights, reasoning, verdict, flip conditions) carried
onto X1's facts and X1's option ids, as pairgold does for the v1 revised arm (R94); C′ v2.1's options are permuted
relative to X1, so its judgment is first renamed back through lineage.detail.option_order.map. The answer key is the
cell's key (C′'s verdict on X1's options). Maps:
    options        X1 -> X2 through every lineage step (pipeline.ops.revcomp.option_map_chain)
    considerations ids are kept by every operator in these chains; a pair is `corresponding` when T's and X2's
                   consideration differ in weight or favors (a flip touched it), else `matched`
    facts          pairgold.compose along the cell's chain; where a surface step left facts unmapped (neighbor /
                   transfer), the LLM aligner (role sft_aligner), reusing a stored alignment when given
Relation: follows (choice = key; X2's verdict must be the key under the option map); flips (via = X2's back-flip, whose
`then` must be the key under the option map; touched = that item). noflip arms record the realized item as touched.
"""
from __future__ import annotations

from bench.schema.pipeline import FrameCmp, PairRecord, Touched

from .pairgold import SAME, Built, Skip, _from_aligner, _gold_map, _ids, align, compose


def live_side(store, X1, cp_id: str):
    """X1 with C′'s judgment in X1's option ids."""
    from bench.schema import Case
    from pipeline.ops.record import load_any
    from pipeline.ops.revcomp import rename_options
    Cp = load_any(store, cp_id)
    om = (Cp.lineage.detail or {}).get("option_order", {}).get("map") or {o: o for o in X1.case.options}
    inv = {v: k for k, v in om.items()}                         # C′ id -> X1 id
    a = rename_options(Cp.case.dump(), inv)
    d = X1.case.dump()
    if [f["id"] for f in d["facts"]] != [f["id"] for f in a["facts"]] or set(a["options"]) != set(d["options"]):
        raise Skip(f"revcomp: {cp_id} does not keep {X1.id}'s fact and option ids")
    for o in d["options"]:
        if " ".join(d["options"][o]["do"].split()).lower() != " ".join(a["options"][o]["do"].split()).lower():
            raise Skip(f"revcomp: option {o} text differs after renaming {cp_id} back to X1's ids")
    for k in ("considerations", "reasoning", "verdict", "flip_conditions", "lesson", "limits"):
        d[k] = a[k]
    return X1.model_copy(update={"case": Case.model_validate(d)}), Cp


def pair_gold_revcomp(store, cell: dict, equities: str = "pilot2", call=None, aligned: dict | None = None) -> Built:
    from pipeline.ops.record import load_any
    from pipeline.ops.revcomp import option_map_chain
    arm = cell["arm"]
    x1, x2, chain = cell["x1"], cell["x2"], cell["chain"]
    X1, X2 = store.scenario(x1), load_any(store, x2)
    if chain[0] != x1 or chain[-1] != x2:
        raise Skip(f"chain {chain} does not run from X1 to X2")
    T, Cp = live_side(store, X1, cell["cprime"])
    key = cell["key"]
    if T.case.verdict.choice != key:
        raise Skip(f"revcomp: C′ verdict on X1's options {T.case.verdict.choice} != cell key {key}")
    g1, g2 = X1.case.global_id, X2.case.global_id
    om = {a: (b, "matched") for a, b in option_map_chain(X1, X2).items()}
    tk = {k.id: k for k in T.case.considerations}
    xk = {k.id: k for k in X2.case.considerations}
    if arm == "revised":
        xk = {k.id: k for k in X2.case.considerations}
    cm = {}
    for i, k in tk.items():
        if i in xk:
            same = k.weight == xk[i].weight and sorted(om[o][0] for o in k.favors) == sorted(xk[i].favors)
            cm[i] = (i, "matched" if same else "corresponding")
    strategy = {"O": "derived", "C": "derived (ids kept)"}
    notes = ["revcomp: live K / decisive / flip conditions are C′'s on X1's facts (R94), C′ renamed to X1's option ids"]
    aligner = None
    frame = SAME
    if arm == "revised":
        fm = {f.id: (f.id, "matched") for f in X1.case.facts}
        strategy["F"] = "identity"
    else:
        fm = compose(store, chain)["F"]
        strategy["F"] = "derived"
        if fm is None:
            aligner = aligned or align(T, X2, cm, call)
            fm = _from_aligner(aligner["facts"], _ids(X1, "F"), _ids(X2, "F"), "facts")
            strategy["F"] = "aligned"
            frame = FrameCmp(**aligner["frame"])
    touched = None
    if cell["relation"] == "flips":
        back = om[key][0]
        items = [w for w in X2.case.flip_conditions.would_change if w.then == back]
        if not items:
            raise Skip(f"{arm}: X2 has no would_change item with then = {back} (the key {key})")
        relation, via = "flips", [g2(w.id) for w in items]
        w = items[0]
        touched = Touched(item=g2(w.id), condition=w.if_, how="the condition the flip made true in the case does not hold in "
                          "the live situation")
    else:
        if om[key][0] != X2.case.verdict.choice:
            raise Skip(f"{arm}: X2's verdict {X2.case.verdict.choice} is not the key {key} under the option map")
        relation, via = "follows", None
        if arm in ("revised_noflip", "revised_xd_noflip"):
            st = (X2.lineage.steps or [{}])[-1].get("delta", {}).get("touched") or {}
            if st:
                touched = Touched(item=None, condition=st.get("condition", ""), how=st.get("how", ""))
        elif arm == "revised":
            dk = ((Cp.lineage.steps or [{}])[-1].get("delta") or {}).get("touched") or {}
            touched = Touched(item=None, condition=dk.get("condition", "the revised weighing"), how=dk.get("how", "re-weighted"))
    intent = "augmented" if relation == "flips" else "revised"
    pair = PairRecord(
        id=f"SFT-{cell['cell']}", intent=intent, arm="relevant", card_view="full", ar_prompt=True, case_scenario=x2,
        trace_scenario=x1, split=X1.split, equities=equities, frame=frame,
        options_map={g1(a): g2(om[a][0]) for a in _ids(X1, "O")},
        fact_map=_gold_map(fm, T, X2, "F"), consideration_map=_gold_map(cm, T, X2, "C"),
        governs=True, relation=relation, via=via, choice=g1(key), acceptable=[],
        gold_tier="by-construction", touched=touched, trace_ref=x1,
        tags=["sft-pairgold", "revcomp", f"pv1-arm:{arm}"] + [f"{k}:{v}" for k, v in strategy.items()])
    return Built(pair=pair, T=T, C=X2, strategy=strategy, notes=notes, aligner=aligner)
