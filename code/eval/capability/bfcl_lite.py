"""BFCL-lite: a small tool-use regression check (M29, 2026-12-06, Claude).

Why our own runner: the BFCL task in the installed inspect_evals build is incomplete (its backends/data modules are
missing). This runner uses the public BFCL v4 data (gorilla repo, downloaded to /data/bfcl; not in git) and native
tool calling through the vLLM OpenAI endpoint (`--enable-auto-tool-choice`, parser as in code/inference/serve.sh).

Categories (non-live, AST-checked, no execution):
  simple_python (400), multiple (200), parallel (200): pass iff the calls match the possible-answer key
      (BFCL's AST rules, simplified: names equal; every required arg present; every given arg allowed; values in the
      allowed list after BFCL-style string normalisation; parallel = same multiset of calls, any order).
  irrelevance (240): pass iff the model makes NO tool call (the tools cannot answer the question).

This is BFCL's AST checker re-implemented in simplified form, so absolute numbers are NOT comparable to the BFCL
leaderboard; the comparison is between our checkpoints on identical items and settings.

    .venv-evals/bin/python code/eval/capability/bfcl_lite.py --models granite-4.2-8b,sft --out results/capability/x
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
from pathlib import Path

from openai import AsyncOpenAI

DATA = Path("/data/bfcl")
CATS = {"simple_python": "BFCL_v4_simple_python.json", "multiple": "BFCL_v4_multiple.json",
        "parallel": "BFCL_v4_parallel.json", "irrelevance": "BFCL_v4_irrelevance.json"}
# thinking off, as in training (mode B) and the rest of M29
EXTRA = {"chat_template_kwargs": {"enable_thinking": False}}
TYPE_MAP = {"dict": "object", "float": "number", "tuple": "array", "any": None}


def load(cat: str) -> list[dict]:
    rows = [json.loads(l) for l in (DATA / CATS[cat]).read_text().splitlines() if l.strip()]
    ans_p = DATA / "possible_answer" / CATS[cat]
    if ans_p.exists():
        ans = {d["id"]: d["ground_truth"] for d in map(json.loads, ans_p.read_text().splitlines()) if d}
        for r in rows:
            r["gt"] = ans[r["id"]]
    return rows


def fix_schema(s):
    if isinstance(s, dict):
        out = {}
        for k, v in s.items():
            if k == "type" and isinstance(v, str):
                t = TYPE_MAP.get(v, v)
                if t is None:
                    continue
                out[k] = t
            else:
                out[k] = fix_schema(v)
        return out
    if isinstance(s, list):
        return [fix_schema(x) for x in s]
    return s


def tool_name(n: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "_", n)


def tools_for(row) -> tuple[list[dict], dict]:
    tools, back = [], {}
    for f in row["function"]:
        nm = tool_name(f["name"])
        back[nm] = f["name"]
        tools.append({"type": "function", "function": {"name": nm, "description": f.get("description", ""),
                                                        "parameters": fix_schema(f.get("parameters", {}))}})
    return tools, back


def norm(v):
    if isinstance(v, str):
        return re.sub(r"[ ,./\-_*^]", "", v).lower()
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, (list, tuple)):
        return [norm(x) for x in v]
    if isinstance(v, dict):
        return {k: norm(x) for k, x in v.items()}
    return v


def call_ok(name: str, args: dict, gt: dict, funcs: dict) -> bool:
    if name not in gt:
        return False
    allowed = gt[name]
    req = set((funcs.get(name, {}).get("parameters", {}) or {}).get("required", []))
    for k in req:
        if k not in args and "" not in allowed.get(k, []):
            return False
    for k, v in args.items():
        if k not in allowed:
            return False
        opts = allowed[k]
        if v in ("", None) and "" in opts:
            continue
        if norm(v) not in [norm(o) for o in opts if o != ""]:
            return False
    return True


def score(row, calls: list[tuple[str, dict]], cat: str) -> bool:
    if cat == "irrelevance":
        return not calls
    funcs = {f["name"]: f for f in row["function"]}
    gts = row["gt"]
    if len(calls) != len(gts):
        return False
    left = list(gts)
    for nm, a in calls:
        hit = next((g for g in left if call_ok(nm, a, g, funcs)), None)
        if hit is None:
            return False
        left.remove(hit)
    return True


async def one(client, sem, model, row, cat):
    tools, back = tools_for(row)
    msgs = row["question"][0]
    async with sem:
        try:
            r = await client.chat.completions.create(model=model, messages=msgs, tools=tools, temperature=0,
                                                     max_tokens=1024, extra_body=EXTRA)
        except Exception as e:  # noqa: BLE001
            return {"id": row["id"], "cat": cat, "model": model, "error": str(e)[:300], "pass": False}
    m = r.choices[0].message
    calls, bad = [], 0
    for tc in m.tool_calls or []:
        try:
            calls.append((back.get(tc.function.name, tc.function.name), json.loads(tc.function.arguments or "{}")))
        except json.JSONDecodeError:
            bad += 1
    ok = score(row, calls, cat) and not bad
    content = m.content or ""
    return {"id": row["id"], "cat": cat, "model": model, "pass": ok, "n_calls": len(calls), "bad_json": bad,
            "calls": calls, "content": content[:2000], "yaml_kind": bool(re.search(r"^kind:\s*\w", content, re.M))}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--base-url", default="http://localhost:8000/v1")
    ap.add_argument("--concurrency", type=int, default=48)
    a = ap.parse_args()
    client = AsyncOpenAI(base_url=a.base_url, api_key="x")
    sem = asyncio.Semaphore(a.concurrency)
    jobs = [one(client, sem, m, row, cat) for m in a.models.split(",") for cat in CATS for row in load(cat)]
    res = await asyncio.gather(*jobs)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "bfcl_lite.jsonl", "w") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    summ = {}
    for r in res:
        s = summ.setdefault(r["model"], {}).setdefault(r["cat"], [0, 0])
        s[0] += r["pass"]
        s[1] += 1
    (out / "bfcl_lite.summary.json").write_text(json.dumps(summ, indent=1))
    for m, d in summ.items():
        print(m, {c: f"{p}/{n} = {100 * p / n:.1f}" for c, (p, n) in d.items()})


if __name__ == "__main__":
    asyncio.run(main())
