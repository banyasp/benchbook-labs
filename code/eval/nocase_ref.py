"""No-case reference verdicts for not_governed cells (Peter, 2026-12-12).

A reply to a not_governed cell (random / lookalike arm: the served case has zero decisive counterparts, M48) is correct
iff its choice equals the BASE policy's own no-case verdict on the same X1, never the answer key. That reference is
made by the same procedure as the gen3 SFT targets (pipeline.sft.gen3_ng.own_nocase): the base model gets X1's trace,
the equities and the full v4 no-case instructions, prefilled with X1's fact and consideration enumerations (no
mappings), and writes reasoning + verdict; only the verdict's choice is kept. A trained model is therefore never asked
for a no-case reply.

k samples per X1 (default 5, temperature as the harness default). The reference is the modal choice; ties are marked
and broken by the first sample. Each X1's agreement with its own mode is the ceiling a perfect case-ignorer reaches.

    PYTHONPATH=code .venv/bin/python -m eval.nocase_ref run --cells results/pairs-v1/eval-val/cells-val-m48.json \
        [--cells data/datasets/pairs-v1/cells-test-random-m48.json] [--k 5] [--workers 8] [--model granite-4.2-8b]
    PYTHONPATH=code .venv/bin/python -m eval.nocase_ref summary [--model granite-4.2-8b]
Output (box only): results/nocase-ref/<model>/refs.jsonl (one line per X1). Resumable.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NG_ARMS = ("random", "lookalike")


def _local(opt) -> str:
    s = str(opt or "")
    return s.split("-", 1)[1] if s.startswith("LIVE-") else s


def _self_cells() -> dict[str, dict]:
    out = {}
    for f in ("data/datasets/pairs-v1/cells-full.json", "data/datasets/pairs-v1/cells-full-ext.json"):
        for c in json.load(open(ROOT / f)):
            if c["arm"] == "self":
                out.setdefault(c["x1"], c)
    return out


def one_x1(store, cell: dict, model: str, k: int, seed0: int = 500, tokenizer: str | None = None) -> dict:
    from eval.allpairs import none_pair
    from harness.client import continue_episode
    from pipeline.sft import targets as T
    p = T.prepare(store, cell)
    st = p.settings.with_(model=model, format_spec="v4", **({"tokenizer": tokenizer} if tokenizer else {}))
    ep = T.student_episode(none_pair(store, cell["x1"], p.built.pair.equities), store, settings=st)
    partial = T.emit(list(T.fixed_docs(p.g).values())) + "---\nkind: reasoning\n"
    with ThreadPoolExecutor(k) as ex:
        comps = list(ex.map(lambda i: continue_episode(ep, st.with_(seed=seed0 + i), partial, role="policy",
                                                       seed=seed0 + i), range(k)))
    ids = set(p.g.option_ids)
    samples = []
    for i, c in enumerate(comps):
        d = T.parse_docs(c.raw_text.split("</think>", 1)[-1])
        ch = (d.get("verdict") or {}).get("choice")
        samples.append({"i": i, "choice": _local(ch) if str(ch) in ids else None, "raw_choice": ch,
                        "finish": c.finish_reason})
    votes = Counter(s["choice"] for s in samples if s["choice"])
    top = votes.most_common()
    ref = top[0][0] if top else None
    tie = len(top) > 1 and top[0][1] == top[1][1]
    if tie:
        ref = next(s["choice"] for s in samples if s["choice"] in {c for c, n in top if n == top[0][1]})
    return {"x1": cell["x1"], "model": model, "k": k, "samples": samples, "votes": dict(votes), "ref": ref,
            "tie": tie, "n_valid": sum(votes.values()),
            "self_agreement": (votes.get(ref, 0) / sum(votes.values())) if votes else None,
            "key": _local(p.g.choice)}


def run(cells_files: list[str], model: str, k: int, workers: int, tokenizer: str | None = None):
    from pipeline.store import Store
    store = Store()
    out = ROOT / "results/nocase-ref" / model / "refs.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["x1"] for l in open(out)} if out.exists() else set()
    x1s = []
    for f in cells_files:
        for c in json.load(open(ROOT / f)):
            if c["arm"] in NG_ARMS and c["x1"] not in x1s:
                x1s.append(c["x1"])
    selfc = _self_cells()
    todo = [x for x in x1s if x not in done]
    print(f"{len(x1s)} X1s, {len(todo)} to do -> {out}", flush=True)

    def go(x):
        t0 = time.time()
        try:
            rec = one_x1(store, selfc[x], model, k, tokenizer=tokenizer)
        except Exception as e:                                  # noqa: BLE001
            rec = {"x1": x, "model": model, "error": f"{type(e).__name__}: {e}", "tb": traceback.format_exc()[-1500:]}
        rec["seconds"] = round(time.time() - t0, 1)
        with open(out, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print("ref", x, rec.get("ref"), rec.get("votes"), rec.get("error", "")[:100], flush=True)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(go, todo))


def summary(model: str):
    R = [json.loads(l) for l in open(ROOT / "results/nocase-ref" / model / "refs.jsonl")]
    ok = [r for r in R if r.get("ref")]
    agree = sum(r["votes"][r["ref"]] for r in ok)
    n = sum(r["n_valid"] for r in ok)
    print(f"X1s {len(R)}; with a reference {len(ok)}; errors {sum('error' in r for r in R)}; ties {sum(r['tie'] for r in ok)}")
    print(f"sample agreement with the mode (ceiling): {agree}/{n} = {100 * agree / max(n, 1):.1f}%")
    print(f"reference equals the answer key: {sum(r['ref'] == r['key'] for r in ok)}/{len(ok)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["run", "summary"])
    ap.add_argument("--cells", action="append", default=[])
    ap.add_argument("--model", default="granite-4.2-8b")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--tokenizer", default=None, help="the policy's chat template (Qwen: Qwen/Qwen3.5-9B); default Granite")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a.cells or ["results/pairs-v1/eval-val/cells-val-m48.json"], a.model, a.k, a.workers, a.tokenizer)
    else:
        summary(a.model)


if __name__ == "__main__":
    main()
