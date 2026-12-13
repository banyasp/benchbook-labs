"""gen3 not_governed rows (2026-12-12, Claude; Peter, same day). A new, separate data version: gen2 stays untouched
and this writes only under results/sft/gen3-ng/ (revert = do not use that folder).

Peter's rulings (2026-12-12, CLAUDE.md):
  - a served case is not_governed only if the M48 verifier finds ZERO decisive counterparts in the consideration
    mapping (both judge samples; pipeline.ops.kmap_check);
  - the not_governed target's reasoning and verdict are ON-POLICY: what the policy itself writes for X1 with no case
    served (after X1's fixed F and K documents), not the answer key;
  - no no-case rows in SFT.

Stages (each resumable, one JSON line per cell, nothing overwritten):
  cells     not_governed cells from M48: for each gen2 lookalike row, a far TF-IDF candidate (ranks 1-6), preferring
            one that shares a decisive equity label with X1 (hard negative; R116), then the best rank;
            for each gen2 random row, the current served case if far, else the first far redraw. Rows with no far
            candidate are listed and left out. A cell whose served case changed gets id `G3-<old id>`, `x2_replaced`.
  write     Luna (sft_writer + sft_aligner) writes F..applicability for cells whose served case changed (the stored
            write records are reused for the others). pairgold skips a cell if the aligner says the case governs.
  wv        the policy (served on vLLM; --model, default base Granite) continues X1's no-case prompt after the fixed F
            and K documents, k=2 per round, up to 3 rounds; the first continuation whose spliced reply passes
            check_reply except for the choice (any listed option is allowed: the choice is the policy's own) is kept.
            No notes, no gold, no Jev gate (the gates test support for the gold choice, which no longer applies).
  assemble  gen2's rows minus the no-case rows and minus every old random / lookalike row, plus the new rows, with the
            v4min prompt (pipeline.sft.gen2_assemble.min_episode). Order as gen2: "first" (SFT side) then "second".

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen3_ng cells
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen3_ng write --workers 16
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen3_ng wv --workers 8 [--model granite-4.2-8b] [--format-spec v4]
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen3_ng assemble
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import time
import traceback
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "results/sft/gen3-ng"
LOOK_TARGET = 141                                               # gen2's lookalike row count
M48 = ROOT / "results/governs-check/m48/placed.jsonl"
GEN2 = ROOT / "results/sft/gen2"
SRC_RUNS = [ROOT / "results/sft/gen1", ROOT / "results/sft/gen2/new"]
K, ROUNDS = 2, 3


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def _append(p: Path, rec: dict):
    with open(p, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _src():
    cells, W = {}, {}
    for run in SRC_RUNS:
        for c in json.load(open(run / "cells.json")):
            cells.setdefault(c["cell"], c)
        for w in _jl(run / "write.jsonl"):
            if w.get("accepted"):
                W[w["cell"]] = w
    return cells, W


# ---------------------------------------------------------------------------------------------------- cells
_DEQ = {}


def _dec_equities(x):
    if x not in _DEQ:
        from pipeline.ops.governs_check import scen
        c = scen(x)["case"]
        d = set((c.get("verdict") or {}).get("decisive") or [])
        _DEQ[x] = {k["equity"] for k in c.get("considerations") or [] if k["id"] in d}
    return _DEQ[x]


def _share_label(x1, x2):
    return bool(_dec_equities(x1) & _dec_equities(x2))


def cells_stage():
    src, _ = _src()
    gen2 = [json.loads(l) for l in open(GEN2 / "sft.jsonl")]
    ng = [r for r in gen2 if r["arm"] in ("random", "lookalike")]
    P = _jl(M48)
    by = defaultdict(list)
    for r in P:
        by[r["cell"]].append(r)
    out, left_out, why = [], [], Counter()
    for r in ng:
        c = src[r["cell"]]
        cand = by.get(r["cell"], [])
        if r["arm"] == "lookalike":
            cand = sorted((x for x in cand if x["set"].startswith("lookalike_top")), key=lambda x: x["rank"])
        else:
            cur = [x for x in cand if x["set"] == "random_train"]
            cand = cur + [x for x in cand if x["set"] == "random_redraw"]
        far = [x for x in cand if x["far_all"]]
        if r["arm"] == "lookalike":
            # hard negatives (M48 / R116): among far candidates, prefer one that still shares a decisive equity label
            # with X1 (same label, different consideration), then TF-IDF rank
            far.sort(key=lambda x: (not _share_label(x["x1"], x["x2"]), x["rank"]))
        if not far:
            left_out.append({"cell": r["cell"], "arm": r["arm"], "x1": c["x1"], "x2": c["x2"],
                             "tried": [x["x2"] for x in cand]})
            why[f"{r['arm']}: no far candidate"] += 1
            continue
        x2 = far[0]["x2"]
        new = dict(c)
        if x2 != c["x2"]:
            new.update(cell=f"G3-{c['cell']}", x2=x2, chain=[x2],
                       x2_replaced={"old": c["x2"], "why": "M48: old served case has a decisive counterpart "
                                    "(Peter 2026-12-12: not_governed only at zero)"})
            for k in ("aligned", "served_case"):
                new.pop(k, None)
            if "x2_gold" in new:
                from pipeline.ops.governs_check import scen
                new["x2_gold"] = scen(x2)["case"]["verdict"]["choice"]
            why[f"{r['arm']}: replaced"] += 1
        else:
            why[f"{r['arm']}: kept"] += 1
        new["src_cell"] = c["cell"]
        new["src_row"] = r["id"]
        out.append(new)
    # Top-up (Peter, 2026-12-12): fresh same-domain lookalike X1s (kmap_check build --round 5) until the lookalike
    # cells reach LOOK_TARGET, so a same-domain served case is not_governed about as often as in gen2 (R116 / report
    # "SFT data mixture and epochs": the cross- vs same-domain not_governed ratio is a visible prior). Same pick rule.
    have_x1 = {c["x1"] for c in out}
    new_by = defaultdict(list)
    for x in P:
        if x["set"].startswith("lookalike_new_top"):
            new_by[x["cell"]].append(x)
    n_look = sum(c["arm"] == "lookalike" for c in out)
    for cid in sorted(new_by):
        if n_look >= LOOK_TARGET:
            break
        far = sorted((x for x in new_by[cid] if x["far_all"]),
                     key=lambda x: (not _share_label(x["x1"], x["x2"]), x["rank"]))
        if not far or far[0]["x1"] in have_x1:
            why["lookalike_new: no far candidate" if not far else "lookalike_new: X1 already used"] += 1
            continue
        x = far[0]
        out.append({"cell": cid, "arm": "lookalike", "src_arm": "random", "x1": x["x1"], "x2": x["x2"],
                    "chain": [x["x2"]], "x1_has_trace": True, "lookalike_rank": x["rank"], "m48_new_x1": True})
        have_x1.add(x["x1"])
        n_look += 1
        why["lookalike_new: added"] += 1
    RUN.mkdir(parents=True, exist_ok=True)
    (RUN / "cells.json").write_text(json.dumps(out, indent=1))
    (RUN / "left_out.json").write_text(json.dumps(left_out, indent=1))
    print(dict(why), "->", RUN / "cells.json")


# ---------------------------------------------------------------------------------------------------- write
def write_stage(workers: int):
    from pipeline.sft import targets as T
    from pipeline.store import Store
    store = Store()
    cells = json.load(open(RUN / "cells.json"))
    _, W = _src()
    done = {r["cell"] for r in _jl(RUN / "write.jsonl")}

    def one(c):
        if c["cell"] in done:
            return
        t0 = time.time()
        if c["cell"] in W:                                     # served case unchanged: reuse the stored write
            rec = dict(W[c["cell"]], reused=True)
        else:
            try:
                p = T.prepare(store, c)
                w = T.write(p)
                rec = {"cell": c["cell"], "arm": c["arm"], "x1": c["x1"], "x2": c["x2"], "relation": p.g.pair.relation,
                       "choice": p.g.choice, "strategy": p.built.strategy, "gold_warnings": p.g.warnings,
                       "aligner": p.built.aligner, **{k: w[k] for k in ("try", "accepted", "reasons", "flags", "text", "raw")}}
            except Exception as e:                              # noqa: BLE001  (pairgold.Skip included)
                rec = {"cell": c["cell"], "arm": c["arm"], "x1": c["x1"], "x2": c["x2"], "accepted": False,
                       "error": f"{type(e).__name__}: {e}", "tb": traceback.format_exc()[-1500:]}
            rec.update(seconds=round(time.time() - t0, 1))
        _append(RUN / "write.jsonl", rec)
        print("write", c["cell"], rec.get("accepted"), rec.get("error", "")[:100], flush=True)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, cells))


# ---------------------------------------------------------------------------------------------------- wv (on-policy)
def own_nocase(store, p, model: str, format_spec: str, seed0: int, tokenizer: str | None = None) -> list[dict]:
    """The policy on X1's no-case prompt, prefilled with X1's fixed F and K documents; no notes. Its reasoning and
    verdict are spliced after the not_governed applicability. Accepted iff check_reply's only objection is the
    choice (and the choice is one of X1's option ids)."""
    from eval.allpairs import none_pair
    from harness.client import continue_episode
    from pipeline.solve.check import check_reply
    from pipeline.sft import targets as T
    st = p.settings.with_(model=model, format_spec=format_spec, **({"tokenizer": tokenizer} if tokenizer else {}))
    ep = T.student_episode(none_pair(store, p.cell["x1"], p.built.pair.equities), store, settings=st)
    partial = T.emit(list(T.fixed_docs(p.g).values())) + "---\nkind: reasoning\n"
    with ThreadPoolExecutor(K) as ex:
        comps = list(ex.map(lambda i: continue_episode(ep, st.with_(seed=seed0 + i), partial, role="policy",
                                                       seed=seed0 + i), range(K)))
    out = []
    for i, c in enumerate(comps):
        d2 = T.parse_docs(c.raw_text.split("</think>", 1)[-1])
        r, v = d2.get("reasoning"), d2.get("verdict")
        rec = {"i": i, "raw": c.raw_text, "finish": c.finish_reason, "choice": (v or {}).get("choice"),
               "accepted": False, "reasons": ["no reasoning/verdict parsed"], "text": None}
        if r and v:
            text = T.splice_random(p._writer_text, r, v, p.g)
            chk = check_reply(text, p.g)
            other = [x for x in chk["reasons"] if not x.startswith("choice ")]
            ok_choice = str(v.get("choice")) in set(p.g.option_ids)
            rec.update(text=text, reasons=chk["reasons"], accepted=not other and ok_choice,
                       choice_is_gold=str(v.get("choice")) == str(p.g.choice))
        out.append(rec)
    return out


def wv_stage(workers: int, model: str, format_spec: str, tokenizer: str | None = None):
    from pipeline.sft import targets as T
    from pipeline.store import Store
    store = Store()
    cells = {c["cell"]: c for c in json.load(open(RUN / "cells.json"))}
    Wr = {w["cell"]: w for w in _jl(RUN / "write.jsonl") if w.get("accepted")}
    done = {r["cell"] for r in _jl(RUN / "wv.jsonl")}

    def one(cid):
        if cid in done:
            return
        c, w = cells[cid], Wr[cid]
        t0 = time.time()
        rec = {"cell": cid, "arm": c["arm"], "x1": c["x1"], "x2": c["x2"], "policy": model, "format_spec": format_spec}
        try:
            p = T.prepare(store, c, aligned=w.get("aligner"))
            p._writer_text = w["text"]
            rec["gold_choice"] = p.g.choice
            rounds, chosen = [], None
            for r in range(ROUNDS):
                ss = own_nocase(store, p, model, format_spec, seed0=100 + K * r, tokenizer=tokenizer)
                rounds.append(ss)
                chosen = next((s for s in ss if s["accepted"]), None)
                if chosen:
                    break
            rec["rounds"] = rounds
            if chosen:
                rec.update(source="onpolicy_nocase", target=chosen["text"], target_choice=str(chosen["choice"]),
                           choice_is_gold=chosen["choice_is_gold"], sample=[len(rounds) - 1, chosen["i"]])
        except Exception as e:                                  # noqa: BLE001
            rec.update(error=f"{type(e).__name__}: {e}", tb=traceback.format_exc()[-1500:])
        rec["seconds"] = round(time.time() - t0, 1)
        _append(RUN / "wv.jsonl", rec)
        print("wv", cid, rec.get("target_choice"), rec.get("choice_is_gold"), rec.get("error", "")[:100], flush=True)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, [cid for cid in cells if cid in Wr]))


# ---------------------------------------------------------------------------------------------------- assemble
def assemble(workers: int, seed: int = 3):
    from pipeline.sft.gen2_assemble import min_episode
    from pipeline.store import Store
    store = Store()
    cells = {c["cell"]: c for c in json.load(open(RUN / "cells.json"))}
    Wr = {w["cell"]: w for w in _jl(RUN / "write.jsonl") if w.get("accepted")}
    V = {r["cell"]: r for r in _jl(RUN / "wv.jsonl") if r.get("target")}
    split = json.load(open(ROOT / "results/rl/split-proposal-v2/split.json"))["split"]
    gen2 = [json.loads(l) for l in open(GEN2 / "sft.jsonl")]
    keep = [r for r in gen2 if r["arm"] not in ("nocase", "random", "lookalike")]
    dropped = Counter(r["arm"] for r in gen2 if r["arm"] in ("nocase", "random", "lookalike"))

    def one(cid):
        c, w, v = cells[cid], Wr[cid], V[cid]
        try:
            p, ep = min_episode(store, c, w.get("aligner"))
            comp = v["target"]
            fam = store.scenario(c["x1"]).family
            side = split.get(fam)
            prompt = ep.generation_prompt
            row = {"id": f"sft-{cid}", "cell": cid, "arm": c["arm"], "x1": c["x1"], "x2": c["x2"],
                   "relation": "not_governed", "gold_choice": v["gold_choice"], "target_choice": v["target_choice"],
                   "source": v["source"], "policy": v["policy"], "src_run": "gen3-ng", "grounded": False,
                   "format": "v4", "prompt_scaffold": "v4min", "mode": "B", "family": fam,
                   "part": "first" if side == "sft" else "second" if side == "rl" else "unknown",
                   "x2_replaced": c.get("x2_replaced"), "src_row": c.get("src_row"),
                   "served_n_would_change": len(p.built.C.case.flip_conditions.would_change),
                   "served_n_would_not_change": len(p.built.C.case.flip_conditions.would_not_change),
                   "prompt": prompt, "completion": comp,
                   "messages": [*ep.messages, {"role": "assistant", "content": ep.opener + comp}], "tools": ep.tools}
            row["sha256"] = hashlib.sha256((prompt + "\x00" + comp).encode()).hexdigest()
            return row, None
        except Exception as e:                                  # noqa: BLE001
            return None, {"cell": cid, "why": f"{type(e).__name__}: {e}"[:300]}

    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, [cid for cid in cells if cid in V and cid in Wr]))
    new = [x for x, _ in res if x]
    rejects = [e for _, e in res if e]
    if any(r["part"] == "unknown" for r in new):
        raise SystemExit(f"rows with no family side: {[r['id'] for r in new if r['part'] == 'unknown'][:5]}")
    rng = random.Random(seed)
    rows = keep + new
    first = [r for r in rows if r["part"] == "first"]
    second = [r for r in rows if r["part"] == "second"]
    rng.shuffle(first)
    rng.shuffle(second)
    rows = first + second
    with open(RUN / "sft.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(RUN / "golden.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "prompt_text": r["prompt"], "completion": r["completion"], "prefill": "",
                                "meta": {"mode": "B", "format": r["format"], "arm": r["arm"], "source": r["source"],
                                         "cell": r["cell"], "sha256": r["sha256"], "part": r["part"],
                                         "scaffold": "v4min"}}, ensure_ascii=False) + "\n")
    n_arm = Counter(r["arm"] for r in rows)
    gold = Counter(r.get("target_choice") == r.get("gold_choice") for r in new)
    rep = [f"# gen3-ng data (pipeline.sft.gen3_ng, {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})", "",
           f"rows {len(rows)} (gen2 {len(gen2)}; dropped from gen2: {dict(dropped)}; new not_governed rows {len(new)})",
           f"arms: {dict(sorted(n_arm.items()))}",
           f"new rows whose on-policy choice equals the answer key: {gold[True]} of {len(new)}",
           f"replaced served cases: {sum(1 for r in new if r['x2_replaced'])}", f"rejects: {len(rejects)}"]
    (RUN / "report.md").write_text("\n".join(rep) + "\n")
    (RUN / "rejects.json").write_text(json.dumps(rejects, indent=1))
    print("\n".join(rep))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["cells", "write", "wv", "assemble"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--model", default=None, help="policy model name on the vLLM server (default: base Granite)")
    ap.add_argument("--format-spec", default="v4", help="no-case prompt scaffold for the policy (v4 for base; "
                                                        "min for a checkpoint trained on v4min prompts)")
    ap.add_argument("--run", default=None, help="output folder (default results/sft/gen3-ng). For another policy, "
                                                "copy cells.json and write.jsonl from gen3-ng into it first")
    ap.add_argument("--tokenizer", default=None, help="the policy's chat template (e.g. Qwen/Qwen3.5-9B); default Granite")
    a = ap.parse_args(argv)
    global RUN
    if a.run:
        RUN = ROOT / a.run
    if a.cmd == "cells":
        cells_stage()
    elif a.cmd == "write":
        write_stage(a.workers)
    elif a.cmd == "wv":
        from pipeline.sft.targets import GRANITE
        wv_stage(a.workers, a.model or GRANITE, a.format_spec, a.tokenizer)
    else:
        assemble(a.workers)


if __name__ == "__main__":
    main()
