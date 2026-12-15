"""Jev judge efficiency profiler (M68, 2026-12-15). ZERO live judge calls.

Re-scores stored eval replies through the real scoring path (`eval.allpairs.score_full` ->
`scorers.score_reply_detailed` -> `scorers.rows` -> `scorers.alignment.align` / `judge.noul`) with a judge that

  * serves answers from the existing judge cache (`results/judge_cache.sqlite`, opened READ-ONLY; the lookup is the real
    `CachedJudge._lookup`, i.e. the R122 label-order table and the old-table reuse rule),
  * never writes to the cache (`_put_label` / `_put` are no-ops),
  * on a cache miss records the request and returns a StubJudge value (never OpenRouter: OPENROUTER_API_KEY is removed
    from the environment, httpx and socket connects are patched to raise),
  * tags every request with the scorer row that made it (by wrapping `scorers.alignment.align`,
    `scorers.rows._resolve_choice`, `eval.allpairs.course_fallback` in this process only; no file is edited), the pass
    (row = gold item vs generated candidates, col = generated item vs gold candidates), and its CachedJudge batch.

Per request it saves: run, sample, arm, tag, pass, outcome (label_hit | old_reused | miss | dup_same_batch |
dup_later), created time of the cache entry it read, o200k token count of the rendered prompt (tiktoken; Jev's own
tokenizer is unknown), the calibrated API input-token estimate, and (choice) the item, candidates and answer.

Subcommands
  calibrate  regress the API's billed input tokens (results/costs/judge-calls.jsonl) on the o200k tokens of the cache
             entries written in the same 10-second windows of one eval run (gen3 seed 1 by default); split-half check.
  profile    re-score runs and write <out>/calls.jsonl + <out>/samples.jsonl.
  report     tables for M68 from <out>.

  cd code && ../.venv/bin/python -m eval.analysis.jev_profile calibrate
  cd code && ../.venv/bin/python -m eval.analysis.jev_profile profile --run sft-gen3s1-v4minB --run base-v4B ...
  cd code && ../.venv/bin/python -m eval.analysis.jev_profile report
"""
from __future__ import annotations

import os
import socket

os.environ.pop("OPENROUTER_API_KEY", None)          # no key in this process: JevJudge._post raises before any request


def _blocked(*a, **k):
    raise RuntimeError("network blocked in eval.analysis.jev_profile (no live judge calls)")


socket.socket.connect = _blocked                     # type: ignore[assignment]
socket.create_connection = _blocked                  # type: ignore[assignment]
try:
    import httpx
    httpx.post = httpx.get = httpx.request = _blocked             # type: ignore[assignment]
    httpx.Client.send = _blocked                                  # type: ignore[assignment]
    httpx.AsyncClient.send = _blocked                             # type: ignore[assignment]
except ImportError:
    pass

import argparse  # noqa: E402
import collections  # noqa: E402
import datetime as dt  # noqa: E402
import json  # noqa: E402
import random  # noqa: E402
import sqlite3  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
EVAL = ROOT / "results/pairs-v1/eval-val"
CACHE = ROOT / "results/judge_cache.sqlite"
COSTLOG = ROOT / "results/costs/judge-calls.jsonl"
OUT = ROOT / "results/analysis/m68-jev-profile"
PRICE_PER_INPUT_TOKEN = 4.2e-8        # $/input token, from usage.cost / usage.input_tokens in the cost log (M68)

_enc = None


def ntok(s: str) -> int:
    global _enc
    if _enc is None:
        import tiktoken
        _enc = tiktoken.get_encoding("o200k_base")
    return len(_enc.encode(s))


# ------------------------------------------------------------------ calibration
def calibrate(run: str = "sft-gen3s1-v4minB", out: Path = OUT) -> dict:
    """API input tokens = a_kind + b_kind * o200k(rendered prompt), fitted on 10-s windows of one fresh eval run."""
    rd = EVAL / run
    raws = sorted((rd / "raw").iterdir(), key=lambda p: p.stat().st_mtime)
    t0, t1 = raws[0].stat().st_mtime - 70, raws[-1].stat().st_mtime + 1
    db = sqlite3.connect(f"file:{CACHE}?mode=ro", uri=True)
    W = collections.defaultdict(lambda: np.zeros(6))     # n_cost, tok_api, n_choice, n_noul, o200k_choice, o200k_noul
    for (created, prompt) in db.execute("select created, prompt from cache_label where created between ? and ?", (t0, t1)):
        w = W[int(created) // 10]
        w[2] += 1
        w[4] += ntok(prompt)
    for (created, prompt) in db.execute("select created, prompt from cache where method='noul' and created between ? and ?",
                                        (t0, t1)):
        w = W[int(created) // 10]
        w[3] += 1
        w[5] += ntok(prompt)
    lo = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0))
    hi = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t1))
    n_calls = tok = 0
    cost = 0.0
    with open(COSTLOG) as f:
        for line in f:
            ts = line[8:28]
            if not (lo <= ts <= hi):
                continue
            r = json.loads(line)
            u = r.get("usage") or {}
            s = int(dt.datetime.strptime(r["ts"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp())
            W[s // 10][0] += 1
            W[s // 10][1] += u.get("input_tokens") or 0
            n_calls += 1
            tok += u.get("input_tokens") or 0
            cost += u.get("cost") or 0.0
    M = np.array([W[k] for k in sorted(W)])
    ok = M[:, 0] == M[:, 2] + M[:, 3]                  # windows where every billed call has its cache entry
    X, y = M[ok][:, [2, 3, 4, 5]], M[ok][:, 1]
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    idx = np.arange(len(X))
    h = idx % 2 == 0
    c1 = np.linalg.lstsq(X[h], y[h], rcond=None)[0]
    pred = X[~h] @ c1
    res = {"run": run, "window_utc": [lo, hi], "cost_log_calls": n_calls, "cost_log_input_tokens": tok,
           "cost_log_usd": round(cost, 4), "cache_entries_choice": int(M[:, 2].sum()), "cache_entries_noul": int(M[:, 3].sum()),
           "windows": int(len(M)), "windows_count_matched": int(ok.sum()),
           "a_choice": coef[0], "a_noul": coef[1], "b_choice": coef[2], "b_noul": coef[3],
           "split_half_observed_over_predicted": float(y[~h].sum() / pred.sum()),
           "split_half_median_abs_pct_err_per_window": float(np.median(np.abs(pred - y[~h]) / y[~h])),
           "usd_per_input_token": cost / tok if tok else None}
    out.mkdir(parents=True, exist_ok=True)
    (out / "calibration.json").write_text(json.dumps(res, indent=1))
    return res


# ------------------------------------------------------------------ the profiling judge
_TAG = threading.local()


def _tag() -> dict:
    return getattr(_TAG, "v", None) or {"tag": "untagged"}


def make_profiler(cal: dict):
    from scorers.judge import MAX_PER_CALL, CachedJudge, JevJudge, StubJudge, render_choice, render_noul

    class ProfJudge(CachedJudge):
        def __init__(self):                                         # no super().__init__: read-only, no CREATE/PRAGMA
            self.inner = StubJudge()
            self.model_id = JevJudge(api_key=None).model_id         # the production cache's model id (no call made)
            self._db = sqlite3.connect(f"file:{CACHE}?mode=ro", uri=True, check_same_thread=False, timeout=60)
            self._lock = threading.Lock()
            self.reuse_old = True
            self.hits = self.misses = 0
            self.stats = {"label_hit": 0, "old_reused": 0, "old_reused_7plus": 0, "old_ambiguous": 0, "fresh": 0}
            self.old_7plus_sample, self._rng = [], random.Random(0)
            self.session: dict[str, list] = {}       # prompt -> label-order answer, as the real cache would hold it
            self.session_batch: dict[str, int] = {}
            self.batch = 0
            self.records: list[dict] = []
            self.sample: dict = {}

        def _put_label(self, *a, **k):              # never write the real cache
            pass

        def _put(self, *a, **k):
            pass

        def _created(self, method, prompt):
            if method == "choice-label":
                row = self._db.execute("select created, source from cache_label where key=?",
                                       (self.key(self.model_id, "choice-label", prompt),)).fetchone()
            else:
                row = self._db.execute("select created, 'noul' from cache where key=?",
                                       (self.key(self.model_id, method, prompt),)).fetchone()
            return row if row else (None, None)

        def _rec(self, **kw):
            self.records.append({**self.sample, **_tag(), **kw})

        def _choice_call(self, item, candidates, context, instruction, _qi=None):
            r = {"item": item, "candidates": candidates, "context": context, "instruction": instruction}
            before = dict(self.stats)
            got, perm, prompt = self._lookup(r)
            created, source = (None, None)
            if prompt in self.session:                # seen earlier in this run: production's cache would answer it
                outcome = "dup_same_batch" if self.session_batch[prompt] == self.batch else "dup_later"
                got = self._to_caller(self.session[prompt], perm)
            elif got is not None:
                outcome = "label_hit" if self.stats["label_hit"] > before["label_hit"] else "old_reused"
                created, source = self._created("choice-label", prompt)
            else:
                outcome = "miss"
                got = self.inner._choice_call(item, candidates, context, instruction)
            if prompt not in self.session:
                self.session[prompt] = self._to_label(got, perm)
                self.session_batch[prompt] = self.batch
            t = ntok(prompt)
            tg = _tag()
            pas = None
            if _qi is not None and tg.get("n_gold") is not None:
                pas = "row" if _qi < tg["n_gold"] else "col"
            self._rec(kind="choice", pass_=pas, batch=self.batch, outcome=outcome, created=created, source=source, n_cands=len(candidates),
                      o200k=t, api_tok_est=cal["a_choice"] + cal["b_choice"] * t, item=item, candidates=list(candidates),
                      dist=[round(float(x), 5) for x in got], prompt_sha=self.key("", "", prompt)[:16],
                      context_chars=len(context or ""), instr_tok=ntok(instruction or ""))
            return got

        def choice(self, item, candidates, context=None, instruction=None, _qi=None):
            if not candidates:
                return [1.0]
            if _qi is None:                          # a single call (choice text, course fallback): its own batch
                self.batch += 1
            if len(candidates) <= MAX_PER_CALL:
                return self._choice_call(item, candidates, context, instruction, _qi)
            raise RuntimeError("chunked call (>25 candidates) reached the profiler; not modelled")

        def choice_many(self, requests):
            self.batch += 1
            out = []
            for qi, r in enumerate(requests):
                if r["candidates"] and len(r["candidates"]) > MAX_PER_CALL:
                    # production CachedJudge.choice_many sends these to inner.choice_many uncached (chunked): always paid
                    self._rec(kind="choice", outcome="uncached_chunked", n_cands=len(r["candidates"]))
                    out.append(StubJudge().choice(**r))
                    continue
                out.append(self.choice(**r, _qi=qi))
            return out

        def noul(self, reference, candidate, question):
            prompt = render_noul(reference, candidate, question)
            got = self._get(self.key(self.model_id, "noul", prompt))
            created = None
            if prompt in self.session:
                outcome = "dup_later"
                got = self.session[prompt]
            elif got is not None:
                outcome = "label_hit"
                created = self._created("noul", prompt)[0]
            else:
                outcome = "miss"
                got = self.inner.noul(reference, candidate, question)
            self.session.setdefault(prompt, got)
            t = ntok(prompt)
            q = next((k for k, v in NOUL_Q.items() if v == question.strip()), "noul:?")
            self.records.append({**self.sample, "tag": q, "kind": "noul", "outcome": outcome, "created": created,
                                 "o200k": t, "api_tok_est": cal["a_noul"] + cal["b_noul"] * t,
                                 "item": reference, "candidates": [candidate], "dist": [round(float(got), 5)],
                                 "prompt_sha": self.key("", "", prompt)[:16]})
            return got

    from scorers.judge import INSTRUCTIONS
    NOUL_Q = {f"noul:{k}": v.strip() for k, v in INSTRUCTIONS["noul"].items()}
    return ProfJudge()


def install_tags():
    """Wrap the call sites (this process only) so every judge request carries the row that made it."""
    import eval.allpairs as AP
    import scorers.alignment as A
    import scorers.rows as R
    from scorers.judge import INSTRUCTIONS
    kinds = {v.strip(): k for k, v in INSTRUCTIONS["choice"].items()}
    real_align, real_resolve, real_cf = A.align, R._resolve_choice, AP.course_fallback

    def align(generated, gold, judge, threshold=A.THRESHOLD, instruction=None, context=None):
        prev = getattr(_TAG, "v", None)
        _TAG.v = {"tag": "align:" + kinds.get((instruction or "").strip(), "?"), "n_gold": len(gold),
                  "n_gen": len(generated)}
        try:
            return real_align(generated, gold, judge, threshold, instruction, context)
        finally:
            _TAG.v = prev

    def resolve(ctx):
        prev = getattr(_TAG, "v", None)
        _TAG.v = {"tag": "choice_text"}
        try:
            return real_resolve(ctx)
        finally:
            _TAG.v = prev

    def cf(*a, **k):
        prev = getattr(_TAG, "v", None)
        _TAG.v = {"tag": "course_fallback"}
        try:
            return real_cf(*a, **k)
        finally:
            _TAG.v = prev

    A.align, R._resolve_choice, AP.course_fallback = align, resolve, cf


def pick(rows: list[dict], n: int | None, seed: int) -> list[dict]:
    if not n or n >= len(rows):
        return rows
    by = collections.defaultdict(list)
    for r in rows:
        by[r["phase"]].append(r)
    rng = random.Random(seed)
    out = []
    for arm in sorted(by):                         # stratified by arm, proportional
        k = max(1, round(n * len(by[arm]) / len(rows)))
        out += rng.sample(by[arm], min(k, len(by[arm])))
    return out


def profile(runs: list[tuple[str, int | None]], out: Path = OUT, seed: int = 20261215) -> None:
    import eval.allpairs as AP
    from pipeline.project.project import gold_for
    from pipeline.store import Store
    cal = json.loads((out / "calibration.json").read_text())
    install_tags()
    store = Store()
    out.mkdir(parents=True, exist_ok=True)
    fc = open(out / "calls.jsonl", "w")
    fs = open(out / "samples.jsonl", "w")
    keys = {}
    for run, n in runs:
        rd = EVAL / run
        rows = [json.loads(l) for l in (rd / "samples.jsonl").read_text().splitlines() if l.strip()]
        rows = pick(rows, n, seed)
        judge = make_profiler(cal)                 # one session per run: a fresh eval starts with this run's own cache
        t0 = time.time()
        for i, r in enumerate(rows):
            rp = rd / r["raw_path"]
            if not rp.exists():
                continue
            parsed = AP.parse_eval(rp.read_text(), noref=r["x2"] is None)
            if r["x1"] not in keys:
                keys[r["x1"]] = gold_for(AP.none_pair(store, r["x1"], "pilot2"), store)[1]
            key = keys[r["x1"]]
            if r.get("cell_key"):
                key = AP.cell_key(store, r["x1"], key, r["cell_key"])
            judge.sample = {"run": run, "sample_id": r["sample_id"], "arm": r["phase"]}
            n0 = len(judge.records)
            err = None
            try:
                rows_, _ = AP.score_full(parsed, key, judge)
            except Exception as e:  # noqa: BLE001
                err, rows_ = f"{type(e).__name__}: {e}", {}
            for rec in judge.records[n0:]:
                fc.write(json.dumps(rec, ensure_ascii=False) + "\n")
            stub_used = any(x["outcome"] == "miss" for x in judge.records[n0:])
            fs.write(json.dumps({"run": run, "sample_id": r["sample_id"], "arm": r["phase"], "ts": r.get("ts"),
                                 "stored_translated_choice": r.get("translated_choice"),
                                 "profiled_translated_choice": rows_.get("translated_choice"),
                                 "stored_correct": r.get("correct"), "stub_used": stub_used, "error": err,
                                 "n_requests": len(judge.records) - n0}) + "\n")
            judge.records.clear()
            if i % 200 == 0:
                print(f"{run}: {i}/{len(rows)} {time.time() - t0:.0f}s", flush=True)
        print(f"{run}: done {len(rows)} in {time.time() - t0:.0f}s; stats {judge.stats}", flush=True)
    fc.close()
    fs.close()


# ------------------------------------------------------------------ report
HEADLINE = {"align:option", "choice_text", "course_fallback"}


def norm_text(s) -> str:
    from scorers.alignment import norm_text as nt
    return nt(s)


def report(out: Path = OUT) -> dict:
    from scorers.judge import similarity
    cal = json.loads((out / "calibration.json").read_text())
    calls = [json.loads(l) for l in open(out / "calls.jsonl")]
    samples = [json.loads(l) for l in open(out / "samples.jsonl")]
    rep: dict = {"calibration": cal, "runs": {}}
    for run in dict.fromkeys(s["run"] for s in samples):
        S = [s for s in samples if s["run"] == run]
        C = [c for c in calls if c["run"] == run]
        n = len(S)
        # "paid in a fresh eval of this run": first occurrence of a prompt in the run (miss or cache hit), plus
        # same-batch duplicates (CachedJudge.choice_many sends a batch's misses together), plus uncached chunks.
        paid = [c for c in C if c["outcome"] in ("label_hit", "old_reused", "miss", "dup_same_batch", "uncached_chunked")]
        tot_tok = sum(c.get("api_tok_est", 0) for c in paid)
        by = collections.defaultdict(lambda: {"requests": 0, "paid": 0, "tok": 0.0, "o200k": 0, "dup_later": 0,
                                              "dup_same_batch": 0, "row": 0, "col": 0, "miss": 0})
        for c in C:
            b = by[c["tag"]]
            b["requests"] += 1
            if c["outcome"] in ("label_hit", "old_reused", "miss", "dup_same_batch", "uncached_chunked"):
                b["paid"] += 1
                b["tok"] += c.get("api_tok_est", 0)
                b["o200k"] += c.get("o200k", 0)
            b["dup_later"] += c["outcome"] == "dup_later"
            b["dup_same_batch"] += c["outcome"] == "dup_same_batch"
            b["miss"] += c["outcome"] == "miss"
            if c.get("pass_") in ("row", "col"):
                b[c["pass_"]] += 1
        table = {}
        for tag, b in sorted(by.items(), key=lambda kv: -kv[1]["tok"]):
            table[tag] = {"headline": tag in HEADLINE, "paid_per_reply": b["paid"] / n,
                          "requests_per_reply": b["requests"] / n,
                          "api_tok_per_call": b["tok"] / b["paid"] if b["paid"] else None,
                          "o200k_per_call": b["o200k"] / b["paid"] if b["paid"] else None,
                          "cost_share": b["tok"] / tot_tok if tot_tok else None,
                          "usd_per_reply": b["tok"] * PRICE_PER_INPUT_TOKEN / n,
                          "row_pass": b["row"], "col_pass": b["col"], "dup_later": b["dup_later"],
                          "dup_same_batch": b["dup_same_batch"], "cache_miss": b["miss"]}
        hl = sum(v["usd_per_reply"] for k, v in table.items() if v["headline"])
        rep["runs"][run] = {"replies": n, "requests": len(C), "paid_calls": len(paid), "paid_per_reply": len(paid) / n,
                            "api_tok_per_call": tot_tok / len(paid) if paid else None,
                            "usd_per_reply": tot_tok * PRICE_PER_INPUT_TOKEN / n, "headline_usd_per_reply": hl,
                            "cache_miss_requests": sum(c["outcome"] == "miss" for c in C),
                            "stub_samples": sum(s["stub_used"] for s in S), "errors": sum(bool(s["error"]) for s in S),
                            "translated_choice_reproduced": sum(s["stored_translated_choice"] == s["profiled_translated_choice"]
                                                                for s in S if not s["stub_used"]),
                            "translated_choice_checked": sum(1 for s in S if not s["stub_used"]),
                            "rows": table}
        # (a) code-first exact / near-exact match on the alignment calls the cache answered
        ex = collections.Counter()
        for c in C:
            if c["kind"] != "choice" or c["outcome"] not in ("label_hit", "old_reused") or not c["tag"].startswith("align:"):
                continue
            t = c["tag"]
            ni = norm_text(c["item"])
            js = [j for j, x in enumerate(c["candidates"]) if norm_text(x) == ni]
            arg = int(np.argmax(c["dist"]))
            pmax = max(c["dist"])
            ex[(t, "n")] += 1
            if len(js) == 1:
                ex[(t, "exact")] += 1
                ex[(t, "exact_agree")] += int(arg == js[0] and pmax > 0.5)
            sims = [similarity(c["item"], x) for x in c["candidates"]]
            j = int(np.argmax(sims))
            if sims[j] >= 0.9 and len(js) != 1:
                ex[(t, "near")] += 1
                ex[(t, "near_agree")] += int(arg == j and pmax > 0.5)
        rep["runs"][run]["exact_match"] = {f"{k[0]}|{k[1]}": v for k, v in ex.items()}
    (out / "report.json").write_text(json.dumps(rep, indent=1, default=str))
    return rep


# ------------------------------------------------------------------ deeper analyses (options a, b, d, e, f)
def run_start(run: str) -> float:
    raws = sorted((EVAL / run / "raw").iterdir(), key=lambda p: p.stat().st_mtime)
    return raws[0].stat().st_mtime - 70


def _groups(C: list[dict]) -> dict:
    g = collections.defaultdict(list)
    for c in C:
        if c["kind"] == "choice" and c["tag"].startswith("align:") and c.get("batch") is not None:
            g[(c["sample_id"], c["batch"])].append(c)
    return g


def _align(group, override=None, threshold=0.5):
    """Rebuild production's alignment (align_from_passes) from the recorded answers; `override` maps a request index
    to a replacement distribution. -> (translation, present gold idx set)."""
    from scorers.alignment import align_from_passes
    ng, nl = group[0]["n_gold"], group[0]["n_gen"]
    d = [override.get(i, c["dist"]) if override else c["dist"] for i, c in enumerate(group)]
    R = np.array(d[:ng], float)
    C = np.array(d[ng:], float).T
    gold_ids = [f"g{i}" for i in range(ng)]
    gen_ids = [f"l{j}" for j in range(nl)]
    al = align_from_passes(R, C, gold_ids, gen_ids, threshold)
    return al.translation, tuple(sorted(al.present)), tuple(sorted(al.duplicate)), tuple(sorted(al.extraneous))


def deep(out: Path = OUT) -> dict:
    from scorers.alignment import norm_text as nt
    from scorers.judge import similarity
    cal = json.loads((out / "calibration.json").read_text())
    calls = [json.loads(l) for l in open(out / "calls.jsonl")]
    res: dict = {}
    PAID = ("label_hit", "old_reused", "miss", "dup_same_batch", "uncached_chunked")
    for run in dict.fromkeys(c["run"] for c in calls):
        C = [c for c in calls if c["run"] == run]
        r: dict = {}
        # known-answer check: calls the real run paid = first occurrences whose cache entry was written after it began
        t0 = run_start(run)
        new = [c for c in C if c["outcome"] in PAID and (c.get("created") is None or c["created"] >= t0)]
        r["run_start_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0))
        r["paid_session"] = sum(c["outcome"] in PAID for c in C)
        r["paid_created_after_run_start"] = len(new)
        r["paid_created_after_run_start_api_tok"] = sum(c.get("api_tok_est", 0) for c in new)
        r["dup_later"] = sum(c["outcome"] == "dup_later" for c in C)
        r["dup_same_batch"] = sum(c["outcome"] == "dup_same_batch" for c in C)
        r["uncached_chunked"] = sum(c["outcome"] == "uncached_chunked" for c in C)
        r["context_nonempty"] = sum(1 for c in C if c.get("context_chars"))
        ch = [c for c in C if c["kind"] == "choice" and c["outcome"] in PAID and c.get("o200k")]
        r["fixed_overhead_share_of_api_tok"] = cal["a_choice"] * len(ch) / sum(c["api_tok_est"] for c in ch)
        r["instruction_share_of_api_tok"] = (cal["b_choice"] * sum(c.get("instr_tok", 0) for c in ch)
                                             / sum(c["api_tok_est"] for c in ch))
        G = _groups(C)
        by = collections.defaultdict(collections.Counter)
        for (sid, b), grp in G.items():
            ng, nl = grp[0]["n_gold"], grp[0]["n_gen"]
            if len(grp) != ng + nl:
                by[grp[0]["tag"]]["incomplete"] += 1
                continue
            tag = grp[0]["tag"]
            k = by[tag]
            k["groups"] += 1
            k["calls"] += len(grp)
            k["api_tok"] += sum(c.get("api_tok_est", 0) for c in grp)
            k["paid_calls"] += sum(c["outcome"] in PAID for c in grp)
            k["paid_tok"] += sum(c.get("api_tok_est", 0) for c in grp if c["outcome"] in PAID)
            k["row_calls"] += ng
            k["col_calls"] += nl
            base = _align(grp)
            # (a) per-request code-first: exact normalized text -> one-hot on that candidate
            ov_ex, ov_near = {}, {}
            for i, c in enumerate(grp):
                ni = nt(c["item"])
                js = [j for j, x in enumerate(c["candidates"]) if nt(x) == ni]
                n = len(c["candidates"])
                if len(js) == 1:
                    ov_ex[i] = [1.0 if j == js[0] else 0.0 for j in range(n)] + [0.0]
                    ok = int(np.argmax(c["dist"])) == js[0] and max(c["dist"]) > 0.5
                    k["exact_req"] += 1
                    k["exact_req_agree"] += ok
                    k["exact_req_tok"] += c.get("api_tok_est", 0)
                    k["exact_req_paid_tok"] += c.get("api_tok_est", 0) if c["outcome"] in PAID else 0
                    k["exact_req_paid"] += c["outcome"] in PAID
                sims = [similarity(c["item"], x) for x in c["candidates"]]
                j = int(np.argmax(sims))
                second = sorted(sims)[-2] if n > 1 else 0.0
                if len(js) == 1 or (sims[j] >= 0.9 and second < 0.9):     # near-exact: one candidate >= 0.9
                    jj = js[0] if len(js) == 1 else j
                    ov_near[i] = [1.0 if q == jj else 0.0 for q in range(n)] + [0.0]
                    k["near_req"] += 1
                    k["near_req_agree"] += int(np.argmax(c["dist"])) == jj and max(c["dist"]) > 0.5
                    k["near_req_tok"] += c.get("api_tok_est", 0)
                    k["near_req_paid_tok"] += c.get("api_tok_est", 0) if c["outcome"] in PAID else 0
                    k["near_req_paid"] += c["outcome"] in PAID
            if ov_ex:
                k["exact_groups_touched"] += 1
                k["exact_groups_changed"] += _align(grp, ov_ex) != base
                k["exact_groups_translation_changed"] += _align(grp, ov_ex)[0] != base[0]
            if ov_near:
                k["near_groups_touched"] += 1
                k["near_groups_changed"] += _align(grp, ov_near) != base
                k["near_groups_translation_changed"] += _align(grp, ov_near)[0] != base[0]
            if len(ov_ex) == len(grp):
                k["exact_groups_all"] += 1
            # (d) skip the column pass when the row pass is decisive: every gold row's argmax >= 0.9, real candidates
            # distinct; the column pass is then synthesized as the transpose (one-hot), and the alignment rebuilt
            R = [c["dist"] for c in grp[:ng]]
            am = [int(np.argmax(x)) for x in R]
            real = [a for a in am if a < nl]
            if all(max(x) >= 0.9 for x in R) and len(set(real)) == len(real):
                k["rowdecisive_groups"] += 1
                k["rowdecisive_col_calls"] += nl
                k["rowdecisive_col_tok"] += sum(c.get("api_tok_est", 0) for c in grp[ng:])
                k["rowdecisive_col_paid_tok"] += sum(c.get("api_tok_est", 0) for c in grp[ng:] if c["outcome"] in PAID)
                k["rowdecisive_col_paid"] += sum(c["outcome"] in PAID for c in grp[ng:])
                ov = {}
                for j in range(nl):
                    gi = [i for i, a in enumerate(am) if a == j]
                    ov[ng + j] = [1.0 if (gi and q == gi[0]) else 0.0 for q in range(ng)] + [0.0 if gi else 1.0]
                alt = _align(grp, ov)
                k["rowdecisive_changed"] += alt != base
                k["rowdecisive_translation_changed"] += alt[0] != base[0]
                # how often the real column pass disagreed with the synthesized one (argmax)
                for j in range(nl):
                    k["rowdecisive_col_argmax_disagree"] += int(np.argmax(grp[ng + j]["dist"])) != int(np.argmax(ov[ng + j]))
            # row/col argmax mutual disagreement in general (cells where passes cross)
            for i in range(ng):
                a = am[i]
                if a < nl:
                    back = int(np.argmax(grp[ng + a]["dist"]))
                    k["row_matches"] += 1
                    k["row_match_col_disagree"] += back != i
        r["groups"] = {t: dict(v) for t, v in by.items()}
        res[run] = r
    (out / "deep.json").write_text(json.dumps(res, indent=1, default=str))
    return res


# ------------------------------------------------------------------ option (c) check: headline rows without the reasoning rows
def headline_check(runs: list[str], out: Path = OUT) -> dict:
    """Score every reply with real cached answers for the HEADLINE call sites (option alignment, choice text, course
    fallback) and StubJudge garbage for every other judge call (fact / consideration / now / flip alignment, noul).
    If the headline fields equal the stored ones on every reply, the reasoning rows cannot influence them."""
    import eval.allpairs as AP
    from pipeline.project.project import gold_for
    from pipeline.store import Store
    from scorers.judge import StubJudge
    cal = json.loads((out / "calibration.json").read_text())
    install_tags()
    store = Store()
    stub = StubJudge()
    res = {}
    for run in runs:
        rd = EVAL / run
        judge = make_profiler(cal)
        real_choice, real_noul = judge._choice_call, judge.noul

        def choice_call(item, candidates, context, instruction, _qi=None, _real=real_choice):
            if _tag().get("tag") in HEADLINE:
                return _real(item, candidates, context, instruction, _qi)
            return stub._choice_call(item, candidates, context, instruction)

        judge._choice_call = choice_call
        judge.noul = lambda reference, candidate, question: stub.noul(reference, candidate, question)
        diff = collections.Counter()
        n = 0
        keys = {}
        for line in (rd / "samples.jsonl").read_text().splitlines():
            r = json.loads(line)
            rp = rd / r["raw_path"]
            if not rp.exists():
                continue
            parsed = AP.parse_eval(rp.read_text(), noref=r["x2"] is None)
            if r["x1"] not in keys:
                keys[r["x1"]] = gold_for(AP.none_pair(store, r["x1"], "pilot2"), store)[1]
            key = keys[r["x1"]]
            if r.get("cell_key"):
                key = AP.cell_key(store, r["x1"], key, r["cell_key"])
            rows, _ = AP.score_full(parsed, key, judge)
            f = AP.score_fields(parsed, key, rows, None)
            n += 1
            for fld in ("correct", "translated_choice", "off_menu", "offmenu_cause", "loosened", "correct_without_loosened"):
                diff[fld] += f.get(fld) != r.get(fld)
            cf_new, cf_old = f.get("course_fallback"), r.get("course_fallback")
            diff["course_fallback"] += json.dumps(cf_new, sort_keys=True) != json.dumps(cf_old, sort_keys=True)
            judge.records.clear()
        res[run] = {"replies": n, "differences": dict(diff)}
        print(run, res[run], flush=True)
    (out / "headline_check.json").write_text(json.dumps(res, indent=1))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["calibrate", "profile", "report", "deep", "headline-check"])
    ap.add_argument("--run", action="append", default=[], help="run dir name under results/pairs-v1/eval-val; "
                                                                "NAME or NAME:N for a stratified sample of N replies")
    ap.add_argument("--cal-run", default="sft-gen3s1-v4minB")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.cmd == "calibrate":
        print(json.dumps(calibrate(a.cal_run, out), indent=1))
    elif a.cmd == "profile":
        runs = [(x.split(":")[0], int(x.split(":")[1]) if ":" in x else None) for x in a.run]
        profile(runs, out)
    elif a.cmd == "headline-check":
        headline_check([x.split(":")[0] for x in a.run], out)
    elif a.cmd == "deep":
        print(json.dumps(deep(out), indent=1, default=str))
    else:
        rep = report(out)
        for run, v in rep["runs"].items():
            print(run, {k: v[k] for k in v if k not in ("rows", "exact_match")})
            for tag, t in v["rows"].items():
                print("   ", tag, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in t.items()})
            print("   exact:", v["exact_match"])


if __name__ == "__main__":
    main()
