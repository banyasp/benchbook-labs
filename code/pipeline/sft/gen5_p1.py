"""gen5-p1 (and, 2026-12-17 ~11:20 AM ET, amendment 2i: the Qwen / Llama P1 data, --family qwen / llama): the gen5 SFT rows with the detailed `v4` prompt instead of the barebones `v4min` line (Claude subagent,
2026-12-17; test-declaration amendment 2g, Peter ~11 AM ET: H6 = T1[P1-trained]·P1 - T1[P0-trained]·P0, so a new
Granite adapter is trained on exactly gen5's rows with only the prompt changed).

What changes, and nothing else: in each row's prompt the one `<benchbook_format>` block that `eval.allpairs` writes for
scaffold v4min (format.min.md, or format.min-noref.md for a no-case row) is replaced by what it writes for scaffold v4:
`<benchbook_method>` (analogical.v1, only with a case) + `<benchbook_format>` (format.v4.md with the case ids, or
format.v4-noref.md, + the mode-B line of modes.v1.yaml). Both blocks are built by the harness's own functions
(harness.episode.analogical_prompt / format_spec / inject), with the settings allpairs uses for each scaffold
(eval.allpairs.SCAFFOLDS). Ids, targets (completion), prefill and every other prompt byte are kept.

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen5_p1 build --src results/sft/gen5/golden.jsonl --out results/sft/gen5-p1/golden.jsonl
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen5_p1 build --src results/sft/gen2/val/golden.jsonl --out results/sft/gen5-p1/val/golden.jsonl
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen5_p1 check-allpairs --n 5        # (c): known answer through allpairs
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen5_p1 check --src ... --new ...    # (a) (b) (d) (e)
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen5_p1 check-train-e2e --n 5        # extra: train rows end to end
"""
from __future__ import annotations

import argparse
import asyncio
import difflib
import hashlib
import json
import random
import re
import sys
from pathlib import Path

from bench.models import ROOT

CASE_IDS = re.compile(r"^case_id: (REF\d+)", re.M)
MSG_END = ("<|end_of_text|>", "<|im_end|>", "<|eot_id|>")     # Granite / Qwen (ChatML) / Llama 3.1 end of a message
TOK = {"granite": "ibm-granite/granite-4.2-8b", "qwen": "Qwen/Qwen3.5-9B", "llama": "meta-llama/Llama-3.1-8B-Instruct"}
SFT_KEY = {"granite": "sft", "qwen": "qwensft", "llama": "llamasft"}     # eval.allpairs model keys (LoRA served names)


def _settings(scaffold: str):
    from eval.allpairs import SCAFFOLDS
    from harness.settings import HarnessSettings
    sc = SCAFFOLDS[scaffold]
    return HarnessSettings(mode="B", format_spec=sc["format_spec"], modes_version=sc["modes_version"],
                           analogical_prompt=sc["analogical"]), sc["analogical"]


def tail_block(scaffold: str, has_case: bool, case_ids: list[str]) -> str:
    """The method + format blocks allpairs appends to the injection message for `scaffold` (harness.episode.inject)."""
    from harness.episode import analogical_prompt, format_spec, inject
    st, ar = _settings(scaffold)
    method = analogical_prompt(st.analogical_version) if (ar and has_case) else None
    fmt = format_spec(st, has_case, case_ids)
    return inject("", None, "x" if has_case else None, method, fmt).lstrip("\n")


def served_ids(prompt: str) -> list[str]:
    """REF ids of the served cases, in order (the case block's `REF1` prefix). Empty = no-case row."""
    m = re.search(r"<benchbook_case>(.*?)</benchbook_case>", prompt, re.S)
    if not m:
        return []
    return list(dict.fromkeys(re.findall(r"\bREF\d+\b", m.group(1))))


def to_v4(prompt: str) -> str:
    """v4min prompt -> v4 prompt. Refuses unless the v4min block occurs exactly once, at the end of a message."""
    ids = served_ids(prompt)
    has_case = bool(ids)
    old = tail_block("v4min", has_case, ids)
    new = tail_block("v4", has_case, ids)
    n = prompt.count(old)
    if n != 1:
        raise ValueError(f"v4min block found {n} times (has_case={has_case})")
    i = prompt.index(old) + len(old)
    if not prompt[i:].startswith(MSG_END):
        raise ValueError(f"v4min block not at the end of a message: {prompt[i:i + 40]!r}")
    if not prompt[:prompt.index(old)].endswith("\n"):
        raise ValueError("v4min block does not start a line")
    return prompt.replace(old, new, 1)


def build(src: Path, out: Path):
    rows = [json.loads(l) for l in src.read_text().splitlines() if l.strip()]
    out.parent.mkdir(parents=True, exist_ok=True)
    bad = []
    new_rows = []
    for r in rows:
        try:
            p = to_v4(r["prompt_text"])
        except ValueError as e:
            bad.append({"id": r["id"], "why": str(e)})
            continue
        meta = dict(r.get("meta") or {})
        meta["src_sha256"] = meta.get("sha256")
        meta["sha256"] = hashlib.sha256((p + "\x00" + r["completion"]).encode()).hexdigest()
        meta["scaffold"] = "v4"
        meta["src_scaffold"] = (r.get("meta") or {}).get("scaffold")
        meta["src_file"] = str(src)
        new_rows.append({**r, "prompt_text": p, "meta": meta})
    if bad:
        raise SystemExit(f"{len(bad)} rows could not be converted (nothing written): {bad[:3]}")
    if out.exists():
        raise SystemExit(f"{out} exists; refusing to overwrite (keep every version)")
    with open(out, "w") as f:
        for r in new_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(new_rows)} rows -> {out}")


# ------------------------------------------------------------------------------------------------------------- checks
def check(src: Path, new: Path, max_length: int, show_diff: bool = True, family: str = "granite") -> dict:
    """(a) ids, (b) targets, (d) only the instructions section differs, (e) token lengths (sft_data._encode)."""
    from training import common, sft_data
    A = [json.loads(l) for l in src.read_text().splitlines() if l.strip()]
    B = [json.loads(l) for l in new.read_text().splitlines() if l.strip()]
    res = {"src": str(src), "new": str(new), "n_src": len(A), "n_new": len(B),
           "ids_identical_in_order": [a["id"] for a in A] == [b["id"] for b in B],
           "completion_identical": sum(a["completion"] == b["completion"] for a, b in zip(A, B)),
           "prefill_identical": sum(a.get("prefill") == b.get("prefill") for a, b in zip(A, B))}
    only, n_case, n_nocase = 0, 0, 0
    first_diff = None
    for a, b in zip(A, B):
        pa, pb = a["prompt_text"], b["prompt_text"]
        ids = served_ids(pa)
        n_case += bool(ids)
        n_nocase += not ids
        old, nw = tail_block("v4min", bool(ids), ids), tail_block("v4", bool(ids), ids)
        i = pa.index(old)
        ok = pa[:i] == pb[:i] and pa[i + len(old):] == pb[i + len(nw):] and pb[i:i + len(nw)] == nw
        only += ok
        if first_diff is None:
            first_diff = "".join(difflib.unified_diff(pa.splitlines(True), pb.splitlines(True), "gen5", "gen5-p1", n=2))
            res["diff_row"] = a["id"]
    res.update(prompt_differs_only_in_instructions=only, rows_with_case=n_case, rows_no_case=n_nocase)
    tok = common.load_tokenizer(TOK[family])
    res["tokenizer"] = TOK[family]
    lens = {}
    for name, rows in (("src", A), ("new", B)):
        ex, rej = sft_data.build_examples(rows, tok, True, None)
        L = sorted(len(e.input_ids) for e in ex)
        lens[name] = {"n": len(ex), "rejected_format": len(rej), "max_total": L[-1], "median_total": L[len(L) // 2],
                      "mean_prompt": round(sum(e.n_prompt for e in ex) / len(ex)),
                      "over_max_length": sum(x > max_length for x in L)}
    res["tokens"] = lens
    res["max_length"] = max_length
    if show_diff:
        res["diff_first_row"] = first_diff
    return res


def capture_prompts(cells: list[dict], scaffold: str, equities: str = "pilot2", model: str = "sft") -> dict:
    """The exact prompt_text eval.allpairs sends for each item, through allpairs' own run_one (generation stubbed)."""
    import tempfile
    from eval import allpairs as AP
    from pipeline.store import Store
    store = Store()
    run_dir = Path(tempfile.mkdtemp(prefix="g5p1-capture-"))   # scratch: only errors.jsonl ("Stop") lands here
    ctx = AP.Ctx(store, run_dir, model, equities, None, 0, 8000, 4)
    ctx.mode, ctx.scaffold, ctx.modes_version = "B", scaffold, None
    got = {}

    class Stop(Exception):
        pass

    async def fake_arun(ep, settings):
        got[cur["sid"]] = ep.prompt_text
        raise Stop()
    ctx.arun = fake_arun
    cur = {}
    items = AP.pairs_schedule(cells, 1)

    async def go():
        for it in items:
            cur["sid"] = AP.sid_of(it, ctx.model)
            await AP.run_one(ctx, it, set())
    asyncio.run(go())
    return got


def check_allpairs(n: int, seed: int, cells_path: str, model: str = "sft") -> dict:
    """(c) For n random val cells (+ their no-case control items): to_v4(allpairs v4min prompt) == allpairs v4 prompt."""
    from eval import allpairs as AP
    cells = [c for c in json.load(open(ROOT / cells_path)) if c.get("in_set") is not False]
    pick = random.Random(seed).sample(cells, n)
    v4min = capture_prompts(pick, "v4min", model=model)
    v4 = capture_prompts(pick, "v4", model=model)
    out = {"model": model, "cells_file": cells_path, "seed": seed, "cells": [c["cell"] for c in pick], "items": []}
    for sid in v4min:
        conv = to_v4(v4min[sid])
        out["items"].append({"sample_id": sid, "byte_identical": conv == v4[sid], "len_v4min": len(v4min[sid]),
                             "len_v4": len(v4[sid]), "len_converted": len(conv),
                             "sha_v4": hashlib.sha256(v4[sid].encode()).hexdigest()[:16],
                             "sha_converted": hashlib.sha256(conv.encode()).hexdigest()[:16]})
    out["n_items"] = len(out["items"])
    out["n_identical"] = sum(i["byte_identical"] for i in out["items"])
    return out


def check_train_e2e(n: int, seed: int, src_dir: str = "results/sft/gen5", new: str = "results/sft/gen5-p1/golden.jsonl",
                    model: str = "sft") -> dict:
    """Extra: n random gen5 training rows of the stored-X2 arms (PV1- cells): allpairs' own v4min / v4 prompt for the
    row's {x1, x2} vs the gen5 / gen5-p1 training prompt (training prompt == inference prompt, end to end)."""
    rows = {}
    for l in open(ROOT / src_dir / "sft.jsonl"):
        r = json.loads(l)
        if r["cell"].startswith("PV1-"):
            rows[r["id"]] = r
    g5 = {r["id"]: r for r in map(json.loads, open(ROOT / src_dir / "golden.jsonl"))}
    p1 = {r["id"]: r for r in map(json.loads, open(ROOT / new))}
    out = []
    for rid in random.Random(seed).sample(sorted(rows), n):
        r = rows[rid]
        cell = [{"arm": r["arm"], "x1": r["x1"], "x2": r["x2"], "cell": r["cell"]}]
        a = [v for k, v in capture_prompts(cell, "v4min", model=model).items() if "|control|" not in k][0]
        b = [v for k, v in capture_prompts(cell, "v4", model=model).items() if "|control|" not in k][0]
        out.append({"id": rid, "arm": r["arm"], "v4min_eq_gen5": a == g5[rid]["prompt_text"],
                    "v4_eq_gen5p1": b == p1[rid]["prompt_text"]})
    return {"model": model, "src_dir": src_dir, "new": new, "seed": seed, "items": out, "n": len(out), "n_v4min_eq": sum(o["v4min_eq_gen5"] for o in out),
            "n_v4_eq": sum(o["v4_eq_gen5p1"] for o in out)}


def check_v4_block(src: Path) -> dict:
    """For a file whose prompts are already v4 (e.g. results/sft/gen-val-qwen35): does each prompt contain the CURRENT
    allpairs v4 block exactly once, ending a message?"""
    rows = [json.loads(l) for l in src.read_text().splitlines() if l.strip()]
    ok, bad = 0, []
    for r in rows:
        p = r["prompt_text"]
        ids = served_ids(p)
        blk = tail_block("v4", bool(ids), ids)
        i = p.find(blk)
        if p.count(blk) == 1 and p[i + len(blk):].startswith(MSG_END):
            ok += 1
        else:
            bad.append(r["id"])
    return {"src": str(src), "n": len(rows), "current_v4_block_ok": ok, "bad": bad[:20], "n_bad": len(bad)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--src", required=True)
    b.add_argument("--out", required=True)
    c = sub.add_parser("check")
    c.add_argument("--src", required=True)
    c.add_argument("--new", required=True)
    c.add_argument("--max-length", type=int, default=16000)
    c.add_argument("--out")
    c.add_argument("--family", default="granite", choices=list(TOK))
    k = sub.add_parser("check-allpairs")
    k.add_argument("--n", type=int, default=5)
    k.add_argument("--seed", type=int, default=20261217)
    k.add_argument("--cells", default="data/datasets/pairs-v1/backflip-repair/cells-val-m48.r69h.json")
    k.add_argument("--out")
    k.add_argument("--family", default="granite", choices=list(TOK))
    e = sub.add_parser("check-train-e2e")
    e.add_argument("--n", type=int, default=5)
    e.add_argument("--seed", type=int, default=7)
    e.add_argument("--out")
    e.add_argument("--family", default="granite", choices=list(TOK))
    e.add_argument("--src-dir", default="results/sft/gen5")
    e.add_argument("--new", default="results/sft/gen5-p1/golden.jsonl")
    v = sub.add_parser("check-v4-block", help="every row's prompt already ends its injection with the current v4 block")
    v.add_argument("--src", required=True)
    v.add_argument("--out")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        build(ROOT / a.src, ROOT / a.out)
        return 0
    if a.cmd == "check":
        res = check(ROOT / a.src, ROOT / a.new, a.max_length, family=a.family)
    elif a.cmd == "check-allpairs":
        res = check_allpairs(a.n, a.seed, a.cells, model=SFT_KEY[a.family])
    elif a.cmd == "check-v4-block":
        res = check_v4_block(ROOT / a.src)
    else:
        res = check_train_e2e(a.n, a.seed, a.src_dir, a.new, model=SFT_KEY[a.family])
    txt = json.dumps(res, indent=1, ensure_ascii=False)
    if a.out:
        Path(ROOT / a.out).write_text(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
