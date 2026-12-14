"""Build docs/site/distance.html: the ΔF / ΔK explainer (Peter, 2026-12-12), with the val numbers from
results/distance/val/m49.json and the figures docs/figures/m49-*.png (copied to docs/site/fig/).

    python3 docs/site/build_distance.py      (after code/eval/analysis/m49_distance_plot.py)
"""
from __future__ import annotations

import html
import json
import shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
ORDER = ["self", "revised", "noflip", "hardneg", "neighbor", "xd_neighbor", "transfer", "xd_noflip", "same_domain_flip",
         "flip_neighbor", "transfer_flip", "distinguished", "random"]
NAMES = {"self": "own case", "revised": "revised C′", "noflip": "non-flip edit", "hardneg": "hard negative",
         "neighbor": "in-domain neighbor", "xd_neighbor": "cross-domain neighbor", "transfer": "cross-domain transfer",
         "xd_noflip": "cross-domain non-flip", "same_domain_flip": "in-domain flip", "flip_neighbor": "flip-neighbor",
         "transfer_flip": "flip-transfer", "distinguished": "distinguished", "random": "unrelated (far)"}

PLANE = """<svg viewBox="0 0 560 430" role="img" aria-label="The fact/consideration plane: own case at the origin; neighbors and transfers far along the fact axis but at zero consideration distance (the wormhole); flips a short way up the consideration axis; unrelated cases at the far corner.">
<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="currentColor"/></marker>
<marker id="arb" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--blue)"/></marker></defs>
<rect x="70" y="40" width="440" height="66" fill="var(--grey)" opacity=".16"/>
<rect x="70" y="106" width="440" height="200" fill="var(--amber)" opacity=".10"/>
<rect x="70" y="306" width="440" height="44" fill="var(--blue)" opacity=".10"/>
<text x="504" y="60" text-anchor="end" font-size="12.5" fill="currentColor" opacity=".8">no decisive counterpart → not_governed</text>
<text x="504" y="126" text-anchor="end" font-size="12.5" fill="currentColor" opacity=".8">weigh: follow, flip or distinguish</text>
<text x="504" y="343" text-anchor="end" font-size="12.5" fill="currentColor" opacity=".8">same considerations → follow</text>
<line x1="70" y1="350" x2="520" y2="350" stroke="currentColor" marker-end="url(#ar)"/>
<line x1="70" y1="350" x2="70" y2="30" stroke="currentColor" marker-end="url(#ar)"/>
<text x="295" y="384" text-anchor="middle" font-size="13" fill="currentColor">ΔF: how different the facts are</text>
<text x="22" y="195" text-anchor="middle" font-size="13" fill="currentColor" transform="rotate(-90 22 195)">ΔK: how different the considerations are</text>
<text x="70" y="368" text-anchor="middle" font-size="11" fill="currentColor" opacity=".7">0</text><text x="510" y="368" text-anchor="middle" font-size="11" fill="currentColor" opacity=".7">1</text>
<text x="60" y="354" text-anchor="end" font-size="11" fill="currentColor" opacity=".7">0</text><text x="60" y="48" text-anchor="end" font-size="11" fill="currentColor" opacity=".7">1</text>
<path d="M84 336 C 200 300, 380 300, 488 334" fill="none" stroke="var(--blue)" stroke-width="2.2" stroke-dasharray="6 4" marker-end="url(#arb)"/>
<text x="286" y="296" text-anchor="middle" font-size="12.5" font-weight="700" fill="var(--blue)">wormhole: new facts, same considerations</text>
<circle cx="76" cy="344" r="7" fill="var(--blue)"/><text x="88" y="336" font-size="12" fill="currentColor">own case, revised C′, non-flip</text>
<circle cx="500" cy="344" r="7" fill="var(--green)"/><text x="494" y="328" text-anchor="end" font-size="12" fill="currentColor">neighbor, transfer</text>
<circle cx="110" cy="262" r="7" fill="var(--amber)"/><text x="122" y="266" font-size="12" fill="currentColor">in-domain flip</text>
<circle cx="500" cy="262" r="7" fill="var(--amber)"/><text x="488" y="250" text-anchor="end" font-size="12" fill="currentColor">flip-transfer</text>
<circle cx="500" cy="52" r="7" fill="var(--grey)"/><text x="488" y="88" text-anchor="end" font-size="12" fill="currentColor">unrelated, look-alike</text>
<line x1="76" y1="344" x2="106" y2="270" stroke="var(--amber)" stroke-width="1.6" marker-end="url(#ar)"/>
<text x="76" y="410" font-size="11.5" fill="currentColor" opacity=".75">Positions are schematic; the measured val cells are in the figure below.</text>
</svg>"""


def main():
    M = json.loads((ROOT / "results/distance/val/m49.json").read_text())
    (SITE / "fig").mkdir(exist_ok=True)
    for f in ("m49-fk-plane.png", "m49-accuracy-vs-distance.png", "m49-plane-splits.png",
              "m49-arm-distributions.png", "m49-accuracy-follow-depart.png",
              "m49-accuracy-vs-distance-binned.png"):
        shutil.copy(ROOT / "docs/figures" / f, SITE / "fig" / f)
    arms = M["arms"]
    rows = "".join(
        f"<tr><td>{NAMES.get(a, a)}</td><td>{arms[a]['n']}</td><td>{arms[a]['dF_median']:.2f}</td>"
        f"<td>{arms[a]['dK_median']:.2f}</td><td>{arms[a]['dK_nodir_median']:.2f}</td>"
        + "".join(f"<td>{100 * M['acc'][m][a]['acc']:.1f}</td>" if a in M["acc"].get(m, {}) else "<td></td>"
                  for m in M["acc"]) + "</tr>"
        for a in ORDER if a in arms)
    mh = "".join(f"<th>{html.escape(m)} acc %</th>" for m in M["acc"])
    Z = M["zones"]
    zn = ["no case", "ΔK ≤ 0.05, ΔF < 0.5", "ΔK ≤ 0.05, ΔF ≥ 0.5", "0.05 < ΔK < 0.7, ΔF < 0.5", "0.05 < ΔK < 0.7, ΔF ≥ 0.5", "ΔK ≥ 0.7"]
    zh = "".join(f"<th>{html.escape(z)}</th>" for z in zn)
    fits = "".join(f"<tr><td>{html.escape(m)}</td>" + "".join(
        f"<td>{100 * Z[m][z]['acc']:.1f} <small>({Z[m][z]['n']})</small></td>" if z in Z[m] else "<td></td>" for z in zn)
        + "</tr>" for m in Z)
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ΔF and ΔK · Benchbook notebook</title>
<meta name="claude:search" content="An explainer of two distances between a live decision and a served reference case: fact distance and consideration distance. It shows the formulas, a drawn plane with the neighborhoods each kind of served case falls in, the measured validation cells on that plane, and accuracy plotted against each distance per model.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="style.css">
<style>
.eq{{font:600 clamp(17px,2vw,21px)/1.5 "Cambria Math","STIX Two Math",Georgia,serif;background:var(--panel);border-left:4px solid var(--blue);padding:12px 16px;margin:12px 0;overflow-x:auto;white-space:nowrap}}
.alt .eq{{background:var(--bg)}}
.two{{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:28px;align-items:start}}
@media(max-width:860px){{.two{{grid-template-columns:minmax(0,1fr)}}}}
figure{{margin:0}} figure svg{{width:100%;height:auto;color:var(--ink)}} figure img{{width:100%;height:auto;border:1px solid var(--rule);border-radius:6px;background:#fff}}
figcaption{{color:var(--mute);font-size:14px;margin-top:6px}}
td,th{{text-align:right;padding:4px 8px;border-bottom:1px solid var(--rule);font-variant-numeric:tabular-nums}} td:first-child,th:first-child{{text-align:left}}
table{{border-collapse:collapse;font-size:14.5px}}
</style>
</head>
<body>
<header class="site"></header>
<main>
<section class="band"><div class="wrap two">
<div>
<p class="meta">Benchbook · Peter's fact/consideration plane, made measurable · 2026-12-12 · val split</p>
<h1>Analogy closes distance in considerations, not in facts</h1>
<p class="lede">Every served case sits at a point on two axes. <b>ΔF</b> counts how much of the two decisions' facts are literally the same. <b>ΔK</b> counts how much of their weighed considerations do the same work. A cross-domain transfer is as far as an unrelated case in fact space (ΔF ≈ 1) and as close as the scenario's own case in consideration space (ΔK ≈ 0). That is the "wormhole": analogy lets a case help across a large fact distance whenever the consideration distance is small.</p>
<p>The claim to test: with the trained model and the harness, accuracy falls with ΔK and is flat in ΔF.</p>
</div>
<figure>{PLANE}<figcaption>The plane, drawn from the operators. Each arm moves a point: permute and transfer replace the facts and keep the considerations; a flip edits one fact so a decisive consideration weakens, turns neutral or pulls the other way; an unrelated case shares nothing decisive.</figcaption></figure>
</div></section>

<section class="band sec alt" id="formulas"><div class="wrap">
<h2>How the two distances are computed</h2>
<p>Both are computed case to case, from the structured YAML of X1 (the live scenario the trace is rendered from) and X2 (the served case, or its stripped version for distinguished and hard-negative cells), never from the trace text. GPT-6 Luna maps the two cases one to one, twice; code does the arithmetic, and the two samples are averaged. Luna judges no number.</p>
<h3>Fact distance</h3>
<div class="eq">ΔF = 1 − 2·M<sub>F</sub> / (|F<sub>1</sub>| + |F<sub>2</sub>|)</div>
<p>|F<sub>1</sub>| and |F<sub>2</sub>| are the two cases' fact counts. M<sub>F</sub> is the number of <b>matched</b> fact pairs: the same actor, object or event with the same content. A <b>corresponding</b> fact (an analogous fact doing the same job in another setting: "the source's identity could be exposed" against "the patient's identity could be exposed") does <i>not</i> count. ΔF measures surface identity. It is a Dice dissimilarity: 0 means every fact is shared, 1 means none is.</p>
<h3>Consideration distance</h3>
<div class="eq">ΔK = 1 − Σ<sub>pairs</sub> c(p)·2·min(w(k<sub>1</sub>), w(k<sub>2</sub>)) / (Σ<sub>k∈K<sub>1</sub></sub> w(k) + Σ<sub>k∈K<sub>2</sub></sub> w(k))</div>
<ul>
<li><b>Pairs</b> are the considerations Luna maps as <b>matched</b> or <b>corresponding</b> (the reply schema's buckets). Doing the same work in another setting counts fully: that is what makes ΔK the space analogy works in. Unpaired considerations are live_only or case_only and add nothing to the sum.</li>
<li><b>w(k) = s(k)·(1 + d(k))</b>: s = 2 if the consideration's recorded weight is strong and 1 if weak; d = 1 if it is in its own verdict's <code>decisive</code> list. A decisive strong consideration weighs 4, a non-decisive weak one 1. Weights come from the corpus, not from Luna.</li>
<li><b>min(w(k<sub>1</sub>), w(k<sub>2</sub>))</b>: a paired consideration overlaps only as far as both sides weigh it, so a consideration that weakens or leaves the decisive list costs |w(k<sub>1</sub>) − w(k<sub>2</sub>)|. Most flips work this way: a decisive consideration weakens or stops favoring any course, rather than reversing.</li>
<li><b>c(p) = 1</b> if the pair favors corresponding options, <b>½</b> otherwise (opposite options, or one side favors none). This is the direction term (ΔK<sub>nodir</sub> in the table drops it).</li>
<li><b>Revision note (2026-12-13, M51).</b> ΔK v1 counted a pair as c·(w(k<sub>1</sub>) + w(k<sub>2</sub>)) with c = ½ only for opposite directions. It charged nothing for a change of weight, so about 12% of flip cells (the re-weighting flips) sat at ΔK = 0. v2 leaves none of the 159 val flip cells at 0.</li>
</ul>
<p>Also a weighted Dice dissimilarity: 0 when every consideration has a same-direction counterpart, 1 when nothing pairs. The not_governed rule (M48: zero decisive counterparts) is the top edge of the plane: no decisive consideration on either side is paired.</p>
<p class="src"><b>Code:</b> <code>code/pipeline/ops/distance.py</code> (<code>delta_f</code>, <code>delta_k</code>; fact prompt FSYS, consideration prompt from <code>pipeline.ops.kmap_check</code>); outputs <code>results/distance/val/</code>. <b>Measurement:</b> M49.</p>
</div></section>

<section class="band sec" id="measured"><div class="wrap two">
<div>
<h2>Where the val cells land</h2>
<p>Medians per relationship, with each model's choice accuracy on the same cells (k = 4 replies per cell; unrelated cells scored against base Granite's no-case choice).</p>
<div class="scroll"><table class="stack"><thead><tr><th>Relationship</th><th>cells</th><th>ΔF</th><th>ΔK</th><th>ΔK<sub>nodir</sub></th>{mh}</tr></thead><tbody>{rows}</tbody></table></div>
</div>
<figure><img src="fig/m49-fk-plane.png" alt="Measured val cells on the ΔF, ΔK plane, coloured by relationship"><figcaption>Measured: each val cell at its (ΔF, ΔK).</figcaption></figure>
</div>
<div class="wrap" style="margin-top:24px"><figure><img src="fig/m49-plane-splits.png" alt="The plane for the gen3 training pairs, the val cells and the test cells, side by side"><figcaption>The same neighborhoods on the gen3 training pairs (2,946), val (619) and test (2,923; labels only, no model evaluated). Under ΔK v2 no val flip cell sits at ΔK = 0 (M51); revised C′ moves up to about 0.5 because it edits the weights.</figcaption></figure></div></section>

<section class="band sec" id="distributions"><div class="wrap">
<h2>Where each relationship falls, one axis at a time</h2>
<figure><img src="fig/m49-arm-distributions.png" alt="Dot strips of ΔF and ΔK per relationship, val and test"><figcaption>Every cell a dot, black tick = median. ΔK is v2 (M51). Test cells carry labels only; no model has been evaluated on test.</figcaption></figure>
<ul>
<li><b>The middle of ΔK (about 0.3–0.6) holds three relationships, not one:</b> the flips (median 0.44), distinguished (0.41) and revised C′ (0.53). Distinguished does not sit on its own, nearer the follows.</li>
<li><b>Why distinguished sits with the flips.</b> A distinguished cell serves the flip case with its firing <code>would_change</code> item removed. ΔK compares considerations only, not <code>would_change</code> lists, so a distinguished cell has the same ΔK as the flip it came from. What separates the two is whether the case listed the difference, which ΔK does not see.</li>
<li><b>Why the change is large, not "a bit".</b> A flip re-weights or turns a <i>decisive</i> consideration, and a decisive strong consideration weighs 4 out of a case's total of about 10 (median 9, middle half 9–12, over the 61 val cases). Counting both sides of the pair, one such change moves ΔK to about 0.3–0.5.</li>
<li><b>ΔF separates in-domain from cross-domain,</b> not follow from depart. In-domain flips and distinguished sit near ΔF 0.1, their cross-domain versions at 1. Hard negatives are bimodal (stripped own cases at 0, stripped neighbors at 1).</li>
</ul>
<p class="src"><b>Code:</b> <code>code/eval/analysis/m49_distance_extra.py</code>. <b>Data:</b> <code>results/distance/{{val,test}}/distance.jsonl</code>.</p>
</div></section>

<section class="band sec" id="followdepart"><div class="wrap">
<h2>Exploratory: accuracy split by what the case asks</h2>
<figure><img src="fig/m49-accuracy-follow-depart.png" alt="Accuracy against ΔK and ΔF per model, for cells where the case should be followed and cells where it should be departed from"><figcaption>Follow = own case, neighbors, transfers, non-flip edits, revised, hard negatives (the copy baseline scores 100% on all). Depart = flips and distinguished (copy baseline 0%). Unrelated cells left out. Points are binned means at each bin's mean distance; exact 0 and exact 1 are their own bins. Not the paper figure.</figcaption></figure>
<ul>
<li><b>Base Granite's curve is a mixture effect.</b> Within either group it is roughly flat in ΔF: about 75–100% when the case should be followed, 0–37% when it should be departed from. The U shape in the main figure comes from which relationships sit at which distance.</li>
<li><b>Trained models depart more reliably as ΔK grows.</b> gen3 on departing cells: 61.5% at ΔK &lt; 0.25 (52 replies), 81.0% at 0.25–0.4 (216), 86.4% at 0.4–0.55 (528), 92.0% above (100). The rise is an arm mix (corrected Dec 13, O59): same-domain flips score 87.5–100% at every ΔK for every trained model; the low bands are hard on transfer flips (gen3 41.7% below 0.25), flip-neighbors (58.3%) and distinguished (43.8%), where the case's facts do not line up word for word with the trace or there is no flip item to point to. The lowest band holds only 3–4 cells per arm.</li>
<li>The departing point at exact ΔF = 0 is one X1–X2 pair (8 replies), where Luna mapped every fact as matched.</li>
</ul>
</div></section>

<section class="band sec alt" id="accuracy"><div class="wrap">
<h2>Accuracy against each distance</h2>
<figure><img src="fig/m49-accuracy-vs-distance-binned.png" alt="Choice accuracy against ΔK and ΔF per model, binned means without fitted curves"><figcaption><b>Paper candidate (Dec 13).</b> Binned means at each bin's own mean distance (exact 0 and exact 1 are bins of their own), marker area proportional to replies, ±95%; no fitted curve. The fitted version below misfit base Granite on ΔF (93% of its replies sit at the two ends, and a quadratic cannot follow the cliff just above ΔF = 0).</figcaption></figure>
<p><b>Earlier version, with fitted curves</b> (kept for comparison):</p>
<figure><img src="fig/m49-accuracy-vs-distance.png" alt="Choice accuracy against ΔK (left) and ΔF (right) for base Granite with the case, SFT gen1 and SFT gen2"><figcaption>Lines: logistic fit of each reply's correctness on the distance. Dots: binned means with 95% intervals (bins with at least 8 replies).</figcaption></figure>
<h3>The wormhole, as numbers</h3>
<p>Choice accuracy in % (replies in brackets), by zone of the plane. "No case" is the same model on the same X1s with nothing served. The wormhole is the second column: every fact replaced, every consideration kept.</p>
<div class="scroll"><table><thead><tr><th>Model</th>{zh}</tr></thead><tbody>{fits}</tbody></table></div>
<ul>
<li><b>Trained model: a case lifts it across a large fact distance.</b> SFT gen1 goes from 57.8% with no case to 93.2% when the served case shares no fact but every consideration (ΔF ≥ 0.5, ΔK ≤ 0.05). Near in facts as well, it reaches 99.4%, so fact distance still costs about 6 points. gen3: 97.6% and 89.3%.</li>
<li><b>Base model: consideration distance decides.</b> Base Granite with a case reaches 88.2% / 77.7% at ΔK ≤ 0.05 and drops to 25.2% / 14.8% once a decisive consideration changes (it copies the case's verdict), whatever the fact distance.</li>
<li><b>ΔK ≥ 0.7 is the unrelated arm,</b> scored against base Granite's no-case choice, not the key. gen1 and gen2 were trained with answer-key targets there, so they disagree with base Granite more; gen3's targets are base Granite's own no-case verdicts.</li>
</ul>
<h3>Read with care</h3>
<ul>
<li><b>ΔK is confounded with what the case asks.</b> Follow arms sit at ΔK ≈ 0, flips near 0.2, unrelated cases at 1. A slope on ΔK is partly "flips are harder", so the per-relationship table is the primary result and the curve its summary.</li>
<li><b>ΔF is nearly two-valued on this data.</b> Arms either keep the scenario's facts (own case, flips, edits) or replace them all (neighbor, transfer, unrelated). Intermediate ΔF needs partial-overlap pairs, which pairs-v1 hardly has.</li>
<li><b>Luna over-pairs considerations that share only an equity label</b> (O50). That pushes ΔK down on unrelated pairs, not up on related ones.</li>
<li>Val only, 2 Luna samples per pair, one seed per model. Test comes once the recipe is frozen.</li>
</ul>
<p class="src"><b>Sources:</b> <code>results/distance/val/m49.json</code>, <code>code/eval/analysis/m49_distance_plot.py</code>; eval runs base-v4B(-gen2dist), sft-final-v4B(-gen2dist), sft-gen2-v4minB(-gen2dist); references <code>results/nocase-ref/granite-4.2-8b/refs.jsonl</code>. M49.</p>
</div></section>
</main>
<footer class="band sec"><div class="wrap"><p class="meta">Written by Claude on 2026-12-12 from the files named on this page. Val split only.</p></div></footer>
</body>
</html>
"""
    (SITE / "distance.html").write_text(page)
    print("wrote", SITE / "distance.html")


if __name__ == "__main__":
    main()
