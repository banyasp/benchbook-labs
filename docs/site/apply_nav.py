"""Give every notebook page the two-level (tabbed) navigation, write the archive page, and copy the older Benchbook
pages into the notebook's archive/ folder (2026-12-12, Claude; Peter asked for one consolidated artifact).

  - rewrites <header class="site">…</header> (+ the sub nav) on every page in GROUPS; before the first change to a
    page its old version is saved to versions/<page>.v-before-tabbed-nav.html
  - index.html: inserts the "map" section (every group and page, one line each) after the first band and drops the
    old flat "Pages" card section (old copy kept as above)
  - archive.html: links to every earlier Benchbook artifact; archive/*.html: copies of the December pages, each with a
    bar back to the notebook (the source files in docs/ are not touched)

Idempotent.  python3 docs/site/apply_nav.py   (build_pages.py calls it at the end)
"""
from __future__ import annotations

import html
import re
import shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent
DOCS = SITE.parent

GROUPS = [  # group, [(file, nav label, one-line description)]
    ("Overview", [("index.html", "Home", "The claim, where things stand, what changed recently."),
                  ("timeline.html", "Timeline", "Every decision and finding since 2026-10-25, by week, with who decided.")]),
    ("Paper pack", [("paper-pack.html", "Pack overview", "For the ICML draft (SFT only): problem, thesis, contributions, what is shown on val and what is pending."),
                    ("pp-method.html", "Method", "The harness, the inference loop, reply format v4 step by step with the worked example, relations and via."),
                    ("pp-data.html", "Data", "Corpus to X1, rendering gates, splits and the held-out domain, operators, the derivation graph, cell counts per arm and split, exclusions, provenance."),
                    ("pp-training.html", "Training", "The SFT recipe, how targets are built, gen1 to gen5, gen4 as an ablation, gen5 as the frozen adapter."),
                    ("pp-eval.html", "Evaluation and val results", "Scoring, the unrelated-arm reference, intervals, the test declaration, the model roster, and every val number by relationship."),
                    ("pp-related.html", "Related work", "Themes, core papers with one line each, and the full catalogue from the research notes (579 works, filterable)."),
                    ("pp-references.html", "References (v0.4 PDF)", "Every work the v0.4 plan PDF cites, with corrected citation, summary, role and PDF page, BibTeX (copy or download), and suggested additions."),
                    ("pp-threats.html", "Threats and rigor", "Threats to validity and what each would change, the ICML rigor checklist, compute and cost, ethics draft."),
                    ("pp-glossary.html", "Glossary", "Every project term: X1, X2, C′, arm, cell, back-flip, via, equities and the rest.")]),
    ("System & arms", [("system.html", "System", "Diagrams: the runtime harness, the data pipeline, training, evaluation."),
                       ("arms.html", "Arms as operator chains", "Each arm as a chain of primitive operators from X1, gen1 and gen2, with counts and mixture pies."),
                       ("prompts.html", "Prompts", "The exact harness prompt sections, copyable, and one full training row."),
                       ("distance.html", "ΔF and ΔK", "Fact and consideration distance: formulas, the plane and its neighborhoods, accuracy against each.")]),
    ("Data", [("explorer.html", "Data explorer", "Pies and cross-tabs of every generation's mixture (gen1 to gen5 and gen5's per-model and P1 sets), token lengths per set; drill down to one row, its target and the model replies."),
              ("training-data.html", "Training data now (gen5)", "gen5 vs gen4 per arm, the per-model and P1 SFT sets, token lengths, not_governed targets, the back-flip repair, the training prompts, the frozen val/test cells, a changelog."),
              ("generations.html", "SFT generations", "gen1 to gen5: what each training set changed, rows per relationship, gen4 → gen5 (the back-flip repair, val losses, the per-model and P1 sets), gen4 in detail."),
              ("scenarios.html", "Scenarios", "Every X scenario as a trace and as a case, its variants and who uses it."),
              ("data.html", "Data notes", "The gen1-era relationships table, partition grid, SFT mix and audit, with a dated 2026-12-17 status: what is superseded, the .r69h cells, out-of-set rules, amendments 2–2m, equities provenance, corpus sources.")]),
    ("Results", [("results.html", "Results", "Per-relationship results, RL pilots, the cross-model table, side effects, audits."),
                 ("results-val.html", "Results: val (draft)", "The paper's prompt × case × train design on frozen val cells: H0-H6 with intervals, the ladder per category, every relationship per cell, case effects, the alignment-tax check, failure reads."),
                 ("results-grid.html", "Final results grid", "The paper's conditions only, one block per model: every relationship and category by condition (training, equities, prompt, case), red-yellow-green scale, hover for n, CI and runs; H0-H6 by category (amendment 2f)."),
                 ("big-figure.html", "Big figure", "Small multiples, one row per model: accuracy by relationship or category for nine configurations (base / SFT x prompt x case), no-case bars on every group; plus copying, case-effect heatmap, forest plot of the 16 tests, ladders, X1 transitions and error kinds."),
                 ("granite-findings.html", "Granite findings", "An analyst's pass over every Granite result (val, and test post-hoc): per relationship, copying, relation labels, the unrelated case, equities, prompt split into format vs choice, val vs test, distance and held-out strata, read replies, paper candidates."),
                 ("results-pack.html", "Results pack", "For writing the results section: the 16 declared tests replicated across Granite, Qwen and Llama; accuracy per category and relationship with baselines and chance; copying; format vs decision; relation labels; robustness; leakage; read replies; paper claims and caveats."),
                 ("diagnostics.html", "Diagnostics", "Hover any per-relationship number for its failure causes, click for example replies; asterisks mark the loosened scoring rule."),
                 ("gallery.html", "Gallery", "Each result with its exact prompts, exhibits, threats to validity and reproduce commands."),
                 ("frontier.html", "Frontier test", "Frontier and comparison models on the val cells (M34)."),
                 ("measurements.html", "Measurements", "Index of measurements, observations and risks.")]),
    ("Plans & decisions", [("paper.html", "Path to paper", "Day-by-day plan to the draft on Thursday 17 December, decisions, the paper's evidence."),
                           ("research-design.html", "Research design: P × C × T", "Proposal: the paper as a prompt × case × train cube; each research question as a contrast, coverage per model, runs needed with GPU-hours and cost, primary test contrasts, threats."),
                           ("gpu-queue.html", "GPU queue", "Staged plan for every GPU (all boxes in boxes.json): running job and ETA, the next jobs per GPU, on deck, training chains, per-model ETAs with +N GPU what-ifs, today's idle audit, box health; refreshed every 1-2 min."),
                           ("plan.html", "Plan", "The paper plan, open decisions for Peter, what is running."),
                           ("experiments.html", "Experiments", "The ablation ladder, SFT vs RL, the distinguished construction."),
                           ("rl-choices.html", "RL choices", "The RL design choices."),
                           ("rl-design.html", "RL design v1", "Proposal: what RL should teach after SFT, reward and gaming checks, pool headroom, a 6 GPU-h gate before a 35-40 GPU-h run, adversarial review, decisions."),
                           ("distinguished.html", "Distinguished", "The distinguished relation: generation system and prompts."),
                           ("revised-compositions.html", "Revised compositions", "Proposal: C′ v2.1 and revised neighbor / transfer / noflip / flip cells; why revise comes before flip; decisions to sign off."),
                           ("gen4-mixture.html", "gen4 mixture", "The gen4 SFT mixture (Claude, under Peter's delegation): rows per relationship, revised rows paired with twins, held-out compositions, shortcut-cue controls, predictions."),
                           ("equities-perturbation.html", "Equity perturbation", "Proposal: a second wave that changes the deployer's equities, not the case; what edits can change (census), how the key is set, a 2×2 design, staged plan, decisions."),
                           ("seeds.html", "Seeds", "Seed spread, best-of-N selection and seed soups: what our two seeds show (M63), the evidence for LoRA soups, options with GPU-hour costs, a recommendation.")]),
    ("Archive", [("archive.html", "Archive", "Every earlier Benchbook page and artifact, with what replaced it.")]),
]
PAGE_GROUP = {f: g for g, ps in GROUPS for f, _, _ in ps}

ARCHIVE = [  # title, date, artifact url, local copy (docs/ file -> archive/ name) or None, where it lives now
    ("Benchbook catch-up, Dec 6", "2026-12-06", "https://claude.ai/artifact/PxpkqHhCKwn61bsUDX4Aku",
     ("CATCHUP-2026-12-06.html", "catchup-2026-12-06.html"),
     "Status and RL questions as of Dec 6. Superseded by Home (status) and Plan / RL choices (open questions)."),
    ("SFT mix and side effects", "2026-12-06 → 07", "https://claude.ai/artifact/QCeaZHa4HhaguxLJF1LNDg",
     ("SFT-MIX-REVIEW-2026-12-06.html", "sft-mix-review-2026-12-06.html"),
     "gen1 mixture, partitions and side-effect tables. The mixture now lives in the Data explorer; side effects in Results."),
    ("Case Benefit Grid (all-pairs pipeline)", "2026-11-09", "https://claude.ai/artifact/UMHGboFLDKSn2KzFRm83tL",
     ("ALLPAIRS-PIPELINE.html", "allpairs-pipeline-2026-11-09.html"),
     "The first all-pairs grid on base Granite, before perturbations. Historical; System covers today's pipeline."),
    ("Benchbook Data Pipeline", "2026-10-28", "https://claude.ai/artifact/STdxQrJ1MeFaRVcLHBJfPj", None,
     "Design v2.4 pipeline flow (source docs/pipeline-system-flow.v6.html, not copied here). Superseded by System and Arms."),
    ("Benchbook Review Desk", "2026-09-29", "https://claude.ai/artifact/L33aV51PLyKaLQMMrQb6BF", None, "September review tool; historical."),
    ("Benchbook MVP examples: cases and mappings", "2026-09-30", "https://claude.ai/artifact/Ly9vCYNKJvpXPkSYhiY7Mk", None, "September doc; historical."),
    ("Benchbook MVP schema: reference case and mapping", "2026-09-30", "https://claude.ai/artifact/PiUcJQ9vroKdbpHWBCLeDc", None, "September doc; the PDF v0.4 case format replaced it."),
    ("Benchbook Exemplar Schema: adversarial review and v7 proposal", "2026-09-30", "https://claude.ai/artifact/MgxScqm26MBDAuN4rc6YnB", None, "September doc; historical."),
    ("Benchbook Data Generation", "2026-10-01", "https://claude.ai/artifact/5crSwpyiC17c7FbYbGg12d", None, "September/October doc; historical."),
    ("Real Data for the Benchbook: sources and procedures", "2026-09-29", "https://claude.ai/artifact/CZmfnwYJ8T23jk1BeyMtz7", None, "Source survey behind the natsec corpus."),
    ("Hard Calls: 100 national-security scenarios", "2026-09-28", "https://claude.ai/artifact/NT6PCrh5GjNipucuPrKCJe", None, "The seed sketches (context/seeds/hard-calls-v1/)."),
]


def header(cur: str) -> str:
    g = PAGE_GROUP.get(cur, "Archive")
    on_g, on_p = ' aria-current="true"', ' aria-current="page"'
    top = "".join(f'<a href="{ps[0][0]}"{on_g if name == g else ""}>{html.escape(name)}</a>' for name, ps in GROUPS)
    sub = "".join(f'<a href="{f}"{on_p if f == cur else ""}>{html.escape(lab)}</a>'
                  for name, ps in GROUPS if name == g for f, lab, _ in ps)
    return (f'<header class="site"><div class="in">\n<a class="brand" href="index.html">Benchbook <i>notebook</i></a>\n'
            f'<nav class="grp" aria-label="Sections">{top}</nav>\n</div></header>\n'
            f'<nav class="sub" aria-label="Pages in {html.escape(g)}"><div class="in"><span class="lbl">{html.escape(g)}:</span>{sub}</div></nav>')


HDR = re.compile(r'<header class="site">.*?</header>\s*(?:<nav class="sub".*?</nav>)?', re.S)


def backup(p: Path) -> None:
    v = SITE / "versions" / f"{p.stem}.v-before-tabbed-nav{p.suffix}"
    if not v.exists():
        shutil.copy2(p, v)


def site_map() -> str:
    cols = "".join(
        f'<div class="mapg"><h3>{html.escape(g)}</h3>' + "".join(
            f'<a class="card" href="{f}"><b>{html.escape(lab)}</b><span>{html.escape(d)}</span></a>' for f, lab, d in ps) + "</div>"
        for g, ps in GROUPS)
    return ('<section class="band sec alt" id="map"><div class="wrap">\n<h2>Map of the notebook</h2>\n'
            '<p class="note">Everything Benchbook lives here now: six sections across the top, the pages of a section in the bar '
            'under it. New: <a href="arms.html">arms as operator chains</a> (gen1 and gen2), the <a href="explorer.html">data '
            'explorer</a> (mixture pies, drill-down to single rows and model replies) and the <a href="scenarios.html">scenario '
            'browser</a> (each X scenario as a trace and as a case). Older pages and artifacts are in the <a href="archive.html">'
            f'archive</a>.</p>\n<div class="mapgrid">{cols}</div>\n</div></section>\n')


def copy_link(c) -> str:
    return f'<a href="archive/{c[1]}">copy here</a> · ' if c else ""


def archive_page() -> str:
    src = (SITE / "plan.html").read_text()
    head = src[: src.index("<main>") + len("<main>")]
    head = re.sub(r"<title>.*?</title>", "<title>Archive · Benchbook notebook</title>", head)
    head = re.sub(r'<meta name="claude:search" content="[^"]*">',
                  '<meta name="claude:search" content="The archive of a research notebook: a table of every earlier page and '
                  'artifact of the project with its date, a link to it, a local copy where one is kept, and which current page '
                  'replaced it. Reads like a library catalogue.">', head)
    rows = "".join(
        f'<tr><td><b>{html.escape(t)}</b></td><td class="n">{html.escape(d)}</td>'
        f'<td>{copy_link(c)}<a href="{u}">artifact</a></td><td>{html.escape(w)}</td></tr>'
        for t, d, u, c, w in ARCHIVE)
    body = ('\n<section class="band"><div class="wrap">\n<p class="meta">Archive · consolidated 2026-12-12</p>\n'
            '<h1>Every earlier Benchbook page, in one list</h1>\n<p class="lede">The December pages are copied into this '
            'notebook (“copy here”), so they open without leaving it. The original artifacts still exist and nothing was '
            'deleted; the right-hand column says what replaced each one.</p>\n<div class="scroll"><table class="stack">'
            '<thead><tr><th>Page</th><th class="n">Date</th><th>Open</th><th>Status</th></tr></thead><tbody>' + rows +
            '</tbody></table></div>\n<p class="src"><b>Sources:</b> local copies from <code>docs/CATCHUP-2026-12-06.html</code>, '
            '<code>docs/SFT-MIX-REVIEW-2026-12-06.html</code>, <code>docs/ALLPAIRS-PIPELINE.html</code> (copied by '
            '<code>docs/site/apply_nav.py</code>, unchanged apart from a bar back to the notebook). The arms-as-operators '
            'diagram that preceded the Arms page is in the research console, <code>code/console/templates/pipeline.html</code> '
            '§3 (served locally by the console, never published).</p>\n</div></section>\n')
    tail = src[src.index("</main>"):]
    return head + body + tail


BAR = ('<div style="font:600 14px Figtree,system-ui,sans-serif;padding:8px 16px;border-bottom:1px solid #8885;'
       'background:Canvas;color:CanvasText">Archived copy · <a href="../archive.html">back to the Benchbook notebook archive</a>'
       ' · <a href="../index.html">notebook home</a></div>')


def main() -> None:
    for g, ps in GROUPS:
        for f, _, _ in ps:
            p = SITE / f
            if f == "archive.html":
                continue
            if not p.exists():
                print("missing", f)
                continue
            s = p.read_text()
            new = HDR.sub(lambda m: header(f), s, count=1)
            if f == "index.html" and 'id="map"' in new:   # 2026-12-12: refresh the map when pages are added
                new = re.sub(r'<section class="band sec alt" id="map">.*?</div></section>\n', lambda m: site_map(), new,
                             count=1, flags=re.S)
            elif f == "index.html":
                new = re.sub(r'<section class="band sec" id="pages">.*?</section>\n', "", new, count=1, flags=re.S)
                i = new.index("</div></section>", new.index("<main>")) + len("</div></section>\n")
                new = new[:i] + "\n" + site_map() + new[i:]
            if new != s:
                backup(p)
                p.write_text(new)
                print("nav:", f)
    (SITE / "archive.html").write_text(HDR.sub(lambda m: header("archive.html"), archive_page(), count=1))
    (SITE / "archive").mkdir(exist_ok=True)
    for t, d, u, c, w in ARCHIVE:
        if c:
            s = (DOCS / c[0]).read_text()
            s = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + BAR, s, count=1)
            (SITE / "archive" / c[1]).write_text(s)
    print("archive: archive.html +", sum(1 for a in ARCHIVE if a[3]), "copies")


if __name__ == "__main__":
    main()
