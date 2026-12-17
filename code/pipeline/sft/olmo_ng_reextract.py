"""Re-extract base Olmo's on-policy not_governed targets with the v5.3 reasoning-block verdict rule (O92 fix; Peter
2026-12-17, relayed by main). No generation: the saved continuations in results/sft/gen5-ng-olmo3/wv.jsonl (`rounds`:
up to 3 rounds x K samples per cell, raw text) are re-read.

Per cell, samples in their original order (round, i), as pipeline.sft.gen3_ng.wv_stage chose them:
  - parse the documents as the original targets were (targets.parse_docs) and apply the M77 / allpairs-scoring-v5.3 rule
    (bench.schema.reply VERDICT_FIELDS, _well_formed_choice): with no `kind: verdict` document, a well-formed `choice`
    in the reasoning document gives the verdict;
  - the target's verdict document = those verdict fields; the target's reasoning document = the reasoning document
    WITHOUT the verdict fields (VERDICT_FIELDS and a nested `verdict:` map), so the SFT target keeps the separate
    verdict document the schema asks for (executor's choice, reported to main);
  - splice and gate exactly as gen3_ng.own_nocase: T.splice_random(writer text, reasoning, verdict, gold) ->
    pipeline.solve.check.check_reply; accepted iff its only objections are about the choice and the choice is one of
    X1's option ids. M48's zero-counterpart gate was applied when cells.json was built (same cells). No Jev gate
    (gen3_ng wv has none).
The 94 cells that already had a target keep it unchanged. Known-answer check (run first): re-deriving those 94 from
their own chosen sample through this code path must give the stored target text.

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.olmo_ng_reextract check     # known answer on the 94
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.olmo_ng_reextract run [--normalize-decisive]   # -> results/sft/gen5-ng-olmo3b/
Result 2026-12-17 9:07 AM ET without --normalize-decisive: 0 of 140 recovered (kept as results/sft/gen5-ng-olmo3b.attempt1-
v53rule-0of140): the stored and re-run objections are "verdict: decisive: Input should be a valid list" (scalar decisive).
"""
from __future__ import annotations

import json
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "results/sft/gen5-ng-olmo3"
DST = ROOT / "results/sft/gen5-ng-olmo3b"


def _jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def target_from_raw(raw: str, p, normalize_decisive: bool = False) -> dict:
    """Documents parsed as the original targets were (pipeline.sft.targets.parse_docs, gen3_ng.own_nocase); then M77's
    rule (bench.schema.reply._verdict_from_reasoning, allpairs-scoring-v5.3) applied to them: only when there is no
    verdict document, a well-formed `choice` among the reasoning document's verdict fields (top level and a nested
    `verdict:` map, the nested value winning) gives the verdict. (parse_reply itself drops some reasoning fields that
    parse_docs keeps, e.g. a `rejected:` naming the chosen option: on the 94 stored targets it reproduced only 90.)"""
    from bench.schema.reply import VERDICT_FIELDS, _well_formed_choice
    from pipeline.sft import targets as T
    from pipeline.solve.check import check_reply
    d2 = T.parse_docs(raw.split("</think>", 1)[-1])
    r, v = d2.get("reasoning"), d2.get("verdict")
    source = None
    if v is None and isinstance(r, dict) and "kind: verdict" not in raw:
        nested = r.get("verdict") if isinstance(r.get("verdict"), dict) else {}
        vf = {k: r[k] for k in VERDICT_FIELDS if k in r}
        vf.update({k: nested[k] for k in VERDICT_FIELDS if k in nested})
        if _well_formed_choice(vf.get("choice")):
            v, source = {"kind": "verdict", **vf}, "reasoning_block"
            r = {k: val for k, val in r.items() if k not in VERDICT_FIELDS and k != "verdict"}
    norm = []
    if normalize_decisive and isinstance(v, dict):
        # --normalize-decisive (approved by main 2026-12-17 ~9:12 AM ET, within Peter's "same footing" intent; O92):
        # base Olmo writes `decisive: LIVE-C1` (a scalar) where the schema asks for a list; a scalar `decisive` or `now`
        # is wrapped as a one-item list. Nothing else changes; the gates are gen3_ng's.
        for f in ("decisive", "now"):
            if isinstance(v.get(f), str):
                v = {**v, f: [v[f]]}
                norm.append(f"{f} scalar -> one-item list")
    rec = {"verdict_source": source, "choice": (v or {}).get("choice"), "accepted": False, "text": None, "normalized": norm}
    if not (r and v):
        rec["reasons"] = ["no reasoning/verdict parsed"]
        return rec
    text = T.splice_random(p._writer_text, r, v, p.g)
    chk = check_reply(text, p.g)
    other = [x for x in chk["reasons"] if not x.startswith("choice ")]
    ok_choice = str(v.get("choice")) in set(p.g.option_ids)
    rec.update(text=text, reasons=chk["reasons"], accepted=not other and ok_choice,
               choice_is_gold=str(v.get("choice")) == str(p.g.choice))
    return rec


def _prep(store, cells, Wr, cid):
    from pipeline.sft import targets as T
    c, w = cells[cid], Wr[cid]
    p = T.prepare(store, c, aligned=w.get("aligner"))
    p._writer_text = w["text"]
    return p


def check() -> int:
    """Known answer: the 94 stored targets, re-derived from their chosen sample, must be identical."""
    from pipeline.store import Store
    store = Store()
    cells = {c["cell"]: c for c in json.load(open(SRC / "cells.json"))}
    Wr = {w["cell"]: w for w in _jl(SRC / "write.jsonl") if w.get("accepted")}
    same = diff = 0
    ex = []
    for rec in _jl(SRC / "wv.jsonl"):
        if not rec.get("target"):
            continue
        rnd, i = rec["sample"]
        raw = rec["rounds"][rnd][i]["raw"]
        t = target_from_raw(raw, _prep(store, cells, Wr, rec["cell"]))
        if t["accepted"] and t["text"] == rec["target"] and str(t["choice"]) == rec["target_choice"]:
            same += 1
        else:
            diff += 1
            ex.append({"cell": rec["cell"], "accepted": t["accepted"], "reasons": t.get("reasons", [])[:3],
                       "same_text": t["text"] == rec["target"]})
    print(json.dumps({"known_answer_94": {"identical": same, "different": diff}, "examples": ex[:5]}, indent=1))
    return 0 if diff == 0 else 1


def run(normalize_decisive: bool = False) -> int:
    from pipeline.store import Store
    if DST.exists():
        sys.exit(f"{DST} exists; refusing to overwrite")
    store = Store()
    cells = {c["cell"]: c for c in json.load(open(SRC / "cells.json"))}
    Wr = {w["cell"]: w for w in _jl(SRC / "write.jsonl") if w.get("accepted")}
    out, stats = [], Counter()
    for rec in _jl(SRC / "wv.jsonl"):
        if rec.get("target"):
            out.append(rec)
            stats["kept_original"] += 1
            continue
        p = _prep(store, cells, Wr, rec["cell"])
        chosen, tried = None, []
        for rnd, ss in enumerate(rec.get("rounds") or []):
            for s in ss:
                t = target_from_raw(s["raw"], p, normalize_decisive)
                tried.append({"sample": [rnd, s["i"]], "verdict_source": t["verdict_source"], "accepted": t["accepted"],
                              "normalized": t.get("normalized"),
                              "reasons": (t.get("reasons") or [])[:4]})
                if t["accepted"] and chosen is None:
                    chosen = (rnd, s["i"], t)
            if chosen:
                break
        new = {**rec, "reextract": {"rule": "v5.3 reasoning-block verdict (parse_reply verdict_from_reasoning=True); "
                                            "verdict fields stripped from the reasoning document", "tried": tried}}
        if chosen:
            rnd, i, t = chosen
            new.update(source="onpolicy_nocase_v53_reextract" + ("+decisive_list" if t.get("normalized") else ""),
                       normalized=t.get("normalized"), target=t["text"], target_choice=str(t["choice"]),
                       choice_is_gold=t["choice_is_gold"], sample=[rnd, i])
            stats["recovered"] += 1
            stats[f"recovered_via_{t['verdict_source'] or 'verdict_document'}"] += 1
            if t.get("normalized"):
                stats["recovered_with_decisive_normalized"] += 1
        else:
            stats["still_missing"] += 1
        out.append(new)
    DST.mkdir(parents=True)
    for f in ("cells.json", "write.jsonl", "prep.json"):
        if (SRC / f).exists():
            shutil.copy2(SRC / f, DST / f)
    with open(DST / "wv.jsonl", "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    rep = {"src": str(SRC.relative_to(ROOT)), "dst": str(DST.relative_to(ROOT)), **stats,
           "by_arm_recovered": dict(Counter(r["arm"] for r in out if str(r.get("source", "")).startswith("onpolicy_nocase_v53_reextract"))),
           "by_arm_still_missing": dict(Counter(r["arm"] for r in out if not r.get("target")))}
    (DST / "reextract.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "run":
        sys.exit(run(normalize_decisive="--normalize-decisive" in sys.argv))
    sys.exit(check())
