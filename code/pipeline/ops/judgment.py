"""judgment_edit: F, Q and K's equity/favors untouched; the weights, W, V and Φ change (OPERATORS-SPEC-v1 §5).

Wraps pipeline.perturb.revise_card with weights_only=True (no favors / rules_out change, no new consideration).
target = an option id, or "auto" (revise_card's seeded pick, balanced by move with the hand-up cap). The writer is an LLM
role (`perturber`) in v1; a human writer (a deployer editing the casebook) is the H4 online-edit case, later.
Gold: relation `revised`; the new judgment is stipulated, not an oracle's (R54).
"""
from __future__ import annotations

from pathlib import Path

from bench.schema.pipeline import Scenario

from . import checks as CK
from .record import OpResult, dump_delta, llm_writer


def judgment_edit(X: Scenario, store, *, target: str = "auto", seed: int = 0, tally=None, mode: str | None = None, **kw) -> OpResult:
    """mode None: v1 weights-only revise (below). mode "v21": C′ v2.1 re-weighing (judgment_edit_v21). mode "port": put a
    C′'s judgment onto surface case X (pipeline.ops.revcomp.port_judgment; kw cprime, x1)."""
    if mode == "v21":
        return judgment_edit_v21(X, store, target=target, seed=seed, **kw)
    if mode == "port":
        from .revcomp import port_judgment
        return port_judgment(X, store, **kw)
    if mode == "restyle":                     # v2.2 wording pass (R136): same judgment, reworded (revcomp.restyle_v22)
        from .revcomp import restyle_v22
        return restyle_v22(X, store, **kw)
    if mode == "styleswap":                   # style-swapped probe (R136): original judgment in the revised editor's voice
        from .revcomp import restyle_v22
        return restyle_v22(X, store, variant="styleswap", **kw)
    if mode is not None:
        raise ValueError(f"judgment_edit mode {mode!r} is not built")
    from pipeline.perturb.common import OperatorError, seed_rng
    from pipeline.perturb.revise_card import revise_card
    args = {"target": target, "seed": seed, "weights_only": True}
    try:
        T, partial = revise_card(X, store, seed_rng(X.id, "judgment_edit", target, seed), tally=tally,
                                 target=None if target == "auto" else target, weights_only=True)
    except OperatorError as e:
        msg = str(e)
        if "cannot reach" in msg or "must be an option" in msg:
            return OpResult("judgment_edit", None, args, None, skipped=msg[:200])
        return OpResult("judgment_edit", None, args, None, log=[{"error": msg[:300]}])
    writer = llm_writer("perturber", Path(__file__).resolve().parents[1] / "perturb" / "prompts" / "revise_card.v1.md")
    r = OpResult("judgment_edit", None, args, T, delta=dump_delta(partial), writer=writer)
    a, b = CK.case_dict(X), CK.case_dict(T)
    sig = lambda c: {k["id"]: (k["equity"], tuple(sorted(k["favors"]))) for k in c["considerations"]}
    r.gates["structure"] = {"pass": sig(a) == sig(b) and all(a[k] == b[k] for k in ("question", "options", "facts"))}
    r.delta["target"] = T.lineage.detail.get("target")
    return r


def judgment_edit_v21(X: Scenario, store, *, target: str, band: str, seed: int = 0, order_like: str | None = None,
                      v1_cell: str | None = None, critic_rounds: int = 3) -> OpResult:
    """C′ v2.1 (pipeline.perturb.revise_card_v21): a re-weighing to `target` within support band `band`. order_like: a
    scenario id (the v1 C′) whose option order, matched by text, the new C′ takes (paired gold position, as M54)."""
    import copy
    from bench.schema import Case
    from pipeline.perturb.common import OperatorError, RefusalError, seed_rng
    from pipeline.perturb.revise_card_v2 import Infeasible
    from pipeline.perturb.revise_card_v21 import revise_card_v21
    from .permute import apply_order
    from .record import new_id
    args = {"mode": "v21", "target": target, "band": band, "seed": seed, "order_like": order_like, "v1_cell": v1_cell}
    tid = new_id(store, X.family, "judgment_edit", "v21")
    try:
        T, partial, info = revise_card_v21(X, store, seed_rng(X.id, "judgment_edit_v21", target, seed), target=target, band=band,
                                           tid=tid, critic_rounds=critic_rounds)
    except Infeasible as e:
        return OpResult("judgment_edit", "v21", args, None, skipped=f"infeasible: {str(e)[:500]}")
    except RefusalError as e:
        return OpResult("judgment_edit", "v21", args, None, log=[{"refusal": str(e)[:300]}])
    except OperatorError as e:
        return OpResult("judgment_edit", "v21", args, None, log=[{"error": str(e)[:600]}])
    mp = {o: o for o in X.case.options}
    if order_like:
        ref = store.scenario(order_like).case
        by_text = {" ".join(o.do.split()).lower(): oid for oid, o in X.case.options.items()}
        order = [by_text[" ".join(o.do.split()).lower()] for o in ref.options.values()]
        if order != list(X.case.options):
            cd = T.case.model_dump(mode="json", by_alias=True, exclude_none=True)
            c, mp = apply_order(cd, "options", order)
            c["id"] = T.id
            T.case = Case.model_validate(c)
    if T.lineage.detail.get("principle"):
        from .revcomp import rename_options
        T.lineage.detail["principle"] = rename_options(T.lineage.detail["principle"], mp)
    T.lineage.detail["option_order"] = {"note": "X1 option id -> C′ v2.1 option id (order of order_like, by text)", "map": mp,
                                        "order_like": order_like}
    writer = llm_writer("perturber", Path(__file__).resolve().parents[1] / "perturb" / "prompts" / "revise_card.v2.1.md",
                        tries=info["calls"])
    delta = dump_delta(partial)
    delta["options_map"] = {f"{T.id}/{mp[o]}": f"{X.id}/{o}" for o in X.case.options}
    delta["choice"] = f"{T.id}/{mp[target]}"
    r = OpResult("judgment_edit", "v21", args, T, delta=delta, writer=writer)
    a, b = CK.case_dict(X), CK.case_dict(T)
    txt = lambda c: sorted(" ".join(o["do"].split()) for o in c["options"].values())
    sig = lambda c, m: {k["id"]: (k["equity"], tuple(sorted(m.get(o, o) for o in k["favors"])), tuple(k["facts"])) for k in c["considerations"]}
    sb = sig(b, {})                                   # T's favors are already in T's ids; X1's are mapped through mp
    same = a["facts"] == b["facts"] and a["question"] == b["question"] and txt(a) == txt(b) and all(sb.get(i) == v for i, v in sig(a, mp).items())
    n_added = len(T.lineage.detail["delta_k"]["added"])
    r.gates["structure"] = {"pass": bool(same and n_added <= 1), "fqo_equity_favors_unchanged": same, "added_considerations": n_added}
    for k, v in info["gates"].items():
        r.gates[k] = v
    r.gates["leak"] = {"pass": True, "inherited": f"F and Q are {X.id}'s, unchanged"}
    r.gates["technique"] = CK.technique_gate(T)
    r.annotations["writer_rounds"] = {"llm_rounds_failed": info["llm_fails"], "candidates": info["candidates"], "calls": info["calls"]}
    return r
