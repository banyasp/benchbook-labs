"""Build docs/site/results-pack.html (Claude subagent, 2026-12-18): the results pack as a notebook page.

The prose (findings, surprises, paper claims, caveats, checks) is docs/paper/RESULTS-PACK-20261218.md rendered to HTML, so
the page and the pack cannot drift; the interactive sections (replication table, accuracy bars with per-relationship
drill-down and sample ids, copying stacks, parse paths, relation-label confusion, strata, read replies) are drawn by
docs/site/results-pack.js from xdata/results-pack/{results-pack,reads}.json. Run apply_nav.py afterwards.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.results_pack_page && python3 docs/site/apply_nav.py
"""
from __future__ import annotations

import html
import json
import re

import markdown

from eval.analysis import results_pack_common as rc

ROOT = rc.ROOT
SITE = ROOT / "docs/site"
MD = ROOT / "docs/paper/RESULTS-PACK-20261218.md"


def section(md, start, stop=None):
    a = md.index(start)
    b = md.index(stop, a + 1) if stop else len(md)
    return md[a:b]


def tagify(h):
    rep = {"VERIFIED": '<span class="lab lv">VERIFIED</span>', "INFERRED": '<span class="lab li">INFERRED</span>',
           "RECORD": '<span class="lab lr">RECORD</span>', "CLAUDE-READ": '<span class="lab lc">CLAUDE-READ</span>'}
    for k, v in rep.items():
        h = re.sub(r"\b" + k + r"\b", v, h)
    return h


def md2(x):
    return tagify(markdown.markdown(x, extensions=["tables"]))


def main():
    md = MD.read_text()
    P = json.loads((rc.DATA / "results-pack.json").read_text())
    intro = section(md, "**Labels.**", "**Sources.**")
    status = section(md, "**Sources.**", "---")
    findings = section(md, "## 1. Findings", "## 2. Surprises")
    surprises = section(md, "## 2. Surprises", "## 3. Ready-to-use")
    paper = section(md, "## 3. Ready-to-use", "## 4. Caveats")
    caveats = section(md, "## 4. Caveats", "## 5. Checks")
    checks = section(md, "## 5. Checks")
    gen = html.escape(P["generated_et"])
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Results pack · Benchbook notebook</title>
<meta name="claude:search" content="The results pack for the paper's results section: cross-model replication of the declared tests, accuracy per category and relationship for every candidate and model, copying, parse effects, relation labels, robustness strata, leakage check and read replies.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="bigfig.css">
<script src="results-pack.js" defer></script>
<style>
.rp-svg{{width:100%;height:auto;max-width:1000px}} .rp-svg text{{fill:var(--bf-ink);font:12px Figtree,system-ui,sans-serif}} .rp-svg .t2{{fill:var(--bf-ink2)}}
.rp-svg .grid{{stroke:var(--bf-axis);stroke-width:.6}} .rp-svg .wh{{stroke:var(--bf-ink);stroke-width:1.2}}
.rp-svg .chance{{stroke:var(--bf-ink);stroke-width:1.4;stroke-dasharray:4 3}} .rp-svg .hit{{fill:transparent;cursor:pointer}} .rp-svg .hit:hover{{fill:var(--bf-ink);fill-opacity:.06}}
.rp-t{{border-collapse:collapse;font-size:13px;margin:8px 0;width:100%}} .rp-t th,.rp-t td{{border-bottom:1px solid var(--rule);padding:3px 6px;text-align:left;vertical-align:top}}
.rp-t th{{font-weight:700;color:var(--mute)}} .rp-small{{font-size:12.5px;color:var(--mute)}}
.v-ok{{background:rgba(46,139,87,.14)}} .v-bad{{background:rgba(209,73,91,.18)}} .v-warn{{background:rgba(242,166,0,.18)}} .v-null{{background:rgba(120,120,120,.10)}} .v-sig{{font-weight:700}}
.rp-leg{{display:inline-flex;align-items:center;gap:5px;margin:0 12px 4px 0;font-size:13px}} .rp-leg i{{display:inline-block;width:14px;height:10px;border-radius:2px}}
.rp-leg i.dash{{background:none;border-top:2px dashed var(--bf-ink);height:0;width:16px}}
.rp-row{{display:flex;align-items:center;gap:10px;margin:2px 0}} .rp-rl{{width:90px;font-size:13px;font-weight:600}} .rp-row .gf-stack{{flex:0 0 420px;margin:0}}
.gf-stack{{display:flex;height:16px;border-radius:4px;overflow:hidden;gap:2px}} .gf-stack span{{display:block}}
.gf-drill{{border:1px solid var(--bf-axis);border-radius:10px;padding:10px 14px;margin:10px 0;background:var(--panel)}}
.gf-sub{{font-size:13px;font-weight:700;color:var(--mute);margin:10px 0 2px;text-transform:uppercase;letter-spacing:.03em}}
.gf-card{{border-top:1px solid var(--rule);padding:6px 0}} .gf-card summary{{cursor:pointer;font-size:14px}}
.gf-pre{{white-space:pre-wrap;font-size:12.5px;background:var(--bg);border:1px solid var(--rule);border-radius:6px;padding:6px 8px;max-height:260px;overflow:auto}}
.gf-opts{{font-size:13px;margin:4px 0;padding-left:18px}} .gf-mode{{margin:12px 0}}
.lab{{display:inline-block;font-size:11px;font-weight:800;letter-spacing:.03em;border-radius:4px;padding:0 5px;vertical-align:1px;border:1px solid}}
.lv{{color:var(--green);border-color:var(--green)}} .li{{color:var(--amber);border-color:var(--amber)}} .lr{{color:var(--blue);border-color:var(--blue)}} .lc{{color:var(--mute);border-color:var(--mute)}}
.ctl{{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:center;margin:10px 0}} .scroll{{overflow-x:auto}}
.md li{{max-width:110ch;margin:4px 0}} .md table{{border-collapse:collapse;font-size:13.5px}} .md td,.md th{{border-bottom:1px solid var(--rule);padding:4px 6px;vertical-align:top}}
.fig img{{max-width:100%;border:1px solid var(--rule);border-radius:8px;background:#fff}}
</style>
</head>
<body>
<header class="site"><div class="in"><a class="brand" href="index.html">Benchbook <i>notebook</i></a></div></header>
<main>
<section class="band"><div class="wrap">
<h1>Results pack</h1>
<p>Everything Peter needs to write the results section: the cross-model replication of the 16 declared tests, accuracy per
category and per relationship for every candidate and model, copying, parse effects, relation labels, robustness, leakage,
and read replies, each claim labelled. Data generated {gen}. Granite, Qwen and Llama on test (Llama landed 2:34 AM ET);
<b>Olmo on val only</b>. Test numbers not copied from a declared analysis are post hoc.</p>
<div class="md">{md2(intro)}{md2(status)}</div>
<p id="rp-err" class="rp-small"></p>
</div></section>

<section class="band alt" id="sec-fig"><div class="wrap">
<h2>The paper figure</h2>
<p class="rp-small">Grouped bars per category: grey baseline (the model untrained, no case, no equities list), three untrained candidates (blue),
two trained (orange, hatched), 95% CIs, dashed chance. PDF and PNG in the Overleaf <code>counsel/figures/</code> folder
(<code>results_bars_all</code>, <code>results_bars_&lt;model&gt;_&lt;split&gt;</code>).</p>
<div class="fig"><img src="figures/results-pack/results_bars_all.png" alt="Grouped bar chart of choice accuracy per category for Granite, Qwen and Llama on test and Olmo on val"></div>
</div></section>

<section class="band" id="sec-rep"><div class="wrap">
<h2>1. Cross-model replication of the 16 declared tests</h2>
<p class="rp-small">Granite: Holm-corrected declared read. Qwen and Llama: their own declared replication reads, uncorrected p on the
declared side. Hover an estimate for the strict value (loosened replies counted wrong) and the conditions. Green = replicates,
red = reversed, amber = does not replicate or replication model only, grey = agrees there is no effect.</p>
<div id="rp-rep" class="scroll"></div>
</div></section>

<section class="band alt" id="sec-acc"><div class="wrap">
<h2>2. Accuracy per category (click a bar for every relationship, with sample ids)</h2>
<div class="ctl" id="rp-acc-ctl"></div>
<div id="rp-acc-leg"></div>
<div id="rp-acc"></div>
<div id="rp-acc-drill"></div>
</div></section>

<section class="band" id="sec-copy"><div class="wrap">
<h2>3. Copying on should-depart cells</h2>
<div class="ctl" id="rp-copy-ctl"></div>
<div id="rp-copy-leg"></div>
<div id="rp-copy"></div>
</div></section>

<section class="band alt" id="sec-parse"><div class="wrap">
<h2>4. Parse paths, and prompt effects split into format vs decision</h2>
<div id="rp-parse" class="scroll"></div>
<h3>Contrasts split: accuracy, readable share, accuracy among readable replies</h3>
<div id="rp-decomp" class="scroll"></div>
</div></section>

<section class="band" id="sec-rel"><div class="wrap">
<h2>5. Relation labels: stated relation vs the cell's relation</h2>
<div class="ctl" id="rp-rel-ctl"></div>
<div id="rp-rel" class="scroll"></div>
</div></section>

<section class="band alt" id="sec-rob"><div class="wrap">
<h2>6. Robustness strata</h2>
<p class="rp-small">Bold = 95% CI excludes 0. A − B with one X1 resample shared by both groups (tested on simulations with a
planted difference).</p>
<div id="rp-rob" class="scroll"></div>
</div></section>

<section class="band" id="sec-find"><div class="wrap md">
{md2(findings)}
</div></section>

<section class="band alt" id="sec-surp"><div class="wrap md">
{md2(surprises)}
</div></section>

<section class="band" id="sec-paper"><div class="wrap md">
{md2(paper)}
{md2(caveats)}
</div></section>

<section class="band alt" id="sec-read"><div class="wrap">
<h2>7. Read the replies (fixed seed, one reply per live scenario)</h2>
<p class="rp-small">Open a card for the options, the served case's flip conditions, and the applicability, weighing and verdict excerpts.</p>
<div id="rp-reads"></div>
</div></section>

<section class="band" id="sec-checks"><div class="wrap md">
{md2(checks)}
<p class="rp-small">Code: <code>code/eval/analysis/results_pack*.py</code>; data: <code>results/pairs-v1/analysis/results-pack/</code>;
page data: <code>docs/site/xdata/results-pack/</code>.</p>
</div></section>
</main>
</body>
</html>
"""
    (SITE / "results-pack.html").write_text(page)
    print("wrote", SITE / "results-pack.html", len(page))


if __name__ == "__main__":
    main()
