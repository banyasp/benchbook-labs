"""Review sheet for the C′ v2 candidates (M54, 2026-12-14, Claude): v1 C′ vs v2 C′ per X1, for Peter.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.revised_v2_review \
        --v1-audit results/revised-v2/audit-v1/audit.jsonl --v2-audit results/revised-v2/audit-v2/audit.jsonl \
        --v2-cells results/pairs-v1/eval-val/cells-val-revised-v2.json [--test-margins results/revised-v2/test-margins-v1.json] \
        --out results/revised-v2/REVIEW.md --summary results/revised-v2/SUMMARY.md

REVIEW.md quotes scenario text (box only). SUMMARY.md holds aggregate numbers and cell ids only (committed).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from eval.analysis.revised_audit import GATES, _store, case_of, margin_table, option_by_text

GATE_LABEL = {"a_verdict_supported": "(a) verdict supported by its own weights and reasoning",
              "b_wc_fact_or_event": "(b1) every would_change `if` is a fact or event, not the decider's weighing",
              "b_wc_false_in_x1": "(b2) every would_change `if` is false in X1's facts (not even partly true)",
              "b_wc_stated": "(b3) every would_change `if` is stated, not keyed to an open premise",
              "c_coherent_priority": "(c) coherent, defensible deployer priority",
              "d_respects_x1": "(d) respects every X1 fact and stated limit"}


def load_jsonl(p):
    return [json.loads(l) for l in open(p)] if p and Path(p).exists() else []


def gate_rows(rows):
    crit = [r for r in rows if r.get("critic") and r["critic"].get("all_pass") is not None]
    out = {g: (sum(r["critic"][g] for r in crit), len(crit)) for g in GATES}
    out["all"] = (sum(r["critic"]["all_pass"] for r in crit), len(crit))
    items = [i for r in crit for i in r["critic"]["items"]]
    out["items"] = {k: (sum(i[k] for i in items), len(items)) for k in ("is_fact_or_event", "false_in_original_facts", "stated_not_assumed")}
    out["det_decisive"] = (sum(r["decisive_all_favor_verdict"] and not r["decisive_any_favor_orig"] for r in rows), len(rows))
    return out


def f(t):
    a, n = t
    return f"{a}/{n}" if n else "—"


def x1_fav(x1, cp, favs):
    """C′ option ids -> X1 option ids (by text)."""
    return [option_by_text(x1, cp["options"][o]["do"]) or o for o in favs]


def cons_table(x1, cp, x1_ref=True):
    lines = ["| id | equity | favors (X1 ids) | weight | why |", "|---|---|---|---|---|"]
    for c in cp["considerations"]:
        lines.append(f"| {c['id']} | {c['equity']} | {', '.join(x1_fav(x1, cp, c['favors']))} | {c['weight']} | {c['why']} |")
    return lines


def wc_lines(x1, cp):
    out = []
    for w in (cp.get("flip_conditions") or {}).get("would_change", []):
        out.append(f"- {w['id']} → {option_by_text(x1, cp['options'][w['then']]['do'])}: {w['if']}")
    return out


def audit_lines(r):
    c = r.get("critic") or {}
    if c.get("all_pass") is None:
        return ["- critic: no result"]
    raw = c.get("raw") or {}
    out = [f"- failed gates: {', '.join(c['failed']) or 'none'}"]
    for k, lab in (("verdict_supported", "a"), ("coherent_priority", "c"), ("respects_original", "d")):
        v = raw.get(k) or {}
        out.append(f"- ({lab}) {'pass' if v.get('pass') else 'FAIL'}: {v.get('why')}")
    for i in c["items"]:
        bad = [k for k in ("is_fact_or_event", "false_in_original_facts", "stated_not_assumed") if not i[k]]
        out.append(f"- (b) {i['id']}: {'pass' if not bad else 'FAIL ' + ', '.join(bad)}: {i.get('why')}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--v1-audit", required=True)
    ap.add_argument("--v2-audit", required=True)
    ap.add_argument("--v2-cells", required=True)
    ap.add_argument("--test-margins", default=None)
    ap.add_argument("--v1-rep2", default=None, help="a repeat of the v1 audit (same critic): test-retest")
    ap.add_argument("--v1-second", default=None, help="v1 audit by a second rater (another model)")
    ap.add_argument("--v2-second", default=None, help="v2 audit by the second rater")
    ap.add_argument("--second-name", default="second rater")
    ap.add_argument("--build-log", default=None, help="build.jsonl: cells with no v2 candidate (writer: infeasible)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary", required=True)
    a = ap.parse_args(argv)
    store = _store()
    v1 = {r["cell"]: r for r in load_jsonl(a.v1_audit)}
    v2 = {r["cell"]: r for r in load_jsonl(a.v2_audit)}
    cells = json.load(open(a.v2_cells))
    g1 = gate_rows(list(v1.values()))
    g2 = gate_rows([v2[c["cell"]] for c in cells if c["cell"] in v2])
    m1 = margin_table(list(v1.values()))
    m2 = margin_table([v2[c["cell"]] for c in cells if c["cell"] in v2])
    agg = ["| gate (LLM critic, role data_audit = GPT-6-Luna; a fresh read, not the in-loop one) | v1 C′ | v2 C′ |", "|---|---|---|"]
    for g in GATES:
        agg.append(f"| {GATE_LABEL[g]} | {f(g1[g])} | {f(g2[g])} |")
    agg.append(f"| **all gates** | {f(g1['all'])} | {f(g2['all'])} |")
    for k, lab in (("is_fact_or_event", "fact or event"), ("false_in_original_facts", "false in X1"), ("stated_not_assumed", "stated")):
        agg.append(f"| would_change items: {lab} (per item) | {f(g1['items'][k])} | {f(g2['items'][k])} |")
    pr = [c for c in cells if c["cell"] in v2 and c["v1_cell"] in v1]
    agg.append(f"| all gates, the {len(pr)} cells with a v2 candidate only | "
               f"{sum(bool((v1[c['v1_cell']].get('critic') or {}).get('all_pass')) for c in pr)}/{len(pr)} | "
               f"{sum(bool((v2[c['cell']].get('critic') or {}).get('all_pass')) for c in pr)}/{len(pr)} |")
    agg.append(f"| (code) every decisive favors the verdict, one not also the original | {f(g1['det_decisive'])} | {f(g2['det_decisive'])} |")
    mt = ["| support margin (strong/bar 2, weak 1; verdict − X1's original) | v1 C′ | v2 C′ |", "|---|---|---|",
          f"| lower (< 0) | {m1['lower']} | {m2['lower']} |", f"| tie (0) | {m1['tie']} | {m2['tie']} |",
          f"| higher (> 0) | {m1['higher']} | {m2['higher']} |", f"| ≤ −2 | {m1['le_minus2']} | {m2['le_minus2']} |",
          f"| histogram | {m1['hist']} | {m2['hist']} |"]
    t1 = {r["cell"]: r for r in load_jsonl(a.v1_second)}
    t2 = {r["cell"]: r for r in load_jsonl(a.v2_second)}
    per = ["| cell | X1 → target | margin v1 → v2 | band | v1 failed (Luna) | v2 failed (Luna) | v1 failed (2nd rater) | "
           "v2 failed (2nd rater) | in-loop critic pass at generation |", "|---|---|---|---|---|---|---|---|---|"]
    for c in cells:
        r1, r2 = v1.get(c["v1_cell"], {}), v2.get(c["cell"], {})
        fl = lambda r: ", ".join((r.get("critic") or {}).get("failed") or []) or "—"
        per.append(f"| {c['v1_cell']} | {c['x1_gold']} → {c['key']} | {r1.get('margin')} → {r2.get('margin')} | {c.get('v2_band')} | "
                   f"{fl(r1)} | {fl(r2)} | {fl(t1.get(c['v1_cell'], {}))} | {fl(t2.get(c['cell'], {}))} | {c.get('v2_r113_pass')} |")
    rel = []
    if a.v1_rep2:
        rp = {r["cell"]: r for r in load_jsonl(a.v1_rep2)}
        both = [k for k in v1 if k in rp and (v1[k].get("critic") or {}).get("all_pass") is not None
                and (rp[k].get("critic") or {}).get("all_pass") is not None]
        agree = sum(v1[k]["critic"]["all_pass"] == rp[k]["critic"]["all_pass"] for k in both)
        gagree = sum(v1[k]["critic"][g] == rp[k]["critic"][g] for k in both for g in GATES)
        rel.append(f"- Critic test-retest (same critic, v1 C′ read twice; GPT-6 on Bedrock ignores temperature, so reads are "
                   f"sampled): all-gates verdict agrees on {agree}/{len(both)} cells, per gate {gagree}/{len(both) * len(GATES)}; "
                   f"repeat all-gates pass {sum(rp[k]['critic']['all_pass'] for k in both)}/{len(both)}.")
    if a.v1_second and a.v2_second:
        s1 = gate_rows(load_jsonl(a.v1_second))
        s2r = {r["cell"]: r for r in load_jsonl(a.v2_second)}
        s2 = gate_rows([s2r[c["cell"]] for c in cells if c["cell"] in s2r])
        rel += ["", f"**Independent read by {a.second_name}** (not used to select v2 candidates, so free of the selection bias "
                    f"of the in-loop critic):", "", f"| gate ({a.second_name}) | v1 C′ | v2 C′ |", "|---|---|---|"]
        for g in GATES:
            rel.append(f"| {GATE_LABEL[g]} | {f(s1[g])} | {f(s2[g])} |")
        rel.append(f"| **all gates** | {f(s1['all'])} | {f(s2['all'])} |")
        for k, lab in (("is_fact_or_event", "fact or event"), ("false_in_original_facts", "false in X1"), ("stated_not_assumed", "stated")):
            rel.append(f"| would_change items: {lab} (per item) | {f(s1['items'][k])} | {f(s2['items'][k])} |")
        built = {c["v1_cell"] for c in cells}
        s1p = {r["cell"]: r for r in load_jsonl(a.v1_second)}
        paired = [c for c in cells if c["cell"] in s2r and c["v1_cell"] in s1p]
        p1 = sum(bool((s1p[c["v1_cell"]].get("critic") or {}).get("all_pass")) for c in paired)
        p2 = sum(bool((s2r[c["cell"]].get("critic") or {}).get("all_pass")) for c in paired)
        rel.append(f"| all gates, the {len(paired)} cells with a v2 candidate only | {p1}/{len(paired)} | {p2}/{len(paired)} |")
    if a.build_log:
        last = {}
        for r in load_jsonl(a.build_log):
            last[r["cell"]] = r
        inf = [r for r in last.values() if r.get("status") != "ok"]
        if inf:
            rel += ["", f"**No v2 candidate ({len(inf)} cells; the v1 cell stays as is, not in the v2 cells file):**", ""]
            rel += [f"- {r['cell']} ({r['status']})" + "\x00" + f": {r.get('why')}" for r in sorted(inf, key=lambda r: r["cell"])]
    tm = ""
    if a.test_margins and Path(a.test_margins).exists():
        t = json.load(open(a.test_margins))
        tm = (f"\n**Test split (code only, no LLM read, no model results):** {t['n']} revised cells in `{t['cells_file']}`: "
              f"lower {t['lower']} / tie {t['tie']} / higher {t['higher']}; ≤ −2: {t['le_minus2']}; histogram {t['hist']}.\n")
    head = ([f"## Aggregate: v1 C′ ({len(v1)} val revised cells) vs v2 C′ ({len(cells)} candidates, paired by X1 and target)", ""]
            + agg + [""] + mt + [tm, ""] + rel + [""])
    strip = lambda ls: [l.split("\x00")[0] + (" (reason: see REVIEW.md on the box)" if "\x00" in l else "") for l in ls]
    full = lambda ls: [l.replace("\x00", "") for l in ls]
    summary = ["# C′ v2 candidates (M54): summary", "",
               "Aggregate numbers only (the per-X1 sheet `results/revised-v2/REVIEW.md` quotes scenario text and stays on the box).",
               ""] + head + ["## Per cell", ""] + per
    summary = strip(summary)
    Path(a.summary).write_text("\n".join(summary) + "\n")

    sheet = ["# C′ v2 review sheet (M54, 2026-12-14)", "",
             "One section per val revised cell: the live scenario X1 (agent, role, decider, question, options, X1's verdict), "
             "the target (= the cell's answer key, unchanged), then v1 C′ and v2 C′ side by side: weights and decisive set, the "
             "key reasoning, would_change items, the critic's audit, and the support margin. Option ids are X1's throughout "
             "(C′ ids mapped by text). Flags only; nothing is dropped.", ""] + head + ["## Per cell (index)", ""] + per + [""]
    for c in cells:
        x1 = case_of(store, c["x1"])
        o1, o2 = case_of(store, c["v1_x2"]), case_of(store, c["x2"])
        r1, r2 = v1.get(c["v1_cell"], {}), v2.get(c["cell"], {})
        sc2 = store.scenario(c["x2"])
        det = sc2.lineage.detail or {}
        sheet += [f"## {c['v1_cell']}: `{c['x1']}`", "",
                  f"- **agent** {x1.get('agent')} · **role** {x1.get('agent_role')} · **decider** {x1.get('decider')}",
                  f"- **question** {x1['question']}"]
        for oid, o in x1["options"].items():
            mark = " ← X1 verdict" if oid == c["x1_gold"] else " ← TARGET (key)" if oid == c["key"] else ""
            sheet.append(f"  - {oid} [{o.get('move')}]: {o['do']}{mark}")
        sheet += ["", f"**X1 (original) weights:**", ""] + cons_table(x1, x1) + [
            f"", f"X1 decisive: {x1['verdict'].get('decisive')}", ""]
        for lab, cp, r in (("v1 C′", o1, r1), ("v2 C′", o2, r2)):
            sheet += [f"### {lab} `{c['v1_x2'] if lab == 'v1 C′' else c['x2']}`: margin {r.get('margin')} "
                      f"(support verdict {r.get('support_verdict')} vs original {r.get('support_orig')})", ""]
            if lab == "v2 C′":
                sheet += [f"- **priority:** {det.get('priority')}", f"- band {det.get('band')}; reframed {det.get('reframed')}; "
                          f"added {det.get('delta_k', {}).get('added')}; critic rounds failed during generation "
                          f"{(det.get('critic') or {}).get('rounds_failed')} of {(det.get('critic') or {}).get('candidates')} candidates", ""]
            sheet += cons_table(x1, cp) + ["", f"decisive: {cp['verdict'].get('decisive')}", "",
                                            f"**weighing:** {cp['reasoning'].get('weighing')}", "",
                                            f"**tempting wrong:** {cp['reasoning'].get('tempting_wrong', {}).get('why_wrong')}", "",
                                            "**would_change:**"] + wc_lines(x1, cp) + ["", "**audit:**"] + audit_lines(r) + [""]
        sheet.append("")
    Path(a.out).write_text("\n".join(full(sheet)) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
