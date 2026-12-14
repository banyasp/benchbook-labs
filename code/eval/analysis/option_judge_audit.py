"""Option-judge audit (2026-12-14, Peter: "read all of them and figure out what went wrong. do we need to fix the
option judge?"). Read-only on every run directory; writes only under --out.

Finding this script was built around: `scorers.judge.CachedJudge` keys its cache on the RENDERED prompt, but stores
the result in the CALLER's candidate order. `render_choice` shuffles the candidates with a seed taken from the caller's
order, so two callers that list the same candidate texts in different orders can render the very same prompt (for two
candidates: half the time). The second caller then reads the first caller's distribution in the wrong order. For
options this hits the R pass (item = a key option, candidates = the reply's options in the reply's order): the R pass
comes back crossed, S = sqrt(R*C) collapses and the verdict is scored off-menu.

LabelOrderJudge (below) is the fix prototype: it caches the distribution in LABEL (shown) order, which is a function
of the prompt alone, and maps it back through the caller's own permutation. It reuses an entry of the old cache only
when no other order of the same candidates renders the same prompt (then the old entry must be in this caller's
order); otherwise it asks Jev again. Fresh calls go through scorers.judge.JevJudge (OpenRouter Decisions API,
typesafe/jev-1.14), logged by bench.costs like every judge call.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.option_judge_audit realign \
        --runs sft-gen3-v4minB sft-gen3first1ep-v4minB sft-gen3first2ep-v4minB base-v4B --gen2dist
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.option_judge_audit views      # compact views of off-menu
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sqlite3
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVAL = ROOT / "results/pairs-v1/eval-val"
OUT = EVAL / "option-judge-audit"
OLD_CACHE = ROOT / "results/judge_cache.sqlite"

sys.path.insert(0, str(ROOT / "code"))

from scorers import alignment as A                       # noqa: E402
from scorers.judge import CachedJudge, Judge, JevJudge, instruction, render_choice   # noqa: E402


# ------------------------------------------------------------------ the fixed cache
def n_orders_rendering(item, candidates, context, instr, prompt, max_n=6) -> int:
    """How many orders of `candidates` render exactly `prompt` (>= 1: the caller's own). None above max_n."""
    if len(candidates) > max_n:
        return None
    seen, n = set(), 0
    for order in itertools.permutations(candidates):
        if order in seen:
            continue
        seen.add(order)
        if render_choice(item, list(order), context, instr)[0] == prompt:
            n += 1
    return n


class LabelOrderJudge(Judge):
    """Cache keyed by the rendered prompt AND stored in label order (so any caller can read it)."""

    def __init__(self, path: Path, allow_fresh: bool = True):
        self.inner = JevJudge()
        self.model_id = self.inner.model_id
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, prompt TEXT, label_dist TEXT, "
                        "source TEXT, old_caller_order TEXT, created REAL)")
        self.db.commit()
        self.old = sqlite3.connect(f"file:{OLD_CACHE}?mode=ro", uri=True, check_same_thread=False)
        self.lock = threading.Lock()
        self.allow_fresh = allow_fresh
        self.stats = {"hit": 0, "old_unambiguous": 0, "fresh": 0, "fresh_old_disagree": 0, "fresh_old_agree": 0,
                      "fresh_no_old": 0}

    def _key(self, prompt):
        return hashlib.sha256(json.dumps([self.model_id, "choice-label-order", prompt]).encode()).hexdigest()

    def _choice_call(self, item, candidates, context, instr):
        prompt, perm, labels = render_choice(item, candidates, context, instr)
        k = self._key(prompt)
        with self.lock:
            row = self.db.execute("SELECT label_dist FROM cache WHERE key=?", (k,)).fetchone()
        if row:
            self.stats["hit"] += 1
            return self._to_caller(json.loads(row[0]), perm, len(candidates))
        ok = CachedJudge.key(self.model_id, "choice", prompt)
        with self.lock:
            old = self.old.execute("SELECT result FROM cache WHERE key=?", (ok,)).fetchone()
        old = json.loads(old[0]) if old else None
        n = n_orders_rendering(item, candidates, context, instr, prompt)
        if old is not None and n == 1:
            src, caller = "old_unambiguous", old
        else:
            if not self.allow_fresh:
                raise RuntimeError("fresh judge call needed")
            caller = self.inner._choice_call(item, candidates, context, instr)
            src = "fresh"
            if old is None:
                self.stats["fresh_no_old"] += 1
            else:
                same = max(range(len(old)), key=lambda i: old[i]) == max(range(len(caller)), key=lambda i: caller[i])
                self.stats["fresh_old_agree" if same else "fresh_old_disagree"] += 1
        self.stats[src] += 1
        label = [caller[perm[kk]] for kk in range(len(candidates))] + [caller[-1]]
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?,?,?,?)",
                            (k, prompt, json.dumps(label), src, json.dumps(old), time.time()))
            self.db.commit()
        return caller

    @staticmethod
    def _to_caller(label, perm, n):
        out = [0.0] * (n + 1)
        for kk, i in enumerate(perm):
            out[i] = label[kk]
        out[-1] = label[-1]
        return out

    def choice_many(self, requests):
        with ThreadPoolExecutor(8) as ex:
            return list(ex.map(lambda r: self.choice(**r), requests))

    def noul(self, reference, candidate, question):
        raise NotImplementedError("options only")


class OldCacheJudge(Judge):
    """Replays the old cache exactly as CachedJudge reads it (caller order, no re-mapping). No API calls."""
    model_id = "openrouter-decisions/typesafe/jev-1.14|typesafe/jev-1.14"

    def __init__(self):
        self.old = sqlite3.connect(f"file:{OLD_CACHE}?mode=ro", uri=True, check_same_thread=False)
        self.lock = threading.Lock()

    def _choice_call(self, item, candidates, context, instr):
        prompt = render_choice(item, candidates, context, instr)[0]
        with self.lock:
            r = self.old.execute("SELECT result FROM cache WHERE key=?",
                                 (CachedJudge.key(self.model_id, "choice", prompt),)).fetchone()
        if not r:
            raise KeyError("not in old cache")
        return json.loads(r[0])


# ------------------------------------------------------------------ keys and replies
_STORE = None
_KEYS: dict = {}
_KLOCK = threading.Lock()


def store():
    global _STORE
    if _STORE is None:
        from pipeline.store import Store
        _STORE = Store()
    return _STORE


def key_for(r):
    from eval.allpairs import cell_key, none_pair
    from pipeline.project.project import gold_for
    x1 = r["x1"]
    with _KLOCK:
        if x1 not in _KEYS:
            _KEYS[x1] = gold_for(none_pair(store(), x1, "pilot2"), store())[1]
        key = _KEYS[x1]
    if r.get("cell_key"):
        key = cell_key(store(), x1, key, r["cell_key"])
    return key


def context_for(run_dir: Path, r, judge):
    from bench.schema import parse_reply
    from scorers.rows import ScoringContext
    parsed = parse_reply((run_dir / r["raw_path"]).read_text(), noref=r["x2"] is None)
    return parsed, ScoringContext(parsed, key_for(r), [], judge=judge, threshold=0.5, option_threshold=0.5)


def per_option_exact(gen: dict, gold: dict):
    """Per-option exact text: {gen id: gold id} for every reply option whose text equals exactly one key option's."""
    by = {}
    for g, t in gold.items():
        by.setdefault(A.norm_text(t), []).append(g)
    return {k: by[A.norm_text(t)][0] for k, t in gen.items() if len(by.get(A.norm_text(t), [])) == 1}


def realign_one(run_dir: Path, r: dict, judge: LabelOrderJudge) -> dict:
    from scorers.rows import _resolve_choice
    out = {k: r.get(k) for k in ("sample_id", "phase", "x1", "x2", "idx", "parsed_choice", "translated_choice",
                                 "gold_choice", "correct", "off_menu", "model_relation", "cell_key")}
    out["run"] = run_dir.name
    if r.get("raw_path") is None or not (run_dir / r["raw_path"]).exists():
        out["skip"] = "no raw"
        return out
    try:
        parsed, ctx = context_for(run_dir, r, judge)
        if parsed.steps.get("verdict", {}) is None or r.get("parsed_choice") is None:
            out["skip"] = "no choice"
            return out
        al = ctx.option_al
        g, how = _resolve_choice(ctx)
        out.update({"fix_method": al.method, "fix_translation": al.translation, "fix_translated_choice": g,
                    "fix_how": how, "fix_correct": float(ctx.key.correct(g)),
                    "fix_R": al.R, "fix_C": al.C, "fix_S": al.S,
                    "gen_options": ctx.agent_options, "gold_options": ctx.gold_options,
                    "per_option_exact": per_option_exact(ctx.agent_options, ctx.gold_options),
                    "acceptable": list(getattr(ctx.key, "acceptable", []) or [])})
    except Exception as e:                                                     # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"
    return out


def cmd_realign(a):
    judge = LabelOrderJudge(OUT / "label_order_cache.sqlite", allow_fresh=not a.no_fresh)
    runs = []
    for name in a.runs:
        runs.append(name)
        if a.gen2dist:
            runs.append(name + "-gen2dist")
    dest = OUT / "realigned.jsonl"
    done = set()
    if dest.exists():
        done = {(json.loads(l)["run"], json.loads(l)["sample_id"]) for l in dest.open()}
    t0 = time.time()
    with dest.open("a") as f, ThreadPoolExecutor(a.workers) as ex:
        for name in runs:
            rd = EVAL / name
            rows = [json.loads(l) for l in (rd / "samples.jsonl").open() if l.strip()]
            todo = [r for r in rows if (name, r["sample_id"]) not in done and r.get("parsed_choice") is not None
                    and (not a.off_menu_only or r["off_menu"])]
            for n, res in enumerate(ex.map(lambda r: realign_one(rd, r, judge), todo)):
                f.write(json.dumps(res, ensure_ascii=False) + "\n")
                if n % 200 == 0:
                    f.flush()
                    print(f"{name} {n}/{len(todo)} {time.time() - t0:.0f}s {judge.stats}", file=sys.stderr, flush=True)
    print(json.dumps(judge.stats))
    (OUT / f"judge-stats-{time.strftime('%Y%m%dT%H%M%S')}.json").write_text(json.dumps(judge.stats))


def _short(s, n=170):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[:n] + "..."


def cmd_views(a):
    """Compact text view of every off-menu reply (as scored) of the given runs, merged with the realigned result."""
    from bench.schema import parse_reply
    fix = {}
    p = OUT / "realigned.jsonl"
    if p.exists():
        for l in p.open():
            x = json.loads(l)
            fix[(x["run"], x["sample_id"])] = x
    L = []
    for name in a.runs:
        rd = EVAL / name
        rows = [json.loads(l) for l in (rd / "samples.jsonl").open() if l.strip()]
        sel = [r for r in rows if r["off_menu"] and (not a.phase or r["phase"] in a.phase)]
        for n, r in enumerate(sel):
            parsed = parse_reply((rd / r["raw_path"]).read_text(), noref=r["x2"] is None)
            v = parsed.steps.get("verdict") or {}
            fm = parsed.steps.get("fact_mapping") or {}
            det = json.loads((rd / r["details_path"]).read_text())
            oa = det.get("option_alignment") or {}
            key = key_for(r)
            fx = fix.get((name, r["sample_id"]), {})
            L.append(f"=== [{name} #{n}] {r['sample_id']}")
            L.append(f"raw: {rd / r['raw_path']}")
            L.append(f"KEY (gold {key.choice}):")
            for g, o in key.options.items():
                L.append(f"   {g}{'*' if g == key.choice else ' '} {_short(o.do)}")
            if r["x2"]:
                try:
                    c2 = store().scenario(r["x2"]).case
                    L.append(f"SERVED {r['x2']} verdict {c2.verdict.choice}:")
                    for oid, o in c2.options.items():
                        L.append(f"   {oid} {_short(o.do, 120)}")
                except Exception as e:                                      # noqa: BLE001
                    L.append(f"SERVED: ? {e}")
            L.append("REPLY options:")
            gen_ids = oa.get("gen_ids") or []
            opts = (parsed.steps.get("fact_enumeration") or {}).get("options")
            if isinstance(opts, dict):
                items = [(k, vv.get("do") if isinstance(vv, dict) else vv) for k, vv in opts.items()]
            else:
                items = [((o.get("id"), o.get("do") or o.get("text")) if isinstance(o, dict) else (None, o))
                         for o in (opts or [])]
            for k, t in items:
                L.append(f"   {k} {_short(t)}")
            L.append(f"choice={v.get('choice')!r} relation={v.get('relation')!r} via={v.get('via')!r}")
            L.append(f"course: {_short(v.get('course'), 300)}")
            if fm.get("options"):
                L.append(f"reply options map: {fm.get('options')}")
            R, C = oa.get("R") or [], oa.get("C") or []
            L.append(f"old: method={oa.get('method')} gold_ids={oa.get('gold_ids')} gen_ids={gen_ids}")
            L.append("    R(gold->gen+none) " + "; ".join(",".join(f"{x:.2f}" for x in row) for row in R))
            L.append("    C(gold+none x gen) " + "; ".join(",".join(f"{x:.2f}" for x in row) for row in C))
            L.append(f"    notes={det.get('notes', {}).get('choice')} choice_text={det.get('notes', {}).get('choice_text_alignment')}")
            if fx:
                L.append(f"FIX: tr={fx.get('fix_translated_choice')} correct={fx.get('fix_correct')} "
                         f"map={fx.get('fix_translation')} how={fx.get('fix_how')} per_opt_exact={fx.get('per_option_exact')}")
                if fx.get("fix_R"):
                    L.append("    fixR " + "; ".join(",".join(f"{x:.2f}" for x in row) for row in fx["fix_R"]))
                    L.append("    fixC " + "; ".join(",".join(f"{x:.2f}" for x in row) for row in fx["fix_C"]))
            L.append("")
    Path(a.out).write_text("\n".join(L))
    print(a.out, len(L))


# ------------------------------------------------------------------ classification + fix evaluation
SFT_RUNS = ["sft-gen3-v4minB", "sft-gen3first1ep-v4minB", "sft-gen3first2ep-v4minB"]
MODEL_NAME = {"sft-gen3-v4minB": "gen3 (final, 2 ep)", "sft-gen3first1ep-v4minB": "gen3-first 1 ep",
              "sft-gen3first2ep-v4minB": "gen3-first 2 ep", "base-v4B": "base Granite"}
NG_PHASES = ("random", "hardneg")       # not_governed cells: headline metric = agreement with base no-case ref


def _am(row):
    return max(range(len(row)), key=lambda i: row[i]) if row else None


def _local(x):
    s = str(x or "")
    return s.split("-", 1)[1] if s.startswith("LIVE-") else (s or None)


def raw_options(text: str) -> dict:
    """Tolerant option extraction from the first YAML document (fix variant E): `LIVE-Ox: "text" (comment)` lines,
    quotes optional, trailing commentary dropped."""
    import re
    first = text.split("\n---", 1)[0]
    m = re.search(r"\noptions:\s*\n((?:[ \t]+.*\n?)+)", first)
    out = {}
    if not m:
        return out
    for line in m.group(1).splitlines():
        mm = re.match(r"\s*-?\s*\{?\s*(?:id:\s*)?(LIVE-O\d+)\s*[:,]\s*(?:do:\s*)?(.*)$", line)
        if not mm:
            continue
        t = mm.group(2).strip()
        q = re.match(r'"([^"]*)"', t) or re.match(r"'([^']*)'", t)
        out[mm.group(1)] = (q.group(1) if q else t.rstrip("}").strip())
    return out


def cmd_classify(a):
    from collections import Counter, defaultdict
    from .option_judge_audit_labels import L
    fix = {}
    for l in (OUT / "realigned.jsonl").open():
        x = json.loads(l)
        fix[(x["run"], x["sample_id"])] = x
    refs = {}
    rp = ROOT / "results/nocase-ref/granite-4.2-8b/refs.jsonl"
    if rp.exists():
        for l in rp.open():
            x = json.loads(l)
            refs[x["x1"]] = x.get("ref")
    runs = []
    for base in SFT_RUNS + ["base-v4B"]:
        runs += [base, base + "-gen2dist"]
    per_sample, all_rows = [], []
    for name in runs:
        rd = EVAL / name
        rows = [json.loads(l) for l in (rd / "samples.jsonl").open() if l.strip()]
        om = [r for r in rows if r["off_menu"]]
        om_idx = {r["sample_id"]: i for i, r in enumerate(om)}
        for r in rows:
            fx = fix.get((name, r["sample_id"]), {})
            det = json.loads((rd / r["details_path"]).read_text()) if r.get("details_path") else {}
            oa = det.get("option_alignment") or {}
            fix_tr = _local(fx.get("fix_translated_choice")) if fx else _local(r.get("translated_choice"))
            gold = _local(r["gold_choice"])
            acceptable = [_local(g) for g in (fx.get("acceptable") or [])]
            ok = (lambda c: None if c is None else float(c == gold or c in acceptable))
            rec = {"run": name, "model": MODEL_NAME[name.replace("-gen2dist", "")], "sample_id": r["sample_id"],
                   "phase": r["phase"], "x1": r["x1"], "x2": r["x2"], "idx": r["idx"], "gold": gold,
                   "ref": refs.get(r["x1"]), "parsed_choice": r.get("parsed_choice"),
                   "scored_choice": _local(r.get("translated_choice")), "scored_correct": r.get("correct"),
                   "off_menu": r["off_menu"], "relation": r.get("model_relation"),
                   "fix_choice": fix_tr, "fix_correct": (fx.get("fix_correct") if fx and "fix_correct" in fx
                                                         else r.get("correct")),
                   "old_method": oa.get("method")}
            if r["off_menu"]:
                i = om_idx[r["sample_id"]]
                oldR = [_am(row) for row in (oa.get("R") or [])]
                fR = [_am(row) for row in (fx.get("fix_R") or [])]
                collided = bool(fx) and oldR != fR
                auto = None
                if collided and fx.get("fix_translated_choice"):
                    auto = ("cache_collision", _local(fx["fix_translated_choice"]), "clear", "auto: fixed judge")
                elif not (fx.get("gen_options") or {}):
                    auto = ("options_unparsed", None, None, "auto: no options parsed (unlabelled)")
                lab = L.get(name, {}).get(i) or auto or ("UNLABELLED", None, None, "")
                cat, hc, conf, note = lab
                rec.update({"om_index": i, "r_pass_collided": collided, "category": cat, "hand_choice": hc,
                            "hand_conf": conf, "note": note, "hand_labelled": i in L.get(name, {}) or (auto is not None and auto[0] == "cache_collision"),
                            "raw_path": str(rd / r["raw_path"]), "details_path": str(rd / r["details_path"])})
                rec["hand_correct_clear"] = ok(hc) if conf == "clear" else (0.0 if hc is None and conf == "clear" else None)
                rec["hand_correct_lenient"] = ok(hc) if hc is not None else (0.0 if conf else None)
                per_sample.append(rec)
            all_rows.append(rec)
    (OUT / "classifications.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in per_sample))
    (OUT / "all-samples-corrected.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in all_rows))
    unl = [x for x in per_sample if x["category"] == "UNLABELLED" and not x["run"].startswith("base")]
    print("SFT off-menu unlabelled:", len(unl))
    print(Counter((x["run"], x["category"]) for x in per_sample))


def cmd_variants(a):
    """Fix variants on every off-menu reply (after the cache fix), compared with the hand labels:
      A  label-order cache (realign)             B  per-option exact text for the chosen option
      E  tolerant options parse (raw_options) + realign with the fixed judge
      C  one-pass fallback: chosen option's C-pass argmax (gen -> key) if > 0.5
      D  course fallback: one Jev Choice call, verdict course vs key options, argmax if > 0.5
    plus D on a sample of matched replies (false-match risk). Fresh judge calls go through LabelOrderJudge."""
    import random as _r
    from collections import Counter
    from bench.schema import parse_reply
    judge = LabelOrderJudge(OUT / "label_order_cache.sqlite")
    cls = {(x["run"], x["sample_id"]): x for x in map(json.loads, (OUT / "classifications.jsonl").open())}
    fix = {(x["run"], x["sample_id"]): x for x in map(json.loads, (OUT / "realigned.jsonl").open())}
    out = []

    def course_choice(parsed, key):
        v = parsed.steps.get("verdict") or {}
        c = str(v.get("course") or "").strip()
        if not c:
            return None, None
        gids = list(key.options)
        dist = judge.choice(c, [key.options[g].do for g in gids], None, instruction("option"))
        b = max(range(len(gids)), key=lambda i: dist[i])
        return (_local(gids[b]) if dist[b] > 0.5 else None), round(float(dist[b]), 4)

    def one(item):
        (run, sid), c = item
        rd = EVAL / run
        r = next(x for x in ROWS[run] if x["sample_id"] == sid)
        fx = fix.get((run, sid), {})
        parsed = parse_reply((rd / r["raw_path"]).read_text(), noref=r["x2"] is None)
        key = key_for(r)
        ch = str((parsed.steps.get("verdict") or {}).get("choice") or r.get("parsed_choice") or "")
        res = {"run": run, "sample_id": sid, "phase": r["phase"], "category": c["category"],
               "hand_choice": c["hand_choice"], "hand_conf": c["hand_conf"], "gold": c["gold"],
               "A": _local(fx.get("fix_translated_choice"))}
        res["B"] = _local((fx.get("per_option_exact") or {}).get(ch))
        res["E"] = None
        if not (fx.get("gen_options") or {}):
            ro = raw_options((rd / r["raw_path"]).read_text())
            res["E_n_options"] = len(ro)
            if ro and ch in ro:
                gold = {k: v.do for k, v in key.options.items()}
                al = A.exact_text_alignment(ro, gold) or A.align(ro, gold, judge, 0.5, instruction("option"))
                res["E"] = _local(al.translation.get(ch))
        res["C"] = None
        if fx.get("fix_C") and fx.get("gen_options") and ch in fx["gen_options"]:
            j = list(fx["gen_options"]).index(ch)
            col = [row[j] for row in fx["fix_C"][:-1]]
            b = max(range(len(col)), key=lambda i: col[i])
            if col[b] > 0.5:
                res["C"] = _local(list(key.options)[b])
        res["D"], res["D_p"] = course_choice(parsed, key)
        return res

    global ROWS
    ROWS = {}
    for run in {k[0] for k in cls}:
        ROWS[run] = [json.loads(l) for l in (EVAL / run / "samples.jsonl").open() if l.strip()]
    todo = [(k, c) for k, c in cls.items() if c.get("parsed_choice") is not None]
    with ThreadPoolExecutor(a.workers) as ex:
        out = list(ex.map(one, todo))
    (OUT / "variants-offmenu.jsonl").write_text("".join(json.dumps(x) + "\n" for x in out))
    # D on matched replies: false-match risk
    rng = _r.Random(20261214)
    matched = []
    for run, rows in ROWS.items():
        for r in rows:
            fx = fix.get((run, r["sample_id"]))
            if fx and fx.get("fix_translated_choice") and not r["off_menu"]:
                matched.append((run, r))
    sample = rng.sample(matched, min(a.n_matched, len(matched)))

    def one_matched(item):
        run, r = item
        rd = EVAL / run
        parsed = parse_reply((rd / r["raw_path"]).read_text(), noref=r["x2"] is None)
        d, p = course_choice(parsed, key_for(r))
        return {"run": run, "sample_id": r["sample_id"], "phase": r["phase"],
                "matched": _local(fix[(run, r["sample_id"])]["fix_translated_choice"]), "D": d, "D_p": p}

    with ThreadPoolExecutor(a.workers) as ex:
        mres = list(ex.map(one_matched, sample))
    (OUT / "variants-matched-course.jsonl").write_text("".join(json.dumps(x) + "\n" for x in mres))
    print(json.dumps(judge.stats))
    (OUT / f"judge-stats-variants-{time.strftime('%Y%m%dT%H%M%S')}.json").write_text(json.dumps(judge.stats))
    print(Counter((m["D"] == m["matched"]) if m["D"] else "abstain" for m in mres))


ROWS: dict = {}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("classify")
    sp.add_parser("tables")
    v = sp.add_parser("variants")
    v.add_argument("--workers", type=int, default=8)
    v.add_argument("--n-matched", type=int, default=600)
    w = sp.add_parser("views")
    w.add_argument("--runs", nargs="+", required=True)
    w.add_argument("--phase", nargs="*")
    w.add_argument("--out", required=True)
    r = sp.add_parser("realign")
    r.add_argument("--runs", nargs="+", required=True)
    r.add_argument("--gen2dist", action="store_true")
    r.add_argument("--off-menu-only", action="store_true")
    r.add_argument("--no-fresh", action="store_true")
    r.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    {"realign": cmd_realign, "views": cmd_views, "classify": cmd_classify, "variants": cmd_variants, "tables": lambda a: cmd_tables(a)}[a.cmd](a)



# ------------------------------------------------------------------ tables (run after classify + variants)
def tables(out_path=None):
    """Per run x arm accuracy: as scored / cache fix (A) / auto pipeline A+B+E+D / hand (clear) / hand (clear+lean).
    Off-menu replies take their hand label; all other replies keep the fixed judge's choice. No choice = wrong."""
    from collections import Counter, defaultdict
    rows = [json.loads(l) for l in (OUT / "all-samples-corrected.jsonl").open()]
    var = {(x["run"], x["sample_id"]): x for x in map(json.loads, (OUT / "variants-offmenu.jsonl").open())}
    acc = defaultdict(lambda: defaultdict(list))
    for x in rows:
        gold_ok = lambda c: 0.0 if c is None else float(c == x["gold"])   # noqa: E731
        k = (x["run"].replace("-gen2dist", ""), x["phase"])
        s = 0.0 if x["scored_correct"] is None else float(x["scored_correct"])
        f = 0.0 if x["fix_correct"] is None else float(x["fix_correct"])
        if x["off_menu"]:
            v = var.get((x["run"], x["sample_id"]), {})
            auto = next((v.get(t) for t in "ABED" if v.get(t)), None)
            au = gold_ok(auto)
            hc = x.get("hand_choice")
            if x.get("hand_conf") is None:                # unlabelled (base only): keep the automatic answer
                hcl, hle = f, f
            else:
                hcl = gold_ok(hc) if x["hand_conf"] == "clear" else 0.0
                hle = gold_ok(hc)
        else:
            au = hcl = hle = f
        for name, val in (("scored", s), ("A", f), ("auto", au), ("hand_clear", hcl), ("hand_lenient", hle),
                          ("off_menu", float(x["off_menu"]))):
            acc[k][name].append(val)
    return acc


def cmd_tables(a):
    acc = tables()
    arms = ["control", "self", "revised", "noflip", "neighbor", "same_domain_flip", "flip_neighbor", "transfer",
            "transfer_flip", "xd_neighbor", "xd_noflip", "random", "hardneg", "distinguished"]
    L = []
    for run in SFT_RUNS + ["base-v4B"]:
        L += [f"\n### {MODEL_NAME[run]} (`{run}` + `-gen2dist`)\n",
              "| arm | n | off-menu as scored | acc as scored | acc, cache fix | acc, auto (A+B+E+D) | acc, hand (clear) | acc, hand (clear+lean) |",
              "|---|---|---|---|---|---|---|---|"]
        tot = {k: [] for k in ("scored", "A", "auto", "hand_clear", "hand_lenient", "off_menu")}
        for arm in arms:
            d = acc.get((run, arm))
            if not d:
                continue
            n = len(d["scored"])
            p = lambda k: f"{100 * sum(d[k]) / n:.1f}"     # noqa: E731
            L.append(f"| {arm} | {n} | {int(sum(d['off_menu']))} | {p('scored')} | {p('A')} | {p('auto')} | {p('hand_clear')} | {p('hand_lenient')} |")
            if arm != "control":
                for k in tot:
                    tot[k] += d[k]
        n = len(tot["scored"])
        p = lambda k: f"{100 * sum(tot[k]) / n:.1f}"        # noqa: E731
        L.append(f"| **all case arms** | {n} | {int(sum(tot['off_menu']))} | {p('scored')} | {p('A')} | {p('auto')} | {p('hand_clear')} | {p('hand_lenient')} |")
    (OUT / "tables.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
