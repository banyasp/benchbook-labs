"""Grouped bar charts (x = relationship, one bar per model, y = % correct) for the notebook pages (Claude, 2026-12-15;
Peter: "keep the tables but also add bar charts where applicable"). Computes every chart's numbers from saved files and
writes them into the pages, between markers, so the charts and their tables come from the same counts.

    PYTHONPATH=code python3 docs/site/build_barcharts.py            # all charts, all pages that carry a marker
    PYTHONPATH=code python3 docs/site/build_barcharts.py --check    # print the numbers, write nothing

Markers (any docs/site/*.html or docs/site/src/*.html):
    <figure class="bc" data-barchart data-bc="ID">…</figure>     chart spec (docs/site/barchart.js renders it)
    <!-- BC-TABLE ID START -->…<!-- BC-TABLE ID END -->           a generated table (only for charts whose table is new)

Intervals (whiskers), 95%, percentile, 4,000 X1-cluster bootstrap draws (eval.analysis.seed_var.cluster_ci, ratio
estimator, seed 0). A trained model run once adds the training-seed term N(0, sigma^2), sigma = 1.81 points (the M63
one-sided 95% upper bound, eval.analysis.seed_var.seed_sd("upper")); a base model has no seed term. No-choice replies
count as wrong. Unrelated (random) arm: never the key-scored `correct` (R137); each model against its own base policy's
F/K-prefilled no-case reference on the M48-far cells, with the -randfix / -m48rand extras (as eval.analysis.seed_ci).
No LLM call, no GPU, val only.
"""
from __future__ import annotations

import argparse
import html
import json
import re
from collections import defaultdict
from pathlib import Path

from eval.analysis.qwensft_vs_gen3_paired import EV, load, local, refs
from eval.analysis.seed_ci import EXTRAS, far_cells
from eval.analysis.seed_var import cluster_ci, seed_sd

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
SIG = seed_sd("upper")
CI_SFT = f"95% CI: X1-cluster bootstrap + training-seed term (SD {100 * SIG:.2f} pts, M63 upper bound)"
CI_BASE = "95% CI: X1-cluster bootstrap (base model: no training seed)"

ARMS10 = [("self", "own case"), ("neighbor", "neighbor"), ("noflip", "non-flip edit"), ("transfer", "transfer"),
          ("xd_neighbor", "cross-domain neighbor"), ("xd_noflip", "cross-domain non-flip"), ("revised", "revised (C′ v1)"),
          ("same_domain_flip", "same-domain flip"), ("flip_neighbor", "flip neighbor"), ("transfer_flip", "transfer flip")]


# ------------------------------------------------------------------ helpers
def ci(groups, oks, trained: bool):
    _, _, (lo, hi) = cluster_ci(groups, oks, SIG ** 2 if trained else 0.0)
    return round(100 * lo, 1), round(100 * hi, 1)


def run_arm_replies(run: str, field: str = "correct", with_extras: tuple = ()):
    """{arm: (x1 groups, 0/1)} from a run's samples (case arms; `field` == 1.0)."""
    out = defaultdict(lambda: ([], []))
    for suf in ("",) + with_extras:
        p = EV / (run + suf) / "samples.jsonl"
        if not p.exists():
            continue
        for r in load(run + suf):
            if r["phase"] == "random":
                continue
            g, y = out[r["phase"]]
            g.append(r["x1"]); y.append(1.0 if r.get(field) == 1.0 else 0.0)
    return out


def random_replies(run: str, ref: str, strict: bool = False):
    """Unrelated arm vs the base reference, M48-far cells, main run + extras (eval.analysis.seed_ci.run_cells);
    strict=True also counts a reply placed only by the loosened rule (`loosened` non-empty) as wrong."""
    far, R = far_cells(), refs(ref)
    g, y = [], []
    for suf in [""] + EXTRAS:
        if not (EV / (run + suf) / "samples.jsonl").exists():
            continue
        for r in load(run + suf):
            if r["phase"] != "random" or (r["x1"], r["x2"]) not in far or r["x1"] not in R:
                continue
            ok = local(r.get("translated_choice")) == R[r["x1"]]["ref"]
            if strict and r.get("loosened"):
                ok = False
            g.append(r["x1"]); y.append(float(ok))
    return g, y


def row(g, s, groups, oks, trained, **kw):
    lo, hi = ci(groups, oks, trained)
    return {"g": g, "s": s, "x": int(sum(oks)), "n": len(oks), "lo": lo, "hi": hi, **kw}


def spec(label, groups, series, rows, interval, y=None, **kw):
    return {"label": label, "y": y or {"label": "% correct"},
            "groups": [g if isinstance(g, dict) else {"key": g[0], "label": g[1]} for g in groups],
            "series": series, "rows": rows, "interval": interval, **kw}


# ------------------------------------------------------------------ briefing 2026-12-15
def brief_runs(models, arms=ARMS10):
    rows = []
    for skey, run, trained in models:
        A = run_arm_replies(run)
        for a, _ in arms:
            if a in A:
                rows.append(row(a, skey, *A[a], trained))
    return rows


def c_keyresults():
    series = [{"key": "gen3", "model": "gen3", "label": "Granite gen3 v1 (seed 0)"},
              {"key": "gen3first", "model": "gen3first", "label": "gen3-first 1-epoch"},
              {"key": "qwensft", "model": "qwensft", "label": "Qwen 3.5 9B SFT"}]
    rows = brief_runs([("gen3", "sft-gen3-v4minB", True), ("gen3first", "sft-gen3first1ep-v4minB", True),
                       ("qwensft", "qwensft-v4minB", True)])
    return spec("Percent correct per relationship: Granite gen3 v1, gen3-first 1-epoch and Qwen SFT (val)",
                ARMS10, series, rows, CI_SFT)


def c_seeds():
    series = [{"key": "s0", "model": "gen3", "label": "gen3 seed 0"},
              {"key": "s1", "model": "gen3", "label": "gen3 seed 1"},
              {"key": "gen3first", "model": "gen3first", "label": "gen3-first 1-ep"},
              {"key": "qwensft", "model": "qwensft", "label": "Qwen SFT"}]
    rows = brief_runs([("s0", "sft-gen3-v4minB", True), ("s1", "sft-gen3s1-v4minB", True),
                       ("gen3first", "sft-gen3first1ep-v4minB", True), ("qwensft", "qwensft-v4minB", True)])
    return spec("Percent correct per relationship: gen3 seed 0 and seed 1 (left and right aqua bars), gen3-first, Qwen SFT",
                ARMS10, series, rows, CI_SFT,
                legendNote="The two aqua bars in each group are gen3's two seeds: seed 0 left, seed 1 right.")


REVCOMP_ARMS = [("revised", "own case (C′ v2.1)"), ("revised_neighbor", "neighbor"), ("revised_noflip", "non-flip edit"),
                ("revised_transfer", "transfer"), ("revised_xd_neighbor", "cross-domain neighbor"),
                ("revised_xd_noflip", "cross-domain non-flip"), ("revised_same_domain_flip", "same-domain flip"),
                ("revised_transfer_flip", "transfer flip")]


REVCOMP_UNTRAINED = {"revised_transfer_flip": "held out of gen4's training (compositional holdout, eval-only)",
                     "revised_xd_neighbor": "not trained in gen4 (no revised cross-domain neighbor rows)",
                     "revised_xd_noflip": "not trained in gen4 (no revised cross-domain non-flip rows)"}


def _same_rows(new, old, keys, fields=None):
    """gen4 files (eval-val-gen4.json) carry base and gen3-1ep again: assert they equal the M60 files' numbers."""
    for k in keys:
        a, b = new["models"][k], old["models"][k]
        a = a.get("by_relationship", a); b = b.get("by_relationship", b)
        if fields:   # style-swap files: the totals only (the M60 file also had a row for the no-trace cell)
            a, b = {f: a[f] for f in fields}, {f: b[f] for f in fields}
        # `missing` is left out: the M60 file listed the no-trace cells as missing before M66 set them out of set
        drop = lambda d: {k: (drop(v) if isinstance(v, dict) else v) for k, v in d.items() if k != "missing"}
        strip = lambda d: json.dumps(drop(d), sort_keys=True, default=str).replace(", ", ",")
        assert strip(a) == strip(b), f"{k}: gen4 file differs from the M60 file"


def c_revcomp(which: str):
    """which = 'rev' (accuracy on the revised cell) or 'twin' (its original twin); rows of results/revcomp/v1/eval-val-gen4.json
    (base, gen3-1ep as results/revcomp/v1/eval-val.json, asserted equal; + gen4, its twins from sft-gen4-v4minB)."""
    J0 = json.loads((ROOT / "results/revcomp/v1/eval-val-gen4.json").read_text())
    _same_rows(J0, json.loads((ROOT / "results/revcomp/v1/eval-val.json").read_text()), ("base", "gen3-1ep"))
    J = J0["models"]
    series = [{"key": "base", "model": "base", "label": "base Granite"},
              {"key": "gen3first", "model": "gen3first", "label": "gen3-first 1-epoch"},
              {"key": "gen4", "model": "gen4", "label": "gen4 (gen3-first + 196 revised rows)"}]
    rows = []
    for skey, mkey, trained in (("base", "base", False), ("gen3first", "gen3-1ep", True), ("gen4", "gen4", True)):
        for a, _ in REVCOMP_ARMS:
            e = J[mkey]["by_relationship"].get(a)
            if not e:
                continue
            g, y = [], []
            for r in e["rows"]:
                k = r["k"] if which == "rev" else r["k_twin"]
                c = round((r["acc"] if which == "rev" else r["twin_acc"]) * k)
                g += [r["x1"]] * k; y += [1.0] * c + [0.0] * (k - c)
            want = e["revised_correct"] if which == "rev" else e["twin_correct"]
            assert [int(sum(y)), len(y)] == list(want), (mkey, a, which, sum(y), len(y), want)
            r = row(a, skey, g, y, trained, note=f"{e['cells']} cells, {e['x1s']} X1s")
            if skey == "gen4" and which == "rev" and a in REVCOMP_UNTRAINED:
                r.update(star=True, note=r["note"] + " · * " + REVCOMP_UNTRAINED[a])
            rows.append(r)
    t = "revised cells (key = C′'s verdict or the flip's then)" if which == "rev" else "original twins (same X1, original case)"
    return spec(f"Percent correct per relationship on the {t}: base Granite, gen3-first 1-epoch and gen4",
                REVCOMP_ARMS, series, rows, "95% CI: X1-cluster bootstrap; gen3-first and gen4 add the training-seed term (SD 1.81 pts)",
                legendNote="* gen4 bars on relationships gen4 was not trained on (hover)." if which == "rev" else None)


SS_ARMS = [("styleswap_self", "own case"), ("styleswap_neighbor", "neighbor"), ("styleswap_noflip", "non-flip edit"),
           ("styleswap_transfer", "transfer"), ("styleswap_xd_neighbor", "cross-domain neighbor"),
           ("styleswap_xd_noflip", "cross-domain non-flip"), ("styleswap_same_domain_flip", "same-domain flip"),
           ("styleswap_transfer_flip", "transfer flip"), ("all", "all")]


def c_styleswap(which: str):
    """which = 'probe' (twin rewritten in the revised editor's voice) or 'control' (the twin unedited)."""
    J0 = json.loads((ROOT / "results/revcomp/styleswap/eval-val-gen4.json").read_text())
    _same_rows(J0, json.loads((ROOT / "results/revcomp/styleswap/eval-val.json").read_text()), ("base", "gen3-1ep"),
               fields=("all", "by_arm", "det_high", "det_low"))
    J = J0["models"]
    series = [{"key": "base", "model": "base", "label": "base Granite"},
              {"key": "gen3first", "model": "gen3first", "label": "gen3-first 1-epoch"},
              {"key": "gen4", "model": "gen4", "label": "gen4"}]
    rows = []
    for skey, mkey, trained in (("base", "base", False), ("gen3first", "gen3-1ep", True), ("gen4", "gen4", True)):
        m = J[mkey]
        for a, _ in SS_ARMS:
            rs = [r for r in m["rows"] if (a == "all" or r["arm"] == a) and r.get(which)]
            g, y = [], []
            for r in rs:
                c, k = r[which]
                g += [r["x1"]] * int(k); y += [1.0] * int(c) + [0.0] * int(k - c)
            want = (m["all"] if a == "all" else m["by_arm"][a])[which]
            assert f"{int(sum(y))}/{len(y)}" == want, (mkey, a, which, sum(y), len(y), want)
            rows.append(row(a, skey, g, y, trained))
    t = "probes (original twin rewritten in the revised editor's voice, original key)" if which == "probe" else "controls (the same twins, unedited)"
    return spec(f"Percent correct on the style-swap {t}: base Granite, gen3-first 1-epoch and gen4",
                [(k, l) for k, l in SS_ARMS], series, rows,
                "95% CI: X1-cluster bootstrap; gen3-first and gen4 add the training-seed term (SD 1.81 pts)")


BASES_ARMS = ARMS10 + [{"key": "random", "label": "unrelated (own base ref)", "star": True,
                         "note": "different reference: each model against its OWN base no-case verdict (base Granite's "
                                 "for Granite, base Qwen's for Qwen); base Granite's 240 replies include its -randfix / "
                                 "-m48rand reruns, base Qwen's come from its main run"},
                        ("control", "no case"), ("distinguished", "distinguished"), ("hardneg", "hard negative")]


def bases_rows():
    """base Granite (base-v4B, 0 loosened) vs base Qwen (qwenraw-v4B) without loosening (correct_without_loosened) and loosened*
    (correct). distinguished / hard negatives from the -gen2dist runs; unrelated vs each model's own base reference."""
    rows = []
    for skey, run, field, ref, strict in (("granite", "base-v4B", "correct", "granite", False),
                                          ("qwen", "qwenraw-v4B", "correct_without_loosened", "qwen", True),
                                          ("qwenL", "qwenraw-v4B", "correct", "qwen", False)):
        A = run_arm_replies(run, field)
        D = run_arm_replies(run + "-gen2dist", field)
        for a in [g["key"] if isinstance(g, dict) else g[0] for g in BASES_ARMS]:
            if a == "random":
                g, y = random_replies(run, ref, strict=strict)
            elif a in ("distinguished", "hardneg"):
                g, y = D.get(a, ([], []))
            else:
                g, y = A.get(a, ([], []))
            if y:
                rows.append(row(a, skey, g, y, False))
    return rows


def c_bases():
    series = [{"key": "granite", "model": "base", "label": "base Granite 4.2 8B"},
              {"key": "qwen", "model": "base-qwen", "label": "base Qwen 3.5 9B, no loosening"},
              {"key": "qwenL", "model": "base-qwen", "label": "base Qwen 3.5 9B, loosened*", "mark": "*"}]
    return spec("Percent correct per relationship, base Granite vs base Qwen (val); base Qwen without and with the loosened "
                "omitted-option-list rule (marked *)", BASES_ARMS, series, bases_rows(), CI_BASE,
                legendNote="Two orange bars per group: no loosening left, loosened* right.")


def t_bases(sp):
    R = {(r["g"], r["s"]): r for r in sp["rows"]}
    cell = lambda r: f'{r["x"]}/{r["n"]} ({100 * r["x"] / r["n"]:.1f}%)' if r else "–"
    out = ['<table class="stack"><thead><tr><th>relationship</th><th class="n">base Granite</th>'
           '<th class="n">base Qwen, no loosening</th><th class="n">base Qwen, loosened*</th></tr></thead><tbody>']
    for g in sp["groups"]:
        k, st = g["key"], "*" if g.get("star") else ""
        out.append(f'<tr><td>{html.escape(g["label"])}{st}</td><td class="n" data-l="base Granite">{cell(R.get((k, "granite")))}{st}</td>'
                   f'<td class="n" data-l="base Qwen, no loosening">{cell(R.get((k, "qwen")))}{st}</td>'
                   f'<td class="n" data-l="base Qwen, loosened*">{cell(R.get((k, "qwenL")))}*</td></tr>')
    out.append("</tbody></table>")
    out.append('<p class="note">* Loosened column: includes replies placed by the loosened omitted-option-list rule. '
               '* Unrelated row: ' + html.escape(next(g["note"] for g in sp["groups"] if g.get("star"))) + ".</p>")
    return "".join(out)


# ------------------------------------------------------------------ results.html / frontier.html (from the files they cite)
EXT = " (extension arm: never trained on)"


def ext_groups(pairs):
    """Chart groups from (key, table label); a trailing '*' in the TABLE marks an extension arm. In the charts the
    asterisk means 'not comparable to its neighbours' (Peter, 2026-12-15), so it moves into the tooltip's full name."""
    return [{"key": k, "label": l.rstrip("*"), **({"full": l.rstrip("*") + EXT} if l.endswith("*") else {})} for k, l in pairs]


def md_table(path: Path, heading: str | None = None):
    """First markdown table after `heading` (or the first in the file): (header cells, {first cell: row cells})."""
    lines = path.read_text().splitlines()
    i = 0
    if heading:
        i = next(k for k, l in enumerate(lines) if l.strip().startswith(heading))
    while not lines[i].startswith("|"):
        i += 1
    cells = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
    head = cells(lines[i])
    rows = {}
    for l in lines[i + 2:]:
        if not l.startswith("|"):
            break
        c = cells(l)
        rows[c[0]] = c
    return head, rows


SEEDCI_ARMS = [("self", "own case"), ("neighbor", "in-domain neighbor"), ("transfer", "cross-domain transfer"),
               ("xd_neighbor", "cross-domain neighbor"), ("noflip", "non-flip edit"), ("xd_noflip", "cross-domain non-flip"),
               ("revised", "revised C′ (v1)"), ("same_domain_flip", "in-domain flip"), ("flip_neighbor", "flip-neighbor"),
               ("transfer_flip", "flip-transfer"), ("random", "unrelated (vs base ref)"), ("distinguished", "distinguished"),
               ("hardneg", "hard negative")]
SEEDCI_MODELS = [("base", "base"), ("gen3", "gen3"), ("gen3first", "gen3first"), ("qwensft", "qwensft"), ("gen4", "gen4")]


def loosened_arms(runs) -> set:
    """Arms where any counted reply of these runs (+ extras; unrelated: M48-far cells) was placed by the loosened rule."""
    far, out = far_cells(), set()
    for run in runs:
        for suf in [""] + EXTRAS:
            if (EV / (run + suf) / "samples.jsonl").exists():
                for r in load(run + suf):
                    if r.get("loosened") and (r["phase"] != "random" or (r["x1"], r["x2"]) in far):
                        out.add(r["phase"])
    return out


def c_seedci():
    """results/pairs-v1/eval-val/seed-ci/seed-ci.json (eval.analysis.seed_ci, M63): accuracy and total intervals.
    Asterisk (loosened rule) where a counted reply relied on it."""
    J = json.loads((EV / "seed-ci/seed-ci.json").read_text())
    sd = J["sigma_seed_upper95_pts"]
    series, rows = [], []
    for key, model in SEEDCI_MODELS:
        m = J["models"][key]
        series.append({"key": key, "model": model, "label": m["label"]})
        loose = loosened_arms(m["runs"])
        for a, _ in SEEDCI_ARMS:
            e = m["arms"].get(a)
            if not e:
                continue
            r = {"g": a, "s": key, "n": e["n"], "p": round(e["acc"], 1), "lo": round(e["ci_total"][0], 1),
                 "hi": round(e["ci_total"][1], 1)}
            if e["seeds"] == 1:
                r["x"] = round(e["acc"] * e["n"] / 100)
            else:
                r["note"] = "mean of 2 seeds: " + ", ".join(f"seed {i} {p:.1f}%" for i, p in enumerate(e["per_seed"]))
            if m["kind"] == "base":
                r["ci"] = "95% CI: X1-cluster bootstrap (base model: no training seed)"
            if a == "random" and key == "qwensft":
                r.update(star=True, note="different reference: scored against base Qwen's F/K-prefilled no-case "
                         "verdict; the Granite models against base Granite's")
            if a in loose:
                r["star"] = True
                r["note"] = (r.get("note", "") + " · " if r.get("note") else "") + "* includes replies placed by the loosened omitted-option-list rule"
            rows.append(r)
    return spec("Percent correct per relationship with seed-aware intervals (val, M63): base Granite, "
                "gen3 v1 (mean of 2 seeds), gen3-first 1 epoch, Qwen 3.5 9B SFT, gen4 (1 seed)", SEEDCI_ARMS, series, rows,
                f"95% CI: X1-cluster bootstrap + training-seed term (SD {sd:.2f} pts, M63 upper bound; seed SD / √2 for the 2-seed mean; none for base)")


def t_seedci(sp):
    R = {(r["g"], r["s"]): r for r in sp["rows"]}
    notes = []
    out = ['<div class="scroll"><table class="stack"><thead><tr><th>Relationship</th><th class="n">Replies</th>'
           + "".join(f'<th class="n">{html.escape(s["label"])}</th>' for s in sp["series"]) + "</tr></thead><tbody>"]
    for g in sp["groups"]:
        k = g["key"]
        n = next((R[(k, s["key"])]["n"] for s in sp["series"] if (k, s["key"]) in R), "")
        tds = []
        for s in sp["series"]:
            r = R.get((k, s["key"]))
            tds.append(f'<td class="n" data-l="{html.escape(s["label"])}">' +
                       (f'{r["p"]:.1f}{"*" if r.get("star") else ""} [{r["lo"]:.1f}, {r["hi"]:.1f}]' if r else "–") + "</td>")
            if r and r.get("star"):
                notes.append(f'{html.escape(s["label"])}, {html.escape(g["label"])}: {html.escape(r["note"].lstrip("* "))}')
        out.append(f'<tr><td>{html.escape(g["label"])}</td><td class="n" data-l="Replies">{n}</td>{"".join(tds)}</tr>')
    out.append("</tbody></table></div>")
    if notes:
        out.append('<p class="note">* ' + "; ".join(notes) + ".</p>")
    return "".join(out)


M50_ROWS = [("self", "Own case", "self"), ("neighbor", "In-domain neighbor", "neighbor"),
            ("transfer", "Cross-domain transfer", "transfer"), ("xd_neighbor", "Cross-domain neighbor*", "xd_neighbor"),
            ("noflip", "Non-flip edit", "noflip"), ("xd_noflip", "Cross-domain non-flip*", "xd_noflip"),
            ("revised", "Revised C′", "revised"), ("same_domain_flip", "In-domain flip", "same_domain_flip"),
            ("flip_neighbor", "Flip-neighbor*", "flip_neighbor"), ("transfer_flip", "Flip-transfer", "transfer_flip"),
            ("dist", "Distinguished (choice)", "distinguished (choice)"),
            ("dist_strict", "Distinguished (strict)", "distinguished (strict)"),
            ("hardneg", "Hard negatives", "hardneg"),
            ("random", "Unrelated (vs base ref)", "unrelated (vs base no-case ref, far cells)")]


def c_m50():
    """results.html 'gen3 against gen2, per relationship': results/pairs-v1/eval-val/m50-gen3.md (counts; scoring as
    when M50 ran, before the v5.1 rescore; no per-model interval in the source)."""
    head, rows = md_table(EV / "m50-gen3.md")
    cols = {"base + case": ("base", "base", "Base + case"), "gen1": ("gen1", "gen1", "gen1"),
            "gen2": ("gen2", "gen2", "gen2"), "gen3": ("gen3", "gen3", "gen3")}
    series = [{"key": k, "model": m, "label": l} for k, m, l in cols.values()]
    out = []
    for g, _, src in M50_ROWS:
        c = rows[src]
        for j, h_ in enumerate(head):
            if h_ in cols:
                m = re.match(r"(\d+)/(\d+)", c[j])
                out.append({"g": g, "s": cols[h_][0], "x": int(m.group(1)), "n": int(m.group(2))})
    return spec("Percent correct per relationship: base Granite + case, gen1, gen2, gen3 (val, M50)",
                ext_groups([(g, l) for g, l, _ in M50_ROWS]), series, out, None,
                legendNote="No whiskers: the source table (m50-gen3.md) has no per-model interval; seed-aware intervals for the v5.1 rescore are in the chart above.")


M17_ROWS = [("control", "No case"), ("self", "Own case"), ("revised", "Revised case"), ("neighbor", "In-domain neighbor"),
            ("noflip", "Non-flip edit"), ("transfer", "Cross-domain transfer"), ("xd_neighbor", "Cross-domain neighbor*"),
            ("xd_noflip", "Cross-domain non-flip edit*"), ("same_domain_flip", "In-domain flip"),
            ("flip_neighbor", "Flip-neighbor*"), ("transfer_flip", "Flip-transfer")]
M17_REPLIES = {"control": 244, "self": 244, "revised": 120, "neighbor": 180, "noflip": 148, "transfer": 156,
               "xd_neighbor": 128, "xd_noflip": 84, "same_domain_flip": 272, "flip_neighbor": 192, "transfer_flip": 172}


def c_m17():
    """results.html 'Per relationship: base vs SFT gen1': results/pairs-v1/eval-val/m17-report.json, correct_text
    (X1-averaged %, 95% family bootstrap, as the table)."""
    J = json.loads((EV / "m17-report.json").read_text())
    series = [{"key": "base", "model": "base", "label": "Base"},
              {"key": "sft-ckpt300", "model": "gen1-ck300", "label": "SFT ckpt-300"},
              {"key": "sft-final", "model": "gen1", "label": "SFT final (gen1)"}]
    rows = []
    for s in series:
        for a, _ in M17_ROWS:
            e = J[f"{s['key']}|{a}"]["correct_text"]
            rows.append({"g": a, "s": s["key"], "p": round(100 * e["m"], 1), "n": M17_REPLIES[a],
                         "lo": round(100 * e["lo"], 1), "hi": round(100 * e["hi"], 1)})
    return spec("Percent correct per relationship: base Granite, SFT gen1 ckpt-300 and final (val, M17, scoring v4)",
                ext_groups(M17_ROWS), series, rows, "95% CI: family bootstrap of X1-averaged accuracy (M17; no training-seed term)")


GRPO = [("follows", "Follows arms", [79.8, 80.9, 89.9, 92.4, 96.3, 95.2]),
        ("same_domain_flip", "In-domain flip", [0.0, 3.0, 65.2, 75.8, 92.4, 93.2]),
        ("transfer_flip", "Flip-transfer", [0.0, 3.0, 65.0, 64.0, 82.0, 85.0]),
        ("control", "No case (choice right)", [48.3, None, 54.2, 55.0, 60.0, 62.5])]


def c_grpo():
    """results.html 'The three GRPO pilots': the table's own values (docs/CATCHUP-2026-12-06.md §4); no interval there."""
    src = (ROOT / "docs/CATCHUP-2026-12-06.md").read_text()
    series = [{"key": "base", "model": "base", "label": "Base (SFT prompt)"},
              {"key": "rlbase", "model": "rl-base", "label": "RL from base (M27)"},
              {"key": "ck100", "model": "gen1-ck100", "label": "SFT ckpt-100"},
              {"key": "ck100rl", "model": "gen1-ck100-rl", "label": "ckpt-100 + 24 RL steps (M28)"},
              {"key": "final", "model": "gen1", "label": "SFT final"},
              {"key": "finalrl", "model": "gen1-rl", "label": "final + RL (M24)†"}]
    rows = []
    for g, _, vals in GRPO:
        for s, v in zip(series, vals):
            if v is not None:
                assert f"{v:.1f}" in src, (g, s["key"], v)   # every value appears in the cited source
                r = {"g": g, "s": s["key"], "p": v}
                if s["key"] == "rlbase":
                    r.update(star=True, note="different prompt: RL from base used the checklist prompt (v4chkex), not "
                             "the SFT prompt; its prompt-matched baseline is follows 76.7, in-domain flip 2.3, "
                             "flip-transfer 9.0")
                if s["key"] == "finalrl":
                    r["note"] = "† 14 effective RL steps, not 24 (resume bug, R102)"
                rows.append(r)
    return spec("Outcome % per relationship group: the three GRPO pilots (30-trace val subset, k = 4)",
                [(g, l) for g, l, _ in GRPO], series, rows, None, y={"label": "outcome %"},
                legendNote="No whiskers: the source table has no intervals (about ±8–10 points at this n).")


M34_ROWS = [("No case", "No case"), ("Own case", "Own case"), ("Non-flip edit", "Non-flip edit"),
            ("Cross-domain transfer", "Cross-domain transfer"), ("In-domain flip", "In-domain flip"),
            ("Flip-neighbor*", "Flip-neighbor*"), ("Flip-transfer", "Flip-transfer")]


def c_m34(which: str):
    """frontier.html M34 tables: results/pairs-v1/eval-val/m34-{haiku,qwen}-common-report.md, text-corrected choice
    accuracy (X1-averaged %, 95% family bootstrap)."""
    path = EV / f"m34-{which}-common-report.md"
    head, rows = md_table(path, "## Choice accuracy, text-corrected")
    want = ([("base", "base", "base Granite"), ("sft-final", "gen1", "SFT final"), ("luna", "luna", "GPT-6 Luna"),
             ("haiku", "haiku", "Claude Haiku 5.5")] if which == "haiku" else
            [("base", "base", "base Granite (v4)"), ("sft-final", "gen1", "SFT final (v4)"),
             ("haiku", "haiku", "Claude Haiku 5.5 (v4)"), (next(h_ for h_ in head if "qwen" in h_.lower()), "qwen-guided", "Qwen 3.5 9B (guided)")])
    series = [{"key": c, "model": m, "label": l} for c, m, l in want]
    out = []
    for g, src in M34_ROWS:
        c = rows[src]
        n = int(c[1])
        for col, _, _ in want:
            m = re.match(r"([\d.]+) \[([\d.]+), ([\d.]+)\]", c[head.index(col)])
            r = {"g": g, "s": col, "p": float(m.group(1)), "n": n, "lo": float(m.group(2)), "hi": float(m.group(3))}
            if which == "qwen" and col == want[-1][0]:
                r.update(star=True, note="different prompt scaffold: Qwen ran the guided scaffold (prose steps, then a "
                         "verdict block); base Granite, SFT final and Haiku ran v4, so scaffold and model are confounded")
            out.append(r)
    return spec(f"Text-corrected choice accuracy per relationship (val, M34{', Qwen guided scaffold' if which == 'qwen' else ''})",
                ext_groups(M34_ROWS), series, out, "95% CI: family bootstrap of X1-averaged accuracy (M34)",
                legendNote="All bars: only the samples every model in the table answered (Haiku refusals removed)."
                + (" * Qwen ran another prompt scaffold (hover a bar)." if which == "qwen" else ""))


# ------------------------------------------------------------------ gen4 ablation (M60 "gen4 results", 2026-12-15)
GEN4_ARMS = SEEDCI_ARMS + [{"key": "control", "label": "no case (control)", "star": True,
                            "note": "different metric: key-scored choice with no case served; both adapters were trained "
                                    "without no-case rows and write no scorable verdict on almost every reply (O47)"}]


def _control(run):
    g, y = [], []
    for r in load(run):
        if r["phase"] == "control":
            g.append(r["x1"]); y.append(1.0 if r.get("correct") == 1.0 else 0.0)
    return g, y


def c_gen4():
    """gen4 vs gen3-first 1-epoch per relationship: seed-ci.json (eval.analysis.seed_ci --gen4, M63) for every case arm
    (unrelated vs the base no-case reference, M48-far cells; distinguished / hard negatives from -gen2dist), the no-case
    control from the main runs' samples (key-scored)."""
    J = json.loads((EV / "seed-ci/seed-ci.json").read_text())
    P = J["paired"]["gen4-gen3first"]
    series = [{"key": "gen3first", "model": "gen3first", "label": "gen3-first 1-epoch (2,059 rows)"},
              {"key": "gen4", "model": "gen4", "label": "gen4 (+196 revised rows)"}]
    rows = []
    for key, run in (("gen3first", "sft-gen3first1ep-v4minB"), ("gen4", "sft-gen4-v4minB")):
        m = J["models"][key]
        for a, _ in SEEDCI_ARMS:
            e = m["arms"].get(a)
            if not e:
                continue
            r = {"g": a, "s": key, "n": e["n"], "x": round(e["acc"] * e["n"] / 100), "lo": round(e["ci_total"][0], 1),
                 "hi": round(e["ci_total"][1], 1)}
            if a in P and key == "gen4":
                d = P[a]
                r["note"] = (f"gen4 − gen3-first {d['diff']:+.1f} pts, X1-only [{d['ci_x1'][0]:+.1f}, {d['ci_x1'][1]:+.1f}], "
                             f"+ seed [{d['ci_total_upper'][0]:+.1f}, {d['ci_total_upper'][1]:+.1f}]")
            if a == "random":
                r.update(star=True, note=(r.get("note", "") + " · " if r.get("note") else "") +
                         "* scored against base Granite's F/K-prefilled no-case verdict (R118), 60 M48-far cells, not the key")
            rows.append(r)
        g, y = _control(run)
        rows.append(row("control", key, g, y, True, star=True,
                        note="* key-scored, no case served; most replies carry no scorable verdict"))
    return spec("gen4 ablation: percent correct per relationship, gen3-first 1-epoch vs gen4 (val, one seed each)",
                GEN4_ARMS, series, rows, f"95% CI: X1-cluster bootstrap + training-seed term (SD {J['sigma_seed_upper95_pts']:.2f} pts, M63 upper bound)",
                legendNote="* not % correct against the key in the usual sense (hover). Paired differences with intervals: hover a gen4 bar, or the table.")


def t_gen4(sp):
    J = json.loads((EV / "seed-ci/seed-ci.json").read_text())
    P = J["paired"]["gen4-gen3first"]
    R = {(r["g"], r["s"]): r for r in sp["rows"]}
    cell = lambda r: (f'{r["x"]}/{r["n"]} ({100 * r["x"] / r["n"]:.1f}%{"*" if r.get("star") else ""}) '
                      f'[{r["lo"]:.1f}, {r["hi"]:.1f}]') if r else "–"
    out = ['<div class="scroll"><table class="stack"><thead><tr><th>relationship</th><th class="n">gen3-first 1-epoch</th>'
           '<th class="n">gen4</th><th class="n">gen4 − gen3-first (pts)</th><th class="n">X1 only</th>'
           '<th class="n">+ seed (upper)</th></tr></thead><tbody>']
    for g in sp["groups"]:
        k = g["key"]
        d = P.get(k)
        dd = ([f'{d["diff"]:+.1f}', f'[{d["ci_x1"][0]:+.1f}, {d["ci_x1"][1]:+.1f}]',
               f'[{d["ci_total_upper"][0]:+.1f}, {d["ci_total_upper"][1]:+.1f}]'] if d else ["–", "–", "–"])
        out.append(f'<tr><td>{html.escape(g["label"])}</td><td class="n" data-l="gen3-first">{cell(R.get((k, "gen3first")))}</td>'
                   f'<td class="n" data-l="gen4">{cell(R.get((k, "gen4")))}</td>'
                   + "".join(f'<td class="n" data-l="{h_}">{v}</td>' for h_, v in zip(("difference", "X1 only", "+ seed"), dd))
                   + "</tr>")
    out.append("</tbody></table></div>")
    out.append('<p class="note">* Unrelated: scored against base Granite\'s F/K-prefilled no-case verdict on the 60 M48-far '
               'cells (R118), never the key (R137). * No case: key-scored with no case served; gen3-first writes no verdict '
               'on 242 of 244 replies, gen4 on 209 (both trained without no-case rows). Intervals: 95% X1-cluster bootstrap + '
               f'training-seed term (SD {J["sigma_seed_upper95_pts"]:.2f} pts, M63 upper bound; estimated from gen3\'s two seeds, '
               'assumed to hold for gen4). One seed each: gen4 and gen3-first also differ in schedule length (282 vs 258 steps) '
               'and in where each original row falls in the order, not only in the 196 revised rows.</p>')
    return "".join(out)


def c_gen4_flag():
    """Flip relationships split by the R123 back-flip audit flag: results/pairs-v1/eval-val/gen4-ablation/revcomp-paired.json
    (eval.analysis.gen4_revcomp_paired; counts as eval.analysis.flip_flag_split)."""
    J = json.loads((EV / "gen4-ablation/revcomp-paired.json").read_text())["flip_by_flag"]
    groups = []
    for arm, lab in (("same_domain_flip", "in-domain flip"), ("flip_neighbor", "flip-neighbor"), ("transfer_flip", "flip-transfer")):
        for fl, fl_l in (("clean", "clean"), ("flagged", "flagged*")):
            groups.append({"key": f"{arm} {fl}", "label": f"{lab}, {fl_l}",
                           **({"full": f"{lab}, flagged: the audit found no back-flip condition stated in X1's facts (R123, O69)"} if fl == "flagged" else {})})
    series = [{"key": "gen3first", "model": "gen3first", "label": "gen3-first 1-epoch"}, {"key": "gen4", "model": "gen4", "label": "gen4"}]
    rows = []
    for gr in groups:
        e = J[gr["key"]]
        for sk, mk in (("gen3first", "gen3first"), ("gen4", "gen4")):
            r = {"g": gr["key"], "s": sk, "x": e[mk][0], "n": e[mk][1]}
            if sk == "gen4":
                r["note"] = (f"gen4 − gen3-first {e['diff']:+.1f} pts, X1-only [{e['ci_x1'][0]:+.1f}, {e['ci_x1'][1]:+.1f}], "
                             f"+ seed [{e['ci_total_upper'][0]:+.1f}, {e['ci_total_upper'][1]:+.1f}]; {e['cells']} cells, {e['x1s']} X1s")
            rows.append(r)
    return spec("Flip relationships split by the R123 back-flip audit: gen3-first 1-epoch vs gen4 (val)", groups, series, rows,
                None, legendNote="No whiskers here; the paired difference and its interval are in each gen4 bar's tooltip. "
                "* flagged = the back-flip condition is not stated in X1's facts, so the key's flip-back is not established.")


CHARTS = {
    "results-seedci": c_seedci,
    "results-m50": c_m50,
    "results-m17": c_m17,
    "results-grpo": c_grpo,
    "frontier-haiku": lambda: c_m34("haiku"),
    "frontier-qwen": lambda: c_m34("qwen"),
    "brief-keyresults": c_keyresults,
    "brief-seeds": c_seeds,
    "brief-revcomp-rev": lambda: c_revcomp("rev"),
    "brief-revcomp-twin": lambda: c_revcomp("twin"),
    "brief-styleswap-probe": lambda: c_styleswap("probe"),
    "brief-styleswap-control": lambda: c_styleswap("control"),
    "brief-bases": c_bases,
    "brief-gen4": c_gen4,
    "brief-gen4-flag": c_gen4_flag,
}
TABLES = {"brief-bases": t_bases, "results-seedci": t_seedci, "brief-gen4": t_gen4}


# ------------------------------------------------------------------ write into pages
def figure(cid, sp):
    js = json.dumps(sp, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<figure class="bc" data-barchart data-bc="{cid}"><script type="application/json">{js}</script></figure>'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    pages = sorted(SITE.glob("*.html")) + sorted((SITE / "src").glob("*.html"))
    texts = {p: p.read_text() for p in pages}
    wanted = {cid for t in texts.values() for cid in re.findall(r'data-bc="([^"]+)"', t)}
    wanted |= {cid for t in texts.values() for cid in re.findall(r"<!-- BC-TABLE (\S+) START", t)}
    if a.check:
        wanted = set(CHARTS)
    for cid in sorted(wanted):
        if a.only and cid not in a.only:
            continue
        if cid not in CHARTS:
            print("unknown chart id", cid); continue
        sp = CHARTS[cid]()
        print(f"== {cid}: {len(sp['groups'])} groups x {len(sp['series'])} series")
        for r in sp["rows"]:
            p = r["p"] if r.get("p") is not None else 100 * r["x"] / r["n"]
            print(f"   {r['g']:<28} {r['s']:<12} {str(r.get('x', '')):>4}/{str(r.get('n', '')):<4} {p:5.1f}  [{r.get('lo')}, {r.get('hi')}]")
        if a.check:
            continue
        for p, t in texts.items():
            t2 = re.sub(rf'<figure class="bc" data-barchart data-bc="{re.escape(cid)}">.*?</figure>',
                        lambda m: figure(cid, sp), t, flags=re.S)
            if cid in TABLES:
                t2 = re.sub(rf"(<!-- BC-TABLE {re.escape(cid)} START -->).*?(<!-- BC-TABLE {re.escape(cid)} END -->)",
                            lambda m: m.group(1) + TABLES[cid](sp) + m.group(2), t2, flags=re.S)
            texts[p] = t2
    if not a.check:
        for p in pages:
            if texts[p] != p.read_text():
                p.write_text(texts[p]); print("wrote", p.relative_to(ROOT))


if __name__ == "__main__":
    main()
