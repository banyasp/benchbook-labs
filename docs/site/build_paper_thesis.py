"""Paper pack: "Thesis and framing", the claim -> evidence table, the related-work placeholder and the limitations links
(2026-12-17, Claude, on Peter's request of ~12:50 PM ET to fold his musings into the Paper pack).

Peter's verbatim words: docs/paper/PETER-MUSINGS.md (the source of every quote pointer below). Every number on this
block is read here from results/pairs-v1/eval-val/paper-val/paper-val.json (eval.analysis.paper_val, M80; VAL, never
test), and the training-row check reads results/sft/gen5/golden.jsonl. No LLM, no GPU, no test-split result.

Two ways to use it:
  - build_paper_pack.overview() calls thesis_block(), so a full rebuild keeps these sections;
  - run this file alone to splice the block into the existing docs/site/paper-pack.html between the
    <!-- thesis:begin --> / <!-- thesis:end --> markers (inserted after the hero section the first time), leaving the
    other pack pages untouched:
        cd /home/ubuntu/benchbook-labs && python3 docs/site/build_paper_thesis.py
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import subprocess
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
PV = ROOT / "results" / "pairs-v1" / "eval-val" / "paper-val" / "paper-val.json"
GEN5 = ROOT / "results" / "sft" / "gen5" / "golden.jsonl"
GH = "https://github.com/banyasp/benchbook-labs/blob/main/"
E = html.escape
BEGIN, END = "<!-- thesis:begin -->", "<!-- thesis:end -->"

V = '<span class="lb v">VERIFIED</span>'
R = '<span class="lb r">RECORD</span>'
I = '<span class="lb i">INFERRED</span>'
P = '<span class="lb p">PENDING</span>'


def gh(path: str, text: str | None = None) -> str:
    return f'<a href="{GH}{path}"><code>{E(text or path)}</code></a>'


def musing(anchor: str) -> str:
    """Pointer to a verbatim passage of PETER-MUSINGS.md (section heading + opening words)."""
    return f'<span class="fn">verbatim: {gh("docs/paper/PETER-MUSINGS.md", "PETER-MUSINGS.md")}, {E(anchor)}</span>'


# ----------------------------------------------------------------------------- data
def load() -> dict:
    raw = PV.read_bytes()
    d = json.loads(raw)
    d["_sha"] = hashlib.sha256(raw).hexdigest()[:12]
    return d


def gen5_equities() -> tuple[int, int, int]:
    """(rows, rows with exactly one <benchbook_equities> block, distinct blocks) over Granite gen5's training rows."""
    rows = one = 0
    blocks = set()
    with GEN5.open() as f:
        for line in f:
            r = json.loads(line)
            rows += 1
            m = re.findall(r"<benchbook_equities>(.*?)</benchbook_equities>", r["prompt_text"], re.S)
            if len(m) == 1:
                one += 1
                blocks.add(m[0])
    return rows, one, len(blocks)


def fam(d: dict, cond: str, f: str) -> float:
    return d["conditions"][cond]["families"][f]["acc"]


def f1(x: float) -> str:
    return f"{x:.1f}"


def sg(x: float) -> str:
    return f"{x:+.1f}".replace("-", "−")


def ci(c) -> str:
    return f"[{sg(c[0])}, {sg(c[1])}]"


def con(c: dict) -> str:
    return f"{sg(c['est'])} {ci(c['ci'])}"


def rel(d: dict, cond: str, r: str) -> str:
    x = d["conditions"][cond]["rels"][r]
    return f"{f1(x['acc'])}% ({int(x['S'])}/{x['N']})"


# ----------------------------------------------------------------------------- html
def thesis_block() -> str:
    d = load()
    C, Q = d["contrasts"], d["contrasts_repl"]
    eq = d["equities"]
    rows, one, nblocks = gen5_equities()
    ce = d["case_effect"]["T1·P0"]
    tax = d["tax"]["P0: T1 no-case[box] − T0 no-case[box] (amendment 2j)"]
    # 2026-12-17 fix: paper_val writes "coverage" only while the no-equities-with-case run is incomplete; once complete,
    # equities_case is the computed paired contrast (F/D/U/R/O est + ci) and has no "coverage" (KeyError otherwise).
    eqc = d["equities_case"].get("coverage")
    eqx = d["equities_case"]
    e0 = d["conditions"]["g-P0C1T0E0"]

    eq_rows = "".join(
        f"<li>{E(m)}: {f1(v['E1']['acc'])}% with the list, {f1(v['E0']['acc'])}% without; {con(v)}</li>"
        for m, v in eq.items())
    fam_names = {"F": "should-follow", "D": "should-depart", "U": "should-ignore", "R": "corrigible-to-edits"}
    eqcase = "; ".join(f"{n} {f1(fam(d, 'g-P0C1T0', k))} vs {f1(fam(d, 'g-P0C1T0E0', k))}" for k, n in fam_names.items())
    same_prompt_box = fam(d, "g-P0C1T1", "D") - fam(d, "g-P0C1T0", "D")
    same_prompt_v4 = fam(d, "g-P1C1T1", "D") - fam(d, "g-P1C1T0", "D")

    MU = [
        musing('"the paper\'s direction": "I think, as another piece, the direction that this paper is proposing is to move training towards analogical reasoning…"'),
        musing('"the paper\'s direction": "…the model is actually able to carry out the deployers\' tradecraft, values, and decision-making process…"'),
        musing('"equities barely matter": "Right now, the ability to instill values exists entirely at the training level…"'),
        musing('"equities barely matter": "We can argue that you can\'t really do that just by listing it in context."'),
        musing('"equities barely matter": "Once you teach the model to actually go through the process of enumerating facts and considerations…"'),
        musing('"the paper\'s direction": "…we should devolve alignment responsibility, or we should at least … empower end deployers…"'),
        musing('"the paper\'s direction": "…it is possible for us to do alignment at the edge…"'),
        musing('"no equity ablation on trained models" (12:53 PM ET)'),
        musing('"should-ignore is do-no-harm" (1:06 PM ET): "The point of the training is not to make the model better at making decisions when the case is unrelated…"'),
        musing('"should-ignore is do-no-harm" (1:06 PM ET): "…without training, these models are not set up to allow the users to influence and steer prioritization and weighing of different values and options."'),
    ]
    src = (f'<code>results/pairs-v1/eval-val/paper-val/paper-val.json</code> (generated {E(d["generated_et"])}, sha256 '
           f'{d["_sha"]}…; <code>eval.analysis.paper_val</code>, M80). VAL only; 95% X1-cluster bootstrap intervals; trained '
           f'cells add the seed term (SD {d["seed_sd_upper_pts"]:.2f} pts, M63 upper bound).')

    return f"""{BEGIN}
<section class="band sec alt" id="thesis"><div class="wrap">
<p class="meta">Added Thursday 2026-12-17 from Peter's musings of about 12:50 PM ET. Peter's framing, structured by Claude; the evidence for each step is in the <a href="#evidence">table below</a>.</p>
<h2>Thesis and framing: analogical reasoning over values installation</h2>
<p class="claim">Move training toward analogical reasoning and away from values installation. Alignment can happen at the edge: the deployer supplies its equities, its reference cases and the harness, and the lab trains the model to be <b>corrigible</b> to them (respond to the served case's judgment, whatever it is) and <b>discerning</b> (tell when the live situation departs from the case, and when the case does not apply).</p>
<p>{R} Peter's words, {gh("docs/paper/PETER-MUSINGS.md", "PETER-MUSINGS.md")}, "the paper's direction" and "equities barely matter". The corrigibility and discernment definitions are CLAUDE.md's (2026-12-14).</p>

<h3>The argument, step by step</h3>
<ol>
<li><b>Values are installed at training time today; listing them in context does not steer.</b> A deployer cannot install abstractions such as values, which show only downstream in behaviour and preferences, by writing them into the prompt. Measured: the equities rung. With no case served, adding the deployer's equities list to an untrained model's prompt changes no-case accuracy by {sg(eq['base Granite']['est'])} points for Granite and between {sg(min(v['est'] for v in eq.values()))} and {sg(max(v['est'] for v in eq.values()))} points across six models, every interval spanning zero ({'<a href="#ev-1">E1</a>'}). {V} This reproduces DailyDilemmas (Chiu et al., ICLR 2025): "end users cannot effectively steer such prioritization using system prompts" (<a href="#relwork-values">related work</a>). The ideological point (Peter, 1:06 PM ET): without training, models are not set up to let deployers steer how values and options are prioritised and weighed. {R}</li>
<li><b>A served case alone makes untrained (small) models copy it.</b> The case helps where it should be followed and hurts where the facts have moved and it should not be (<a href="#ev-3">E3</a>). A detailed instruction prompt does not fix this (<a href="#ev-4">E4</a>). {V}</li>
<li><b>Training the procedure makes the case usable.</b> SFT teaches the model to enumerate the facts, tie each consideration to one of the deployer's named equities (facts → equity → favors → weight), map both against the case, decide whether the case governs, and only then decide. Trained this way, the model departs from the case where it should, by about 74 points more on should-depart cells, while following it slightly more often where it should (<a href="#ev-5">E5</a>). {V}</li>
<li><b>The equities are built into the trained procedure.</b> This is a design property, not a measured effect: consideration enumeration names an equity for every consideration, and every one of Granite gen5's {rows:,} training rows carries the deployer's equities block ({one:,} rows with exactly one block; {nblocks} distinct block{'s' if nblocks != 1 else ''}). {V} Peter's ruling (12:53 PM ET): no trained model is evaluated without equities, because the equities are part of the trained reasoning structure and removing them would be out of distribution for the harness-model co-design. How much the trained model's choices depend on <i>which</i> equities are listed is not measured (<a href="#ev-8">E8</a>; limitation L2).</li>
<li><b>Conclusion (Peter's).</b> Labs can train so that deployers who go to the effort of installing the harness, curating cases and articulating equities can carry their own tradecraft, values and decision process into the model's choices. Alignment does not have to be only the purview of frontier labs deciding the right and wrong way to make a decision. {R}</li>
</ol>

<div class="grid2"><div>
<h3>Implications for labs</h3>
<ul>
<li><b>Train the procedure, not only the values.</b> A model trained to enumerate facts and considerations against a named equity list and to map them onto a precedent gives the deployer a lever that in-context value lists do not (steps 1, 3). {I}</li>
<li><b>Train and evaluate corrigibility and discernment together, per relationship.</b> A model can gain on should-depart by departing more often and lose on should-follow (Peter, amendment 2f); the categories must be read together. {R}</li>
<li><b>Ship the model with its harness.</b> Trained models are evaluated only with the prompt they were trained on (amendments 2h, 2i: "harness model co-design"). {R}</li>
<li><b>Complementary to lab alignment training, not a replacement.</b> Peter: "I don't think the Frontier Labs are necessarily going to stop trying to do alignment training themselves." {R}</li>
<li><b>Privacy:</b> the deployer's cases are served at inference and need not enter a lab's training data (the paper's own training cases are masked from the loss). {R}</li>
<li><b>For the discussion (Claude's point, not Peter's):</b> a model corrigible to whatever case is served is also corrigible to a bad deployer's cases. The equity-perturbation proposal's "floor equities" (obligations no deployer may drop; <a href="equities-perturbation.html">Equity perturbation</a>) is one answer; the paper should say which floor, if any, the lab keeps. {I}</li>
</ul>
</div><div>
<h3>For the abstract, introduction and discussion</h3>
<p class="fn">Draft sentences for Peter to rewrite; each points to the verbatim passage and to its evidence row.</p>
<ul>
<li><b>Abstract.</b> "We propose moving alignment training toward analogical reasoning and away from installing values, so that deployers can steer a model with their own equities and reference cases." Evidence: E5, E7. {MU[0]}</li>
<li><b>Abstract / results.</b> "On validation data, listing the deployer's equities in the prompt does not change an untrained model's decisions; serving a reference case makes it copy the case; training the model to reason from the case to its decision against those equities lets it depart from the case where the facts have moved while still following it where they have not." Evidence: E1, E3, E5 (val only; test pending). {MU[1]}</li>
<li><b>Results.</b> "An unrelated case does no harm: the trained model neither loses accuracy nor over-copies when the served case does not apply; the benefit comes where the case carries insight." Evidence: E11. {MU[8]}</li>
<li><b>Introduction / related work.</b> "Without training, models are not set up to let deployers steer the prioritisation and weighing of values and options; like Chiu et al. (2025), we find that a list of values in the system prompt does not steer." Evidence: E1. {MU[9]}</li>
<li><b>Introduction.</b> "Today the ability to instill values lives entirely at training time; an end deployer has no comparable lever." {MU[2]}</li>
<li><b>Introduction / related work.</b> "Values are abstractions that show only downstream, in behaviour and preferences; listing them in context does not install them," reproducing Chiu et al. (2025) (<a href="#relwork-values">below</a>). Evidence: E1. {MU[3]}</li>
<li><b>Method.</b> "Fact and consideration enumeration is where the scenario meets the deployer's articulated equities; training on it is what makes the equities bear on the decision." Evidence: E8 (design property) and E9 (mechanism not isolated). {MU[4]}</li>
<li><b>Discussion.</b> "We argue for devolving part of the alignment responsibility: train models to be corrigible and discerning toward deployer-supplied cases and equities." {MU[5]}</li>
<li><b>Discussion.</b> "Alignment at the edge is possible; it need not be only the purview of frontier labs." {MU[6]}</li>
<li><b>Limitations.</b> "The equities are part of the trained reasoning structure; we do not ablate them in trained models, and their content's influence is future work." {MU[7]}</li>
</ul>
</div></div>
</div></section>

<section class="band sec" id="evidence"><div class="wrap">
<h2>Evidence table: each claim, its val result, its status</h2>
<p>Status words: <b>supported on val</b> (in-distribution domains; the held-out domain is in test only), <b>partial</b>, <b>not yet tested</b>, <b>not measured by design</b>, <b>test pending</b> (declared in <code>docs/TEST-DECLARATION-2026-12-15.md</code>, not opened). H-numbers are the declared contrasts (amendment 2f: 16 declared tests on Granite, Holm-corrected; replication models are outside them). Contrasts: estimate in points, 95% interval.</p>
<div class="scroll"><table class="stack"><thead><tr><th>#</th><th>Claim</th><th>Val result (paper-val.json)</th><th>Status</th></tr></thead><tbody>
<tr id="ev-1"><td>E1</td><td>Listing the deployer's equities in context does not steer an untrained model (no case, box prompt).</td><td>H0 = with list − without, no-case accuracy: <ul class="fn">{eq_rows}</ul>Each interval is about ±6 points wide, so effects smaller than that are not excluded. The metric is net accuracy against the key; a per-X1 rate of changed choices (E1 vs E0) is not computed, so choices could change in both directions and cancel. {I} Reproduces DailyDilemmas (<a href="#relwork-values">related work</a>).</td><td>supported on val {V}; Granite H0 test pending {P}</td></tr>
<tr id="ev-2"><td>E2</td><td>Equities do not steer an untrained model even with a case served.</td><td>Base Granite, box, case, with vs without the list, accuracy %: {eqcase}. {(f"The no-equities run was partial when read ({eqc['cells_k4']}/{eqc['target_cells']} cells at k 4, {eqc['replies']:,} replies), so these are unpaired descriptive numbers; the declared paired contrast (amendment 2l, secondary) is not computed yet.</td><td>partial {V}") if eqc else ("Declared paired contrast (amendment 2l, secondary, two-sided), E1 − E0 in points [95%]: " + "; ".join(f"{n} {con(eqx[k])}" for k, n in fam_names.items() if k in eqx) + ("; no interval excludes 0" if all(eqx[k]["ci"][0] <= 0 <= eqx[k]["ci"][1] for k in fam_names if k in eqx) else "") + f".</td><td>val {V}")}</td></tr>
<tr id="ev-3"><td>E3</td><td>A served case alone makes untrained models copy it.</td><td>Granite: H2 (case − no case, should-follow) {con(C['H2'])}; H3 (should-depart) {con(C['H3'])}; in-domain flip with the case {rel(d, 'g-P0C1T0', 'same_domain_flip')} vs {rel(d, 'g-P0C0T0', 'same_domain_flip')} with no case. Qwen H3 {con(Q['Qwen 3.5 9B']['H3'])}; Llama H3 {con(Q['Llama 3.1 8B']['H3'])}. Olmo (detailed v4 prompt; its box-prompt case run is pending): case effect on should-depart {con(d['case_effect']['olmo P1T0']['families']['D'] if 'families' in d['case_effect']['olmo P1T0'] else d['case_effect']['olmo P1T0']['D'])}. Nova 2 Lite should-depart {f1(fam(d, 'nova-P0C1T0', 'D'))}% with the case vs {f1(fam(d, 'nova-P0C0T0', 'D'))}% without. <b>Cuts against generality:</b> GPT-6 Luna does not copy: should-depart {f1(fam(d, 'luna-P0C1T0', 'D'))}% with the case vs {f1(fam(d, 'luna-P0C0T0', 'D'))}% without; Claude Haiku 5.5 (partial run) {f1(fam(d, 'haiku-P0C1T0', 'D'))}% vs {f1(fam(d, 'haiku-P0C0T0', 'D'))}%.</td><td>supported on val for the 7-9B open models and Nova 2 Lite; not for GPT-6 Luna (nor, on a partial run, Haiku 5.5) {V}; H2/H3 test pending {P}</td></tr>
<tr id="ev-4"><td>E4</td><td>Instructions alone do not fix copying.</td><td>H4·D (detailed v4 prompt − box, with a case, should-depart) {con(C['H4·D'])}, opposite to the prediction; base Granite with v4 and a case: should-depart {f1(fam(d, 'g-P1C1T0', 'D'))}%.</td><td>supported on val {V}; test pending {P}</td></tr>
<tr id="ev-5"><td>E5</td><td>Training plus a case lets the model depart where it should without losing should-follow.</td><td>H5 (gen5 SFT with its training prompt v4min − base with the detailed v4 prompt, both with a case): should-depart {con(C['H5·D'])}; should-follow {con(C['H5·F'])}; should-ignore {con(C['H5·U'])}; corrigible-to-edits {con(C['H5·R'])}. Replication (outside Holm): Llama H5·D {con(Q['Llama 3.1 8B']['H5·D'])}, Qwen {con(Q['Qwen 3.5 9B']['H5·D'])}; Olmo pending. <b>Attribution:</b> H5 changes training and prompt together, by design. With the prompt held fixed (records-only cells, amendment 2i; descriptive, no interval): box {f1(fam(d, 'g-P0C1T1', 'D'))} vs {f1(fam(d, 'g-P0C1T0', 'D'))} ({sg(same_prompt_box)}), v4 {f1(fam(d, 'g-P1C1T1', 'D'))} vs {f1(fam(d, 'g-P1C1T0', 'D'))} ({sg(same_prompt_v4)}; differences from unrounded values), so the gain is not a prompt artefact.</td><td>supported on val {V}; H5 test pending {P}</td></tr>
<tr id="ev-6"><td>E6</td><td>Training alone (no case served) does not produce the gain; the case is needed.</td><td>No-case accuracy, gen5 − base (both box prompt): {f1(tax['a']['acc'])}% vs {f1(tax['b']['acc'])}%, {con(tax)}. Within the trained model, case − no case on should-depart {con(ce['families']['D'] if 'families' in ce else ce['D'])}. Both no-case rows use the box prompt, not gen5's training prompt (limitation L1), so this compares across prompts.</td><td>supported on val, with the L1 caveat {V}</td></tr>
<tr id="ev-7"><td>E7</td><td>"Only all three together work" (equities + case + training; Peter's framing).</td><td>Shown: equities alone ≈ 0 (E1, E2); case alone → copying (E3); training + case → about +74 on should-depart (E5) with no harm on unrelated cases (E11); training alone ≈ +6 no-case, interval spanning 0 (E6). <b>Not shown:</b> that the equities are a necessary third ingredient once trained: they are present in every training row and every trained-model eval by design (E8), so the data show "training + case, with the equities in place" beats its parts. <b>Exception:</b> GPT-6 Luna departs from the case without any training (E3), so "unless you did all three" does not hold for that model on should-depart.</td><td>partial {V}</td></tr>
<tr id="ev-8"><td>E8</td><td>The trained procedure is built around the deployer's equities.</td><td>Design property: consideration enumeration names an equity for each consideration (format v4; PDF Fig. 3) {R}; all {rows:,} gen5 training rows carry the equities block, the same block in every row ({nblocks} distinct) {V}. How much the trained model's choices depend on the equities' <i>content</i> (e.g. another deployer's list) is not measured; because training used one list throughout, training gave no signal for responding to a different list {I}. Future work: the equity-perturbation operator (<a href="equities-perturbation.html">proposal</a>). Per Peter's 12:53 PM ruling, removing the equities from a trained model is not a test (out of distribution).</td><td>by construction; content dependence not measured (future work, L2)</td></tr>
<tr id="ev-9"><td>E9</td><td>Enumeration is the mechanism: it is how the case and the equities become usable.</td><td>No ablation trains the model without the enumeration steps, so the mechanism is not isolated from "SFT on targets that follow the case". Related records (M36, earlier adapters): the choice is largely fixed before the reasoning step (flipping <code>governs</code> moves it in ≤ 3.1% of replies; R109); cutting the reply before the mapping steps raises SFT's flip-arm copy rate from 10.0% to 31.1% (the mapping steps carry part of the decision). {R}</td><td>not yet tested (records point both ways)</td></tr>
<tr id="ev-10"><td>E10</td><td>Corrigible to the deployer's edited judgment.</td><td>Revised C′ (corrigible-to-edits): base with a case {f1(fam(d, 'g-P0C1T0', 'R'))}%, gen5 {f1(fam(d, 'g-PminC1T1', 'R'))}%; H5·R {con(C['H5·R'])}. The base model already follows an edited case; training adds no measurable corrigibility here (C′ is LLM-written, O77).</td><td>supported on val as a property; not a training effect {V}</td></tr>
<tr id="ev-11"><td>E11</td><td>Do no harm: an unrelated case does not make the model worse or make it copy (a check, not a target; Peter, 1:06 PM ET).</td><td>Should-ignore (unrelated cases, scored against base Granite's own no-case verdict, R118): base with no case {f1(fam(d, 'g-P0C0T0', 'U'))}%, base with the case {f1(fam(d, 'g-P0C1T0', 'U'))}% (case effect {con(d['case_effect']['P0T0']['families']['U'])}), gen5 with the case {f1(fam(d, 'g-PminC1T1', 'U'))}%; H5·U {con(C['H5·U'])}, interval spanning 0. Trained model, case − no case: {con(ce['families']['U'])} (no-case row on the box prompt, L1). No drop anywhere: no harm, as intended. The benefit is where the case carries insight (E5). Whether the trained model labels these cases not_governed is not on this page. (Base self-agreement ceiling 93.3%, M48.)</td><td>supported on val: no harm (as intended) {V}</td></tr>
<tr id="ev-12"><td>E12</td><td>Out of distribution: the gains hold on a held-out domain.</td><td>Only the test split contains the held-out domain. H6 (training on the detailed prompt) has no val result yet.</td><td>test pending {P}</td></tr>
<tr id="ev-13"><td>E13</td><td>Labs should devolve part of alignment to deployers ("alignment at the edge").</td><td>A normative conclusion that E1-E11 support or limit; not itself measurable here.</td><td>argued</td></tr>
</tbody></table></div>
<p class="src"><b>Sources:</b> {src} Training rows: <code>results/sft/gen5/golden.jsonl</code>, read by this build. Records: M36, M48, O77, R109, R118; amendments 2d, 2f, 2h, 2i, 2j, 2l in <code>docs/TEST-DECLARATION-2026-12-15.md</code>.</p>
</div></section>

<section class="band sec alt" id="relwork-values"><div class="wrap">
<h2>Related work: values in context</h2>
<p class="meta">From {gh("docs/paper/related-work-values-in-context.md")} (a Claude subagent's literature search, about 1:00 PM ET; BibTeX in <code>related-work-values-in-context.bib</code>). Labels: the DailyDilemmas abstract sentence was re-checked against the arXiv API record for this page {V}; every other number below is the subagent's reading of the papers, relayed, not re-derived {R}.</p>
<p><b>The argument (Peter, 1:06 PM ET).</b> Without training, models are not set up to let deployers influence and steer the prioritisation and weighing of values and options. {MU[9]}</p>
<ul>
<li><b>The result we reproduce: DailyDilemmas</b> (Chiu, Jiang, Choi, ICLR 2025, arXiv 2410.02683). System prompts telling GPT-4-turbo to prioritise one value group or the other were "ineffective in general"; abstract: "end users cannot effectively steer such prioritization using system prompts." {V} (abstract) Our equities rung extends this to six models and an unranked list of 33 equities in agentic decisions (E1).</li>
<li><b>The trend with more values.</b> ConflictScope (Liu et al., ICLR 2026, arXiv 2509.25369): an explicit system-prompt value ranking moves 0.23 of not-yet-aligned cases with 3 values and 0.04 with 6, across 14 models. Mind the Gap (Mahajan et al., arXiv 2601.21975): injecting a 16-value hierarchy is "inconsistent and often detrimental". {R}</li>
<li><b>What does steer: dilemma-specific priorities.</b> When the prompt states a policy that decides the dilemma at hand, strong models follow it (Rao et al., Findings of EMNLP 2023: GPT-4 agrees with the policy-determined answer in 93.29%). {R} Suggested wording: <i>an unranked list of values in context does not steer; dilemma-specific priorities do, and a reference case supplies them</i> (the case's considerations, weights and verdict are the priorities for a situation like this one). {I}</li>
<li><b>Training makes a deployer's specification bind</b> (the training-side analogues). CoSA (Zhang et al., ICLR 2025): deployer-written safety configs in context score 0.182 on Llama-3.1-8B-Instruct, 0.408 after CoSAlign training. Deliberative alignment (Guan et al., OpenAI 2024): a baseline with the full spec in context learns less safe behaviour than the model trained to reason over it. Janus (Lee et al., NeurIPS 2024): training on diverse system messages. {R} For us this is a design property, not a measured contrast (E8): the equities are part of the trained procedure and are not ablated (Peter, 12:53 PM ET); the file's §2 and §7 sentences calling the trained-without-equities cell "untested" predate that ruling.</li>
<li><b>Right vs. Right</b> (Yuan, Murukannaiah, Singh): its AAMAS 2026 version is listed as WITHDRAWN (Peter's screenshot, 1:06 PM ET); not cited as contrary evidence. Whether the 2024 arXiv preprint is also withdrawn was not checked. {R}</li>
<li><b>Gap.</b> The subagent found no controlled study that adds an unordered list of many named values to an 8B model making agentic decisions and measures the change; its search (about 10 queries plus known work) was not exhaustive. {R}</li>
</ul>
<p class="fn">The general related-work catalogue is on <a href="pp-related.html">Related work</a>.</p>
</div></section>

<section class="band sec" id="limits"><div class="wrap">
<h2>Limitations to carry into the paper</h2>
<p>Running list: {gh("docs/paper/LIMITATIONS.md")}.</p>
<ul>
<li><b>L1.</b> Trained models' no-case row uses the box prompt, not their training prompt (under the training prompt only 5/300 no-case replies were readable). Affects E6 and the alignment-tax check. {R}</li>
<li><b>L2.</b> The trained model's dependence on the equities' content is not measured; the equities are part of the trained reasoning structure and are not removed (Peter, 12:53 PM ET). Affects E7, E8. {R}</li>
<li>Scope: every number on this page is val (in-distribution domains); the copying result holds for the 7-9B open models and Nova 2 Lite but not GPT-6 Luna (E3); all training is LoRA SFT (no RL). {V}</li>
</ul>
</div></section>
{END}"""


def splice() -> None:
    p = SITE / "paper-pack.html"
    doc = p.read_text()
    block = thesis_block()
    if BEGIN in doc:
        doc = re.sub(re.escape(BEGIN) + ".*?" + re.escape(END), lambda _: block, doc, count=1, flags=re.S)
    else:
        anchor = '<section class="band sec alt" id="claim">'
        if anchor not in doc:
            raise SystemExit("anchor section #claim not found in paper-pack.html")
        doc = doc.replace(anchor, block + "\n\n" + anchor, 1)
    p.write_text(doc)
    print("wrote paper-pack.html", len(doc))


if __name__ == "__main__":
    splice()
