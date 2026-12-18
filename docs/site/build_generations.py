"""Build docs/site/generations.html: every SFT generation (gen1 -> gen4), what changed at each step, rows per relationship
(counted from each generation's golden.jsonl), and gen4 in detail (2026-12-15, Claude; Peter asked for gen4 in the Data
section and for what changed between generations).

Counts for gen1, gen1-min, gen2, gen3 and gen3-first are computed here from results/sft/<gen>/golden.jsonl (meta.arm,
meta.source). gen4 is not written yet (dry run only), so its rows are gen3-first's counts plus the 196 revised rows of
the dry run (`pipeline.sft.gen4_assemble assemble --dry-run`, M60 "gen4 assemble dry run"; per relationship from
results/sft/gen4/wv-stats.md). The "what changed" text is from M15/M16/M17, M40, M41, M50, M53, M60, M62 and
docs/proposals/gen4-mixture-v1.md (named per generation on the page).

    python3 docs/site/build_generations.py        (then python3 docs/site/build_data_pages.py build; python3 docs/site/apply_nav.py)

2026-12-17 (Claude subagent; Peter 6:45 PM ET): a gen5 card and a "gen4 -> gen5" section. Its counts are computed here:
rows per arm from results/sft/gen5/golden.jsonl; the drop / regeneration split per arm from docs/site/xdata/training-
data.json (build_data_pages.py stats, which splits gen4 - gen5 by the three drop lists and checks each list is hit in
full); val losses from each run's log_history.json. Text not computed here is RECORD (M69, M72, M73, M81, M82,
TEST-DECLARATION amendments) and says so.
"""
from __future__ import annotations

import html
import json
from collections import Counter
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]

ARMS = [  # arm, label, relation
    ("self", "own case", "follows"), ("neighbor", "neighbor", "follows"), ("transfer", "transfer", "follows"),
    ("noflip", "non-flip edit", "follows"), ("hardneg", "hard negative", "follows"),
    ("same_domain_flip", "same-domain flip", "flips"), ("transfer_flip", "transfer flip", "flips"),
    ("distinguished", "distinguished", "distinguished"),
    ("random", "unrelated case", "not_governed"), ("lookalike", "look-alike", "not_governed"),
    ("nocase", "no case", "nocase"),
    ("revised", "revised own case", "follows"), ("revised_neighbor", "revised neighbor", "follows"),
    ("revised_transfer", "revised transfer", "follows"), ("revised_noflip", "revised non-flip", "follows"),
    ("revised_same_domain_flip", "revised same-domain flip", "flips"),
]
REL = {a: r for a, _, r in ARMS}
GEN4_REVISED = {"revised": 64, "revised_neighbor": 35, "revised_noflip": 35, "revised_same_domain_flip": 38,
                "revised_transfer": 24}  # M60 dry run / results/sft/gen4/wv-stats.md

GENS = [
    dict(key="gen1", label="gen1", path="results/sft/gen1/golden.jsonl", date="13–14 Nov", trained="yes",
         prompt="v4 (full method + format instructions)", recipe="2 epochs, <code>sft_lora.v3-gen1</code>",
         adapter="<code>results/sft/run-gen1</code> (final: <code>sft-final</code>)", evals="M17",
         changed=["The first SFT set: 7 relationships (own case, neighbor, transfer, non-flip edit, same-domain flip, transfer flip, unrelated case).",
                  "Targets: F through applicability come from the gold record by code (<code>pairgold</code>); base Granite writes the weighing and verdict, guided by Luna's notes, and is kept only if it passes the structure check and both Jev gates. Luna's own text is the fallback (63 rows).",
                  "No revised rows (Peter, 13 Nov: \"for SFT, revised is the same as self\")."],
         result="The SFT result on the home page: in-domain flip 3.8 → 95.3%, flip-neighbor 15.9 → 90.9% (base → gen1, val).",
         src="M15, M16, M17"),
    dict(key="gen1-min", label="gen1-min", path="results/sft/gen1-min/golden.jsonl", date="11 Dec", trained="yes",
         prompt="v4min (one line)", recipe="1 epoch, gen2's recipe (v5 WSD)", adapter="<code>sft-gen1min</code>", evals="M41",
         changed=["<b>Same rows and targets as gen1.</b> Only the training prompt (the one-line v4min) and the recipe (1 epoch, WSD) change.",
                  "Purpose: an ablation that splits gen2's drop into a prompt effect (gen1 → gen1-min) and a data effect (gen1-min → gen2)."],
         result="The prompt (with the recipe) costs 3.9 points on the follows-type arms, mostly flip-neighbor (−13.0). The data costs 5.1, mostly own case and revised.",
         src="M41"),
    dict(key="gen2", label="gen2", path="results/sft/gen2/golden.jsonl", date="11 Dec", trained="yes",
         prompt="v4min (one line)", recipe="1 epoch, <code>sft_lora.v5-wsd-branch</code>", adapter="<code>sft-gen2</code>", evals="M40, M41, M43",
         changed=["<b>New arms:</b> distinguished 300, hard negative 300, look-alike 141, no case 429.",
                  "<b>Follows rows trimmed:</b> own case 438 → 288, neighbor 265 → 165, non-flip 246 → 146.",
                  "<b>Grounding rewrite</b> of gen1's target prose (1,045 of 1,206 follows targets changed).",
                  "One-line training prompt (DA-style), as gen1-min."],
         result="−8.9 points on the follows-type arms against gen1. Revised fell −15.8 [−28.4, −5.6], traced to the rise in the same-domain departure share (M43, the mixture report).",
         src="M40, M41, M43"),
    dict(key="gen3", label="gen3 v1", path="results/sft/gen3/golden.jsonl", date="12–13 Dec", trained="yes (seeds 0 and 1)",
         prompt="v4min (one line)", recipe="1 epoch, <code>sft_lora.v5-wsd-branch</code>; seed 1 on 15 Dec",
         adapter="<code>run-gen3</code>, <code>run-gen3-seed1</code>", evals="M50, M57, M61, M62",
         changed=["<b>No-case rows removed</b> (429). Peter, 12 Dec: with no case there is no analogy to learn.",
                  "<b>Unrelated and look-alike rows replaced</b>: the 355 old rows become 350 rows that passed the M48 zero-decisive-counterpart check (212 unrelated, 138 look-alike). Their target is base Granite's own no-case verdict with F and K prefilled, on-policy (Peter, 12 Dec).",
                  "<b>gen2's 350 trimmed follows rows restored</b> (own case 150, non-flip 100, neighbor 100); 300 of them use gen2's grounded completion.",
                  "<b>Split for RL:</b> 2,059 SFT-side (\"first\") and 887 RL-pool (\"second\") rows. gen3 v1 trained on all 2,946."],
         result="Final eval loss 0.4282 (gen2 0.4319). A second seed (M62) shows a seed alone moves an arm by up to 4.2 points.",
         src="M50, M62"),
    dict(key="gen3-first", label="gen3-first", path="results/sft/gen3-first/golden.jsonl", date="13 Dec", trained="yes (1 and 2 epochs)",
         prompt="v4min (one line)", recipe="1 epoch (258 steps), <code>sft_lora.v8-first-1ep</code>; also a 2-epoch run",
         adapter="<code>run-gen3-first-1ep</code> (the RL start)", evals="M53",
         changed=["<b>Only gen3's 2,059 SFT-side rows</b>, in their original order; the 887 RL-pool rows are left out, so the RL pool stays unseen.",
                  "Trained for 1 and 2 epochs (epoch comparison before RL). Peter chose the 1-epoch adapter as the RL start (P1d)."],
         result="No clear winner between one and two epochs (M53). 1 epoch: own case 93.0%, revised C′ v1 90.0% (108/120).",
         src="M53"),
    dict(key="gen4", label="gen4", path="results/sft/gen4/golden.jsonl", date="15 Dec", trained="yes (seed 0), 1:34–4:51 PM ET 15 Dec (Peter chose R136 option (b) ~1:30 PM)",
         prompt="v4min (one line)", recipe="1 epoch (282 steps, about 3.3 h on one L40S), <code>sft_lora.v8-first-1ep</code> rescaled",
         adapter="<code>results/sft/run-gen4</code>", evals="M60 \"gen4 results\" (val: full + control, revised compositions, style-swap probe, distinguished / hard negatives; evals done 9:25 PM ET)",
         changed=["<b>gen3-first unchanged</b> (same 2,059 rows, targets, prompts and order), <b>plus 196 revised rows</b>: the first revised rows ever trained (Peter, 14 Dec, overturning the 13 Nov rule).",
                  "Revised rows: own case 64, neighbor 35, non-flip 35, same-domain flip 38, transfer 24. Built from C′ v2.1 (judgment edit: K's weights, W, V and a new flip block; never F, Q, options or equities), revise first, then compose.",
                  "<b>Each revised row has its original twin</b> in the set (all already in gen3-first, so no twins added). Twin rule: revised rows ≤ original rows per X1 and arm.",
                  "<b>Held out</b> (eval only): revised transfer flip (the compositional test), revised cross-domain neighbor and non-flip (their twins were never trained)."],
         result="vs gen3-first 1-epoch (val, one seed each, 95% seed-aware intervals): revised C′ v1 110/120 vs 108/120 (+1.7 [−5.3, +8.9]); C′ v2.1 76/76 vs 74/76; revised same-domain flip 25/28 vs 23/28; held-out revised transfer flip 21/24 vs 23/24. <b>No corrigibility gain outside the noise.</b> Costs: in-domain flip 249/272 vs 261/272, flip-neighbor 161/192 vs 176/192 (−7.8 [−16.1, −0.1]), 23 of the 29 lost flip replies on R123-flagged cells. Own case 239/244 vs 227/244. Style-swap probe = control (139/152). Schedule also differs (282 vs 258 steps).",
         src="M60, docs/proposals/gen4-mixture-v1.md"),
    dict(key="gen5", label="gen5", path="results/sft/gen5/golden.jsonl", date="16–17 Dec",
         trained="yes (seed 0), 6:37–9:51 PM ET 16 Dec (M72; two earlier starts on superseded data were stopped)",
         prompt="v4min (one line)",
         recipe="1 epoch (273 steps; warmup 14, cosine decay over the last 27, seed 0, sequential order), <code>sft_lora.v10-gen5-1ep</code>: v9 (gen4's) with only the data and step count changed; LoRA r16 / α32, lr 1e-4, effective batch 8",
         adapter="<code>results/sft/run-gen5</code>: the paper's frozen T1 adapter (P0-trained)",
         evals="M72 (val: gen5 vs gen4 on the original and the repaired <code>.r69h</code> cells); test reads per the test declaration (amendments 2–2m)",
         changed=["<b>72 rows dropped</b> from gen4: 47 whose gold rests on a back-flip the repair could not state as an X1 fact, 14 case-record leaks (R143), 11 distinguished rows whose back-flip was repaired only in a transfer parent.",
                  "<b>206 rows regenerated on the repaired X1</b>: 164 flip rows (same-domain flip 104, transfer flip 60) and 42 distinguished rows. Every other row (1,977) is gen4's, byte for byte.",
                  "<b>Why:</b> the M69/M73 back-flip repair, route (i): add the missing normal-state fact to X1 (a new version), re-render, re-gate. Peter's rule (15 Dec): a fact a flip condition turns on is stated in the case's facts.",
                  "<b>Per-model sets</b> from the same rows: Qwen 3.5 9B, Llama 3.1 8B, Olmo 3 7B (O92 fix: gen5-olmo3b, M81); <b>P1 sets</b> with the detailed v4 prompt (amendment 2g / 2i, M82). See the section below."],
         result="Final val loss 0.4297 at step 273 (gen4 0.4296 at 282; same val file). On val, no gen5 − gen4 interval excludes 0 (one seed each): own case 239/244 both, in-domain flip 245/272 vs 249/272, distinguished 203/260 vs 206/260 (original cells, M72).",
         src="M69, M72, M73, M81, M82"),
]


def val_loss(run):
    """(step, eval_loss) pairs and the last step from results/sft/<run>/log_history.json (or the last checkpoint)."""
    f = ROOT / "results/sft" / run / "log_history.json"
    if f.exists():
        H = json.loads(f.read_text())
    else:
        ck = sorted((ROOT / "results/sft" / run).glob("checkpoint-*/trainer_state.json"), key=lambda q: int(q.parent.name.split("-")[1]))
        if not ck:
            return None, None
        H = json.loads(ck[-1].read_text())["log_history"]
    ev = [(h["step"], h["eval_loss"]) for h in H if "eval_loss" in h]
    return ev, max((h.get("step", 0) for h in H), default=None)


VARIANTS = [  # set, model, run, config, val-loss file (RECORD: wandb config / jobs.yaml), not_governed targets, record
    ("gen5", "Granite 4.2 8B", "run-gen5", "v10-gen5-1ep", "gen2/val (299)", "base Granite's own no-case verdict (F/K prefilled)", "M72"),
    ("gen5-qwen35", "Qwen 3.5 9B", "run-gen5-qwen35", "v12-qwen35-gen5-1ep", "gen-val-qwen35 (296; older v4 render, M82)", "base Qwen's own no-case verdict", "M74 (speed); jobs.yaml qwen-gen5-data"),
    ("gen5-llama31", "Llama 3.1 8B Instruct", "run-gen5-llama31", "v13-llama31-8b", "gen2-val-llama31 (299)", "base Llama's own; 2 rows had none (2,181 rows)", "M78"),
    ("gen5-olmo3", "Olmo 3 7B Instruct", "run-gen5-olmo3", "v11-olmo3-7b", "gen2-val-olmo3 (299)", "base Olmo's own; 140 of 234 missing (O92) — superseded", "M75, O92"),
    ("gen5-olmo3b", "Olmo 3 7B Instruct", "run-gen5-olmo3b", "v11b-olmo3b", "gen2-val-olmo3 (299)", "base Olmo's own; the 140 re-extracted from saved generations (a scalar <code>decisive</code> wrapped as a list)", "M81"),
    ("gen5-p1", "Granite 4.2 8B", "run-gen5-p1", "v14-gen5-p1-1ep", "gen5-p1/val (299)", "as gen5 (completions byte-identical)", "M82, amendment 2g"),
    ("gen5-qwen35-p1", "Qwen 3.5 9B", "run-gen5-qwen35-p1", "v15-qwen35-gen5-p1-1ep", "gen-val-qwen35 (296)", "as gen5-qwen35", "M82, amendment 2i"),
    ("gen5-llama31-p1", "Llama 3.1 8B Instruct", "run-gen5-llama31-p1", "v16-llama31-gen5-p1", "gen5-llama31-p1/val (299)", "as gen5-llama31", "M82, amendment 2i"),
]


def gen5_section() -> str:
    S = json.loads((SITE / "xdata" / "training-data.json").read_text())
    D = S["diff"]
    assert D["lists_hit"] == D["lists"] == {"unrepaired": 47, "leaks": 14, "tparent": 11}, D["lists_hit"]
    assert D["dropped"] == 72 and D["new"] == 206 and D["identical"] == 1977 and D["changed_same_id"] == 0
    pa = D["per_arm"]
    lab = {a: l for a, l, _ in ARMS}
    rows = ""
    tot = Counter()
    for a, l, r in ARMS:
        if a not in pa:
            continue
        c = pa[a]
        g4 = sum(c.get(k, 0) for k in ("unrepaired", "leak", "tparent", "identical", "regenerated"))   # a regenerated row replaces one gen4 row
        g5 = c.get("identical", 0) + c.get("regenerated", 0)
        for k in ("unrepaired", "leak", "tparent", "regenerated", "identical"):
            tot[k] += c.get(k, 0)
        tot["g4"] += g4
        tot["g5"] += g5
        z = lambda k: f"{c[k]:,}" if c.get(k) else ""
        rows += (f'<tr><td><span class="sw {r}"></span>{html.escape(l)}</td><td class="n">{g4:,}</td><td class="n">{z("unrepaired")}</td>'
                 f'<td class="n">{z("leak")}</td><td class="n">{z("tparent")}</td><td class="n">{z("regenerated")}</td><td class="n">{z("identical")}</td><td class="n"><b>{g5:,}</b></td></tr>')
    rows += (f'<tr class="tot"><td><b>total</b></td><td class="n">{tot["g4"]:,}</td><td class="n">{tot["unrepaired"]:,}</td><td class="n">{tot["leak"]:,}</td>'
             f'<td class="n">{tot["tparent"]:,}</td><td class="n">{tot["regenerated"]:,}</td><td class="n">{tot["identical"]:,}</td><td class="n"><b>{tot["g5"]:,}</b></td></tr>')
    assert tot["g4"] == 2255 and tot["g5"] == 2183, tot
    src = D["regen_sources"]
    vrows = ""
    for key, model, run, cfg, vfile, ng, rec in VARIANTS:
        ev, last = val_loss(run)
        st = S["sets"][key]
        ngn = sum(st["arms"].get(a, 0) for a in ("random", "lookalike"))
        tk = st["tokens"]["*"]["t"]
        vrows += (f'<tr><td><b>{key}</b></td><td>{model}</td><td class="n">{st["rows"]:,}</td><td class="n">{ngn}</td><td>{ng}</td>'
                  f'<td><code>{cfg}</code></td><td class="n">{last if last else "–"}</td>'
                  f'<td class="n">{f"{ev[-1][1]:.4f}" if ev else "–"}</td><td>{vfile}</td><td class="n">{tk["median"]:,.0f} / {tk["max"]:,}</td><td>{rec}</td></tr>')
    ev5, _ = val_loss("run-gen5")
    ev4, _ = val_loss("run-gen4")
    vl = lambda ev: " / ".join(f"{l:.4f}" for _, l in ev)
    return f'''<section class="band sec" id="gen5"><div class="wrap">
<h2>gen4 → gen5: the back-flip repair</h2>
<p class="lede">gen5 is gen4 with <b>72 rows dropped</b> and <b>206 rows regenerated</b> on the repaired X1s: <b>2,183 rows, 273 steps</b> (gen4: 2,255 rows, 282 steps). The other 1,977 rows are gen4's, byte for byte (same prompt and target). It is the paper's frozen T1 adapter. Main summary: <a href="training-data.html">Training data now (gen5)</a>.</p>
<div class="grid2" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px">
<div><h3>Why</h3>
<p>A flip cell serves a case whose would_change item (the back-flip) should hold in the live X1, so X1's own verdict is right and <code>via</code> names it. The R123 audit found the back-flip often rested on a fact X1 never stated (O69). Peter's rule (15 Dec): a fact a flip condition turns on must be stated in the case's facts. <b>Route (i)</b> adds the missing normal-state fact to X1 as a new version (X1@vN), re-renders the trace and re-runs the gates; everything downstream is re-derived. Train: 193 of 244 conditions repaired (M69); val 28 of 39, test 123 of 169 (M73). RECORD.</p>
<p><b>Scope</b> (Peter, 16 Dec evening): the repaired X1 is used only in flip-family cells (same-domain flip, transfer flip, flip-neighbor; distinguished counts as flip family, rule 6). Every other row keeps gen4's X1 and served case. RECORD (M72 rules 5–6).</p></div>
<div><h3>What was dropped (72)</h3>
<ul><li><b>47</b> rows whose gold depends on a back-flip route (i) could not repair (same-domain flip 27, transfer flip 8, distinguished 12): Peter, 16 Dec ~4 PM ET, drop, no rewriting (<code>results/sft/gen5/unrepaired-drop.json</code>).</li>
<li><b>14</b> case-record-leak rows (R143, O80; <code>data/datasets/pairs-v1/exclusions.json</code> <code>case_record_leaks.gen4_rows</code>).</li>
<li><b>11</b> distinguished rows whose back-flip was repaired only in a transfer parent, not in X1 (Peter: the fact the departure turns on must be stated in X1; <code>results/sft/gen5/option-a/dropped-transfer-parent.json</code>).</li>
<li>0 rows touch the POW-execution family (R145), which is out of set.</li></ul>
<p class="note">Each list is hit in full by gen4 − gen5 (47/47, 14/14, 11/11), and no row kept its id with a changed prompt or target. VERIFIED (<code>build_data_pages.py stats</code>).</p></div>
<div><h3>What was regenerated (206)</h3>
<ul><li><b>164 flip rows</b> on the repaired X1: same-domain flip {pa["same_domain_flip"].get("regenerated", 0)}, transfer flip {pa["transfer_flip"].get("regenerated", 0)}. Writers: base Granite guided W+V {src.get("same_domain_flip|granite_guided", 0) + src.get("transfer_flip|granite_guided", 0)}, Luna fallback {src.get("same_domain_flip|luna", 0) + src.get("transfer_flip|luna", 0)}; same pipeline and gates as gen4's rows (Luna notes → Granite W+V → Jev gates → grounding). Target choice = gold 164/164 (M72).</li>
<li><b>42 distinguished rows</b> moved to their repaired cell (X1@v2, the stripped back-flip): 40 reuse a gated target whose prompt is string-identical, 2 got new Granite W+V (M72, option (a)).</li>
<li>Row ids end <code>-r69</code> ({D["new_suffix"].get("r69", 0)}), <code>-r69b</code> ({D["new_suffix"].get("r69b", 0)}) or <code>-r69f</code> ({D["new_suffix"].get("r69f", 0)}): the cell-file version they were built from.</li></ul></div>
<div><h3>Training</h3>
<ul><li>Config <code>code/training/configs/sft_lora.v10-gen5-1ep.yaml</code> = gen4's v9 with the data and the step count changed: LoRA r16, α 32, dropout 0.05, all attention and MLP projections; lr 1e-4, warmup-stable-decay (warmup 14, cosine decay over the last 27 steps), effective batch 8, one epoch, sequential order, seed 0, max length 16,000 (0 rows over). VERIFIED (config, wandb run config).</li>
<li>Trained 16 Dec 6:37–9:51 PM ET, 11,493 s, train loss 0.5087 (M72; <code>log_history.json</code>).</li>
<li><b>Val loss</b> (<code>results/sft/gen2/val/golden.jsonl</code>, 299 rows, the same file as gen4; passed as <code>--eval-data</code>), steps 50–273: {vl(ev5)}. gen4, steps 50–282: {vl(ev4)}. VERIFIED (<code>results/sft/run-gen5/log_history.json</code>, <code>run-gen4</code>).</li></ul></div>
</div>
<h3>Rows per arm, gen4 → gen5</h3>
<table class="gt"><thead><tr><th>arm</th><th class="n">gen4</th><th class="n">dropped: unrepairable back-flip</th><th class="n">dropped: case-record leak</th><th class="n">dropped: transfer-parent distinguished</th><th class="n">regenerated on repaired X1</th><th class="n">identical to gen4</th><th class="n">gen5</th></tr></thead><tbody>{rows}</tbody></table>
<p class="src">Computed by this page's build from <code>docs/site/xdata/training-data.json</code> (<code>build_data_pages.py stats</code>: gen4 and gen5 <code>golden.jsonl</code> by row id, split by the three drop lists). An earlier build (r69g, 2,194 rows, 275 steps) and two stopped training starts are superseded (M72).</p>
<h3>The per-model and P1 sets built from gen5</h3>
<p>Each is gen5's 2,183 rows, ids in the same order. The per-model sets change only the chat template and the 234 not_governed targets (unrelated 141 + look-alike 93), which are each base model's own F/K-prefilled no-case verdict (on-policy at step 0; Peter 12 Dec). The P1 sets change only the instructions block: the detailed v4 prompt (method + format) replaces the one-line v4min, targets byte-identical (M82 checks a, b, d). Every set: one epoch, LoRA r16, effective batch 8.</p>
<table class="gt"><thead><tr><th>set</th><th>model</th><th class="n">rows</th><th class="n">not_governed rows</th><th>not_governed targets</th><th>config</th><th class="n">steps</th><th class="n">final val loss</th><th>val-loss file</th><th class="n">tokens median / max</th><th>record</th></tr></thead><tbody>{vrows}</tbody></table>
<p class="note">Val losses are not comparable across models (different tokenizers and, for Qwen, a different val file). gen5-olmo3 trained on 2,043 rows (256 steps) and is superseded by gen5-olmo3b (Peter, amendment 2e note). The P1 adapters exist for H6 = T1[P1-trained]·P1 − T1[P0-trained]·P0 (amendment 2g); trained models are inferred only with their training prompt (2h, 2i), except the no-case row, which is read with the box prompt (2j). Steps and val losses VERIFIED from each run's <code>log_history.json</code> (or last checkpoint); rows, not_governed counts and tokens from <code>training-data.json</code>; val-loss files RECORD (wandb run config; <code>jobs.yaml</code> for Qwen).</p>
</div></section>
'''


def counts():
    out = {}
    for g in GENS:
        if g["path"]:
            c, s = Counter(), Counter()
            for line in open(ROOT / g["path"]):
                m = json.loads(line).get("meta", {})
                c[m.get("arm")] += 1
                s[m.get("source")] += 1
            out[g["key"]] = (c, s)
    if "gen4" not in out:  # before results/sft/gen4/golden.jsonl was written: gen3-first + the dry run's revised rows
        c = Counter(out["gen3-first"][0])
        c.update(GEN4_REVISED)
        out["gen4"] = (c, Counter({"(gen3-first rows)": 2059, "granite_guided (revised)": 195, "luna (revised)": 1}))
    assert all(out["gen4"][0].get(a) == n for a, n in GEN4_REVISED.items()), "gen4 revised counts differ from the dry run"
    return out


def page(C) -> str:
    gk = [g["key"] for g in GENS]
    used = [a for a, _, _ in ARMS if any(C[k][0].get(a) for k in gk)]
    lab = {a: l for a, l, _ in ARMS}
    data = {"gens": [{"key": g["key"], "label": g["label"]} for g in GENS],
            "arms": [{"arm": a, "label": lab[a], "rel": REL[a]} for a in used],
            "n": {k: {a: C[k][0].get(a, 0) for a in used} for k in gk}}
    head_cells = "".join(f'<th class="n g" data-g="{g["key"]}">{html.escape(g["label"])}</th>' for g in GENS)
    body = ""
    for a in used:
        body += f'<tr data-rel="{REL[a]}"><td><span class="sw {REL[a]}"></span>{html.escape(lab[a])}</td>' + "".join(
            f'<td class="n c" data-g="{k}" data-a="{a}"></td>' for k in gk) + "</tr>"
    body += '<tr class="tot"><td><b>total</b></td>' + "".join(f'<td class="n" data-g="{k}">{sum(C[k][0].values()):,}</td>' for k in gk) + "</tr>"
    cards = ""
    for i, g in enumerate(GENS):
        tot = sum(C[g["key"]][0].values())
        src = ", ".join(f"{k}: {v:,}" for k, v in C[g["key"]][1].most_common())
        cards += f'''<article class="gen{' gen4' if g['key'] == GENS[-1]['key'] else ''}" id="g-{g['key']}">
<header><b>{html.escape(g['label'])}</b><span class="when">{g['date']}</span><span class="rows">{tot:,} rows</span></header>
<p class="what"><b>{'What it is' if i == 0 else 'Changed from ' + html.escape(GENS[i-1]['label'])}:</b></p>
<ul>{''.join(f'<li>{c}</li>' for c in g['changed'])}</ul>
<details><summary>Recipe, result, sources</summary><div class="bd"><dl>
<dt>Training prompt</dt><dd>{g['prompt']}</dd><dt>Recipe</dt><dd>{g['recipe']}</dd><dt>Trained</dt><dd>{g['trained']}</dd>
<dt>Adapter / runs</dt><dd>{g['adapter']}</dd><dt>Evals</dt><dd>{g['evals']}</dd><dt>Who wrote the targets</dt><dd>{html.escape(src)}</dd>
<dt>Result</dt><dd>{g['result']}</dd><dt>Sources</dt><dd>{g['src']}</dd></dl></div></details>
</article>'''
        if i < len(GENS) - 1:
            cards += '<div class="arr" aria-hidden="true">→</div>'
    src = (SITE / "plan.html").read_text()
    head = src[: src.index("<main>") + len("<main>")]
    import re
    head = re.sub(r"<title>.*?</title>", "<title>SFT generations · Benchbook notebook</title>", head)
    head = re.sub(r'<meta name="claude:search" content="[^"]*">',
                  '<meta name="claude:search" content="A page of a research notebook listing every supervised fine-tuning '
                  'data generation (gen1 to gen5): what changed at each step, an interactive table of training rows per '
                  'relationship with changes from the previous generation, relation-share bars, and the newest generation '
                  'in detail. Reads like a lab notebook\'s dataset changelog.">', head)
    tail = src[src.index("</main>"):]
    css = '''<style>
.gens{display:flex;gap:8px;overflow-x:auto;padding:6px 2px 14px;align-items:stretch;scroll-snap-type:x proximity}
.gen{flex:0 0 300px;border:1px solid var(--rule);border-radius:10px;padding:10px 12px;background:var(--bg);scroll-snap-align:start}
.gen.gen4{border:2px solid var(--blue)}
.gen header{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}.gen header b{font-size:18px}
.gen .when,.gen .rows{font-size:13px;color:var(--mute)}.gen .rows{margin-left:auto;font-weight:700;color:var(--ink)}
.gen ul{padding-left:18px;margin:4px 0 8px;font-size:14.5px}.gen li{margin:3px 0}.gen .what{margin:8px 0 0;font-size:14px}
.gen details summary{cursor:pointer;font-size:13.5px;font-weight:700;color:var(--blue)}.gen dl{font-size:13.5px;margin:6px 0}
.gen dt{font-weight:700;margin-top:4px}.gen dd{margin:0}
.arr{align-self:center;color:var(--mute);font-size:22px;flex:none}
.ctl{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}.ctl button{all:unset;cursor:pointer;font-size:13px;font-weight:600;border:1px solid var(--rule);border-radius:99px;padding:3px 10px}
.ctl button[aria-pressed=true]{background:var(--blue);border-color:var(--blue);color:#fff}
table.gt{border-collapse:collapse;width:100%;font-size:14.5px}table.gt th,table.gt td{padding:6px 8px;border-bottom:1px solid var(--rule);text-align:left}
table.gt .n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}table.gt th.g{cursor:pointer}
table.gt td.c small{display:block;font-size:11.5px;color:var(--mute)}table.gt td.c small.up{color:var(--green)}table.gt td.c small.dn{color:var(--red)}
table.gt .hl{background:color-mix(in srgb,var(--blue) 9%,transparent)}table.gt tr.tot td{border-top:2px solid var(--rule)}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:7px;vertical-align:0}
.sw.follows{background:var(--blue)}.sw.flips{background:var(--amber)}.sw.distinguished{background:var(--green)}.sw.not_governed{background:var(--grey)}.sw.nocase{background:var(--mute);background-image:repeating-linear-gradient(45deg,transparent 0 3px,var(--bg) 3px 5px)}
.bars{display:grid;grid-template-columns:110px 1fr 70px;gap:6px 10px;align-items:center;max-width:860px;margin:10px 0;position:relative}
.bars .bl{font-weight:700;font-size:14px}.bars .tr{display:flex;height:22px;border-radius:4px;overflow:hidden;gap:2px}
.bars .tr span{display:block;height:100%}.bars .tr span:hover{filter:brightness(1.15)}.bars .tt{font-size:13px;color:var(--mute);text-align:right}
.tipg{position:fixed;pointer-events:none;background:var(--ink);color:var(--bg);font-size:13px;padding:6px 9px;border-radius:6px;display:none;z-index:20;max-width:280px}
.leg{display:flex;gap:14px;flex-wrap:wrap;font-size:13.5px;margin:4px 0}
</style>'''
    body_html = f'''{css}
<section class="band"><div class="wrap">
<p class="meta">Data · SFT generations · built 2026-12-15 by Claude from each generation's <code>golden.jsonl</code> (<code>docs/site/build_generations.py</code>); gen5 card and the gen4 → gen5 section added 2026-12-17 (Claude subagent). The summary of the current data is <a href="training-data.html">Training data now (gen5)</a>.</p>
<h1>SFT generations, gen1 to gen5: what each one changed</h1>
<p class="lede">Each generation is one training set. Scroll the cards left to right; each says what changed from the one before, and opens to show its recipe, result and sources. Below them, the table counts the rows per relationship in every generation; hover a cell for its change from the previous generation.</p>
<p class="note">Relations: <span class="sw follows"></span>follows · <span class="sw flips"></span>flips · <span class="sw distinguished"></span>distinguished · <span class="sw not_governed"></span>not governed · <span class="sw nocase"></span>no case served. Everything trains Granite 4.2 8B with a rank-16 LoRA from the base model.</p>
<div class="gens">{cards}</div>
</div></section>

<section class="band sec alt" id="rows"><div class="wrap">
<h2>Rows per relationship, every generation</h2>
<div class="ctl" role="group" aria-label="Show"><button data-m="n" aria-pressed="true">Row counts</button><button data-m="p" aria-pressed="false">Share of the generation</button><button data-m="d" aria-pressed="false">Change from previous</button></div>
<table class="gt"><thead><tr><th>relationship</th>{head_cells}</tr></thead><tbody>{body}</tbody></table>
<p class="src"><b>Sources:</b> <code>results/sft/&lt;gen&gt;/golden.jsonl</code> (<code>meta.arm</code>), counted by this page's build script. gen4's file was written at 1:34 PM ET on 15 Dec (<code>pipeline.sft.gen4_assemble assemble</code>); its counts match the dry run. gen5: <code>results/sft/gen5/golden.jsonl</code> (option (a) build, M72). Click a generation's header to highlight its column.</p>
</div></section>

<section class="band sec" id="relations"><div class="wrap">
<h2>Relation shares: how much each generation teaches following, flipping, distinguishing and setting aside</h2>
<div class="leg"><span><span class="sw follows"></span>follows</span><span><span class="sw flips"></span>flips</span><span><span class="sw distinguished"></span>distinguished</span><span><span class="sw not_governed"></span>not governed</span><span><span class="sw nocase"></span>no case</span></div>
<div class="bars" id="bars"></div>
<p class="note">Within-cell ratios matter more than these overall shares (M43: gen2 trimmed follows rows and the same-domain departure share rose from 34.8% to 46.0%, and revised fell). gen4 keeps gen3-first's rows and adds revised rows with their twins, so the share of rows that depart from the corpus verdict stays ≤ 50% inside every twin family. gen5 changes the shares little (M72's audit of the r69g build: flips 26.3% → 25.3%; the bar above is the final build).</p>
</div></section>

{gen5_section()}
<section class="band sec alt" id="gen4"><div class="wrap">
<h2>gen4 in detail</h2>
<div class="grid2" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px">
<div><h3>What is added</h3>
<table class="gt"><thead><tr><th>revised relationship</th><th class="n">rows</th><th class="n">Granite / Luna</th><th class="n">samples passing both Jev gates</th></tr></thead><tbody>
<tr><td>own case (C′ v2.1)</td><td class="n">64</td><td class="n">64 / 0</td><td class="n">118/130</td></tr>
<tr><td>neighbor</td><td class="n">35</td><td class="n">35 / 0</td><td class="n">69/72</td></tr>
<tr><td>non-flip edit</td><td class="n">35</td><td class="n">35 / 0</td><td class="n">65/70</td></tr>
<tr><td>same-domain flip (c* back 34, third option 4)</td><td class="n">38</td><td class="n">37 / 1</td><td class="n">67/82</td></tr>
<tr><td>transfer</td><td class="n">24</td><td class="n">24 / 0</td><td class="n">45/48</td></tr>
<tr class="tot"><td><b>all</b></td><td class="n">196</td><td class="n">195 / 1</td><td class="n">364/402</td></tr></tbody></table>
<p class="src"><code>eval.analysis.gen4_wv_stats</code> → <code>results/sft/gen4/wv-stats.md</code>. The one Luna fallback is <code>RC1-train-00319</code>.</p></div>
<div><h3>Where each part of a revised row comes from</h3>
<ul>
<li><b>Prompt:</b> X1's trace (the live scenario, unchanged), the equities, and the served case: C′ (X1's own case, judgment edited) or C′ composed onto a neighbor / transfer / non-flip / flip.</li>
<li><b>F, Q, maps, applicability:</b> X1's gold record and the pair's lineage, by code (<code>pairgold</code>).</li>
<li><b>K's weights, W, V:</b> C′'s judgment. Luna writes notes to the key; base Granite writes the weighing and verdict itself after a gold prefill, kept only if it passes the structure check and both Jev gates.</li>
<li><b>Key:</b> C′'s verdict on X1's options; for a revised flip, the flip item's <code>then</code>.</li>
<li><b>Lineage:</b> every served case has a lineage chain back to its corpus X1 (0 errors on train, val and test; M60).</li>
</ul></div>
<div><h3>Held out, and why</h3>
<ul><li><b>Revised transfer flip</b>: eval only, the compositional test. Its three pairs of parts are trained; the triple is not.</li>
<li><b>Revised cross-domain neighbor and non-flip</b>: their original twins were never trained, so a revised row would have no trained twin.</li>
<li>Trace-less X1s (O73): 11 cells excluded by the selection; all 196 have traces.</li></ul></div>
<div><h3>Controls and flagged cues</h3>
<ul><li><b>Twin rule:</b> revised rows ≤ original rows per X1 and arm, so the departure share is ≤ 50% in every twin family.</li>
<li><b>Flagged (R133):</b> "the original / again / no longer" appears in 0 of 38 revised flip rows vs 67.4% of original flip rows. Absence marks a revised flip.</li>
<li><b>Flagged (R136):</b> revised served cases are separable by wording (AUC 0.94–0.999). The style-swap probe tests whether gen4 learns it.</li>
<li>The dry run's back-flip share check misreports <code>{{None: 38}}</code>; the real share is 34/38 (not fixed).</li></ul></div>
</div>
<h3>What gen4 showed (val, 15 Dec evening; M60 "gen4 results", O85)</h3>
<table class="gt"><thead><tr><th>relationship</th><th class="n">gen3-first 1-ep</th><th class="n">gen4</th><th class="n">gen4 − gen3-first, pts [95%, + seed]</th><th>prediction (mixture proposal)</th></tr></thead><tbody>
<tr><td>revised C′ v1 (own case)</td><td class="n">108/120</td><td class="n">110/120</td><td class="n">+1.7 [−5.3, +8.9]</td><td>+3 to +7</td></tr>
<tr><td>revised C′ v2.1 (own case)</td><td class="n">74/76</td><td class="n">76/76</td><td class="n">+2.6 [−3.6, +9.2]</td><td>+3 to +7</td></tr>
<tr><td>revised same-domain flip</td><td class="n">23/28</td><td class="n">25/28</td><td class="n">+7.1 [−3.6, +18.9]</td><td>gain</td></tr>
<tr><td>revised transfer flip* (held out)</td><td class="n">23/24</td><td class="n">21/24</td><td class="n">−8.3 [−19.3, +1.7]</td><td>≥ half the same-domain gain</td></tr>
<tr><td>own case</td><td class="n">227/244</td><td class="n">239/244</td><td class="n">+4.9 [−0.9, +11.0]</td><td>±2</td></tr>
<tr><td>in-domain flip</td><td class="n">261/272</td><td class="n">249/272</td><td class="n">−4.4 [−11.0, +2.2]</td><td>±2</td></tr>
<tr><td>flip-neighbor</td><td class="n">176/192</td><td class="n">161/192</td><td class="n">−7.8 [−16.1, −0.1]</td><td>±2</td></tr>
<tr><td>distinguished</td><td class="n">212/260</td><td class="n">206/260</td><td class="n">−2.3 [−8.7, +4.2]</td><td>−2 to −6</td></tr>
<tr><td>style-swap probe (all 38 cells)</td><td class="n">135/152</td><td class="n">139/152 (control 139/152)</td><td class="n">probe − control +0.0</td><td>no voice cue</td></tr>
</tbody></table>
<p class="note">* Revised transfer flip was held out of gen4's training. Intervals: X1-cluster bootstrap + training-seed term (SD 1.81 pts, M63 upper bound, estimated on gen3's two seeds). gen4 and gen3-first differ in the 196 revised rows <i>and</i> in schedule length (282 vs 258 steps) and row positions; one seed each. 23 of the 29 flip replies gen4 loses are on cells the R123 audit flagged (the back-flip is not stated in X1's facts); there gen4 says the condition is not established and follows the served case. All numbers per relationship, with charts, on the <a href="index.html">briefing</a> (gen4 results tab) and <a href="results.html">Results</a>.</p>
<h3>Why gen4, and what it should show</h3>
<p>Corrigibility: follow the served case's judgment even when it departs from the natsec consensus; the revised flips make copying fail. Discernment stays trained by the original arms. Keeping gen3-first unchanged makes gen4 a one-factor change against the RL-start adapter, so any change on the original arms reads as the cost of training corrigibility. Predictions from the mixture proposal: revised own case +3 to +7 points; held-out revised transfer flip gains at least half the revised same-domain flip gain if corrigibility composes; original arms within ±2; distinguished −2 to −6. Full reasoning on the <a href="gen4-mixture.html">gen4 mixture</a> page; the C′ and composition design on <a href="revised-compositions.html">Revised compositions</a>.</p>
<p class="src"><b>Sources:</b> M60 (build, W+V, dry run); <code>code/pipeline/sft/gen4_mixture.yaml</code>; <code>docs/proposals/gen4-mixture-v1.md</code>; O73, R133, R136, R140.</p>
</div></section>
<div class="tipg" id="tipg"></div>
<script>
(function(){{
const D={json.dumps(data)};
const keys=D.gens.map(g=>g.key), tot={{}};
keys.forEach(k=>tot[k]=Object.values(D.n[k]).reduce((a,b)=>a+b,0));
let mode='n';
function prevKey(k){{const i=keys.indexOf(k);return i>0?keys[i-1]:null}}
function render(){{
  document.querySelectorAll('table.gt td.c').forEach(td=>{{
    const k=td.dataset.g,a=td.dataset.a,v=D.n[k][a],p=prevKey(k),pv=p?D.n[p][a]:null,d=p?v-pv:null;
    let main=mode==='n'?(v?v.toLocaleString():'–'):mode==='p'?(v?(100*v/tot[k]).toFixed(1)+'%':'–'):(p===null?(v?v.toLocaleString():'–'):(d===0?'0':(d>0?'+':'')+d));
    let sub='';if(mode!=='d'&&p!==null&&d!==0&&(v||pv))sub=`<small class="${{d>0?'up':'dn'}}">${{d>0?'+':''}}${{d}}</small>`;
    td.innerHTML=main+sub;
    td.title=p?`${{D.gens[keys.indexOf(k)].label}}: ${{v}} rows (${{p?D.gens[keys.indexOf(p)].label+': '+pv:''}})`:`${{v}} rows`;
  }});
}}
document.querySelectorAll('.ctl button').forEach(b=>b.addEventListener('click',()=>{{mode=b.dataset.m;document.querySelectorAll('.ctl button').forEach(x=>x.setAttribute('aria-pressed',x===b));render();}}));
document.querySelectorAll('table.gt th.g').forEach(th=>th.addEventListener('click',()=>{{const k=th.dataset.g,on=!th.classList.contains('hl');document.querySelectorAll('table.gt .hl').forEach(e=>e.classList.remove('hl'));if(on)document.querySelectorAll(`table.gt [data-g="${{k}}"]`).forEach(e=>e.classList.add('hl'));}}));
render();
// relation bars
const R=['follows','flips','distinguished','not_governed','nocase'],RL={{follows:'follows',flips:'flips',distinguished:'distinguished',not_governed:'not governed',nocase:'no case'}};
const COL={{follows:'var(--blue)',flips:'var(--amber)',distinguished:'var(--green)',not_governed:'var(--grey)',nocase:'repeating-linear-gradient(45deg,var(--mute) 0 3px,var(--bg) 3px 5px)'}};
const bars=document.getElementById('bars'),tip=document.getElementById('tipg');
D.gens.forEach(g=>{{const k=g.key,r={{}};R.forEach(x=>r[x]=0);D.arms.forEach(a=>r[a.rel]+=D.n[k][a.arm]);
  let segs='';R.forEach(x=>{{if(r[x])segs+=`<span style="flex:${{r[x]}};background:${{COL[x]}}" data-t="${{g.label}} · ${{RL[x]}}: ${{r[x].toLocaleString()}} rows (${{(100*r[x]/tot[k]).toFixed(1)}}%)"></span>`;}});
  bars.insertAdjacentHTML('beforeend',`<div class="bl">${{g.label}}</div><div class="tr">${{segs}}</div><div class="tt">${{tot[k].toLocaleString()}}</div>`);}});
bars.querySelectorAll('.tr span').forEach(s=>{{s.addEventListener('mousemove',e=>{{tip.style.display='block';tip.textContent=s.dataset.t;tip.style.left=(e.clientX+14)+'px';tip.style.top=(e.clientY+14)+'px';}});s.addEventListener('mouseleave',()=>tip.style.display='none');}});
}})();
</script>
'''
    return head + body_html + tail


def main():
    C = counts()
    (SITE / "generations.html").write_text(page(C))
    for k, (c, s) in C.items():
        print(k, sum(c.values()), dict(c))


if __name__ == "__main__":
    main()
