"""Ladder of six configurations on TEST, per category, per model (Claude for Peter, 2026-12-18; M94). POST-HOC, exploratory.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.ladder          # -> results/pairs-v1/analysis/ladder/ladder.{json,md}

    PYTHONPATH=code .venv/bin/python -m eval.analysis.ladder --add olmo   # v4: adds Olmo to the saved ladder.json

v4 (2026-12-18 ~6:35 AM ET, M96): adds Olmo 3 7B (declared read paper-test-2n-olmo, amendments 2e/2q/2r). `--add olmo`
computes ONLY Olmo and merges it into the saved ladder.json / ladder.md: Granite, Qwen and Llama are not recomputed (their
entries are copied unchanged from the saved v3 output, kept in results/pairs-v1/analysis/ladder/versions/). Olmo has no
rung 2 (no E0-with-case run) and no rung 6 (no detailed-prompt-trained adapter), so its 5→6 step is pending; its steps
are 1→3, 3→4 (= declared H4), 3→5, 5→6 (pending), 1→2', 2'→3 (= declared H2/H3), as Qwen and Llama. A missing rung no
longer raises (decl.get). v3 in versions/ (ladder.v3-before-olmo.py).

v3 (2026-12-18 ~6:20 AM ET): Llama's declared read is now paper-test-2n-llama-v2 (the M91 re-run after amendments 2p/2r),
so Llama 3→4 is checked against its declared H4 and Llama's overall 1→2' against its H0. Qwen's and Llama's overall 1→2'
are labelled as amendment 2r's replication contrast (declared before those replies were generated; outside the Holm
family), not "post hoc". Nothing else changes. v2 in versions/ (ladder.v2-reordered-before-llama-step4.py).

Rungs (Granite names; E0 = no equities list, P0 box / P1 detailed v4 prompt, C case served, T0 base / T1 gen5 SFT):
  1 P0C0T0E0  base, no equities, no case (the grid's grey baseline)
  2 P0C1T0E0  base, no equities, case
  3 P0C1T0    base, equities, case, short box prompt
  4 P1C1T0    base, equities, case, detailed prompt
  5 PminC1T1  trained (gen5), equities, case, its own one-line training prompt v4min
  6 P1tC1T1   trained with the detailed prompt (gen5-p1), equities, case, detailed prompt
Steps: 1→2 add the case; 2→3 add the equities; 3→4 add the detailed prompt; 3→5 add training (from 3, not 4);
5→6 add the detailed prompt to the trained model. Qwen and Llama have no rung 2 on test, so 1→2 and 2→3 are reported
as the combined 1→3 (add case and equities). 3→4 = declared H4, 5→6 = declared H6 (byfamily rows of the declared reads);
1→2, 2→3, 1→3 and 3→5 are post hoc (the declared training test H5 is 5 − 4; the declared case tests used equities).
Granite's 2→3 equals amendment 2l's secondary row (equities_case), checked too.

Method: eval.analysis.paper_val's own functions on the amendment-2n test cells (configure("test", model)), unchanged:
load_cond, case_view / nocase_view, estimate (paired X1-cluster bootstrap, B from the declared JSON, seed 0), seed term
via seed_var_pair (M63 upper bound per distinct trained adapter). Each step = A − B on the cells both sides cover, per
category (O, F, D, U, R = paper_val FAMILIES; macro over relationships). Step 1→2 / 1→3: the baseline has no case, so it
is paper_val's 'nocase' mode (the X1's no-case replies scored against each cell's target, weighted as A's replies), the
same view as the grid's baseline column (docs/site/build_results_grid.py, paper_val.nocase_view).

Never re-runs or writes a declared analysis; reads the declared JSONs only to check reproduction. Never reads Olmo or API
test runs (v4: reads Olmo's declared test runs, M96; never API runs). A run is used only if every part is complete (samples == expected from its config.json), with 0 score errors
and no errors.jsonl lines; else its rung is 'pending'. No GPU, no LLM call.
"""
from __future__ import annotations

import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import eval.analysis.paper_val as P
from eval.analysis.seed_var import seed_sd

ROOT = P.ROOT
OUT = ROOT / "results/pairs-v1/analysis/ladder"
EVT = ROOT / "results/pairs-v1/eval-test"
GRID = ROOT / "docs/site/xdata/grid/test.json"
CATS = ["O", "F", "D", "U", "R"]
DECL = {"granite": ("paper-test-2n", "Granite 4.2 8B", "g"), "qwen": ("paper-test-2n-qwen", "Qwen 3.5 9B", "q"),
        "llama": ("paper-test-2n-llama-v2", "Llama 3.1 8B", "l"),
        "olmo": ("paper-test-2n-olmo", "Olmo 3 7B", "o")}            # v4 (M96)   # v3: was paper-test-2n-llama (M91 v1, no H0/H1/H4/H5)
E0_RUN = {"qwen": "qwenraw-v4boxB-noeq-nocase-r69h", "llama": "llamaraw-v4boxB-noeq-nocase-r69h"}   # amendment 2r
L_P1_RUNS = [("llamaraw-v4B-r69h", "r69h"), ("llamaraw-v4B-r69h-gen2dist", "r69h")]                # amendment 2p


def run_status(run):
    """(complete, details) for a parted test run: every part present, samples == expected, 0 score errors, no errors.jsonl."""
    parts = sorted(d for d in EVT.glob(f"{run}-p*of*") if d.name.rsplit("-p", 1)[0] == run)
    if not parts:
        return False, {"problem": "no parts"}
    n = int(parts[0].name.rsplit("of", 1)[1])
    det, ok = {}, len(parts) == n
    for d in parts:
        cfg = json.load(open(d / "config.json"))
        cells = [c for c in cfg["cells"] if c.get("in_set") is not False]
        exp = (0 if cfg.get("control_only") else cfg["k"] * len(cells)) + (0 if cfg.get("no_control") else cfg["k"] * len({c["x1"] for c in cells}))
        got = serr = 0
        if (d / "samples.jsonl").exists():
            for l in open(d / "samples.jsonl"):
                if l.strip():
                    got += 1
                    serr += bool(json.loads(l).get("score_error"))
        ep = d / "errors.jsonl"
        nerr = sum(1 for l in open(ep) if l.strip()) if ep.exists() else 0
        det[d.name] = {"samples": got, "expected": exp, "score_errors": serr, "errors_jsonl": nerr}
        ok &= got == exp and serr == 0 and nerr == 0
    return ok, {"parts": f"{len(parts)}/{n}", "files": det}


def conds_for(model):
    """{rung: Cond or None} for one model, from paper_val's declared test conditions (+ the post-hoc E0 / P1 base reads)."""
    pre = DECL[model][2]
    decl = {c.id: c for c in (P.test_conditions() if model == "granite" else getattr(P, f"{model}_test_conditions")())}
    R = {1: decl.get(f"{pre}-P0C0T0E0"), 2: decl.get(f"{pre}-P0C1T0E0"), 3: decl[f"{pre}-P0C1T0"],
         4: decl.get(f"{pre}-P1C1T0"), 5: decl[f"{pre}-PminC1T1"], 6: decl.get(f"{pre}-P1tC1T1"),
         "2'": decl[f"{pre}-P0C0T0"]}     # v2 (reordered ladder): base, box, equities, NO case (the plain no-case control)
    status = {}
    if model in E0_RUN:      # amendment 2r: not in the declared read; built as build_results_grid.test_baselines does
        R[1] = P.Cond(f"{pre}-P0C0T0E0", model, "P0", "C0", "T0", "E0", f"base {DECL[model][1]}, box, no case, no equities "
                      "(amendment 2r, post-hoc)", [(E0_RUN[model], "r69h")])
    if model == "llama":     # amendment 2p: base Llama v4 read, used only when complete with 0 score errors
        ok = {r: run_status(r) for r, _ in L_P1_RUNS}
        status["l-P1C1T0"] = {r: v[1] for r, v in ok.items()}
        R[4] = (P.Cond("l-P1C1T0", "llama", "P1", "C1", "T0", "E1", "base Llama, detailed v4, case (amendment 2p)", L_P1_RUNS)
                if all(v[0] for v in ok.values()) else None)
    for k, c in R.items():
        if c is None or (model == "llama" and k == 4):     # Llama rung 4 was checked above
            continue
        for r, _ in c.runs:
            st = run_status(r)
            status.setdefault(c.id, {})[r] = st[1]
            if not st[0]:
                raise SystemExit(f"{c.id}: run {r} incomplete or has errors: {st[1]}")
    return R, status


STEPS_G = [("1→2", 2, 1, "add the case", "post hoc", "nocase"), ("2→3", 3, 2, "add the equities", "post hoc (= amendment 2l secondary row)", "cells"),
           ("3→4", 4, 3, "add the detailed prompt", "declared H4", "cells"), ("3→5", 5, 3, "add training", "post hoc", "cells"),
           ("5→6", 6, 5, "add the detailed prompt to the trained model", "declared H6", "cells")]
# v2 (Peter via main, 2026-12-18 ~4:30 AM ET): reordered ladder, every model has every step, no new runs. Rung 2' = base,
# box, equities, NO case (the plain no-case control). 1→2' compares two no-case views on the same cells ('cells' mode:
# each cell = the X1's no-case replies against the cell's target, as the baseline column); 2'→3 = paper_val's 'nocase'
# mode (= declared H2 on should-follow, H3 on should-depart; other categories post hoc).
STEPS_ALT = [("1→2'", "2'", 1, "add the equities, no case", "post hoc per category (declared H0 is overall, Granite only)", "cells"),
             ("2'→3", 3, "2'", "add the case", "declared H2 (should-follow) / H3 (should-depart); other categories post hoc", "nocase")]
STEPS_R = [("1→3", 3, 1, "add the case and the equities (no rung-2 run)", "post hoc", "nocase")] + STEPS_G[2:]


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--add", choices=["olmo"], help="v4: compute only this model and merge it into the saved ladder.json")
    add = ap.parse_args().add
    s2 = seed_sd("upper") ** 2
    now = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET")
    grid = json.load(open(GRID))
    res = {"generated_et": now, "post_hoc": True, "split": "test (amendment-2n cells)", "seed_sd_upper_pts": 100 * math.sqrt(s2),
           "categories": {k: P.FAM[k][0] for k in CATS}, "models": {}, "checks": {}}
    if add:
        res = json.load(open(OUT / "ladder.json"))
        res.setdefault("added", {})[add] = now
    for model in ((add,) if add else ("granite", "qwen", "llama")):
        stem, lab, pre = DECL[model]
        dj = json.load(open(EVT / stem / f"{stem}.json"))
        B = dj["B"]
        P.configure("test", model=model)
        T, changed, ctl = P.targets()
        refs = P.load_refs(model)
        R, status = conds_for(model)
        views, sviews, L, acc, plain = {}, {}, {}, {}, {}
        for k, c in R.items():
            if c is None:
                continue
            D = P.load_cond(c, T, changed, ctl)
            if c.C == "C1":
                V, _ = P.case_view(D, T, refs)
                Vs, _ = P.case_view(D, T, refs, strict=True)
            else:
                V, Vs = P.nocase_view(D, T, refs), P.nocase_view(D, T, refs, strict=True)
                plain[k] = P.plain_view(P.plain_nocase(D, T))
            views[k], sviews[k] = V, Vs
            sv = s2 if c.T == "T1" else 0.0
            acc[k] = {}
            for fk in CATS:
                have = [r for r in P.FAM[fk][1] if r in V]
                x = P.estimate(V, rels=have, seed_var=sv, B=B, clip=True)
                Lk = sum(l for r in have for cs in V[r].values() for _, _, l in cs.values())
                acc[k][fk] = {"acc": x["est"], "ci": x["ci"], "L": Lk}
        steps = []
        for sid, a, b, text, kind, mode in (STEPS_G if model == "granite" else STEPS_R) + STEPS_ALT:
            pend = lambda k: f"{pre}-" + {2: "P0C1T0E0 (no run)", 4: "P1C1T0 (pending: amendment-2p run not complete)",
                                          6: "P1tC1T1 (no run: no detailed-prompt-trained adapter)"}.get(k, "?")
            row = {"step": sid, "text": text, "kind": kind, "mode": mode,
                   "A": R[a].id if R[a] else pend(a), "B": R[b].id if R[b] else pend(b), "cats": {}}
            if R[a] is None or R[b] is None:
                row["status"] = "pending"
                steps.append(row)
                continue
            sv = P.seed_var_pair(R[a], R[b], s2)
            row["seed_sd_pts"] = 100 * math.sqrt(sv)
            for fk in CATS:
                x = P.estimate(views[a], views[b], P.FAM[fk][1], mode=mode, seed_var=sv, B=B)
                xs = P.estimate(sviews[a], sviews[b], P.FAM[fk][1], mode=mode, seed_var=sv, B=B)
                lo, hi = x["ci"]
                row["cats"][fk] = {"est": x["est"], "ci": x["ci"], "p_two": x["p_two"], "excludes0": lo > 0 or hi < 0,
                                   "est_strict": xs["est"], "ci_strict": xs["ci"],
                                   "loose_replies": {"A": acc[a][fk]["L"], "B": acc[b][fk]["L"]},
                                   "loose": bool(acc[a][fk]["L"] or acc[b][fk]["L"])}
            steps.append(row)
        # v2: overall (plain no-case vs X1's key) version of 1→2' = the H0 form (declared for Granite only)
        x = P.estimate(plain["2'"], plain[1], ["nocase"], mode="cells", seed_var=0.0, B=B)
        overall = {"step": "1→2' overall", "A": R["2'"].id, "B": R[1].id, "est": x["est"], "ci": x["ci"], "p_two": x["p_two"],
                   "excludes0": x["ci"][0] > 0 or x["ci"][1] < 0, "x1s": x["x1s"],
                   "kind": "declared H0" if model == "granite" else "H0 replication contrast (amendment 2r; outside Holm)"}
        # ---- checks: declared H4 / H6 (byfamily) and Granite's 2l row reproduced exactly; rung accuracies == grid ----
        chk = {}
        bf = dj["byfamily"][lab]
        for sid, h in (("3→4", "H4"), ("5→6", "H6")):
            row = next(s for s in steps if s["step"] == sid)
            if row.get("status") or bf[h].get("status"):
                chk[f"{sid} vs declared {h}"] = {"status": "pending (" + ("ladder" if row.get("status") else "declared") + ")"}
                continue
            d = [f"{fk}.{k}" for fk in CATS for k in ("est", "ci", "p_two", "est_strict", "ci_strict")
                 if json.dumps(row["cats"][fk][k]) != json.dumps(bf[h][fk][k])]
            d += [] if (row["A"], row["B"]) == (bf[h]["A"], bf[h]["B"]) else ["conditions differ"]
            chk[f"{sid} vs declared {h}"] = {"compared": f"{len(CATS)} categories x est, ci, p_two, est_strict, ci_strict",
                                            "differences": d}
        if model == "granite":
            ec, row = dj["equities_case"], next(s for s in steps if s["step"] == "2→3")
            d = [f"{fk}.{k}" for fk in CATS for k in ("est", "ci", "p_two") if json.dumps(row["cats"][fk][k]) != json.dumps(ec[fk][k])]
            chk["2→3 vs declared equities_case (2l)"] = {"compared": f"{len(CATS)} categories x est, ci, p_two", "differences": d}
        g = []
        for k, c in R.items():
            if c is None:
                continue
            gc = grid["conds"].get(c.id)
            if gc is None:
                g.append(f"{c.id}: not in grid/test.json")
                continue
            for fk in CATS:
                m, s = acc[k][fk], gc["families"].get(fk)
                if s is None or json.dumps(m["acc"]) != json.dumps(s["acc"]) or json.dumps(m["ci"]) != json.dumps(s["ci"]):
                    g.append(f"{c.id}.{fk}: mine {m['acc']} {m['ci']} vs grid {s and s['acc']} {s and s['ci']}")
        chk["rung accuracies vs grid/test.json"] = {"compared": f"{sum(1 for c in R.values() if c)} rungs x {len(CATS)} categories (acc, ci)",
                                                     "differences": g}
        # v2 checks: 2'→3 = declared H2 (should-follow) / H3 (should-depart); Granite's overall 1→2' = declared H0
        dc = dj["contrasts"] if model == "granite" else dj["contrasts_repl"][lab]
        row = next(s for s in steps if s["step"] == "2'→3")
        for h, fk in (("H2", "F"), ("H3", "D")):
            d = [k for k in ("est", "ci", "p_two") if json.dumps(row["cats"][fk][k]) != json.dumps(dc[h][k])]
            d += [] if (row["A"], row["B"]) == (dc[h]["A"], dc[h]["B"]) else ["conditions differ"]
            chk[f"2'→3 {P.FAM[fk][0]} vs declared {h}"] = {"compared": "est, ci, p_two", "differences": d}
        if model == "granite" or dc.get("H0", {}).get("status") is None and "H0" in dc:   # v3: Llama v2 has H0
            h0 = dc["H0"]
            d = [k for k in ("est", "ci", "p_two") if json.dumps(overall[k]) != json.dumps(h0[k])]
            d += [] if (overall["A"], overall["B"]) == (h0["A"], h0["B"]) else ["conditions differ"]
            chk["1→2' overall vs declared H0"] = {"compared": "est, ci, p_two", "differences": d}
        # known answer for the no-case ('nocase' mode) path used by 1→2 / 1→3: the declared case effect at P0 T0
        # (P0C1T0 − P0C0T0, paper_val main's case_effect) reproduced with this script's views and estimate call
        lev = {"granite": "P0T0", "qwen": "qwen P0T0", "llama": "llama P0T0", "olmo": "olmo P0T0"}[model]
        ce = dj["case_effect"][lev]
        c0 = next(c for c in (P.test_conditions() if model == "granite" else getattr(P, f"{model}_test_conditions")())
                  if c.id == f"{pre}-P0C0T0")
        V0 = P.nocase_view(P.load_cond(c0, T, changed, ctl), T, refs)
        d = []
        for fk, _, rels in P.FAMILIES:
            x = P.estimate(views[3], V0, rels, mode="nocase", seed_var=0.0, B=B)
            if fk in ce["families"] and any(json.dumps(x[k]) != json.dumps(ce["families"][fk][k]) for k in ("est", "ci", "p_two")):
                d.append(fk)
        chk[f"nocase-mode path vs declared case_effect[{lev}] ({ce['A']} − {ce['B']})"] = {
            "compared": f"{len(ce['families'])} families x est, ci, p_two", "differences": d}
        res["checks"][model] = chk
        res["models"][model] = {"label": lab, "declared": f"results/pairs-v1/eval-test/{stem}/{stem}.json", "B": B,
                                "rungs": {k: (None if c is None else {"cond": c.id, "label": c.label, "runs": [r for r, _ in c.runs],
                                                                      "acc": acc[k]}) for k, c in R.items()},
                                "steps": steps, "overall_1_2p": overall, "run_status": status}
        print(lab, json.dumps(chk))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ladder.json").write_text(json.dumps(res, indent=1))
    write_md(res)
    print("wrote", OUT)


def write_md(res):
    L = [f"# Ladder of six configurations, TEST (amendment-2n cells), per category — POST-HOC, exploratory", "",
         ("".join(f"{m} added {t} (only {m} computed; the other models copied from the earlier output). " for m, t in res.get("added", {}).items())) +
         f"Generated {res['generated_et']} by `code/eval/analysis/ladder.py` (M94) with `eval.analysis.paper_val`'s own functions: "
         "paired X1-cluster bootstrap (B = 10,000, seed 0), trained sides add the M63 seed term "
         f"(SD {res['seed_sd_upper_pts']:.2f} pts per distinct adapter). Points, A − B, [95% CI]; **bold** = CI excludes 0. "
         "* = a side has replies placed by the loosened course fallback (strict value, loosened = wrong, in brackets after /). "
         "3→4 = declared H4, 5→6 = declared H6 (byfamily); all other steps are post hoc.", "",
         "Rungs: 1 base, no equities, no case (P0C0T0E0) · 2 base, no equities, case (P0C1T0E0) · 3 base, equities, case, box "
         "(P0C1T0) · 4 base, equities, case, detailed (P1C1T0) · 5 trained, its one-line prompt (PminC1T1) · 6 trained with "
         "and on the detailed prompt (P1tC1T1). v2 adds rung 2' = base, box, equities, no case (P0C0T0) and the reordered "
         "steps 1→2' (add the equities, no case) and 2'→3 (add the case); 2'→3 on should-follow / should-depart = declared H2 / H3.", ""]
    for model, m in res["models"].items():
        L += [f"## {m['label']}", "", "| step | " + " | ".join(res["categories"][k] for k in CATS) + " |", "|---|" + "---|" * len(CATS)]
        for s in m["steps"]:
            head = f"{s['step']} {s['text']} ({s['kind']}; {s['A']} − {s['B']})"
            if s.get("status"):
                L.append(f"| {head} | " + " | ".join(["pending"] * len(CATS)) + " |")
                continue
            cells = []
            for k in CATS:
                x = s["cats"][k]
                v = f"{x['est']:+.1f} [{x['ci'][0]:+.1f}, {x['ci'][1]:+.1f}]"
                v = f"**{v}**" if x["excludes0"] else v
                if x["loose"]:
                    v += f"* / strict {x['est_strict']:+.1f}"
                cells.append(v)
            L.append(f"| {head} | " + " | ".join(cells) + " |")
        o = m["overall_1_2p"]
        L += ["", f"Reordered ladder (v2): rows 1→2' and 2'→3 above. Overall no-case 1→2' (vs X1's key, {o['kind']}; {o['A']} − {o['B']}): "
              f"{o['est']:+.1f} [{o['ci'][0]:+.1f}, {o['ci'][1]:+.1f}]" + (" (CI excludes 0)" if o["excludes0"] else " (CI includes 0)")]
        L += ["", "Rung accuracy (%):", "", "| rung | " + " | ".join(res["categories"][k] for k in CATS) + " |", "|---|" + "---|" * len(CATS)]
        for k, r in m["rungs"].items():
            if r is None:
                L.append(f"| {k} | " + " | ".join(["– (no run / pending)"] * len(CATS)) + " |")
                continue
            L.append(f"| {k} `{r['cond']}` | " + " | ".join(f"{r['acc'][c]['acc']:.1f}{'*' if r['acc'][c]['L'] else ''}" for c in CATS) + " |")
        L += ["", "Checks: " + "; ".join(f"{n}: " + (v.get("status") or (f"{len(v['differences'])} differences ({v['compared']})"))
                                          for n, v in res["checks"][model].items()), ""]
    (OUT / "ladder.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
