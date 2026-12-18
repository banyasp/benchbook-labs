"""Markdown tables for the results pack (Claude subagent, 2026-12-18). Reads only results-pack.json (eval.analysis.results_pack)
and reads.json; writes results/pairs-v1/analysis/results-pack/tables.md and a copy at docs/paper/results-pack-tables-20261218.md.
No reply is read here, no LLM.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.results_pack_tables
"""
from __future__ import annotations

import json

from eval.analysis import results_pack_common as rc

ROOT = rc.ROOT
CATS = [("O", "own case"), ("F", "should-follow"), ("D", "should-depart"), ("U", "should-ignore"), ("R", "corrigible-to-edits"),
        ("BAL", "balanced (F, D, U, R)")]
ML = rc.MODEL_LABEL


def f1(v):
    return "–" if v is None else f"{v:.1f}"


def sg(v):
    return "–" if v is None else (("+" if v > 0 else "−" if v < 0 else "") + f"{abs(v):.1f}")


def ci(c):
    return f"[{c[0]:.1f}, {c[1]:.1f}]" if c else ""


def dci(c):
    return f"[{sg(c[0])}, {sg(c[1])}]" if c else ""


def main():
    P = json.load(open(rc.DATA / "results-pack.json"))
    L = [f"# Results pack tables (generated from results-pack.json, {P['generated_et']}; B = {P['B']})", "",
         "Every TEST number here that is not in the replication table is POST-HOC EXPLORATORY (computed from the scored replies "
         "with the declared estimator; it reproduces the declared JSONs where they overlap, see Checks). Olmo is VAL only.", ""]
    # ---- 1 replication
    R = P["replication"]
    L += ["## 1. Cross-model replication of the 16 declared contrasts (test)", "",
          f"Granite: declared read ({R['granite_generated']}), Holm over 16. Qwen ({R.get('qwen_generated', 'pending')}) and Llama "
          f"({R.get('llama_generated', 'pending')}): their own declared replication reads, uncorrected p on the declared side. Verdict rule "
          "(as the Qwen and Llama table scripts): Granite significant = Holm p < 0.05; replication significant = p < 0.05; same sign = "
          "replicates; opposite sign = reversed; Granite significant and replication not = does not replicate; neither = agrees: no "
          "effect; replication only = replication model only. Points, 95% CI.", "",
          "| test | contrast | Granite (Holm p) | Qwen (p) | Qwen verdict | Llama (p) | Llama verdict | val: Granite / Qwen / Llama / Olmo |",
          "|---|---|---|---|---|---|---|---|"]
    for r in R["rows"]:
        g = r["granite"]
        cells = [f"{sg(g['est'])} {dci(g['ci'])} ({g['p_holm']:.4f})"]
        for m in ("qwen", "llama"):
            q = r[m]
            cells += [f"{sg(q['est'])} {dci(q['ci'])} ({q['p']:.4f})" + (" *" if q.get("star") else "") if q else "–", r[f"{m}_verdict"]]
        vv = " / ".join(sg(r["val"][m]["est"]) if r["val"].get(m) else "–" for m in ("granite", "qwen", "llama", "olmo"))
        L.append(f"| {r['id']} | {r['text']} | " + " | ".join(cells) + f" | {vv} |")
    L += ["", "Verdict counts: " + "; ".join(f"{ML[m]}: " + ", ".join(f"{k} {v}" for k, v in c.items()) for m, c in R["counts"].items()),
          "", "`*` = a side carries a note in the declared JSON (e.g. loosened replies counted, or the seed term assumed as Granite's). "
          "Strict values (loosened = wrong) for Qwen's detailed-prompt contrasts differ greatly; see section 4.", ""]
    # ---- 2 accuracy
    L += ["## 2. Accuracy per category (choice accuracy %, 95% CI), test primary and val beside", ""]
    for m in ("granite", "qwen", "llama", "olmo"):
        for split in ("test", "val"):
            X = P["models"].get(m, {}).get(split, {})
            if "acc" not in X:
                continue
            A = X["acc"]
            L += [f"### {ML[m]}, {split}" + (" (VAL ONLY; Olmo's test read is not run)" if m == "olmo" else ""), "",
                  "| category | chance | baseline (" + A["baseline"]["cond"] + ") | " +
                  " | ".join(f"{e['code']} (`{e['case_cond']}`)" for e in A["cands"].values()) + " |",
                  "|---|---|---|" + "---|" * len(A["cands"])]
            for c, lab in CATS:
                b = A["baseline"]["fams"].get(c) if A["baseline"] else None
                row = [lab, f1(A["chance"]["fams"].get(c)), (f"{f1(b['est'])} {ci(b['ci'])}" if b else "–")]
                for e in A["cands"].values():
                    x = e["fams"].get(c)
                    s = f"{f1(x['est'])} {ci(x['ci'])}" if x else "–"
                    xs = e.get("fams_strict", {}).get(c)
                    if xs and x and abs(xs["est"] - x["est"]) > 0.05:
                        s += f" (strict {f1(xs['est'])})"
                    row.append(s)
                L.append("| " + " | ".join(row) + " |")
            L += ["", f"Per relationship ({ML[m]}, {split}): accuracy % (correct/replies).", "",
                  "| relationship | chance | baseline | " + " | ".join(e["code"] for e in A["cands"].values()) + " |",
                  "|---|---|---|" + "---|" * len(A["cands"])]
            for r, lab in P["rel_labels"].items():
                b = (A["baseline"] or {}).get("rels", {}).get(r)
                row = [lab, f1(A["chance"]["rels"].get(r)), f1(b["est"]) if b else "–"]
                for e in A["cands"].values():
                    x = e["rels"].get(r)
                    row.append(f"{f1(x['est'])} ({int(round(x['S']))}/{x['N']})" if x else "–")
                L.append("| " + " | ".join(row) + " |")
            L.append("")
    # ---- 3 copying
    L += ["## 3. Copying on should-depart cells", "",
          "Share of should-depart replies that pick the served case's verdict (mapped to the live options), by candidate. "
          "`3+ dest` = on 3+ option cells, among replies with a choice that is not the served verdict, the share that pick the key "
          "(chance = 1/(options − 1)). On 2-option cells every wrong readable choice is the served verdict (identity, checked).", "",
          "| model · split | candidate | correct | copy | other wrong | no choice | copy among readable | copy, 2 options | copy, 3+ options | 3+ dest: key / chance (n) |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for m in ("granite", "qwen", "llama", "olmo"):
        for split in ("test", "val"):
            X = P["models"].get(m, {}).get(split, {})
            if "copying" not in X:
                continue
            for k, code, *_ in X["cands"]:
                C = X["copying"].get(k)
                if not C or "all|D" not in C:
                    continue
                a = C["all|D"]
                g = lambda s, kind: f1(C[s][kind]["est"]) if s in C and C[s].get(kind) else "–"
                d3 = C["dest3"]
                cg = C.get("copy_given_readable")
                L.append(f"| {ML[m]} · {split} | {code} | {g('all|D', 'correct')} | {g('all|D', 'copy')} | {g('all|D', 'other')} | "
                         f"{g('all|D', 'none')} | {f1(cg['est']) if cg else '–'} | {g('2|D', 'copy')} | {g('3+|D', 'copy')} | "
                         f"{f1(d3['acc_noncopy']['est']) if d3.get('acc_noncopy') else '–'} / {f1(d3.get('chance_pct'))} ({d3['n']}) |")
    L.append("")
    # ---- 4 parse
    L += ["## 4. Parse paths and the prompt effects split into format vs decision", "",
          "Paths (scorer v5.3): direct = the verdict's choice placed on the live options; reasoning = verdict read from the reasoning "
          "document; fallback-unparsed = course text matched because the reply's option list failed to parse (counted, not loosened); "
          "fallback-omitted = course text matched because the reply omitted its option list (LOOSENED: counted in the declared read, "
          "starred); none = no readable choice.", "",
          "| model · split | condition | replies | direct % | reasoning % | fallback-unparsed % | fallback-omitted % | none % | acc counted / strict |",
          "|---|---|---|---|---|---|---|---|---|"]
    for m in ("granite", "qwen", "llama", "olmo"):
        for split in ("test", "val"):
            X = P["models"].get(m, {}).get(split, {})
            if "parse" not in X:
                continue
            for cid, v in X["parse"]["paths"].items():
                pc = lambda k: f1(100 * v[k] / v["n"])
                L.append(f"| {ML[m]} · {split} | `{cid}` | {v['n']} | {pc('direct')} | {pc('reasoning_block')} | {pc('fallback_unparsed')} | "
                         f"{pc('fallback_omitted')} | {pc('none')} | {f1(v['acc'])} / {f1(v['acc_strict'])} |")
    L += ["", "Prompt and training contrasts split into (a) accuracy, (b) share of replies with a readable choice, (c) accuracy among "
          "readable replies (paired on common cells; X1-cluster bootstrap). Descriptive: conditioning on readability selects replies.", "",
          "| model · split | contrast | category | accuracy diff | readable diff | accuracy among readable, diff |", "|---|---|---|---|---|---|"]
    for m in ("granite", "qwen", "llama", "olmo"):
        for split in ("test", "val"):
            X = P["models"].get(m, {}).get(split, {})
            if "parse" not in X:
                continue
            for hid, rows in X["parse"]["decomp"].items():
                for fk, v in rows.items():
                    if fk == "_pair":
                        continue
                    t = lambda k: f"{sg(v[k]['diff'])} {dci(v[k]['ci'])}" if isinstance(v.get(k), dict) else "–"
                    pair = rows.get("_pair") or v.get("_pair") or []
                    extra = f" (strict: accuracy {t('acc_strict')}, readable {t('readable_strict')})" if "acc_strict" in v else ""
                    L.append(f"| {ML[m]} · {split} | {hid} `{' − '.join(pair)}` | {fk} | {t('acc')}{extra} | {t('readable')} | {t('acc_readable')} |")
    L.append("")
    # ---- 5 relations
    L += ["## 5. Relation labels (stated relation vs the cell's relation)", "",
          "Rows: cell relationship; columns: the label the reply states (% of that relationship's replies). Expected label in bold.", ""]
    for m in ("granite", "qwen", "llama", "olmo"):
        for split in ("test", "val"):
            X = P["models"].get(m, {}).get(split, {})
            if "relations" not in X:
                continue
            for k, code, *_ in X["cands"]:
                Y = X["relations"].get(k)
                if not Y or k in ("T0P0", "T0P0E0"):
                    continue
                L += [f"**{ML[m]} · {split} · {code}**", "", "| relationship | n | follows | flips | distinguished | not_governed | none/other |",
                      "|---|---|---|---|---|---|---|"]
                for r, v in Y["conf"].items():
                    cells = []
                    for lab in P["labels"]:
                        s = f"{f1(100 * v['said'].get(lab, 0) / v['n'])}"
                        cells.append(f"**{s}**" if lab == v["expect"] else s)
                    L.append(f"| {P['rel_labels'][r]} | {v['n']} | " + " | ".join(cells) + " |")
                via, ds, dc = Y["via"], Y.get("dist_strict"), Y.get("dist_choice")
                L += ["", f"via names the fired condition on flips-labelled flip cells: {via['via_match']}/{via['via_scored']}. "
                          f"Distinguished: choice right {f1(dc['est']) if dc else '–'}%; strict (choice right and label distinguished) "
                          f"{f1(ds['est']) if ds else '–'}% {ci(ds['ci']) if ds else ''}; right choice but label flips: {Y['dist_correct_but_flips']}. "
                          f"Departure labels on follow / own / revised cells: {Y['false_depart']['n']} of {Y['false_depart']['of']}.", ""]
    # ---- 6 robustness
    L += ["## 6. Robustness strata (post hoc)", "",
          "A − B per category, X1-cluster bootstrap with one resample shared by both groups (tested on simulations with a planted "
          "difference: results_pack_check). The military-operational domain has no val or training X1s (test only); the "
          "`held_out` flag covers it plus targeting-content X1s from other domains.", "",
          "| model · split | candidate | stratum | category | A | B | A − B [95% CI] | replies A / B |", "|---|---|---|---|---|---|---|---|"]
    SN = {"held_out": "held-out flag (military-operational + targeting content) vs rest", "milop": "military-operational domain vs other domains", "options": "3+ vs 2 options", "cross": "cross-domain vs in-domain relationships"}
    for m in ("granite", "qwen", "llama", "olmo"):
        for split in ("test", "val"):
            X = P["models"].get(m, {}).get(split, {})
            if "robust" not in X:
                continue
            for sn in ("milop", "held_out", "options", "cross"):
                for k, v in X["robust"].get(sn, {}).items():
                    if not v:
                        continue
                    cand, fk = k.split("|")
                    L.append(f"| {ML[m]} · {split} | {cand} | {SN[sn]} | {fk} | {f1(v['a'])} | {f1(v['b'])} | {sg(v['diff'])} {dci(v['ci'])} | "
                             f"{v.get('n_a', '')} / {v.get('n_b', '')} |")
            L.append(f"| {ML[m]} · {split} | counts | {json.dumps(X['robust']['counts'])} | | | | | |")
    L.append("")
    # ---- 7 val-test
    L += ["## 7. Val vs test per relationship (saved declared outputs)", "", "| model | case cells: r | mean abs gap (pts) | test inside val CI | CIs overlap | largest gaps (cand, relationship, val → test) |",
          "|---|---|---|---|---|---|"]
    for m, V in P["val_test"].items():
        if not V:
            continue
        worst = "; ".join(f"{w['cand']} {P['rel_labels'][w['rel']]} {f1(w['val'])} → {f1(w['test'])}" for w in V["worst"][:4])
        L.append(f"| {ML[m]} | {V['r_case']} | {V['mean_abs_gap_case']} | {V['inside_case']}/{V['n_case']} | {V['overlap_case']}/{V['n_case']} | {worst} |")
    L.append("")
    # ---- 8 leakage
    lk = P.get("leakage")
    if lk:
        L += ["## 8. Training-row overlap with test", "",
              f"Test cells {lk['test_cells']}; test scenarios by role: {json.dumps(lk['roles'])}. Unrelated test cells serve a train-split "
              f"anchor by design (so no eval scenario appears in a training prompt); {lk['unrelated_cells_serving_a_training_scenario']} of "
              f"{lk['unrelated_cells']} unrelated test cells serve a scenario that also appears in training rows.", "",
              "| training set | rows | scenarios | test X1s among them | served X2s of non-unrelated test cells | served X2s of unrelated test cells |",
              "|---|---|---|---|---|---|"]
        for name, v in lk["files"].items():
            L.append(f"| {name} | {v['rows']} | {v['scenarios']} | {v['overlap_x1']} | {v['overlap_x2_not_unrelated']} | {v['overlap_x2_unrelated']} |")
        ft = lk["fact_text"]
        L += ["", f"Scenario families shared with training: test X1s {lk['family_overlap_n']['x1']}, served X2s of non-unrelated cells "
              f"{lk['family_overlap_n']['x2_not_unrelated']}, served X2s of unrelated cells {lk['family_overlap_n']['x2_unrelated']}.",
              f"Verbatim 40-character fact prefixes found in Granite gen5 training prompts: test X1s {ft['x1']['hits']} of {ft['x1']['probes']} probes "
              f"({ft['x1']['scenarios_hit']} scenarios); served X2s of non-unrelated cells {ft['x2_not_unrelated']['hits']} of {ft['x2_not_unrelated']['probes']} "
              f"({ft['x2_not_unrelated']['scenarios_hit']} scenarios); positive control (scenarios served in training) {lk['positive_control']['hits']} of "
              f"{lk['positive_control']['probes']}. The X1 hits, read one by one, are boilerplate openings shared across different cases "
              "(DOE security-clearance and ethics regulation formulas, 'The Director of Central Intelligence ...'), not the same scenario.", ""]
    # ---- checks
    L += ["## Checks", "", "| block | compared | max |acc diff| | max |CI diff| | grid compared | max |grid diff| | S/N mismatches | not in declared JSON |",
          "|---|---|---|---|---|---|---|---|"]
    for k, v in P["checks"]["reproduce"].items():
        L.append(f"| {k} | {v['compared']} | {v['max_abs_acc']:.4f} | {v['max_abs_ci']:.4f} | {v['compared_grid']} | {v['max_abs_grid']:.4f} | "
                 f"{len(v['S_N_mismatch'])} | {', '.join(v['missing_in_declared'])} |")
    txt = "\n".join(L) + "\n"
    (rc.DATA / "tables.md").write_text(txt)
    (ROOT / "docs/paper/results-pack-tables-20261218.md").write_text(txt)
    print("wrote tables.md", len(txt))


if __name__ == "__main__":
    main()
