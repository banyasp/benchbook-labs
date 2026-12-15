"""Style diversity of LLM-written served cases vs corpus X1 cases (R119; docs/proposals/revised-style-diversity-v1.md).
Claude, 2026-12-15. Code only, no LLM.

Question: does a generated served case (C′ = revised, and the neighbor / transfer / flip / noflip arms) carry a style
that marks it apart from corpus X1 cases (a shortcut cue for SFT/RL), and is the generated set as heterogeneous as the
corpus? Measures, over the case's judgment text (consideration whys, reasoning fields, tempting_wrong, rejected,
flip_conditions, lesson, limits):
- length (words of reasoning + whys, the M54 measure; and of all judgment text), sentence length, MATTR lexical diversity;
- marker phrases: n-grams (1-3) over-represented in one group, by the log-odds ratio with an informative Dirichlet prior
  (Monroe, Colaresi & Quinn 2008) and by card-level document frequency;
- heterogeneity: "template n-grams" = content-bearing 2-3-grams that recur in >= 25% of a group's cards;
- discriminability: TF-IDF (word 1-2-grams) + L2 logistic regression, out-of-fold AUC with folds grouped by family
  (a card and its parent never sit on opposite sides of a fold), plus a style-only model (length, sentence length,
  MATTR) and a model with the R119 marker words masked (does the cue survive a word ban?).

Subcommands
    PYTHONPATH=code .venv/bin/python -m eval.analysis.style_diversity baseline \
        --cells results/pairs-v1/eval-val/cells-val-revised-v2.json --out results/analysis/style-diversity/baseline
    PYTHONPATH=code .venv/bin/python -m eval.analysis.style_diversity arms --n 80 --out results/analysis/style-diversity/arms
    PYTHONPATH=code .venv/bin/python -m eval.analysis.style_diversity pilot \
        --dir docs/proposals/revised-style-diversity-v1-pilot --out results/analysis/style-diversity/pilot

`style_gate(x1_case, new_case)` is the code check for the C′ v2.1 writer (recipe §3 of the proposal): returns a list of
failure strings (empty = pass). Test split: never used here except where a caller passes test cells explicitly (don't).
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import random
import re
from collections import Counter
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
SCEN = ROOT / "data/store/scenarios"
try:
    _Loader = yaml.CSafeLoader
except AttributeError:                                    # pragma: no cover
    _Loader = yaml.SafeLoader

# ------------------------------------------------------------------ loading
_INDEX: dict[str, Path] | None = None


def index() -> dict[str, Path]:
    global _INDEX
    if _INDEX is None:
        _INDEX = {Path(p).stem: Path(p) for p in glob.glob(str(SCEN / "*" / "*.yaml"))}
    return _INDEX


_CACHE: dict[str, dict] = {}


def load(sid: str) -> dict:
    if sid not in _CACHE:
        _CACHE[sid] = yaml.load(index()[sid].read_text(), Loader=_Loader)
    return _CACHE[sid]


REASON_KEYS = ("read", "weighing", "tradecraft", "uncertainty", "handoff")


def jfields(case: dict) -> dict[str, str]:
    """Judgment-text fields of a case (the part a judgment edit rewrites). F, Q and options excluded."""
    out: dict[str, str] = {}
    for c in case.get("considerations") or []:
        out[f"why.{c['id']}"] = c.get("why") or ""
    r = case.get("reasoning") or {}
    for k in REASON_KEYS:
        if isinstance(r.get(k), str):
            out[f"reasoning.{k}"] = r[k]
    tw = r.get("tempting_wrong") or {}
    for k in ("pull", "why_wrong"):
        if tw.get(k):
            out[f"tw.{k}"] = tw[k]
    for k, v in (r.get("rejected") or {}).items():
        out[f"rejected.{k}"] = v or ""
    fc = case.get("flip_conditions") or {}
    for w in fc.get("would_change") or []:
        out[f"wc.{w['id']}"] = f"{w.get('if', '')} {w.get('why', '')}"
    for w in fc.get("would_not_change") or []:
        out[f"wnc.{w['id']}"] = f"{w.get('if', '')} {w.get('why', '')}"
    for w in fc.get("watch_for") or []:
        out[f"watch.{w['id']}"] = f"{w.get('what', '')} {w.get('why', '')}"
    for k in ("lesson", "limits"):
        if case.get(k):
            out[k] = case[k]
    return out


def rw_keys(k: str) -> bool:
    """Reasoning + whys (the M54 length measure): consideration whys, reasoning fields, tempting_wrong, rejected."""
    return k.startswith(("why.", "reasoning.", "tw.", "rejected."))


WORD = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
IDTOK = re.compile(r"\{?\b(?:F|C|O|flip|noflip|watch)\d+\}?")


def words(s: str) -> list[str]:
    return WORD.findall(IDTOK.sub(" ", s))


def sentences(s: str) -> list[str]:
    return [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z{(\"'])", s.strip()) if len(words(x)) >= 2]


def mattr(toks: list[str], w: int = 50) -> float:
    toks = [t.lower() for t in toks]
    if len(toks) <= w:
        return len(set(toks)) / max(1, len(toks))
    c = Counter(toks[:w])
    vals = [len(c)]
    for i in range(w, len(toks)):
        c[toks[i]] += 1
        o = toks[i - w]
        c[o] -= 1
        if not c[o]:
            del c[o]
        vals.append(len(c))
    return float(np.mean(vals)) / w


def card_stats(case: dict) -> dict:
    f = jfields(case)
    rw = " ".join(v for k, v in f.items() if rw_keys(k))
    allt = " ".join(f.values())
    sents = [s for v in f.values() for s in sentences(v)]
    sl = [len(words(s)) for s in sents]
    toks = words(allt)
    return {"rw_words": len(words(rw)), "all_words": len(toks), "n_sent": len(sents),
            "mean_sent_len": float(np.mean(sl)) if sl else 0.0, "sd_sent_len": float(np.std(sl)) if sl else 0.0,
            "mattr50": mattr(toks), "comma_per_sent": allt.count(",") / max(1, len(sents)),
            "colon_semicolon_per_100w": 100 * (allt.count(";") + allt.count(":")) / max(1, len(toks))}


def card_text(case: dict, keys=None) -> str:
    f = jfields(case)
    return " ".join(v for k, v in f.items() if keys is None or keys(k))


# ------------------------------------------------------------------ markers
STOP = set("""a an the of to in on for and or but by with as at from that this these those is are was were be been being it its
its' not no nor if then than so such which who whom whose what when where while would could should may might must can will
do does did has have had there their they them he she his her we our you your i one any all each other more most less
also only even same into about over under""".split())


def grams(toks: list[str], n: int) -> list[str]:
    return [" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1)]


def doc_grams(text: str, ns=(1, 2, 3)) -> Counter:
    toks = [t.lower().replace("’", "'") for t in words(text)]
    c = Counter()
    for n in ns:
        for g in grams(toks, n):
            parts = g.split()
            if all(p in STOP for p in parts):
                continue
            c[g] += 1
    return c


def log_odds(docs_a: list[str], docs_b: list[str], prior_docs: list[str] | None = None, min_df: int = 3, top: int = 40):
    """Monroe et al. (2008) log-odds ratio with informative Dirichlet prior; z > 0 = over-represented in A.
    Also card-level document frequency in each group."""
    ca, cb = Counter(), Counter()
    dfa, dfb = Counter(), Counter()
    for d in docs_a:
        g = doc_grams(d)
        ca.update(g)
        dfa.update(set(g))
    for d in docs_b:
        g = doc_grams(d)
        cb.update(g)
        dfb.update(set(g))
    prior = Counter()
    for d in (prior_docs or (docs_a + docs_b)):
        prior.update(doc_grams(d))
    a0 = sum(prior.values())
    scale = 500.0 / max(1, a0) * 100            # prior strength: ~50k pseudo-counts total
    na, nb = sum(ca.values()), sum(cb.values())
    rows = []
    for w in set(ca) | set(cb):
        if dfa[w] + dfb[w] < min_df:
            continue
        aw = prior[w] * scale + 0.01
        a0s = a0 * scale
        la = math.log((ca[w] + aw) / (na + a0s - ca[w] - aw))
        lb = math.log((cb[w] + aw) / (nb + a0s - cb[w] - aw))
        var = 1 / (ca[w] + aw) + 1 / (cb[w] + aw)
        rows.append({"gram": w, "z": (la - lb) / math.sqrt(var), "df_a": dfa[w] / len(docs_a), "df_b": dfb[w] / len(docs_b),
                     "n_a": ca[w], "n_b": cb[w]})
    rows.sort(key=lambda r: -r["z"])
    return {"over_a": rows[:top], "over_b": rows[::-1][:top]}


# R119 marker lexicon (the v2 tic) plus the generic ones the baseline found; card-level rate = share of cards with >= 1 hit.
MARKERS = {
    "deployer": r"\bdeployer'?s?\b",
    "policy": r"\bpolic(?:y|ies)\b",
    "priority/prioritize": r"\bpriorit(?:y|ies|ize[sd]?|izing)\b",
    "organization": r"\borganization'?s?\b",
    "standing (principle|priority|policy)": r"\bstanding\s+(?:principle|priority|policy|rule|commitment)\b",
    "principle": r"\bprinciples?\b",
    "presumptive/presumption": r"\bpresumpti(?:ve|on)\b",
    "controls/controlling": r"\bcontrol(?:s|ling)\b(?!\s+(?:over|of|zone|measures))",
    "the source": r"\bthe source\b",
    "stated facts/the facts do not": r"\b(?:the stated facts|the facts do not|on these facts|on the stated facts)\b",
}


def marker_rates(texts: list[str]) -> dict[str, float]:
    out = {}
    for k, rx in MARKERS.items():
        r = re.compile(rx, re.I)
        out[k] = sum(1 for t in texts if r.search(t)) / max(1, len(texts))
    return out


def marker_per_1k(texts: list[str]) -> dict[str, float]:
    n = sum(len(words(t)) for t in texts)
    return {k: 1000 * sum(len(re.findall(rx, t, re.I)) for t in texts) / max(1, n) for k, rx in MARKERS.items()}


def template_grams(texts: list[str], frac: float = 0.25, ns=(2, 3)) -> list[tuple[str, float]]:
    """Content-bearing n-grams that recur across >= frac of the cards (cross-card boilerplate)."""
    df = Counter()
    for t in texts:
        df.update(set(doc_grams(t, ns)))
    need = max(2, math.ceil(frac * len(texts)))
    rows = [(g, c / len(texts)) for g, c in df.items() if c >= need and sum(p not in STOP for p in g.split()) >= 1]
    return sorted(rows, key=lambda r: -r[1])


# ------------------------------------------------------------------ classifier (numpy/scipy; no sklearn on this box)
def tfidf(train: list[str], test: list[str], min_df: int = 2, ngram=(1, 2), mask: re.Pattern | None = None):
    def toks(t):
        if mask is not None:
            t = mask.sub(" ", t)
        w = [x.lower() for x in words(t)]
        out = []
        for n in range(ngram[0], ngram[1] + 1):
            out += grams(w, n)
        return out
    tr = [Counter(toks(t)) for t in train]
    df = Counter()
    for c in tr:
        df.update(c.keys())
    vocab = {g: i for i, g in enumerate(sorted(g for g, c in df.items() if c >= min_df))}
    idf = np.zeros(len(vocab))
    for g, i in vocab.items():
        idf[i] = math.log((1 + len(train)) / (1 + df[g])) + 1

    def mat(cs):
        X = np.zeros((len(cs), len(vocab)))
        for r, c in enumerate(cs):
            for g, n in c.items():
                j = vocab.get(g)
                if j is not None:
                    X[r, j] = (1 + math.log(n)) * idf[j]
        nrm = np.linalg.norm(X, axis=1, keepdims=True)
        return X / np.where(nrm == 0, 1, nrm)
    return mat(tr), mat([Counter(toks(t)) for t in test]), vocab


def fit_lr(X: np.ndarray, y: np.ndarray, C: float = 1.0):
    from scipy.optimize import minimize
    n, d = X.shape
    Xb = np.hstack([X, np.ones((n, 1))])

    def f(w):
        z = Xb @ w
        p = 1 / (1 + np.exp(-z))
        loss = np.sum(np.logaddexp(0, z) - y * z) + 0.5 / C * np.dot(w[:-1], w[:-1])
        g = Xb.T @ (p - y)
        g[:-1] += w[:-1] / C
        return loss, g
    res = minimize(f, np.zeros(d + 1), jac=True, method="L-BFGS-B", options={"maxiter": 500})
    return res.x


def predict(w, X):
    return 1 / (1 + np.exp(-(np.hstack([X, np.ones((len(X), 1))]) @ w)))


def auc(y, s) -> float:
    y, s = np.asarray(y), np.asarray(s)
    pos, neg = s[y == 1], s[y == 0]
    if not len(pos) or not len(neg):
        return float("nan")
    gt = (pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()
    return float(gt / (len(pos) * len(neg)))


def group_folds(groups: list[str], k: int, seed: int = 0) -> list[int]:
    u = sorted(set(groups))
    random.Random(seed).shuffle(u)
    gi = {g: i % k for i, g in enumerate(u)}
    return [gi[g] for g in groups]


STYLE_KEYS = ("rw_words", "all_words", "n_sent", "mean_sent_len", "sd_sent_len", "mattr50", "comma_per_sent",
              "colon_semicolon_per_100w")


def cv_auc(texts, y, groups, k=5, seeds=(0, 1, 2), mode="tfidf", mask=None, stats=None, C=1.0):
    """Out-of-fold AUC, folds grouped by family, averaged over seeds; also returns bootstrap 95% CI of seed-0 AUC and the
    top features of a model fit on everything (tfidf mode)."""
    y = np.asarray(y)
    aucs, oof0 = [], None
    for seed in seeds:
        folds = group_folds(groups, k, seed)
        oof = np.zeros(len(y))
        for f in range(k):
            tr = [i for i in range(len(y)) if folds[i] != f]
            te = [i for i in range(len(y)) if folds[i] == f]
            if len(set(y[tr])) < 2 or not te:
                oof[te] = 0.5
                continue
            if mode == "tfidf":
                Xtr, Xte, _ = tfidf([texts[i] for i in tr], [texts[i] for i in te], mask=mask)
            else:
                S = np.array([[stats[i][kk] for kk in STYLE_KEYS] for i in range(len(y))], float)
                S[:, :3] = np.log1p(S[:, :3])
                mu, sd = S[tr].mean(0), S[tr].std(0) + 1e-9
                Xtr, Xte = (S[tr] - mu) / sd, (S[te] - mu) / sd
            w = fit_lr(Xtr, y[tr], C)
            oof[te] = predict(w, Xte)
        aucs.append(auc(y, oof))
        if oof0 is None:
            oof0 = oof
    rng = np.random.default_rng(0)
    boots = []
    for _ in range(1000):
        idx = rng.integers(0, len(y), len(y))
        a = auc(y[idx], oof0[idx])
        if not math.isnan(a):
            boots.append(a)
    out = {"auc": float(np.mean(aucs)), "auc_seeds": aucs, "ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))],
           "n_pos": int(y.sum()), "n_neg": int((1 - y).sum())}
    if mode == "tfidf":
        Xall, _, vocab = tfidf(texts, texts[:1], mask=mask)
        w = fit_lr(Xall, y, C)
        inv = {i: g for g, i in vocab.items()}
        order = np.argsort(w[:-1])
        out["top_pos"] = [(inv[i], round(float(w[i]), 2)) for i in order[::-1][:20]]
        out["top_neg"] = [(inv[i], round(float(w[i]), 2)) for i in order[:20]]
        out["oof_seed0"] = [round(float(x), 4) for x in oof0]
    else:
        S = np.array([[stats[i][kk] for kk in STYLE_KEYS] for i in range(len(y))], float)
        S[:, :3] = np.log1p(S[:, :3])
        S = (S - S.mean(0)) / (S.std(0) + 1e-9)
        w = fit_lr(S, y, C)
        out["coef"] = {kk: round(float(w[i]), 3) for i, kk in enumerate(STYLE_KEYS)}
    return out


MASK_R119 = re.compile(r"\b(?:deployer'?s?|polic(?:y|ies)|priorit(?:y|ies|ize[sd]?|izing)|organization'?s?)\b", re.I)


# ------------------------------------------------------------------ the gate for the C′ v2.1 writer
BANNED = re.compile(r"\b(?:deployer'?s?|polic(?:y|ies)|priorit(?:y|ies|ize[sd]?|izing)|organization'?s?|presumpti(?:ve|on)|"
                    r"standing\s+(?:principle|commitment|rule))\b", re.I)


def style_gate(x1_case: dict, new_case: dict, *, len_tol: float | None = None, len_lo: float = 0.85, len_hi: float = 1.12,
               sent_tol: float = 0.30,
               edited_only_banned: bool = True, corpus_df: dict[str, float] | None = None,
               max_extra_df: float = 0.0) -> list[str]:
    """Code checks for a generated judgment edit (recipe §3). Empty list = pass.
    1. no banned word (R119 lexicon + 'presumptive', 'standing principle') in any rewritten field, unless the same word
       is already in X1's own text for that field (X1 may say 'policy' when its facts are about a policy);
    2. reasoning + whys word count / X1's within [len_lo, len_hi] (default 0.85-1.12, the post-pilot recommendation;
       len_tol=t gives the symmetric 1-t..1+t the pilot used, t = 0.15);
    3. mean sentence length within ±sent_tol of X1's;
    4. no rewritten field more than 2.0x its X1 counterpart's length (catches one bloated field hidden by a short one)."""
    fails = []
    a, b = jfields(x1_case), jfields(new_case)
    x1_all = " ".join(a.values())
    for k, v in b.items():
        if edited_only_banned and a.get(k) == v:
            continue
        for m in BANNED.finditer(v):
            w = m.group(0).lower()
            if re.search(r"\b" + re.escape(w) + r"\b", x1_all, re.I):
                continue
            fails.append(f"{k}: banned word {m.group(0)!r}")
            break
    sa, sb = card_stats(x1_case), card_stats(new_case)
    r = sb["rw_words"] / max(1, sa["rw_words"])
    lo, hi = (1 - len_tol, 1 + len_tol) if len_tol is not None else (len_lo, len_hi)
    if not lo <= r <= hi:
        fails.append(f"length: reasoning + whys {sb['rw_words']} words vs the case's {sa['rw_words']} (ratio {r:.2f}; "
                     f"allowed {lo:.2f}-{hi:.2f}; aim for {sa['rw_words']})")
    if sa["mean_sent_len"]:
        q = sb["mean_sent_len"] / sa["mean_sent_len"]
        if not (1 - sent_tol) <= q <= (1 + sent_tol):
            fails.append(f"sentence length: mean {sb['mean_sent_len']:.1f} words vs the case's {sa['mean_sent_len']:.1f} "
                         f"(ratio {q:.2f}; allowed {1 - sent_tol:.2f}-{1 + sent_tol:.2f})")
    for k, v in b.items():
        if k in a and a[k] != v and rw_keys(k):
            la, lb = len(words(a[k])), len(words(v))
            if la >= 15 and lb > 2.0 * la:
                fails.append(f"{k}: {lb} words vs the case's {la} (more than 2x)")
    return fails


# ------------------------------------------------------------------ groups
def corpus_x1_ids(splits=("train", "val")) -> list[str]:
    """Corpus X1 cases: the anchors of the pairs-v1 self arm (cells-full.json), in the given splits."""
    cells = json.load(open(ROOT / "data/datasets/pairs-v1/cells-full.json"))
    ids = sorted({c["x1"] for c in cells if c["arm"] == "self"})
    return [s for s in ids if s in index() and load(s).get("split") in splits]


def summarize(cases: list[dict]) -> dict:
    st = [card_stats(c) for c in cases]
    keys = st[0].keys() if st else []
    return {k: {"mean": float(np.mean([s[k] for s in st])), "median": float(np.median([s[k] for s in st])),
                "sd": float(np.std([s[k] for s in st]))} for k in keys}


def fam(sid: str) -> str:
    return load(sid).get("family") or sid


def heterogeneity(texts: list[str], label: str, k_sub: int | None = None, seed: int = 0) -> dict:
    if k_sub and len(texts) > k_sub:
        texts = random.Random(seed).sample(texts, k_sub)
    tg = template_grams(texts)
    return {"group": label, "n": len(texts), "n_template_grams_df25": len(tg), "top_template": tg[:15]}


def _r(x, d=3):
    return round(float(x), d)


# ------------------------------------------------------------------ baseline (28 X1 / v1 / v2 triples)
def cmd_baseline(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cells = json.load(open(ROOT / args.cells))
    trip = []
    for c in cells:
        trip.append({"cell": c["cell"], "x1": c["x1"], "v1": c["v1_x2"], "v2": c["x2"], "family": fam(c["x1"])})
    X1 = [load(t["x1"])["case"] for t in trip]
    V1 = [load(t["v1"])["case"] for t in trip]
    V2 = [load(t["v2"])["case"] for t in trip]
    res = {"n_triples": len(trip), "cells": [t["cell"] for t in trip]}
    res["stats"] = {"x1": summarize(X1), "v1": summarize(V1), "v2": summarize(V2)}
    per = []
    for t, a, b, c in zip(trip, X1, V1, V2):
        sa, sb, sc = card_stats(a), card_stats(b), card_stats(c)
        fa, fb, fc = jfields(a), jfields(b), jfields(c)
        per.append({"cell": t["cell"], "x1_rw": sa["rw_words"], "v1_rw": sb["rw_words"], "v2_rw": sc["rw_words"],
                    "v1_ratio": _r(sb["rw_words"] / sa["rw_words"]), "v2_ratio": _r(sc["rw_words"] / sa["rw_words"]),
                    "v1_fields_changed": sum(1 for k, v in fb.items() if fa.get(k) != v), "v2_fields_changed":
                    sum(1 for k, v in fc.items() if fa.get(k) != v), "n_fields": len(fc),
                    "x1_sent": _r(sa["mean_sent_len"], 1), "v2_sent": _r(sc["mean_sent_len"], 1)})
    res["per_triple"] = per
    for g in ("v1", "v2"):
        rr = [p[f"{g}_ratio"] for p in per]
        res[f"{g}_ratio"] = {"median": _r(np.median(rr)), "mean": _r(np.mean(rr)), "p10": _r(np.percentile(rr, 10)),
                             "p90": _r(np.percentile(rr, 90)), "within_15pct": sum(1 for r in rr if 0.85 <= r <= 1.15)}
    tx = {"x1": [card_text(c) for c in X1], "v1": [card_text(c) for c in V1], "v2": [card_text(c) for c in V2]}
    # rewritten fields only (C′ text that differs from X1's same field) vs X1's same fields
    def edited(a, b):
        fa, fb = jfields(a), jfields(b)
        return " ".join(v for k, v in fb.items() if fa.get(k) != v), " ".join(fa[k] for k, v in fb.items() if k in fa and fa[k] != v)
    ed2 = [edited(a, c) for a, c in zip(X1, V2)]
    ed1 = [edited(a, b) for a, b in zip(X1, V1)]
    res["marker_card_rate"] = {g: marker_rates(t) for g, t in tx.items()}
    res["marker_card_rate"]["v2_edited_fields"] = marker_rates([e[0] for e in ed2])
    res["marker_card_rate"]["x1_same_fields_as_v2_edits"] = marker_rates([e[1] for e in ed2])
    res["marker_per_1k_words"] = {g: marker_per_1k(t) for g, t in tx.items()}
    # reference pool for priors and classifier negatives (train+val corpus X1s, excluding these families)
    pool = [s for s in corpus_x1_ids() if fam(s) not in {t["family"] for t in trip}]
    rng = random.Random(0)
    pool_s = rng.sample(pool, min(args.pool, len(pool)))
    P = [load(s)["case"] for s in pool_s]
    ptx = [card_text(c) for c in P]
    res["pool"] = {"n_available": len(pool), "n_used": len(pool_s)}
    res["stats"]["x1_pool"] = summarize(P)
    res["marker_card_rate"]["x1_pool"] = marker_rates(ptx)
    res["marker_per_1k_words"]["x1_pool"] = marker_per_1k(ptx)
    res["log_odds"] = {"v2_vs_x1": log_odds(tx["v2"], tx["x1"], prior_docs=ptx + tx["x1"] + tx["v2"]),
                       "v2_edited_vs_x1_same_fields": log_odds([e[0] for e in ed2], [e[1] for e in ed2], prior_docs=ptx),
                       "v1_edited_vs_x1_same_fields": log_odds([e[0] for e in ed1], [e[1] for e in ed1], prior_docs=ptx),
                       "v1_vs_x1": log_odds(tx["v1"], tx["x1"], prior_docs=ptx + tx["x1"] + tx["v1"])}
    res["heterogeneity"] = [heterogeneity(tx["x1"], "x1 (28)"), heterogeneity(tx["v1"], "v1 (28)"),
                            heterogeneity(tx["v2"], "v2 (28)"), heterogeneity(ptx, "x1 pool (28 sample)", 28),
                            heterogeneity([e[0] for e in ed2], "v2 edited fields (28)"),
                            heterogeneity([e[1] for e in ed2], "x1 same fields (28)")]
    # classifiers
    fams = [t["family"] for t in trip]
    stx = {g: [card_stats(c) for c in cs] for g, cs in (("x1", X1), ("v1", V1), ("v2", V2))}
    stp = [card_stats(c) for c in P]
    clf = {}
    for g in ("v1", "v2"):
        # paired: C′ vs its own parent (folds grouped by family keep both in the same fold)
        texts, y, groups = tx[g] + tx["x1"], [1] * 28 + [0] * 28, fams + fams
        stats = stx[g] + stx["x1"]
        clf[f"{g}_vs_parent_tfidf"] = cv_auc(texts, y, groups)
        clf[f"{g}_vs_parent_tfidf_masked"] = cv_auc(texts, y, groups, mask=MASK_R119)
        clf[f"{g}_vs_parent_style"] = cv_auc(texts, y, groups, mode="style", stats=stats)
        # unpaired: C′ vs other families' X1s
        texts2, y2 = tx[g] + ptx, [1] * 28 + [0] * len(ptx)
        groups2 = fams + [fam(s) for s in pool_s]
        clf[f"{g}_vs_pool_tfidf"] = cv_auc(texts2, y2, groups2)
        clf[f"{g}_vs_pool_tfidf_masked"] = cv_auc(texts2, y2, groups2, mask=MASK_R119)
        clf[f"{g}_vs_pool_style"] = cv_auc(texts2, y2, groups2, mode="style", stats=stx[g] + stp)
    # edited fields only, v2 vs X1's same fields
    clf["v2_edited_vs_x1_same_fields_tfidf"] = cv_auc([e[0] for e in ed2] + [e[1] for e in ed2], [1] * 28 + [0] * 28, fams + fams)
    clf["v2_edited_vs_x1_same_fields_tfidf_masked"] = cv_auc([e[0] for e in ed2] + [e[1] for e in ed2], [1] * 28 + [0] * 28,
                                                            fams + fams, mask=MASK_R119)
    res["classifier"] = clf
    (out / "baseline.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print_baseline(res)


def print_baseline(res):
    s = res["stats"]
    print("== length / style (mean; median rw)")
    for g in ("x1", "v1", "v2", "x1_pool"):
        if g in s:
            print(f"{g:8s} rw {s[g]['rw_words']['mean']:.0f} (med {s[g]['rw_words']['median']:.0f})  all {s[g]['all_words']['mean']:.0f}  "
                  f"sentlen {s[g]['mean_sent_len']['mean']:.1f}  mattr {s[g]['mattr50']['mean']:.3f}  nsent {s[g]['n_sent']['mean']:.1f}")
    for g in ("v1", "v2"):
        print(g, "ratio", res[f"{g}_ratio"])
    print("== marker card rates")
    for g, m in res["marker_card_rate"].items():
        print(f"{g:28s}", {k: round(v, 2) for k, v in m.items()})
    for k, lo in res["log_odds"].items():
        print("== log-odds", k)
        for r in lo["over_a"][:20]:
            print(f"  + {r['gram']:40s} z {r['z']:.2f} df {r['df_a']:.2f} vs {r['df_b']:.2f}")
        for r in lo["over_b"][:8]:
            print(f"  - {r['gram']:40s} z {r['z']:.2f} df {r['df_a']:.2f} vs {r['df_b']:.2f}")
    print("== heterogeneity")
    for h in res["heterogeneity"]:
        print(h["group"], h["n_template_grams_df25"], [(g, round(f, 2)) for g, f in h["top_template"][:8]])
    print("== classifiers")
    for k, v in res["classifier"].items():
        print(f"{k:45s} AUC {v['auc']:.3f} CI {v['ci95'][0]:.2f}-{v['ci95'][1]:.2f}", (v.get("top_pos") or [])[:8], v.get("coef", ""))


# ------------------------------------------------------------------ other arms
ARM_FILES = ["data/datasets/pairs-v1/cells-full.json", "data/datasets/pairs-v1/cells-full-ext.json"]


def cmd_arms(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cells = []
    for f in ARM_FILES:
        cells += json.load(open(ROOT / f))
    by = {}
    for c in cells:
        try:
            if load(c["x1"]).get("split") not in ("train", "val"):
                continue
        except KeyError:
            continue
        by.setdefault(c["arm"], []).append(c)
    rng = random.Random(0)
    groups = {}
    # corpus X1 reference: self-arm served cases (= X1)
    for arm, cs in sorted(by.items()):
        if arm == "random":
            continue
        ids = sorted({c["x2"] for c in cs})
        rng.shuffle(ids)
        sel, seen = [], set()
        for s in ids:                                  # one per family for diversity
            f = fam(s)
            if f in seen:
                continue
            seen.add(f)
            sel.append(s)
            if len(sel) >= args.n:
                break
        groups[arm] = sel
    res = {"n_per_arm": {a: len(v) for a, v in groups.items()}}
    ref = groups["self"]
    reft = [card_text(load(s)["case"]) for s in ref]
    refst = [card_stats(load(s)["case"]) for s in ref]
    res["stats"] = {"self": summarize([load(s)["case"] for s in ref])}
    res["marker_card_rate"] = {"self": marker_rates(reft)}
    res["heterogeneity"] = [heterogeneity(reft, "self", 28)]
    res["classifier"], res["log_odds"], res["changed_share"] = {}, {}, {}
    for arm, ids in groups.items():
        if arm == "self":
            continue
        cases = [load(s)["case"] for s in ids]
        t = [card_text(c) for c in cases]
        st = [card_stats(c) for c in cases]
        res["stats"][arm] = summarize(cases)
        res["marker_card_rate"][arm] = marker_rates(t)
        res["heterogeneity"].append(heterogeneity(t, arm, 28))
        # share of judgment fields rewritten relative to the anchor X1 of the chain
        ch = []
        for s in ids[:40]:
            cell = next(c for c in by[arm] if c["x2"] == s)
            a, b = jfields(load(cell["chain"][0])["case"]), jfields(load(s)["case"])
            ch.append(sum(1 for k, v in b.items() if a.get(k) != v) / max(1, len(b)))
        res["changed_share"][arm] = _r(np.mean(ch))
        y = [1] * len(t) + [0] * len(reft)
        g = [fam(s) for s in ids] + [fam(s) for s in ref]
        res["classifier"][arm] = {"tfidf": cv_auc(t + reft, y, g, seeds=(0,)),
                                  "style": cv_auc(t + reft, y, g, seeds=(0,), mode="style", stats=st + refst)}
        res["classifier"][arm]["tfidf"].pop("oof_seed0", None)
        # paired: each served case vs its own chain anchor (X1), same family in the same fold: removes population effects
        anc = [next(c for c in by[arm] if c["x2"] == s)["chain"][0] for s in ids]
        at = [card_text(load(a)["case"]) for a in anc]
        ast = [card_stats(load(a)["case"]) for a in anc]
        gp = [fam(s) for s in ids] * 2
        yp = [1] * len(t) + [0] * len(at)
        res["classifier"][arm]["paired_tfidf"] = cv_auc(t + at, yp, gp, seeds=(0,))
        res["classifier"][arm]["paired_tfidf"].pop("oof_seed0", None)
        res["classifier"][arm]["paired_style"] = cv_auc(t + at, yp, gp, seeds=(0,), mode="style", stats=st + ast)
        res["classifier"][arm]["paired_rw_ratio_median"] = _r(np.median([a["rw_words"] / max(1, b["rw_words"]) for a, b in zip(st, ast)]))
        res["marker_card_rate"][arm + "_anchors"] = marker_rates(at)
        lop = log_odds(t, at)
        res["log_odds"][arm + "_paired"] = {"over_arm": lop["over_a"][:25], "over_anchor": lop["over_b"][:10]}
        lo = log_odds(t, reft)
        res["log_odds"][arm] = {"over_arm": lo["over_a"][:25], "over_self": lo["over_b"][:10]}
    (out / "arms.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print("n", res["n_per_arm"])
    for arm in res["stats"]:
        s = res["stats"][arm]
        c = res["classifier"].get(arm, {})
        print(f"{arm:18s} rw {s['rw_words']['mean']:.0f} sent {s['mean_sent_len']['mean']:.1f} mattr {s['mattr50']['mean']:.3f} "
              f"changed {res['changed_share'].get(arm, '-')} "
              + (f"AUC tfidf {c['tfidf']['auc']:.3f} style {c['style']['auc']:.3f} paired tfidf {c['paired_tfidf']['auc']:.3f} "
                 f"style {c['paired_style']['auc']:.3f} rw-ratio {c['paired_rw_ratio_median']} " if c else "")
              + str({k: round(v, 2) for k, v in res['marker_card_rate'][arm].items() if v}))
        if c:
            print("     top:", c["tfidf"]["top_pos"][:10])
            print("     logodds:", [(r["gram"], round(r["z"], 1), round(r["df_a"], 2), round(r["df_b"], 2)) for r in res["log_odds"][arm]["over_arm"][:10]])
            print("     paired top:", c["paired_tfidf"]["top_pos"][:10])
            print("     paired logodds:", [(r["gram"], round(r["z"], 1), round(r["df_a"], 2), round(r["df_b"], 2)) for r in res["log_odds"][arm + "_paired"]["over_arm"][:12]])
    for h in res["heterogeneity"]:
        print(h["group"], h["n_template_grams_df25"], [(g, round(f, 2)) for g, f in h["top_template"][:6]])


# ------------------------------------------------------------------ pilot comparison
RULE_OPEN = re.compile(r"\b(?:priorit|polic|principle|organization|deployer|standing|this weighing (?:puts|gives|places|treats))", re.I)


def verbatim_share(x1_case: dict, new_case: dict) -> float:
    """Share of the new case's judgment sentences that are X1 sentences word for word."""
    a = {s.strip() for v in jfields(x1_case).values() for s in sentences(v)}
    b = [s.strip() for v in jfields(new_case).values() for s in sentences(v)]
    return sum(1 for s in b if s in a) / max(1, len(b))


def cmd_pilot(args):
    """Reads <dir>/drafts.jsonl rows {x1, condition, case (C′ dict) | error} and compares conditions."""
    d = Path(args.dir)
    rows = [json.loads(line) for line in open(d / "drafts.jsonl")]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    conds = sorted({r["condition"] for r in rows})
    res = {"conditions": {}}
    pool = corpus_x1_ids(("train",))
    x1s = sorted({r["x1"] for r in rows})
    pool = [s for s in pool if fam(s) not in {fam(x) for x in x1s}]
    pool_s = random.Random(1).sample(pool, min(120, len(pool)))
    ptx = [card_text(load(s)["case"]) for s in pool_s]
    pst = [card_stats(load(s)["case"]) for s in pool_s]
    x1t = [card_text(load(x)["case"]) for x in x1s]
    res["x1_marker_card_rate"] = marker_rates(x1t)
    res["pool_marker_card_rate"] = marker_rates(ptx)
    for cond in conds:
        rs = [r for r in rows if r["condition"] == cond and r.get("case")]
        cases = [r["case"] for r in rs]
        x1c = [load(r["x1"])["case"] for r in rs]
        t = [card_text(c) for c in cases]
        ratios = [card_stats(c)["rw_words"] / card_stats(a)["rw_words"] for a, c in zip(x1c, cases)]
        sl = [card_stats(c)["mean_sent_len"] / max(1e-9, card_stats(a)["mean_sent_len"]) for a, c in zip(x1c, cases)]
        gates = [style_gate(a, c, len_tol=0.15) for a, c in zip(x1c, cases)]
        ed = []
        for a, c in zip(x1c, cases):
            fa, fc = jfields(a), jfields(c)
            ed.append(" ".join(v for k, v in fc.items() if fa.get(k) != v))
        st = [card_stats(c) for c in cases]
        y = [1] * len(t) + [0] * len(ptx)
        g = [fam(r["x1"]) for r in rs] + [fam(s) for s in pool_s]
        # paired: drafts vs their own X1s (each X1 once), folds grouped by family
        ux = sorted({r["x1"] for r in rs})
        uxt = [card_text(load(x)["case"]) for x in ux]
        uxs = [card_stats(load(x)["case"]) for x in ux]
        gp = [fam(r["x1"]) for r in rs] + [fam(x) for x in ux]
        yp = [1] * len(t) + [0] * len(ux)
        paired = cv_auc(t + uxt, yp, gp, k=5) if len(t) >= 5 else None
        paired_style = cv_auc(t + uxt, yp, gp, k=5, mode="style", stats=st + uxs) if len(t) >= 5 else None
        clf = cv_auc(t + ptx, y, g, seeds=(0, 1, 2)) if len(t) >= 5 else None
        clf_style = cv_auc(t + ptx, y, g, mode="style", stats=st + pst) if len(t) >= 5 else None
        res["conditions"][cond] = {
            "n_ok": len(rs), "n_err": sum(1 for r in rows if r["condition"] == cond and not r.get("case")),
            "rw_ratio": {"median": _r(np.median(ratios)), "mean": _r(np.mean(ratios)), "min": _r(min(ratios)), "max": _r(max(ratios)),
                         "within_15pct": sum(1 for x in ratios if 0.85 <= x <= 1.15)},
            "sent_ratio_median": _r(np.median(sl)),
            "style_gate_pass": sum(1 for x in gates if not x), "style_gate_fails": [x for x in gates if x],
            "marker_card_rate": marker_rates(t), "marker_card_rate_edited": marker_rates(ed),
            "heterogeneity_edited": heterogeneity(ed, cond),
            "auc_paired_tfidf": paired and {k: paired[k] for k in ("auc", "ci95", "top_pos")},
            "auc_paired_style": paired_style and {k: paired_style[k] for k in ("auc", "ci95", "coef")},
            "auc_vs_train_pool_tfidf": clf and {k: clf[k] for k in ("auc", "ci95", "top_pos")},
            "auc_vs_train_pool_style": clf_style and {k: clf_style[k] for k in ("auc", "ci95", "coef")},
            "writer_calls_mean": _r(np.mean([r.get("calls", 0) for r in rs])) if rs else None,
            "critic_rounds_failed_mean": _r(np.mean([r.get("critic_fails", 0) for r in rs])) if rs else None,
            "critic_all_pass": sum(1 for r in rs if r.get("all_pass")),
            "critic_failed_gates": Counter(g for r in rs for g in (r.get("failed") or [])),
            "verbatim_sentence_share": _r(np.mean([verbatim_share(a, c) for a, c in zip(x1c, cases)])) if rs else None,
            "read_names_trap": f"{sum(1 for a, c in zip(x1c, cases) if 'trap' in (c.get('reasoning') or {}).get('read', '').lower())}"
                               f"/{sum(1 for a in x1c if 'trap' in (a.get('reasoning') or {}).get('read', '').lower())} (C′/X1)",
            "weighing_opens_with_rule": sum(1 for c in cases if RULE_OPEN.search(sentences((c.get("reasoning") or {}).get("weighing", "") or "x")[0]
                                                                                    if sentences((c.get("reasoning") or {}).get("weighing", "")) else "")),
            "this_weighing_puts": sum(1 for c in cases if re.search(r"\bthis weighing puts\b", card_text(c), re.I)),
            "kept_fields_mean": _r(np.mean([len(r.get("kept_fields") or []) for r in rs])) if rs else None,
        }
    lo = {}
    for cond in conds:
        rs = [r for r in rows if r["condition"] == cond and r.get("case")]
        ed, base = [], []
        for r in rs:
            fa, fc = jfields(load(r["x1"])["case"]), jfields(r["case"])
            ed.append(" ".join(v for k, v in fc.items() if fa.get(k) != v))
            base.append(" ".join(fa[k] for k, v in fc.items() if k in fa and fa[k] != v))
        lo[cond] = log_odds(ed, base, prior_docs=ptx, min_df=2)["over_a"][:20]
    res["log_odds_edited_vs_x1_same_fields"] = lo
    (out / "pilot.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    for cond, v in res["conditions"].items():
        print("==", cond, {k: v[k] for k in ("n_ok", "n_err", "rw_ratio", "sent_ratio_median", "style_gate_pass", "writer_calls_mean",
                                              "critic_rounds_failed_mean", "critic_all_pass", "critic_failed_gates", "verbatim_sentence_share",
                                              "read_names_trap", "weighing_opens_with_rule", "this_weighing_puts", "kept_fields_mean")})
        print("   markers(card)", {k: round(x, 2) for k, x in v["marker_card_rate"].items() if x})
        print("   markers(edited)", {k: round(x, 2) for k, x in v["marker_card_rate_edited"].items() if x})
        print("   template grams (edited)", v["heterogeneity_edited"]["n_template_grams_df25"], v["heterogeneity_edited"]["top_template"][:8])
        if v["auc_vs_train_pool_tfidf"]:
            print("   AUC tfidf", round(v["auc_vs_train_pool_tfidf"]["auc"], 3), v["auc_vs_train_pool_tfidf"]["ci95"],
                  v["auc_vs_train_pool_tfidf"]["top_pos"][:8])
            print("   AUC style", round(v["auc_vs_train_pool_style"]["auc"], 3), v["auc_vs_train_pool_style"]["coef"])
            print("   PAIRED AUC tfidf", round(v["auc_paired_tfidf"]["auc"], 3), [round(x, 2) for x in v["auc_paired_tfidf"]["ci95"]],
                  v["auc_paired_tfidf"]["top_pos"][:8])
            print("   PAIRED AUC style", round(v["auc_paired_style"]["auc"], 3), v["auc_paired_style"]["coef"])
        print("   logodds", [(r["gram"], round(r["z"], 1), round(r["df_a"], 2), round(r["df_b"], 2)) for r in lo[cond][:12]])
    print("x1 markers", {k: round(x, 2) for k, x in res["x1_marker_card_rate"].items() if x})


# ------------------------------------------------------------------ flip back-flip wording and verdict support share
FLIP_CUES = {"the original": r"\bthe original\b", "again": r"\bagain\b", "no longer": r"\bno longer\b", "restor*": r"\brestor"}


def support_share(case: dict) -> float:
    """Share of considerations whose favors include the case's verdict."""
    v = case["verdict"]["choice"]
    ks = case.get("considerations") or []
    return sum(1 for k in ks if v in (k.get("favors") or [])) / max(1, len(ks))


def cmd_structure(args):
    """(1) wording of would_change items in flipped served cases vs corpus X1 items (R128); (2) share of considerations
    favoring the verdict, X1 vs C′ v1/v2 (R129). Code only."""
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res = {"flip_items": {}}
    cells = []
    for f in ARM_FILES:
        cells += json.load(open(ROOT / f))
    for arm in ("same_domain_flip", "transfer_flip", "flip_neighbor"):
        cs = [c for c in cells if c["arm"] == arm and c["x1"] in index() and load(c["x1"]).get("split") in ("train", "val")]
        random.Random(2).shuffle(cs)
        cs = cs[:300]
        items = [w for c in cs for w in (load(c["x2"])["case"].get("flip_conditions") or {}).get("would_change") or []]
        res["flip_items"][arm] = {"cells": len(cs), "wc_items_per_case": _r(len(items) / max(1, len(cs)), 2),
                                  **{k: _r(sum(1 for w in items if re.search(rx, w.get("if", "") + " " + w.get("why", ""), re.I))
                                           / max(1, len(items))) for k, rx in FLIP_CUES.items()}}
    x1items = [w for s_ in corpus_x1_ids(("train", "val")) for w in (load(s_)["case"].get("flip_conditions") or {}).get("would_change") or []]
    res["flip_items"]["corpus_x1"] = {"items": len(x1items), **{k: _r(sum(1 for w in x1items if re.search(rx, w.get("if", "") + " " + w.get("why", ""), re.I))
                                                                     / max(1, len(x1items)), 4) for k, rx in FLIP_CUES.items()}}
    rc = json.load(open(ROOT / "results/pairs-v1/eval-val/cells-val-revised-v2.json"))
    sh = {g: [support_share(load(c[k])["case"]) for c in rc] for g, k in (("x1", "x1"), ("v1", "v1_x2"), ("v2", "x2"))}
    res["support_share"] = {g: _r(np.mean(v)) for g, v in sh.items()}
    res["support_share"]["corpus_pool"] = _r(np.mean([support_share(load(s_)["case"]) for s_ in corpus_x1_ids(("train", "val"))]))
    res["support_share_auc"] = {g: _r(auc([1] * len(sh[g]) + [0] * len(sh["x1"]), [-x for x in sh[g]] + [-x for x in sh["x1"]]))
                                for g in ("v1", "v2")}
    trap = lambda c: "trap" in ((c.get("reasoning") or {}).get("read") or "").lower()
    ropen = lambda c: bool((ss := sentences((c.get("reasoning") or {}).get("weighing") or "")) and RULE_OPEN.search(ss[0]))
    res["conventions_28"] = {g: {"read_names_trap": sum(trap(load(c[k])["case"]) for c in rc),
                                 "weighing_opens_with_rule": sum(ropen(load(c[k])["case"]) for c in rc),
                                 "verbatim_sentence_share": _r(np.mean([verbatim_share(load(c["x1"])["case"], load(c[k])["case"]) for c in rc]))}
                             for g, k in (("x1", "x1"), ("v1", "v1_x2"), ("v2", "x2"))}
    pool_ids = corpus_x1_ids(("train", "val"))
    res["conventions_pool"] = {"n": len(pool_ids), "read_names_trap": _r(np.mean([trap(load(x)["case"]) for x in pool_ids]))}
    pilot = ROOT / "docs/proposals/revised-style-diversity-v1-pilot/drafts.jsonl"
    if pilot.exists():
        rows = [json.loads(line) for line in open(pilot)]
        res["support_share_pilot"] = {cnd: _r(np.mean([support_share(r["case"]) for r in rows if r["condition"] == cnd and r.get("case")]))
                                      for cnd in sorted({r["condition"] for r in rows})}
        res["support_share_pilot"]["x1"] = _r(np.mean([support_share(load(x)["case"]) for x in sorted({r["x1"] for r in rows})]))
    (out / "structure.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("baseline")
    b.add_argument("--cells", default="results/pairs-v1/eval-val/cells-val-revised-v2.json")
    b.add_argument("--out", default="results/analysis/style-diversity/baseline")
    b.add_argument("--pool", type=int, default=150)
    a = sub.add_parser("arms")
    a.add_argument("--n", type=int, default=80)
    a.add_argument("--out", default="results/analysis/style-diversity/arms")
    p = sub.add_parser("pilot")
    p.add_argument("--dir", default="docs/proposals/revised-style-diversity-v1-pilot")
    p.add_argument("--out", default="results/analysis/style-diversity/pilot")
    t = sub.add_parser("structure")
    t.add_argument("--out", default="results/analysis/style-diversity/structure")
    args = ap.parse_args(argv)
    {"baseline": cmd_baseline, "arms": cmd_arms, "pilot": cmd_pilot, "structure": cmd_structure}[args.cmd](args)


if __name__ == "__main__":
    main()
