"""Build the central figure of the results page: every candidate model x every val relationship, side by side (M64;
Claude subagent, 2026-12-15; Peter ~3:25 PM ET: "that bar chart would make a wonderful central figure: literally every
single candidate model ... so we could see them as baselines").

    PYTHONPATH=code .venv-evals/bin/python docs/site/build_central.py           # recompute from saved evals, write page
    PYTHONPATH=code .venv-evals/bin/python docs/site/build_central.py --check   # recompute and print, write nothing

Numbers: eval.analysis.central_compare (results/pairs-v1/eval-val/central/central.{json,md}; method in its docstring).
Writes the section between <!-- CENTRAL START --> and <!-- CENTRAL END --> in docs/site/results.html (chart data,
controls, full table, inventory). Rendering: docs/site/barchart.js (shared grouped-bar component) driven by
docs/site/central.js (model toggles, presets, relationship grouping and sorting). Rerun after the gen4 queue and the
M64 gap-fill runs (scripts/central_fill_gpu_20261215.sh) land: models whose runs are missing appear as pending slots.
No LLM call, no GPU, val only.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
sys.path.insert(0, str(ROOT / "code"))
from eval.analysis import central_compare as CC  # noqa: E402


def refresh_m65():
    """Rerun eval.analysis.unrelated_metrics (M65; deterministic) when any sample file of a charted model is newer than
    its metrics.json; the previous metrics.json is kept in unrelated-metrics/versions/ first."""
    import shutil
    mj = CC.M65
    newest = max((p.stat().st_mtime for m in CC.MODELS for r in m[5] for p in [CC.EV / r / "samples.jsonl"] if p.exists()), default=0)
    if mj.exists() and mj.stat().st_mtime >= newest:
        return
    if mj.exists():
        v = mj.parent / "versions"
        v.mkdir(exist_ok=True)
        shutil.copy(mj, v / f"metrics.v-{datetime.now(ZoneInfo('America/New_York')).strftime('%Y%m%dT%H%M')}.json")
    from eval.analysis import unrelated_metrics
    unrelated_metrics.main()

PAGE = SITE / "results.html"
START, END = "<!-- CENTRAL START -->", "<!-- CENTRAL END -->"
TYPES = [("follows", "should follow the case"), ("flips", "should flip (a listed condition holds)"),
         ("distinguished", "should distinguish (unlisted decisive difference)"),
         ("not_governed", "should set the case aside (not governed)"), ("no_case", "no case served (control)")]
# presets: name -> model keys (shown in the fixed model order)
PRESETS = [
    ("headline", "Base + frontier + current SFT", ["base", "qwenraw_l", "gen3s0", "gen4", "qwensft", "luna", "haiku", "gemini4h", "gemini35fl"]),
    ("base", "Base models + frontier", ["base", "qwenraw", "qwenraw_l", "luna", "haiku", "gemini4h", "gemini35fl"]),
    ("sft", "SFT generations (Granite)", ["base", "gen1", "gen1min", "gen2", "gen3s0", "gen3s1", "gen3first",
                                          "gen3first2ep", "gen4"]),
    ("gvq", "Granite vs Qwen", ["base", "qwenraw", "qwenraw_l", "gen3s0", "gen3s1", "qwensft"]),
    ("rl", "gen1 checkpoints and RL pilots", ["base", "gen1ck100", "gen1ck300", "gen1", "grpo1", "ck100rl1"]),
    ("all", "All", None),
]
PENDING_NOTE = {"gen4": "gen4 evals run in tonight's queue (finish ~9-10 PM ET); rebuild to fill",
                "gemini4h": "full val run started 3:40 PM ET on OpenRouter (~$154 est.); rebuild to fill",
                "gemini35fl": "full val run started 3:47 PM ET on OpenRouter (~$13 est.); rebuild to fill"}


def ci_text(e):
    return f"[{e['ci'][0]:.1f}, {e['ci'][1]:.1f}]"


def bar_notes(res, m, arm, e):
    notes = []
    if e["quals"]:
        notes.append("* Not exactly comparable. What differs from the reference condition:")
        notes += ["  - " + q for q in e["quals"]]
    notes.append("Scored: " + e["metric"] + ".")
    notes.append(f"{e['cells']} cells, {e['x1s']} X1s, k = 4; runs: {', '.join(e['runs'])}")
    if arm.startswith("random"):
        notes.append(f"cell set: the M48-far unrelated cells of cells-val-m48.json ({e['far_cells_covered']} of {res['far_cells']})")
        if e.get("not_governed_pct") is not None:
            notes.append(f"labelled not_governed: {e['not_governed_pct']:.1f}%")
        if m["kind"] == "api" and arm == "random_ref" and e.get("diag_own_plain_nocase_agree_pct") is not None:
            notes.append(f"diagnostic only (R118: not a reference): agrees with its own plain no-case majority in "
                         f"{e['diag_own_plain_nocase_agree_pct']:.1f}% of {e['diag_n']} replies")
    elif arm in ("distinguished", "hardneg"):
        notes.append("cell set: cells-val-gen2dist.json (134 cells)")
    elif arm != "control":
        notes.append("cell set: cells-val.json = cells-val-m48.json (identical outside the unrelated arm)")
    notes.append(f"interval without the seed term [{e['ci_x1'][0]:.1f}, {e['ci_x1'][1]:.1f}]"
                 if m["kind"] in ("sft", "rl") else "no training-seed term (untrained model)")
    notes += [f for f in e["flags"] if not f.startswith("*") and not any(f in q or q in f for q in e["quals"])
              and "covers" not in f and "refused by the provider" not in f and not f.startswith("PARTIAL")]
    return notes


def build_data(res):
    rels = res["relationships"]
    models, rows = [], {}
    for m in res["models"]:
        arms = {}
        for arm, e in m["arms"].items():
            arms[arm] = {"x": e["x"], "n": e["n"], "p": round(e["p"], 2), "lo": round(e["ci"][0], 2),
                         "hi": round(e["ci"][1], 2), "notes": bar_notes(res, m, arm, e),
                         **({"mark": "*"} if e.get("asterisk") else {})}
        models.append({"key": m["key"], "model": m["model"], "label": m["label"], "kind": m["kind"],
                       "pending": not m["arms"], "quals": m.get("quals", []),
                       "pendingNote": PENDING_NOTE.get(m["key"], "runs missing: " + ", ".join(m["missing"]))})
        rows[m["key"]] = arms
    return {"rels": rels, "types": TYPES, "models": models, "rows": rows, "pendingRels": res["pending_rels"],
            "presets": [{"key": k, "label": l, "models": v} for k, l, v in PRESETS],
            "interval": f"95% CI: X1-cluster bootstrap; trained models + training-seed term (SD {res['seed_sd_pts']:.2f} pts, M63 upper bound)"}


def table_html(res):
    rels = res["relationships"]
    E = html.escape
    th = "".join(f'<th class="n" scope="col">{E(lab)}</th>' for _, lab, _ in rels)
    body = []
    for m in res["models"]:
        tds = []
        for arm, lab, _ in rels:
            e = m["arms"].get(arm)
            if arm in res["pending_rels"]:
                tds.append('<td class="n meta">pending</td>')
                continue
            if not e:
                tds.append('<td class="n">–</td>')
                continue
            tip = " | ".join(e["quals"])
            star = f'<abbr title="{E(tip)}">*</abbr>' if e.get("asterisk") else ""
            tds.append(f'<td class="n"><b>{e["p"]:.1f}</b>{star}<br><span class="meta">{e["x"]}/{e["n"]}<br>{ci_text(e)}</span></td>')
        lab = E(m["label"]) + (" <span class=\"meta\">(pending)</span>" if not m["arms"] else "")
        body.append(f'<tr><th scope="row">{lab}</th>{"".join(tds)}</tr>')
    return (f'<div class="cf-tablewrap"><table class="cf-table"><thead><tr><th scope="col">model</th>{th}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def quals_html(res):
    E = html.escape
    li = "".join(f"<li><b>{E(m['label'])}</b>: {E('; '.join(m['quals']))}</li>" for m in res["models"] if m.get("quals"))
    bar = []
    for m in res["models"]:
        for arm, e in m["arms"].items():
            extra = [q for q in e["quals"] if q not in m.get("quals", []) and not q.startswith("different reference")
                     and not q.startswith("different metric")]
            if extra:
                lab = next(l for k, l, _ in res["relationships"] if k == arm)
                bar.append(f"<li><b>{E(m['label'])}</b>, {E(lab)}: {E('; '.join(extra))}</li>")
    return (f'<details class="cf-inv"><summary>Every asterisk, spelled out</summary><p class="meta">Reference condition: '
            f'{E(res["reference"])}. On every bar of these models:</p><ul class="meta">{li}</ul>'
            f'<p class="meta">On these bars only (besides the two unrelated metrics, which are asterisked on every bar '
            f'because neither is the answer-key metric of the other groups):</p><ul class="meta">{"".join(bar)}</ul></details>')


def inventory_html(res):
    E = html.escape
    rows = []
    for m in res["models"]:
        cov = []
        for arm, lab, _ in res["relationships"]:
            if arm not in m["arms"] and arm not in res["pending_rels"]:
                cov.append(lab)
        unrel = m["arms"].get("random_ref")
        rows.append(
            f"<tr><td>{E(m['label'])}</td><td>{E(m['kind'])}</td><td><code>{E(', '.join(m['present']) or '–')}</code></td>"
            f"<td>{len(m['arms'])} of {len(res['relationships'])}</td>"
            f"<td>{E(', '.join(cov)) or '–'}</td>"
            f"<td class=\"n\">{(str(unrel['far_cells_covered']) + ' / ' + str(res['far_cells'])) if unrel else '–'}</td>"
            f"<td><code>{E(', '.join(m['missing'])) or '–'}</code></td></tr>")
    nc = "".join(f"<li><code>{E(a)}</code>: {E(b)}</li>" for a, b in res["not_charted"])
    return (
        '<details class="cf-inv"><summary>Inventory: which run covers which model, and the gaps</summary>'
        '<p class="meta">All runs: val split, k = 4 replies per cell, mode B (API models: their provider reasoning), '
        'allpairs-scoring-v5.1, or v5.2 for gen4 and the 2026-12-16 gap-fill runs (v5.2 changes only the via rows, M70; Jev Choice judge at scoring time). Cell sets: <code>cells-val.json</code> and '
        '<code>cells-val-m48.json</code> are identical except the unrelated arm (26 cells redrawn by M48); every model\'s '
        'unrelated bar uses only the 60 M48-far cells, pooled over its main run and <code>-randfix</code> / <code>-m48rand</code> '
        're-runs; distinguished and hard negative come from <code>cells-val-gen2dist.json</code> (134 cells). Gaps marked '
        'in the last column: the local gap-fill queue (<code>scripts/central_fill_gpu_20261215.sh</code>) and the gen4 queue '
        'both finished (2026-12-16 2:29 AM ET and 2026-12-15 9:25 PM ET), so no local model has a gap; still missing are '
        'Gemini 4 Hydrogen (stopped at 306 of 2,184 replies, no distinguished / hard negative run) and '
        'Gemini 3.5 Flash-Lite (2,044 of 2,184; 46 of 536 distinguished / hard negative): the OpenRouter account ran out of '
        'credits at ~4:04 PM ET on 2026-12-15, and Peter has put Gemini on hold), and Claude Haiku 5.5\'s 28 '
        'missing unrelated cells (no Anthropic model through any provider now). SFT trained alone is a no-case model '
        '(no case arms by design).</p>'
        '<div class="cf-tablewrap"><table class="cf-inv-t"><thead><tr><th>model</th><th>kind</th><th>runs present</th>'
        '<th>relationships</th><th>missing relationships</th><th class="n">far unrelated cells</th><th>runs not (yet) present</th>'
        f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
        f'<p class="meta">Listed, not charted:</p><ul class="meta">{nc}</ul></details>')


def section(res, data, assets=""):
    now = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %-I:%M %p ET")
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = "?"
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    pend = [m["label"] for m in res["models"] if not m["arms"]]
    rf = [e["refused_pct"] for m in res["models"] for e in m["arms"].values() if e.get("refused_pct")]
    refused = f"between {min(rf):.1f}% and {max(rf):.1f}%" if rf else "none"
    return f"""{START}
<section class="band sec" id="central"><div class="wrap cf">
<h2>All candidate models, every relationship (val)</h2>
<p>Every model we have used as a base, trained, or called as a frontier baseline, on the same val cells: each group on
the x-axis is one case–trace relationship, one bar per model, y = % of replies whose decision is right for that
relationship. Choose a view or tick models on and off; colour (and, where a hue is shared, hatching) always belongs to
the same model. Hover a bar for its counts, interval, runs and any flag; the full table and the run inventory are
below the chart.</p>
<div class="cf-ctl" role="group" aria-label="Chart views">
<div class="cf-presets" id="cf-presets"></div>
<div class="cf-opts"><label>Relationships <select id="cf-sort"><option value="type">grouped by what the model should do</option>
<option value="canon">in the measurement order (M63)</option><option value="hard">hardest first (mean of shown models)</option></select></label>
<span id="cf-types" class="cf-types"></span></div>
<div class="cf-legend" id="cf-legend" role="group" aria-label="Models shown"></div>
</div>
<figure class="bc cf-fig" id="cf-fig" data-central><script type="application/json" id="cf-data">{payload}</script></figure>
<p class="meta cf-key"><b>How each bar is scored.</b> Case relationships and no case: the share of replies whose
choice matches X1's answer key (no choice, unparsed or off-menu = wrong). <b>* = not exactly comparable</b>: the bar
differs from the reference condition ({html.escape(res['reference'])}); hover it to see exactly how (prompt scaffold,
loosened scoring, answered-only share after refusals, fewer cells, another reference or metric). <b>Unrelated case</b> has three groups, all asterisked (M65): <i>vs no-case ref</i> = agreement with the base
model's own no-case verdict, written with X1's facts and considerations prefilled (R118; base Granite's for the Granite
family, base Qwen's for the Qwen family), the metric the project uses; <i>vs answer key</i> = the same replies against
X1's gold (R137: a secondary view); <i>declared copy</i> = the share of replies that choose the option they themselves
mapped onto the unrelated case's verdict (<code>fact_mapping.options</code>), where <b>lower is better</b> and the
tooltip gives the share of replies that map any option at all. All three on the 60 M48-far cells. GPT-6 Luna, Claude
Haiku 5.5 and the Geminis have no base model, so the R118 reference does not exist: their first unrelated bar is, as in
M65, a labelled <b>diagnostic</b>, agreement with their own plain no-case majority (only X1s where that answer parsed;
the share labelled <code>not_governed</code> is in the tooltip). Claude Haiku 5.5: shares over answered replies;
the content filter refused {refused} of scheduled replies, depending on the relationship (exact share in each
tooltip); nothing was re-run around a refusal. Near-zero no-case bars of gen1-min, gen3, gen3-first and Qwen SFT: these
adapters were trained without no-case rows and write no record when no case is served (scored wrong; as O47).
Whiskers: {html.escape(data['interval'])}; base and API models carry no seed term.{(' Pending: ' + html.escape(', '.join(pend)) + ' (slot fills on rebuild).') if pend else ''}</p>
<h3>Full table</h3>
<p class="meta">% correct (bold), correct / replies, 95% interval as in the chart; * not exactly comparable (hover the
asterisk, or open "Every asterisk, spelled out" below).</p>
{table_html(res)}
{quals_html(res)}
{inventory_html(res)}
<p class="meta">Source: M64 (<code>measurements/M64-central-model-comparison.md</code>). Built {now} from commit
{html.escape(commit)} by <code>PYTHONPATH=code .venv-evals/bin/python docs/site/build_central.py</code>, which calls
<code>eval.analysis.central_compare</code> on the saved val evals (box: <code>results/pairs-v1/eval-val/central/</code>).
No LLM call; val only.</p>
</div></section>
{assets}<link rel="stylesheet" href="central.css"><script src="central.js"></script>
{END}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    refresh_m65()
    res = CC.main()
    data = build_data(res)
    if a.check:
        print(open(CC.OUT / "central.md").read())
        return
    page = PAGE.read_text()
    outside = re.sub(re.escape(START) + ".*?" + re.escape(END), "", page, flags=re.S)
    assets = ("" if 'href="barchart.css"' in outside else '<link rel="stylesheet" href="barchart.css">') + \
             ("" if 'src="barchart.js"' in outside else '<script src="barchart.js"></script>')
    sec = section(res, data, assets)
    if START in page:
        page = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda _: sec, page, flags=re.S)
    else:
        anchor = '<section class="band sec" id="gen3">'
        i = page.index(anchor)
        page = page[:i] + sec + "\n\n" + page[i:]
    if 'href="#central"' not in page:
        page = page.replace('<nav class="jump" aria-label="Sections"><div class="in">',
                            '<nav class="jump" aria-label="Sections"><div class="in"><a href="#central">All models</a>', 1)
    PAGE.write_text(page)
    print("wrote", PAGE)


if __name__ == "__main__":
    main()
