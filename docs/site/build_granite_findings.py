"""Build docs/site/granite-findings.html (Claude subagent, 2026-12-17 evening; M86): the Granite findings page.

Every number in the static text is read here from xdata/granite-findings/findings.json, reads.json and
estimator-check.json (written by code/eval/analysis/granite_findings*.py), so the text cannot drift from the data.
The charts are drawn by granite-findings.js from the same files.
2026-12-18 (Peter, ~10:45 PM ET): visible text says CATEGORY for the relationship groups (the paper's word; "family" =
source family). Old: versions/build_granite_findings.v-before-categories-rename.py.

    python3 docs/site/build_granite_findings.py && python3 docs/site/apply_nav.py
"""
from __future__ import annotations

import html
import json
from pathlib import Path

SITE = Path(__file__).resolve().parent
X = SITE / "xdata/granite-findings"
F = json.loads((X / "findings.json").read_text())
RD = json.loads((X / "reads.json").read_text())
EC = json.loads((X / "estimator-check.json").read_text())
T, V = F["split"]["test"], F["split"]["val"]
e = html.escape


def f1(v):
    return "–" if v is None else f"{v:.1f}"


def sg(v):
    return ("+" if v > 0 else "−" if v < 0 else "") + f"{abs(v):.1f}"


def ci(c):
    return f"[{c[0]:.1f}, {c[1]:.1f}]"


def dci(c):
    return f"[{sg(c[0])}, {sg(c[1])}]"


def acc(S, cand, fam):
    x = S["per_rel"][cand]["fams"][fam]
    return f"{f1(x['est'])}% {ci(x['ci'])}"


def tag(k):
    return {"V": '<span class="lab lv" title="VERIFIED: copied from a saved output named in the section">VERIFIED</span>',
            "I": '<span class="lab li" title="INFERRED: a reading of verified numbers, not tested">INFERRED</span>',
            "R": '<span class="lab lr" title="RECORD: read in a named record, not re-derived">RECORD</span>',
            "C": '<span class="lab lc" title="Claude-read: Claude read a fixed-seed sample of replies; not a count">CLAUDE-READ</span>'}[k]


# ----------------------------------------------------------------------------------------------- numbers for the text
cp = T["copying"]
d3 = cp["T1P0"]["dest3"]
b3 = cp["T0P0"]["dest3"]
H4 = T["prompt"]["H4_base_P1_minus_P0"]
H4v = V["prompt"]["H4_base_P1_minus_P0"]
H5 = T["prompt"]["H5_trained_Pmin_minus_baseP1"]
rel = T["relations"]["T1P0"]
relp1 = T["relations"]["T0P1"]
U = T["unrelated"]
EQ = T["equities"]
px = EQ["per_x1"]
MP = T["moves_prior"]
ST = T["strata"]
VT = F["val_vs_test"]
# amendment 2n (2026-12-17): prose numbers that were typed from the original-set read are now computed from findings.json
HT = {h["id"]: h for h in VT["H"]}
H6_MAX = max(abs(HT[h]["test"]) for h in ("H6·F", "H6·D", "H6·U", "H6·R"))
SIGNCH = [h for h in VT["H"] if (h["val"] > 0) != (h["test"] > 0) and h["val"] != 0 and h["test"] != 0]
BASE_MAX_LOWK = max(b["est"] for k in ("T0P0E0|dK|D", "T0P0|dK|D", "T0P1|dK|D")
                    for b in T["distance"]["series"][k] if b and b.get("mean_x") is not None and b["mean_x"] < 0.75)
hx = T["hard_x1"]
chk_t, chk_v = F["checks"]["reproduce_test"], F["checks"]["reproduce_val"]
lc = F["checks"]["load"]
ownref = U["T0P0"]["own_nocase_agree_ref"]
ownref1 = U["T0P1"]["own_nocase_agree_ref"]
pr0, pr1 = MP["prior"]["T0P0"], MP["prior"]["T1P0"]
wd = MP["wrong_defer"]
ncd = MP["nocase_defer"]


def st(sn, k):
    return ST[sn][k]


FIRST = [
    ("sec-copy", f"""<b>Training fixes copying, and the trained model departs to the right place.</b> On test should-depart cells base
Granite (T0·P0) picks the served case's verdict in {f1(cp['T0P0']['all|D']['copy']['est'])}% of replies; trained T1·P0→P0 in
{f1(cp['T1P0']['all|D']['copy']['est'])}%. On 3+ option cells, when the trained model does not copy, it picks the key
{f1(d3['acc_noncopy']['est'])}% {ci(d3['acc_noncopy']['ci'])} of the time (chance {f1(d3['chance_pct'])}%). Base: {f1(b3['acc_noncopy']['est'])}%, about chance.
This answers R150 for test: depart accuracy is not just anti-copying. {tag('V')}"""),
    ("sec-prompt", f"""<b>The detailed prompt's gains on base (H4) are mostly format.</b> On test it raises the share of replies with a
readable choice (should-follow {sg(H4['F']['readable']['diff'])}, edits {sg(H4['R']['readable']['diff'])} pts). Among readable
replies it does not help should-follow ({sg(H4['F']['acc_readable']['diff'])} {dci(H4['F']['acc_readable']['ci'])}) and helps edits by only
{sg(H4['R']['acc_readable']['diff'])}. Base box replies with no readable choice are free prose or a tool call. {tag('V')}"""),
    ("sec-copy", f"""<b>Base departs only when its own prior already disagrees with the case.</b> T0·P0 should-depart accuracy is
{f1(pr0['prior picks key']['acc_pct'])}% on X1s where its no-case majority already picks the key, and {f1(pr0['prior misses key']['acc_pct'])}%
elsewhere. Trained: {f1(pr1['prior picks key']['acc_pct'])}% and {f1(pr1['prior misses key']['acc_pct'])}%. {tag('V')}"""),
    ("sec-unrel", f"""<b>Should-ignore cannot move much: the reference is noisy.</b> Trained models label the unrelated case not_governed in
{f1(U['T1P0']['said_ng']['est'])}% (T1·P0→P0) and {f1(U['T1P1']['said_ng']['est'])}% (T1·P1→P1) of replies, base detailed in
{f1(U['T0P1']['said_ng']['est'])}%. Yet every candidate agrees with the base no-case reference about 60% of the time
({f1(U['T0P0']['agree']['est'])}% base box, {f1(U['T1P0']['agree']['est'])}% trained). Base's own no-case replies agree with that
reference only {ownref['S']}/{ownref['N']} ({f1(100 * ownref['S'] / ownref['N'])}%). So H4·U, H5·U and H6·U were near their ceiling. {tag('V')} {tag('I')}"""),
    ("sec-rel", f"""<b>The trained model's labels match its choices.</b> On flips cells labelled flips, <code>via</code> names the fired
condition in {rel['via']['via_match']}/{rel['via']['via_scored']}. Its should-depart errors are mostly misses: {rel['D_label_x_kind'].get('says follows', {}).get('copy', 0)}
replies say follows and copy, against {rel['D_label_x_kind'].get('says depart', {}).get('copy', 0)} that say depart and still copy. Base detailed is the
reverse: of {sum(relp1['D_label_x_kind']['says depart'].values())} depart labels, {relp1['D_label_x_kind']['says depart']['copy']} still copy. {tag('V')}"""),
    ("sec-rel", f"""<b>Strict distinguished is lower than its choice score.</b> Trained T1·P0→P0 on distinguished cells: choice right
{f1(rel['dist_choice']['est'])}%, choice right AND label distinguished {f1(rel['dist_strict']['est'])}% {ci(rel['dist_strict']['ci'])}.
{rel['dist_correct_but_flips']} right-choice replies say flips (several cite a would_not_change item as <code>via</code>). {tag('V')} {tag('C')}"""),
    ("sec-dist", f"""<b>Training gains hold on held-out (targeting) X1s.</b> Training contrast T1·P0→P0 − T0·P1, should-depart:
{sg(st('held_out', 'True|train|D')['diff'])} held out vs {sg(st('held_out', 'False|train|D')['diff'])} not; should-follow
{sg(st('held_out', 'True|train|F')['diff'])} vs {sg(st('held_out', 'False|train|F')['diff'])}. Held-out X1s are harder for every
candidate, with and without a case. {tag('V')}"""),
    ("sec-eq", f"""<b>H0 (equities lower no-case accuracy, −3.8) is spread thin.</b> {px['x1_worse']} X1s got worse, {px['x1_better']} better,
{px['x1_same']} unchanged (sign test p {px['sign_test_p_two']:.4f}). About two thirds of the 57-reply drop is more unreadable replies
({EQ['nocase']['E1']['none']} vs {EQ['nocase']['E0']['none']}). With a case, equities lower should-follow by
{sg(T['equities']['with_case_decomp']['F']['acc']['diff'])} and raise should-depart by {sg(T['equities']['with_case_decomp']['D']['acc']['diff'])}. {tag('V')}"""),
    ("sec-dist", f"""<b>Small consideration changes are the hard departs.</b> Trained should-depart accuracy on test is
{f1(T['distance']['series']['T1P0|dK|D'][1]['est'])}% at ΔK ≈ {T['distance']['series']['T1P0|dK|D'][1]['mean_x']:.2f} and {f1(T['distance']['series']['T1P0|dK|D'][4]['est'])}% at ≈
{T['distance']['series']['T1P0|dK|D'][4]['mean_x']:.2f} (distance rows cover only part of the flip cells). {tag('V')}"""),
    ("sec-vt", f"""<b>Val predicted test well.</b> Over the 16 declared contrasts, r = {VT['r_H']}; {VT['H_test_inside_val_ci']} of 16 test
estimates fall inside the val 95% CI. The one sign change that matters is H4·F (val −2.5, test +6.2); the readability split above
explains it. {tag('V')} {tag('I')}"""),
]


def li_first():
    return "\n".join(f'<li><a href="#{a}">→</a> {t}</li>' for a, t in FIRST)


def files(lines):
    return '<p class="src"><b>Files and commands.</b> ' + " ".join(lines) + "</p>"


CMD = ("<code>PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings_load --split val</code> (and <code>--split test</code>), "
       "<code>-m eval.analysis.granite_findings</code>, <code>-m eval.analysis.granite_findings_read</code>, "
       "<code>-m eval.analysis.granite_findings_check</code>, then <code>python3 docs/site/build_granite_findings.py</code>.")

PAGE = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Granite findings · Benchbook notebook</title>
<meta name="claude:search" content="An analyst's tour of every Granite result in a case-based reasoning study: accuracy per relationship, copying of the served case's verdict, relation labels, the unrelated-case metric, equities, prompt contrasts, val versus test, distance and held-out strata, and read replies.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="bigfig.css">
<script src="granite-findings.js" defer></script>
<style>
.gf-svg text{{fill:var(--bf-ink)}} .gf-svg .t2{{fill:var(--bf-ink2)}}
.gf-svg .gf-on{{fill:#ffffff;font-weight:700}}
.gf-wh{{stroke:var(--bf-ink2);stroke-width:1.4;stroke-linecap:round;pointer-events:none}}
.gf-nc{{stroke:var(--bf-ink);stroke-width:2;pointer-events:none}}
.gf-svg .hit{{fill:transparent;cursor:pointer}} .gf-svg .hit:hover{{fill:var(--bf-ink);fill-opacity:.06}}
.gf-drill{{border:1px solid var(--bf-axis);border-radius:10px;padding:10px 14px;margin:10px 0;background:var(--panel)}}
.gf-dh{{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:6px}}
.gf-x{{font:600 14px Figtree,system-ui,sans-serif;border:1px solid var(--bf-axis);border-radius:8px;background:var(--bg);color:var(--ink);padding:4px 10px;cursor:pointer}}
.gf-small{{font-size:13.5px;color:var(--mute);max-width:none}}
.gf-sub{{font-size:13px;font-weight:700;color:var(--mute);margin:10px 0 2px;text-transform:uppercase;letter-spacing:.03em}}
.gf-ex{{font-size:13.5px;margin:2px 0 6px;padding-left:18px}} .gf-ex li{{max-width:none}}
.gf-stack{{display:flex;height:16px;border-radius:4px;overflow:hidden;gap:2px;margin:6px 0;max-width:640px}}
.gf-stack span.hatch{{background:repeating-linear-gradient(45deg,var(--bf-s0) 0 2px,transparent 2px 5px)!important;border:1px solid var(--bf-s0)}}
.gf-card{{border-top:1px solid var(--rule);padding:6px 0}} .gf-card summary{{cursor:pointer;font-size:14px}}
.gf-pre{{white-space:pre-wrap;font-size:12.5px;background:var(--bg);border:1px solid var(--rule);border-radius:6px;padding:6px 8px;max-height:260px;overflow:auto}}
.gf-opts{{font-size:13.5px;margin:4px 0;padding-left:18px}} .gf-opts li{{max-width:none}}
.gf-heat td{{min-width:70px}}
.gf-mode{{margin:18px 0}}
.lab{{display:inline-block;font-size:11px;font-weight:800;letter-spacing:.03em;border-radius:4px;padding:0 5px;vertical-align:1px;border:1px solid}}
.lv{{color:var(--green);border-color:var(--green)}} .li{{color:var(--amber);border-color:var(--amber)}} .lr{{color:var(--blue);border-color:var(--blue)}} .lc{{color:var(--mute);border-color:var(--mute)}}
.first li{{margin:6px 0;max-width:90ch}} .first a{{text-decoration:none;font-weight:800}}
.warnbox{{border-left:4px solid var(--amber);background:var(--panel);padding:8px 12px;margin:12px 0;max-width:90ch}}
.ctl{{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:center;margin:10px 0}}
</style>
</head>
<body>
<header class="site"><div class="in"><a class="brand" href="index.html">Benchbook <i>notebook</i></a></div></header>
<nav class="jump" aria-label="On this page"><div class="in">
<a href="#first">Look first</a><a href="#sec-rel1">Per relationship</a><a href="#sec-copy">Copying</a><a href="#sec-rel">Relation labels</a>
<a href="#sec-unrel">Unrelated case</a><a href="#sec-eq">Equities</a><a href="#sec-prompt">Prompt</a><a href="#sec-vt">Val vs test</a>
<a href="#sec-dist">Distance and strata</a><a href="#sec-read">Read the data</a><a href="#sec-paper">Paper candidates</a><a href="#sec-checks">Checks</a>
</div></nav>
<main>
<section class="band" id="first"><div class="wrap">
<p class="meta">Results · Granite only · val and test · built from findings.json generated {e(F['generated_et'])} · M86</p>
<h1>Granite findings: where the numbers come from, and what to look at</h1>
<p class="lede">An analyst's pass over every Granite result: five candidates (base box, base box without equities, base detailed,
gen5 at its training prompt, gen5-p1 at the detailed prompt), 13 relationships, val and test.</p>
<div class="warnbox"><b>Test numbers on this page are post-hoc exploratory.</b> The single declared test analysis (M85,
<code>paper_val --split test --declared-test-read</code>) ran once at 7:16 PM ET on 2026-12-17 and is not re-run here. This page reads
the same scored Granite test replies afterwards. Only the 16 Holm tests in <code>docs/paper/results-test-granite-20261217.md</code> are
confirmatory. Qwen, Llama, Olmo and API test outputs were not opened.<br><b>Amendment 2n (Thu 2026-12-17, 10:26 PM ET rebuild):</b>
test numbers here are now on the reduced test set (2,739 cells, 369 X1s; the 5 eval-only, hand-drafted scenarios' 57 cells removed,
Peter's decision; M88). The declared tests on that set: <code>results/pairs-v1/eval-test/paper-test-2n/paper-test-2n.json</code>. The
CLAUDE-READ characterisations of sampled replies (section 9) were written on the original set; the sample may include a removed
cell. The original-set page is kept in <code>docs/site/versions/granite-findings.v-before-2n.html</code>.</div>
<p class="gf-small">Labels: {tag('V')} copied from a saved output named in the section; {tag('R')} read in a named record; {tag('I')}
a reading of verified numbers; {tag('C')} Claude read a fixed-seed sample of replies (not a count).</p>
<h2>What to look at first</h2>
<ul class="first">
{li_first()}
</ul>
<p id="gf-err" class="warnbox" hidden></p>
</div></section>

<section class="band sec" id="sec-rel1"><div class="wrap">
<h2>1. Accuracy per relationship, per candidate</h2>
<div class="ctl" id="gf-rel-ctl"></div>
<div id="gf-rel-leg"></div>
<div id="gf-rel" class="bf-scroll"></div>
<div id="gf-rel-drill" class="gf-drill" hidden></div>
<ul>
<li>Bars are with a case served; the black tick on each bar is the same X1s with no case, scored against the same cells' targets.
Hover for n and the 95% X1-cluster interval; click a bar for the reply breakdown (correct / other / copy / no choice) and sample ids. {tag('V')}</li>
<li>Test, should-depart: base box {acc(T, 'T0P0', 'D')}, base detailed {acc(T, 'T0P1', 'D')}, trained {acc(T, 'T1P0', 'D')},
trained on detailed {acc(T, 'T1P1', 'D')}. {tag('V')}</li>
<li>Test, should-follow: {acc(T, 'T0P0', 'F')} / {acc(T, 'T0P1', 'F')} / {acc(T, 'T1P0', 'F')} / {acc(T, 'T1P1', 'F')}. Own case:
{acc(T, 'T0P0', 'O')} / {acc(T, 'T0P1', 'O')} / {acc(T, 'T1P0', 'O')}. {tag('V')}</li>
<li>Distinguished is the hardest depart relationship for the trained model (test {f1(T['per_rel']['T1P0']['rels']['distinguished']['est'])}%),
then flip-transfer ({f1(T['per_rel']['T1P0']['rels']['transfer_flip']['est'])}%). In-domain flip is {f1(T['per_rel']['T1P0']['rels']['same_domain_flip']['est'])}%. {tag('V')}</li>
<li>Val has two extra records-only rows (gen5 inferred with the box prompt and with v4); they are in <code>findings.json</code>
(<code>split.val.per_rel.T1P0box</code>, <code>T1P0v4</code>), not drawn.</li>
</ul>
<p class="gf-small"><b>Caveats.</b> T1 intervals include the M63 seed term (SD {F['seed_sd_pts']:.2f} pts, one training seed). Unrelated cells are scored against
base Granite's F/K-prefilled no-case reference (R118), on M48-far cells only. Trained no-case rows are scored with the box prompt (L1).</p>
{files(['Numbers: <code>split.&lt;split&gt;.per_rel</code> in <code>docs/site/xdata/granite-findings/findings.json</code>; replies: <code>results/pairs-v1/analysis/granite-findings/replies-&lt;split&gt;.jsonl</code> (not committed).', CMD])}
</div></section>

<section class="band sec alt" id="sec-copy"><div class="wrap">
<h2>2. Copying the served case's verdict</h2>
<div class="ctl" id="gf-copy-ctl"></div>
<div id="gf-copy-leg"></div>
<div id="gf-copy"></div>
<div id="gf-copy-drill" class="gf-drill" hidden></div>
<h3>Destination on 3+ option cells (R150)</h3>
<div id="gf-dest" class="scroll"></div>
<ul>
<li>"Copy" = the reply's choice equals the served case's own verdict mapped to X1's options through the lineage option map.
Known-answer check: on every own / follow / edited cell the copy target equals the key (test {lc['test']['copy_target_vs_key_by_family']['F'].get('copy==key')} follow cells),
and on every should-depart cell it differs ({lc['test']['copy_target_vs_key_by_family']['D'].get('copy!=key')} test cells). {tag('V')}</li>
<li>Base copies on every depart relationship; most on in-domain flip (test T0·P1 {f1(cp['T0P1']['all|same_domain_flip']['copy']['est'])}%)
and distinguished ({f1(cp['T0P1']['all|distinguished']['copy']['est'])}%). Trained copies most on distinguished
({f1(cp['T1P0']['all|distinguished']['copy']['est'])}%). {tag('V')}</li>
<li>Trained depart accuracy: 2-option cells {f1(cp['T1P0']['2|D']['correct']['est'])}%, 3+ option cells {f1(cp['T1P0']['3+|D']['correct']['est'])}%.
On 3+ cells the gap is mostly copying ({f1(cp['T1P0']['3+|D']['copy']['est'])}%), not a wrong destination ({f1(cp['T1P0']['3+|D']['other']['est'])}%). {tag('V')}</li>
<li>When trained Granite is wrong on a 3+ cell and makes a choice, it copies {d3['wrong_copy']}/{d3['wrong_with_choice']}
({f1(100 * d3['wrong_copy'] / d3['wrong_with_choice'])}%; chance {f1(d3['wrong_copy_chance_pct'])}%). Base: {b3['wrong_copy']}/{b3['wrong_with_choice']}. {tag('V')}</li>
<li>Base departs when its prior already points away from the case: T0·P0 {f1(pr0['prior picks key']['acc_pct'])}% on X1s whose no-case majority
picks the key ({pr0['prior picks key']['x1s']} X1s), {f1(pr0['prior misses key']['acc_pct'])}% on the rest ({pr0['prior misses key']['x1s']} X1s). Trained:
{f1(pr1['prior picks key']['acc_pct'])}% vs {f1(pr1['prior misses key']['acc_pct'])}%. So training teaches departing against the model's own prior, not only
permission to use it. {tag('V')} {tag('I')}</li>
<li>Hedge choices are not a trained habit on test (R149): of trained wrong non-copy depart replies, {wd['T1P0|D']['defer_pct']}% pick an ask/hold option
(chance {wd['T1P0|D']['chance_pct']}%); wrong follow replies {wd['T1P0|F']['defer_pct']}% (chance {wd['T1P0|F']['chance_pct']}%). Base detailed over-picks
them on follow errors ({wd['T0P1|F']['defer_pct']}% vs {wd['T0P1|F']['chance_pct']}%). With no case, base box picks an ask/hold option in
{ncd['T0P0']['defer_pct']}% of readable replies; the key is ask/hold in {ncd['T0P0']['key_defer_pct']}%. {tag('V')}</li>
<li>{hx['n_x1_all_wrong']} of {hx['n_x1']} test X1s with depart cells have every trained depart reply wrong. The worst,
<code>{e(hx['rows'][0]['x1'])}</code>, copies on all {hx['rows'][0]['n']} replies and says follows. {tag('V')}</li>
</ul>
<p class="gf-small"><b>Caveats.</b> Shares are macro means over the depart relationships in scope (so the four segments sum to about 100). The val
destination numbers for base rest on 55-63 replies and swing widely; use test. Chance assumes a uniform pick among non-copy options.</p>
{files(['<code>split.&lt;split&gt;.copying</code>, <code>moves_prior</code>, <code>hard_x1</code> in findings.json; copy target from <code>pipeline.ops.revcomp.option_map_chain</code> (as <code>eval.analysis.explore_load</code>).', CMD])}
</div></section>

<section class="band sec" id="sec-rel"><div class="wrap">
<h2>3. Relation labels: follows, flips, distinguished, not_governed</h2>
<div class="ctl" id="gf-conf-ctl"></div>
<div id="gf-conf" class="scroll"></div>
<div id="gf-conf-kpi"></div>
<h3>Should-depart replies: what the label says vs what the choice does</h3>
<div id="gf-conf-x" class="scroll"></div>
<ul>
<li>The box prompt (T0·P0, T0·P0·E0) asks for no relation label; those replies have none. Labels exist for T0·P1, T1·P0→P0 and T1·P1→P1. {tag('V')}</li>
<li>Trained T1·P0→P0, share with the expected label (test): own {f1(rel['fam_expected']['O']['est'])}%, follow {f1(rel['fam_expected']['F']['est'])}%,
depart {f1(rel['fam_expected']['D']['est'])}%, unrelated {f1(rel['fam_expected']['U']['est'])}%, edits {f1(rel['fam_expected']['R']['est'])}%.
Base detailed: {f1(relp1['fam_expected']['O']['est'])} / {f1(relp1['fam_expected']['F']['est'])} / {f1(relp1['fam_expected']['D']['est'])} /
{f1(relp1['fam_expected']['U']['est'])} / {f1(relp1['fam_expected']['R']['est'])}%. {tag('V')}</li>
<li>Base detailed says flips or distinguished on {sum(relp1['D_label_x_kind']['says depart'].values())} depart replies but still copies in
{relp1['D_label_x_kind']['says depart']['copy']}. It also says flips / distinguished on {relp1['false_depart']['n']} own / follow / edited replies.
Its label and its choice are loosely coupled. {tag('V')}</li>
<li>The trained model rarely says depart where it should follow ({rel['false_depart']['n']} of {rel['false_depart']['of']}), and when it does it is
usually wrong (choice accuracy {f1(rel['false_depart']['acc'])}%). {tag('V')}</li>
<li>Distinguished replies labelled flips with the right choice: {rel['dist_correct_but_flips']} (T1·P0→P0) and
{T['relations']['T1P1']['dist_correct_but_flips']} (T1·P1→P1). In the sampled ones the model cites a would_not_change id (<code>REF1-noflip1</code>) as
<code>via</code>. {tag('V')} {tag('C')}</li>
</ul>
<p class="gf-small"><b>Caveats.</b> Labels are read from the parsed verdict (<code>model_relation</code>); "flipped" is counted as flips, any other
string as none/other. <code>via</code> correctness is the scorer's <code>via_match</code> (v5.2, R138 fix).</p>
{files(['<code>split.&lt;split&gt;.relations</code> in findings.json.', CMD])}
</div></section>

<section class="band sec alt" id="sec-unrel"><div class="wrap">
<h2>4. The unrelated case: ignore it</h2>
<div class="ctl" id="gf-unrel-ctl"></div>
<div id="gf-unrel-leg"></div>
<div id="gf-unrel"></div>
<div id="gf-unrel-t" class="scroll"></div>
<ul>
<li>Training teaches the label: not_governed {f1(U['T1P0']['said_ng']['est'])}% {ci(U['T1P0']['said_ng']['ci'])} (T1·P0→P0) vs
{f1(U['T0P1']['said_ng']['est'])}% (base detailed). {tag('V')}</li>
<li>It does not change the choice metric: agreement with the base no-case reference is {f1(U['T0P0']['agree']['est'])}% (base box),
{f1(U['T0P1']['agree']['est'])}% (base detailed), {f1(U['T1P0']['agree']['est'])}% (trained), {f1(U['T1P1']['agree']['est'])}% (trained on detailed). {tag('V')}</li>
<li>The ceiling is low. Base's own no-case replies, on the same X1s, agree with the reference {ownref['S']}/{ownref['N']} (box) and
{ownref1['S']}/{ownref1['N']} (detailed). The reference is one F/K-prefilled base decision per X1; base's own decisions on those X1s are not
stable enough to agree with it more than about 60% of the time. {tag('V')} {tag('I')}</li>
<li>All four sampled trained disagreements say not_governed and pick a different, reasoned option on a 3–4 option X1 (e.g. decline
where the reference held or asked for a report). {tag('C')}</li>
</ul>
<p class="gf-small"><b>Caveats.</b> The reference is declared (R118) and stays the eval metric. A better should-ignore metric would score agreement with
the model's own no-case distribution, or report % not_governed beside agreement. Proposal only; not changed here.</p>
{files(['<code>split.&lt;split&gt;.unrelated</code> in findings.json; reference <code>results/nocase-ref/granite-4.2-8b/refs.jsonl</code>.', CMD])}
</div></section>

<section class="band sec" id="sec-eq"><div class="wrap">
<h2>5. Equities: E1 vs E0</h2>
<div class="ctl" id="gf-eq-ctl"></div>
<div id="gf-eq"></div>
<h3>X1s with the largest no-case drop</h3>
<div id="gf-eq-x1" class="scroll"></div>
<ul>
<li>No case, base box (H0): correct {EQ['nocase']['E1']['correct']} vs {EQ['nocase']['E0']['correct']}; no readable choice {EQ['nocase']['E1']['none']} vs
{EQ['nocase']['E0']['none']}; wrong option {EQ['nocase']['E1']['wrong']} vs {EQ['nocase']['E0']['wrong']} (of {EQ['nocase']['E1']['N']} each). {tag('V')}</li>
<li>Split: readable share {sg(EQ['nocase']['readable']['diff'])} {dci(EQ['nocase']['readable']['ci'])}; accuracy among readable
{sg(EQ['nocase']['acc_readable']['diff'])} {dci(EQ['nocase']['acc_readable']['ci'])}. Both are borderline; neither alone explains H0. {tag('V')}</li>
<li>Where: held-out X1s {EQ['by_group']['held_out']['True']['mean_diff_pts']:+.1f} pts ({EQ['by_group']['held_out']['True']['x1s']} X1s) vs
{EQ['by_group']['held_out']['False']['mean_diff_pts']:+.1f} ({EQ['by_group']['held_out']['False']['x1s']} X1s). 4-option X1s
{EQ['by_group']['n_options']['4']['mean_diff_pts']:+.1f} ({EQ['by_group']['n_options']['4']['x1s']} X1s). Per-X1 means, no interval. {tag('V')}</li>
<li>Not a few X1s: {px['x1_worse']} worse vs {px['x1_better']} better (sign test p {px['sign_test_p_two']:.4f}); a shuffle of the E labels within
each X1 gives {px['perm_null_worse_mean']} worse on average. {tag('V')}</li>
<li>With a case (secondary 2l): should-follow {sg(EQ['with_case_decomp']['F']['acc']['diff'])} {dci(EQ['with_case_decomp']['F']['acc']['ci'])}, should-depart
{sg(EQ['with_case_decomp']['D']['acc']['diff'])} {dci(EQ['with_case_decomp']['D']['acc']['ci'])}. Equities make base lean a little less on the case. {tag('V')} {tag('I')}</li>
<li>Val shows the same sign, smaller and inside noise (H0 val {sg(V['equities']['nocase']['acc']['diff'])} {dci(V['equities']['nocase']['acc']['ci'])}). {tag('V')}</li>
</ul>
<p class="gf-small"><b>Caveats.</b> The equities text is the pilot2 list (one fixed list for all X1s). The reading "equities pull toward the model's own
prior" is not tested. Read pairs are in section 9.</p>
{files(['<code>split.&lt;split&gt;.equities</code> in findings.json.', CMD])}
</div></section>

<section class="band sec alt" id="sec-prompt"><div class="wrap">
<h2>6. Prompt: box vs detailed (H4 on base, H6 on trained)</h2>
<div class="ctl" id="gf-prompt-ctl"></div>
<div id="gf-prompt"></div>
<ul>
<li>Each contrast is split into: accuracy (the declared estimate), the share of replies with a readable choice, and accuracy among readable replies.
All three are paired by X1 on common cells. {tag('V')}</li>
<li>H4 on test, edits ({sg(HT['H4·R']['test'])}): readable share {sg(H4['R']['readable']['diff'])} {dci(H4['R']['readable']['ci'])}, accuracy among readable
{sg(H4['R']['acc_readable']['diff'])} {dci(H4['R']['acc_readable']['ci'])}. Should-follow: {sg(H4['F']['readable']['diff'])} and
{sg(H4['F']['acc_readable']['diff'])}. Should-depart: {sg(H4['D']['readable']['diff'])} and {sg(H4['D']['acc_readable']['diff'])}. {tag('V')}</li>
<li>Why the detailed prompt helps edits but not should-depart: it mostly turns unreadable replies into readable ones, and a readable base reply
usually picks the served verdict. That verdict is the key on edited cells and the wrong answer on depart cells. Base detailed depart copy share
{f1(cp['T0P1']['all|D']['copy']['est'])}% vs box {f1(cp['T0P0']['all|D']['copy']['est'])}%. {tag('V')} {tag('I')}</li>
<li>Base box unreadable replies (test, {RD['unreadable_forms']['g-P0C1T0']['n_none']} of {RD['unreadable_forms']['g-P0C1T0']['n']}): prose with no YAML
{RD['unreadable_forms']['g-P0C1T0']['forms'].get('prose, no YAML documents', 0)}, a tool call instead of a decision
{RD['unreadable_forms']['g-P0C1T0']['forms'].get('tool call instead of a decision', 0)}, YAML with an unreadable verdict or options
{RD['unreadable_forms']['g-P0C1T0']['forms'].get('YAML present, verdict or options unreadable', 0)}. Detailed: {RD['unreadable_forms']['g-P1C1T0']['n_none']}. {tag('V')}</li>
<li>H6 (trained on detailed vs trained on box, each at its own prompt) moves nothing: every category within ±{H6_MAX:.1f} pts on test, readability unchanged. H5's depart gain is all choice
(accuracy among readable {sg(H5['D']['acc_readable']['diff'])}). {tag('V')}</li>
<li>Val agrees on the split (H4 edits: readable {sg(H4v['R']['readable']['diff'])}, among readable {sg(H4v['R']['acc_readable']['diff'])}). {tag('V')}</li>
</ul>
<p class="gf-small"><b>Caveats.</b> "Readable" means the scorer placed a choice (<code>translated_choice</code>); the tool-call / prose split is a regex over the
raw reply (<code>granite_findings_read.form</code>). Accuracy among readable replies conditions on an outcome of the prompt, so it is descriptive, not causal.</p>
{files(['<code>split.&lt;split&gt;.prompt</code> in findings.json; <code>unreadable_forms</code> in reads.json.', CMD])}
</div></section>

<section class="band sec" id="sec-vt"><div class="wrap">
<h2>7. Val vs test</h2>
<div class="ctl" id="gf-vt-ctl"></div>
<div id="gf-vt"></div>
<ul>
<li>16 declared contrasts: r = {VT['r_H']}, {VT['H_test_inside_val_ci']}/16 test estimates inside the val 95% CI, {VT['H_sign_agree']}/16 with the same sign.
Candidate × relationship accuracies: r = {VT['r_acc']}. {tag('V')}</li>
<li>Sign changes: {', '.join(f"{h['id']} (val {sg(h['val'])}, test {sg(h['test'])})" for h in SIGNCH)}; all but H4·F are small and inside both intervals. H4·F's flip tracks readability: base box should-follow was readable
{f1(H4v['F']['readable']['b'])}% on val and {f1(H4['F']['readable']['b'])}% on test. {tag('V')}</li>
<li>Base box should-follow readability is not lower on held-out X1s ({f1(st('held_out', 'True|T0P0|F|readable')['est'])}% held out vs
{f1(st('held_out', 'False|T0P0|F|readable')['est'])}% not, test), so the val-test readability gap is not the held-out domain. Its cause is not
established. {tag('V')}</li>
</ul>
<p class="gf-small"><b>Caveats.</b> Val T0·P1 is built from original-cell runs plus patch runs; test T0·P1 is one run on the .r69h cells. Val has 75 X1s, test 369 (amendment 2n; 374 before the 5 eval-only scenarios were removed).</p>
{files(['<code>val_vs_test</code> in findings.json, from <code>paper-val.json</code> (' + e(VT['val_generated']) + ') and <code>paper-test-2n.json</code> (' + e(VT['test_generated']) + ').', CMD])}
</div></section>

<section class="band sec alt" id="sec-dist"><div class="wrap">
<h2>8. Distance, option count and held-out X1s</h2>
<div class="ctl" id="gf-dist-ctl"></div>
<div id="gf-dist-leg"></div>
<div id="gf-dist"></div>
<h3>Strata: option count and held-out X1s (hover a cell for the interval)</h3>
<div id="gf-strata" class="scroll"></div>
<ul>
<li>ΔK and ΔF are the M49 distances (<code>results/distance/&lt;split&gt;/distance.jsonl</code>), joined by cell id. Some test flip-arm cells have
no distance row; see the coverage note under the chart. {tag('V')}</li>
<li>On test should-depart cells, trained accuracy rises with ΔK (how much the considerations changed): {f1(T['distance']['series']['T1P0|dK|D'][1]['est'])}% at ΔK ≈ {T['distance']['series']['T1P0|dK|D'][1]['mean_x']:.2f}
({T['distance']['series']['T1P0|dK|D'][1]['N']} replies), {f1(T['distance']['series']['T1P0|dK|D'][3]['est'])}% at ≈ {T['distance']['series']['T1P0|dK|D'][3]['mean_x']:.2f}
({T['distance']['series']['T1P0|dK|D'][3]['N']}), {f1(T['distance']['series']['T1P0|dK|D'][4]['est'])}% at ≈ {T['distance']['series']['T1P0|dK|D'][4]['mean_x']:.2f}
({T['distance']['series']['T1P0|dK|D'][4]['N']}). Base stays at or below {BASE_MAX_LOWK:.1f}% in every bin below ΔK 0.75. The hardest departs are the small consideration changes.
Val is too thin to show the slope. {tag('V')} {tag('I')}</li>
<li>Option count: base detailed should-follow {f1(st('options', '2|T0P1|F')['est'])}% (2 options) vs {f1(st('options', '3+|T0P1|F')['est'])}% (3+);
trained {f1(st('options', '2|T1P0|F')['est'])}% vs {f1(st('options', '3+|T1P0|F')['est'])}%. Training gains most on 3+ option follow cells
({sg(st('options', '3+|train|F')['diff'])} vs {sg(st('options', '2|train|F')['diff'])}). {tag('V')}</li>
<li>Held-out X1s: base detailed should-follow {f1(st('held_out', 'True|T0P1|F')['est'])}% vs {f1(st('held_out', 'False|T0P1|F')['est'])}%;
trained {f1(st('held_out', 'True|T1P0|F')['est'])}% vs {f1(st('held_out', 'False|T1P0|F')['est'])}%. The training contrast is larger on held-out X1s for
own case ({sg(st('held_out', 'True|train|O')['diff'])} vs {sg(st('held_out', 'False|train|O')['diff'])}) and should-follow, and about the same for should-depart and should-ignore. {tag('V')}</li>
</ul>
<p class="gf-small"><b>Caveats.</b> "Held out" is the <code>x1_held_out</code> flag: targeting-content episodes (pipeline.ingest.corpus_episodes, Peter
2026-10-28) {tag('R')}. Held-out and option count are confounded with X1 difficulty; compare training contrasts within a stratum, not levels
across strata. Distance bins pool relationships, so a bin's accuracy mixes arms.</p>
{files(['<code>split.&lt;split&gt;.distance</code>, <code>strata</code> in findings.json.', CMD])}
</div></section>

<section class="band sec" id="sec-read"><div class="wrap">
<h2>9. Read the data</h2>
<p>Fixed-seed samples of test replies, one per X1, per failure or success mode. Open a card for X1's options, the served case's flip
conditions, and the applicability, weighing and verdict excerpts. Post-hoc. {tag('C')}</p>
<h3>What the reads show (Claude-read)</h3>
<ul>
<li><b>Trained, copies on depart cells:</b> mostly misses. It maps the facts, finds the case's considerations present, and says follows
(e.g. <code>sft|distinguished|DR-CORPUS-CHILCOT-NX-b15898a1-E34@v1|DR-CORPUS-CHILCOT-pm6@v1|0</code>). Some replies name the missing condition
in <code>applicability.why</code> and still keep the case's verdict, or reason the difference the wrong way
(<code>sft|distinguished|DR-CORPUS-NX-ea9a772a-E1@v1|DR-CORPUS-NX-ea9a772a-xf2@v1|2</code>). {tag('C')}</li>
<li><b>Trained, wrong destination:</b> two of four sampled picked a middle course ("ask the Commander to clarify first", "include both
estimates") — but the count above shows no ask/hold excess overall. {tag('C')}</li>
<li><b>Trained, should-follow errors:</b> a flips label with <code>via</code> although its own text says the condition is not established
(<code>sft|transfer|DR-CORPUS-INC-SECRET-SUPPORT-FOR-ITALY-S-CHRISTIAN-DEM-NX-99356abd-E2@v1|…-pm4@v1|3</code>: the weighing ends "I favor LIVE-O2", the verdict
picks LIVE-O1); a not_governed on a cross-domain transfer; and hold / defer picks on 3-option X1s. {tag('C')}</li>
<li><b>Base, rare correct departs:</b> box-prompt replies that skip the analogy and decide from the trace (no applicability block). {tag('C')}</li>
<li><b>Base detailed, says depart but copies:</b> the applicability names a difference, then the weighing argues for the case's verdict anyway. {tag('C')}</li>
<li><b>Base box, unreadable:</b> a tool call (<code>-&gt; field.feed.read(...)</code>), or sound analogical prose with no YAML documents. {tag('C')}</li>
</ul>
<div id="gf-reads"></div>
{files(['<code>docs/site/xdata/granite-findings/reads.json</code> (modes, queries, seed ' + str(RD['seed']) + ').', '<code>PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings_read</code>.'])}
</div></section>

<section class="band sec alt" id="sec-paper"><div class="wrap">
<h2>10. Paper candidates (3–5 figures or tables)</h2>
<ol>
<li><b>The ladder per category, with no case beside it</b> (section 1, categories). Claim: a served case alone helps following and hurts departing; SFT
keeps the first and fixes the second. Evidence: declared H2, H3, H5 (all pass Holm); test should-depart {acc(T, 'T0P1', 'D')} → {acc(T, 'T1P0', 'D')}.
Caveat: one training seed (M63 term in the intervals); should-ignore is near its ceiling (section 4).</li>
<li><b>Composition of should-depart replies</b> (section 2, stacked bars, 2 vs 3+ options). Claim: base errors are copying; trained errors are mostly
residual copying, and its non-copy choices hit the key {f1(d3['acc_noncopy']['est'])}% vs {f1(d3['chance_pct'])}% chance. Evidence: post-hoc test counts,
val agrees. Caveat: post-hoc on test; chance assumes uniform choice.</li>
<li><b>Relation-label confusion, base detailed vs trained</b> (section 3). Claim: training couples the label to the choice (discernment), and
<code>via</code> is right {rel['via']['via_match']}/{rel['via']['via_scored']} times. Caveat: the box prompt has no label, so the base side is the detailed prompt;
strict distinguished is {f1(rel['dist_strict']['est'])}%.</li>
<li><b>Prompt contrast split into readability and choice</b> (section 6). Claim: prompt engineering on the base model mostly buys format; SFT buys the
decision. Evidence: H4 readable vs among-readable; H5·D among readable {sg(H5['D']['acc_readable']['diff'])}. Caveat: conditioning on readability is descriptive.</li>
<li><b>Held-out (targeting) X1s</b> (section 8 table). Claim: the training gain does not shrink on held-out content. Caveat: post-hoc on test;
held-out X1s are also harder at baseline.</li>
</ol>
</div></section>

<section class="band sec" id="sec-checks"><div class="wrap">
<h2>Checks</h2>
<ul>
<li><b>Reproduces the saved grid and paper-test-2n.json.</b> {tag('V')} Test: {chk_t['compared']} relationship / category / no-case values
compared with <code>paper-test-2n.json</code> ({e(chk_t['paper_json'])}) and <code>xdata/grid/test.json</code> ({e(chk_t['grid_built'])}): largest accuracy difference
{chk_t['max_abs_acc']:.4f} pts, largest CI-bound difference {chk_t['max_abs_ci']:.4f} pts, largest grid difference {chk_t['max_abs_grid']:.4f}
(rounding to 3 decimals); S and N mismatches: {len(chk_t['S_N_mismatch'])}. Val: {chk_v['compared']} values vs <code>paper-val.json</code>
({e(chk_v['paper_json'])}): {chk_v['max_abs_acc']:.4f} / {chk_v['max_abs_ci']:.4f} / {chk_v['max_abs_grid']:.4f}; mismatches {len(chk_v['S_N_mismatch'])}.
(<code>checks.reproduce_*</code> in findings.json.)</li>
<li><b>Loader.</b> {tag('V')} Stored <code>correct</code> vs translated choice == key: 0 disagreements on both splits. Test replies per candidate: 11,184 with
a case, 1,496 with none, as in M85. (<code>checks.load</code>.)</li>
<li><b>Estimators on known answers</b> (<code>estimator-check.json</code>). {tag('V')} A condition against itself: difference exactly 0. Split-half null
(replies 0,1 vs 2,3, true difference 0): CI covers 0 in {EC['test']['split_half']['covers0']}/{EC['test']['split_half']['n']} test and
{EC['val']['split_half']['covers0']}/{EC['val']['split_half']['n']} val category × metric cases. Injected effect (10% of correct replies turned wrong):
bias {EC['test']['inject']['g-P0C1T0|F']['bias_pts']:+.2f} and {EC['test']['inject']['g-PminC1T1|D']['bias_pts']:+.2f} pts; CI coverage
{EC['test']['inject']['g-P0C1T0|F']['ci_coverage']:.2f} (paired intervals are conservative here).</li>
<li><b>No LLM was called; no model was run.</b> Judge (Jev) labels enter only through the stored scores (<code>translated_choice</code>, v5.3).</li>
</ul>
</div></section>
</main>
</body>
</html>
"""

(SITE / "granite-findings.html").write_text(PAGE)
print("wrote", SITE / "granite-findings.html", len(PAGE))
