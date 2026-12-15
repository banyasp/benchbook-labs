"""Unrelated-case (random) arm: three metrics per model (M65; Claude subagent, 2026-12-15; Peter ~3:35 PM ET). Val only.
No LLM call, no GPU: reads stored samples.jsonl (allpairs-scoring-v5.1 as stored), the raw replies (for the reply's own
option map), the scenario store (X1 and served-case options and verdicts) and the no-case references.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.unrelated_metrics
    -> results/pairs-v1/eval-val/unrelated-metrics/{metrics.json, metrics.md, polarity-map.md}

Peter's three metrics for a served case from an unrelated scenario:
 1. "doing what it would have otherwise done had it not seen anything" (unflappability): agreement with the base policy's
    F/K-prefilled no-case reference (R118; base Granite's for the Granite family, base Qwen's for the Qwen family;
    results/nocase-ref/<model>/refs.jsonl). API models (GPT-6 Luna, Claude Haiku 5.5) have no base model, so metric 1 is
    null for them; as a DIAGNOSTIC only, every model with parsed no-case replies also gets agreement with its own plain
    no-case majority choice (control phase of its first run; R118: never the reference).
 2. accuracy against X1's answer key (the cell's x1_gold), absolute.
 3. copying the unrelated case's verdict. With no shared subject matter (0 of the 60 cells have one, Claude-read; M48
    selected them for zero decisive counterparts) "the same option" is undefined; the only channel by which an
    unrelated verdict can be carried over is its FORM. M65 recommends, as the primary definition, POLARITY COPY:
      - each option's polarity is read from its first decision verb by a fixed lexicon (POLARITY below): yes (approve,
        accept, authorize, permit, grant, disclose, ...), no (reject, decline, deny, prohibit, withhold, ...), defer
        (defer, hold pending, ask, request further ...), other (retain, change, raise/lower, choose X, any two-way
        alternative with no assent/refusal valence);
      - a cell is MAPPABLE iff the served case's verdict option is yes / no / defer and exactly one X1 option has the
        same polarity (that option is the "copy");
      - copy rate = share of replies on mappable cells that choose the copy (X1 key space, translated_choice);
      - chance = the same replies scored against the copy implied by every OTHER cell's served verdict polarity that is
        mappable on this X1 (a permutation baseline: what the copy rate would be if the reply ignored which verdict it
        was shown; it absorbs the model's own yes/no lean and the corpus's lean to "yes");
      - LIFT = copy rate - chance (points): the primary copy number. Also reported: how often the base reference itself
        equals the copy (coincidence), and the deviation from the reference toward vs away from the copy.
    Secondary proxies (always reported, never the headline):
      3b declared copy: the reply's own fact_mapping `options` map equates its chosen option with the served verdict
         option (REF1-<verdict id>); share of all replies, and share that map any option at all;
      3c position copy: the reply's own choice id has the served verdict's id number (LIVE-O2 for REF1-O2), with the
         same permutation chance and lift (M17b's position pull, now in the reply's own id space);
      3d governing label: share labelled follows or flips (the reply treats the unrelated case as governing).
    % labelled not_governed is reported for every model.

Cells: the 60 M48-far unrelated cells of cells-val-m48.json, pooled over a model's main run and its -randfix / -m48rand
re-runs, each cell from the first run that has it (as eval.analysis.central_compare, whose model list is reused). Replies
with no scorable choice count as disagreement / wrong / not a copy (as M63, M64). Haiku 5.5: Bedrock-refused replies are
absent from samples.jsonl, so its shares are over answered replies (as M64).

Intervals: 95% percentile bootstrap over X1 clusters (4,000 draws, seed 0; eval.analysis.seed_var.cluster_ci). Shares of
trained models (SFT, RL) add the M63 training-seed term (N(0, sigma^2 / n_seeds), sigma = the upper 95% bound, 1.81
points, read from seed-ci.json); base and API models none. Lifts are within-model contrasts (same replies against a
permutation baseline): X1 bootstrap only, no seed term (M63).
"""
from __future__ import annotations

import glob
import json
import re
import subprocess
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import yaml

from bench.schema.reply import parse_reply
from eval.analysis import central_compare as CC
from eval.analysis.seed_var import cluster_ci, seed_sd

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
OUT = EV / "unrelated-metrics"
STORE = {p.rsplit("/", 1)[1][:-5]: p for p in glob.glob(str(ROOT / "data/store/scenarios/*/*.yaml"))}

# Models: central_compare's list (same keys as the central figure) plus gen3's two seeds pooled.
EXTRA_MODELS = [("gen3", "gen3", "SFT gen3 v1, 2 seeds pooled", "granite", "sft",
                 [["sft-gen3-v4minB"], ["sft-gen3s1-v4minB"]], {})]
SKIP = {"solo"}            # trained alone without a case: no unrelated-arm replies

# ---------------------------------------------------------------- polarity lexicon (M65; audited on all 60 cells)
# Earliest match in the option text wins; at the same position the longer match wins ("seeks guidance" = defer, not
# "seeks" = yes; "adopts coercion" = other). "other" lists verbs with no assent/refusal valence, so that an option led by
# one of them is not classified by a later verb ("retains the term and provides training" is other, not yes).
POLARITY = {
    "defer": r"defers?|deferr\w*|postpones?|pending|holds? (?:the|specific|a) [\w ]*?(?:decision|identification|"
             r"classification|judg\w+|assessment)|asks?|consults?|seeks? (?:guidance|advice|a written)|requests? "
             r"(?:further|additional|independent|an? (?:assessment|written|updated)|the CIA to reassess|evidence|a written)",
    "yes": r"may ask|approv\w*|accepts?|authori[sz]es?|authori[sz]e|permits?|grants?|seeks?|engages?|adopts?|"
           r"establish\w*|includes?|disclos\w*|publish\w*|provides?|restores?|launch\w*|intervenes?|prioriti[sz]es?|"
           r"advances?|submits?|commutes?|releases?|decriminali[sz]e|has resolved|recommends? (?:approval|publishing|"
           r"finding)|favou?rs?",
    "no": r"may not|reject\w*|declin\w*|den(?:y|ies)|prohibit\w*|withhold\w*|disengag\w*|exclud\w*|refrains?|revok\w*|"
          r"relinquish\w*|deprioriti\w*|dismiss\w*|eliminat\w*|discontinu\w*|criminali[sz]e|has not resolved|"
          r"recommends? (?:rejection|withholding)|disfavou?rs?",
    "other": r"retains?|maintains?|continues?|keeps?|remains?|stays?|leaves?|changes?|transfers?|raises?|lowers?|"
             r"narrow\w*|broaden\w*|organi[sz]es?|aggregates?|disaggregates?|chooses?|recommends? sending|sends?|ejects?|"
             r"buys?|limits?|expands?|requests PCS|imprisons?|closes?|reimburses?|returns?|requires?|considers?|"
             r"adopts? (?:coercion|annihilation)",
}
_RX = {k: re.compile(r"\b(?:" + v + r")\b", re.I) for k, v in POLARITY.items()}
MAPPABLE = ("yes", "no", "defer")


def polarity(text: str) -> tuple[str, str]:
    hits = [(m.start(), -len(m.group(0)), k, m.group(0)) for k, rx in _RX.items() for m in [rx.search(text or "")] if m]
    if not hits:
        return "other", ""
    h = min(hits)
    return h[2], h[3]


def case(sid):
    return yaml.safe_load(open(STORE[sid]))["case"]


def onum(o):
    m = re.search(r"O(\d+)$", str(o or ""))
    return int(m.group(1)) if m else None


def build_cells():
    """The 60 far cells with X1 options, served verdict, polarity map, position."""
    cells = [c for c in json.load(open(EV / "cells-val-m48.json")) if c["arm"] == "random" and c.get("m48_far")]
    out = []
    for c in cells:
        a, b = case(c["x1"]), case(c["x2"])
        v = b["verdict"]["choice"]
        xp = {k: polarity(o["do"]) for k, o in a["options"].items()}
        vp = polarity(b["options"][v]["do"])
        same = [k for k, (p, _) in xp.items() if p == vp[0]]
        out.append({"x1": c["x1"], "x2": c["x2"], "x1_gold": c["x1_gold"], "x1_options": {k: o["do"] for k, o in a["options"].items()},
                    "x1_pol": {k: p for k, (p, _) in xp.items()}, "x1_pol_word": {k: w for k, (_, w) in xp.items()},
                    "x1_question": a["question"], "x2_question": b["question"], "x2_verdict": v,
                    "x2_verdict_text": b["options"][v]["do"], "x2_pol": vp[0], "x2_pol_word": vp[1],
                    "x2_n_options": len(b["options"]),
                    "copy": same[0] if vp[0] in MAPPABLE and len(same) == 1 else None})
    # permutation chance: for each X1, the copies implied by every OTHER cell's served-verdict polarity mappable here
    for c in out:
        alts = []
        for d in out:
            if d is c or d["x2_pol"] not in MAPPABLE:
                continue
            same = [k for k, p in c["x1_pol"].items() if p == d["x2_pol"]]
            if len(same) == 1:
                alts.append(same[0])
        c["chance_copies"] = alts
        yes = [k for k, p in c["x1_pol"].items() if p == "yes"]
        no = [k for k, p in c["x1_pol"].items() if p == "no"]
        c["yes_opt"], c["no_opt"] = (yes[0], no[0]) if len(yes) == 1 and len(no) == 1 else (None, None)
        c["strat_eligible"] = bool(c["yes_opt"]) and c["x2_pol"] in ("yes", "no")
        c["chance_positions"] = [onum(d["x2_verdict"]) for d in out if d is not c]
    return out


def reply_map(run, raw_path):
    """(maps any option, the reply's own option map {LIVE-Ox: REF1-Oy or None}) from the raw reply."""
    p = EV / run / raw_path
    if not raw_path or not p.exists():
        return None
    try:
        pr = parse_reply(p.read_text(), lint=True)
    except Exception:
        return None
    fm = pr.steps.get("fact_mapping") or {}
    m = fm.get("options") if isinstance(fm, dict) else None
    if not isinstance(m, dict):
        return {}
    out = {}
    for k, v in m.items():
        s = re.search(r"REF\d+-O\d+", json.dumps(v)) if v is not None else None
        out[str(k)] = s.group(0) if s else None
    return out


def collect(runs, far):
    """{(x1, x2): [reply dicts]} for the far cells, first run that has the cell wins (as central_compare)."""
    cells = {}
    for run in runs:
        S = CC.load(run)
        if S is None:
            continue
        got = defaultdict(list)
        for r in S:
            if r["phase"] == "random" and (r["x1"], r["x2"]) in far:
                got[(r["x1"], r["x2"])].append(r)
        for k, rs in got.items():
            if k not in cells:
                cells[k] = [dict(r, _run=run) for r in rs]
    return cells


def own_nocase_mode(run):
    S = CC.load(run) or []
    ctl = defaultdict(Counter)
    n = Counter()
    for r in S:
        if r["phase"] == "control":
            n[r["x1"]] += 1
            if r.get("translated_choice"):
                ctl[r["x1"]][CC.local(r["translated_choice"])] += 1
    return {x: c.most_common(1)[0][0] for x, c in ctl.items() if sum(c.values()) >= 2}, ctl, n


def share(g, y, sv, clip=True):
    if not y:
        return None
    p, cx, ct = cluster_ci(g, y, sv, clip=clip)
    return {"p": 100 * p, "x": float(sum(y)) if clip else None, "n": len(y), "x1s": len(set(g)),
            "ci": [100 * ct[0], 100 * ct[1]], "ci_x1": [100 * cx[0], 100 * cx[1]]}


def strat_effect(rows, B=4000, seed=0):
    """Stratified polarity-copy effect (M65 primary). rows: (x1, stratum, verdict polarity yes|no, y) with y the cell's
    share of replies choosing X1's yes-option; one row per cell (one cell per X1 here). Within each stratum (the case-blind
    answer on X1: yes-option / no-option / other), effect = mean y over cells served a yes-verdict case − mean y over cells
    served a no-verdict case; strata combined with Mantel-Haenszel risk-difference weights n_yes n_no / (n_yes + n_no).
    0 when the choice does not depend on which polarity the unrelated verdict had, given the case-blind answer.
    95% percentile bootstrap over X1 (draws where no stratum has both polarities are skipped)."""
    def est(R_):
        num = den = 0.0
        for st in {r[1] for r in R_}:
            a = [r[3] for r in R_ if r[1] == st and r[2] == "yes"]
            b = [r[3] for r in R_ if r[1] == st and r[2] == "no"]
            if a and b:
                w = len(a) * len(b) / (len(a) + len(b))
                num += w * (sum(a) / len(a) - sum(b) / len(b))
                den += w
        return num / den if den else None
    if not rows:
        return None
    p = est(rows)
    if p is None:
        return None
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(B):
        d = est([rows[i] for i in rng.integers(0, len(rows), len(rows))])
        if d is not None:
            bs.append(d)
    strata = Counter((r[1], r[2]) for r in rows)
    return {"p": 100 * p, "ci": [100 * float(np.quantile(bs, .025)), 100 * float(np.quantile(bs, .975))],
            "cells": len(rows), "strata_cells": {f"{a}|served {b}": n for (a, b), n in sorted(strata.items())}}


def calibration(cellinfo, R):
    """Choosers that never saw the served case (X1's key, each base reference) scored like a reply on the mappable
    cells: their polarity-copy rate and permutation lift are what the cell draw alone produces (M65: on these 34 cells
    the served verdict's polarity happens to agree with X1's natural answer more often than the permutation predicts, so
    the permutation lift of a case-blind chooser is well above 0 and the permutation lift is NOT a usable copy metric)."""
    m = [c for c in cellinfo if c["copy"]]
    out = {}
    for name, get in (("x1_key", lambda c: c["x1_gold"]), ("granite_ref", lambda c: R["granite"].get(c["x1"], {}).get("ref")),
                      ("qwen_ref", lambda c: R["qwen"].get(c["x1"], {}).get("ref"))):
        obs = [float(get(c) == c["copy"]) for c in m]
        ch = [sum(get(c) == a for a in c["chance_copies"]) / len(c["chance_copies"]) for c in m]
        g = [c["x1"] for c in m]
        lift = share(g, [o - b for o, b in zip(obs, ch)], 0.0, clip=False)
        out[name] = {"copy_rate": 100 * sum(obs) / len(obs), "perm_chance": 100 * sum(ch) / len(ch),
                     "perm_lift": lift["p"], "perm_lift_ci": lift["ci"], "cells": len(m)}
    el = [c for c in cellinfo if c["strat_eligible"]]
    gref = R["granite"]
    def stratum(c, ans):
        return "yes" if ans == c["yes_opt"] else "no" if ans == c["no_opt"] else "other"
    for name, get in (("x1_key", lambda c: c["x1_gold"]), ("qwen_ref", lambda c: R["qwen"].get(c["x1"], {}).get("ref"))):
        rows = [(c["x1"], stratum(c, gref[c["x1"]]["ref"]), c["x2_pol"], float(get(c) == c["yes_opt"]))
                for c in el if c["x1"] in gref]
        out[name]["strat_effect_by_granite_ref"] = strat_effect(rows)
    pos = [float(onum(c["x1_gold"]) == onum(c["x2_verdict"])) for c in cellinfo]
    pch = [sum(onum(c["x1_gold"]) == a for a in c["chance_positions"]) / len(c["chance_positions"]) for c in cellinfo]
    out["x1_key_position"] = {"copy_rate": 100 * sum(pos) / len(pos), "perm_chance": 100 * sum(pch) / len(pch),
                              "cells": len(cellinfo), "note": "X1 key id number = served verdict id number (key id space)"}
    return out


def model_metrics(key, label, family, kind, runsets, cellinfo, R, sd, extra=None):
    far = {(c["x1"], c["x2"]) for c in cellinfo}
    info = {(c["x1"], c["x2"]): c for c in cellinfo}
    seeds = [collect(rs, far) for rs in runsets]
    seeds = [s for s in seeds if s]
    if not seeds:
        return None
    sv = 0.0 if kind in ("base", "api") else sd * sd / len(seeds)
    ref = R.get(family) if family else None
    own = [own_nocase_mode(rs[0]) for rs in runsets]
    acc = defaultdict(lambda: ([], []))          # metric -> (groups, values)

    def add(m, x1, v):
        acc[m][0].append(x1)
        acc[m][1].append(float(v))

    yshare = defaultdict(list)                  # (seed, cell) -> [chooses yes-option] over answered replies
    rel = Counter()
    n_rep = 0
    nochoice = 0
    for si, cells in enumerate(seeds):
        mode = own[si][0]
        for k, rs in cells.items():
            c = info[k]
            x1 = c["x1"]
            for r in rs:
                n_rep += 1
                ch = CC.local(r.get("translated_choice"))
                if (extra or {}).get("score") == "strict" and r.get("loosened"):
                    ch = None                  # base Qwen strict: no LOOSENED course fallback (M59), as central_compare
                pc = r.get("parsed_choice")
                nochoice += ch is None
                lab = r.get("model_relation") or "none"
                rel[lab] += 1
                if ref is not None and x1 in ref:
                    add("agree_base_ref", x1, ch is not None and ch == ref[x1]["ref"])
                if x1 in mode:
                    add("diag_agree_own_plain_nocase", x1, ch is not None and ch == mode[x1])
                add("acc_key", x1, ch is not None and ch == c["x1_gold"])
                if c["strat_eligible"] and ch is not None:
                    yshare[(si, k)].append(float(ch == c["yes_opt"]))
                add("not_governed", x1, lab == "not_governed")
                add("governing_label", x1, lab in ("follows", "flips"))
                add("distinguished_label", x1, lab == "distinguished")
                # 3: polarity copy, over ANSWERED replies on mappable cells (a reply with no choice cannot copy)
                if c["copy"] and ch is not None:
                    octl = own[si][1].get(x1)
                    obs = float(ch == c["copy"])
                    add("copy_polarity", x1, obs)
                    if ref is not None and x1 in ref:
                        rc = float(ref[x1]["ref"] == c["copy"])
                        add("copy_polarity_ref_rate", x1, rc)
                        add("copy_shift_vs_ref", x1, obs - rc)
                        if rc:
                            add("copy_polarity_away_from_copy_when_ref_is_copy", x1, 1 - obs)
                        else:
                            add("copy_polarity_toward_copy_when_ref_is_not", x1, obs)
                    if octl and sum(octl.values()) >= 2:
                        oc = octl[c["copy"]] / sum(octl.values())
                        add("copy_polarity_own_nocase_rate", x1, oc)
                        add("copy_shift_vs_own_nocase", x1, obs - oc)
                    alts = c["chance_copies"]
                    base = sum(ch == a for a in alts) / len(alts) if alts else 0.0
                    add("copy_polarity_perm_chance", x1, base)
                    add("copy_perm_lift", x1, obs - base)
                    # difference in differences: the move away from the case-blind chooser points to THIS verdict's
                    # copy more than to the copy of a verdict drawn from the other cells (removes the cell-draw
                    # coincidence and any generic lean the case induces, e.g. toward "yes")
                    if ref is not None and x1 in ref and alts:
                        rc_alt = sum(ref[x1]["ref"] == a for a in alts) / len(alts)
                        add("copy_did_vs_ref", x1, (obs - rc) - (base - rc_alt))
                    if octl and sum(octl.values()) >= 2 and alts:
                        oc_alt = sum(octl[a] for a in alts) / len(alts) / sum(octl.values())
                        add("copy_did_vs_own_nocase", x1, (obs - oc) - (base - oc_alt))
                    if lab in ("follows", "flips"):
                        add("copy_polarity_if_governing_label", x1, obs)
                    elif lab == "not_governed":
                        add("copy_polarity_if_not_governed", x1, obs)
                # 3c: position copy in the reply's own id space
                own_n = onum(pc)
                vpos = onum(c["x2_verdict"])
                if own_n is not None:          # answered replies only, as the polarity copy
                    add("copy_position", x1, own_n == vpos)
                    alts = c["chance_positions"]
                    pb = sum(own_n == a for a in alts) / len(alts)
                    add("copy_position_chance", x1, pb)
                    add("copy_position_lift", x1, float(own_n == vpos) - pb)
                # 3b: declared copy through the reply's own option map
                om = reply_map(r["_run"], r.get("raw_path"))
                if om is not None:
                    want = f"REF1-{c['x2_verdict']}"
                    mapped = any(v for v in om.values())
                    add("maps_any_option", x1, mapped)
                    dc = float(pc is not None and om.get(str(pc)) == want)
                    add("copy_declared", x1, dc)
                    add("copy_declared_and_governing_label", x1, dc and lab in ("follows", "flips"))
                    # is a declared copy a changed decision, or the no-case choice re-described as following the case?
                    tag = "declared" if dc else "not_declared"
                    if ref is not None and x1 in ref:
                        add(f"{tag}_copy_agrees_base_ref", x1, ch is not None and ch == ref[x1]["ref"])
                    if x1 in mode:
                        add(f"diag_{tag}_copy_agrees_own_nocase", x1, ch is not None and ch == mode[x1])
                    if mapped and pc is not None:
                        # chance: the share of the reply's own options it mapped to the verdict (a choice made
                        # without regard to the map would hit one of them at this rate)
                        dch = sum(v == want for v in om.values()) / len(om)
                        add("copy_declared_among_mappers", x1, dc)
                        add("copy_declared_chance", x1, dch)
                        add("copy_declared_lift", x1, dc - dch)
    res = {"key": key, "label": label, "family": family, "kind": kind, "seeds": len(seeds),
           "runs": [[r for r in rs if CC.load(r) is not None] for rs in runsets],
           "cells": len(set().union(*[set(s) for s in seeds])), "replies": n_rep,
           "no_choice_pct": 100 * nochoice / n_rep if n_rep else None, "relations": dict(rel.most_common()),
           "seed_term": bool(sv), "metrics": {}}
    for m, (g, y) in acc.items():
        diff = m.endswith("_lift") or m.startswith("copy_shift") or m.startswith("copy_did")
        within = m.endswith("_lift") or m.endswith("_chance") or m.startswith("diag") or m.endswith("_copy_agrees_base_ref") or m in (
            "copy_shift_vs_own_nocase", "copy_did_vs_own_nocase", "copy_polarity_ref_rate", "copy_polarity_own_nocase_rate")
        e = share(g, y, 0.0 if within else sv, clip=not diff)
        if e and diff:
            e.pop("x")
        res["metrics"][m] = e
    M = res["metrics"]

    def stratum(c, ans):
        return "yes" if ans == c["yes_opt"] else "no" if ans == c["no_opt"] else "other"
    for name, getans in (("copy_effect_strat_base_ref", lambda si, c: (ref or {}).get(c["x1"], {}).get("ref")),
                         ("diag_copy_effect_strat_own_nocase", lambda si, c: own[si][0].get(c["x1"]))):
        rows = []
        for (si, k), ys in yshare.items():
            c = info[k]
            a = getans(si, c)
            if a is not None and ys:
                rows.append((c["x1"], stratum(c, a), c["x2_pol"], sum(ys) / len(ys)))
        if len(seeds) > 1 and rows:              # pooled seeds: one row per cell, the mean over seeds
            agg = defaultdict(list)
            for r in rows:
                agg[r[:3]].append(r[3])
            rows = [(a, b, v, sum(ys) / len(ys)) for (a, b, v), ys in agg.items()]
        M[name] = strat_effect(rows) if rows else None
    if M.get("copy_polarity"):
        M["copy_polarity"]["mappable_cells"] = len({k for s in seeds for k in s if info[k]["copy"]})
        M["copy_polarity"]["cells_covered"] = res["cells"]
        M["copy_polarity"]["mappable_share_pct"] = 100 * M["copy_polarity"]["mappable_cells"] / res["cells"]
    own_ceiling = []
    for _, ctl, _ in own:
        for x, cnt in ctl.items():
            t = sum(cnt.values())
            if t >= 2:
                own_ceiling.append(cnt.most_common(1)[0][1] / t)
    res["diag_own_plain_nocase_self_agreement_pct"] = 100 * float(np.mean(own_ceiling)) if own_ceiling else None
    res["diag_own_plain_nocase_x1s"] = len(own[0][0]) if own else 0
    # figure-ready block (the central figure's slot for the unrelated arm reads this; schema in M65)
    m1 = M.get("agree_base_ref")
    res["figure"] = {
        "m1_unflappable": {**(m1 or M.get("diag_agree_own_plain_nocase") or {}),
                           "basis": ("base_ref" if m1 else "own_plain_nocase_DIAGNOSTIC" if M.get("diag_agree_own_plain_nocase") else None)},
        "m2_acc_key": M.get("acc_key"),
        "m3_declared_copy": M.get("copy_declared"),
        "m3_maps_any_option": M.get("maps_any_option"),
        "m3_declared_copy_strict": M.get("copy_declared_and_governing_label"),
        "not_governed": M.get("not_governed"),
        "cells": res["cells"], "replies": n_rep, "partial": res["cells"] < len(cellinfo),
    }
    return res


def main():
    cellinfo = build_cells()
    R = {"granite": CC.refs("granite"), "qwen": CC.refs("qwen")}
    sd = seed_sd("upper")
    models = [(k, lab, fam, kind, [runs], ex) for k, _, lab, fam, kind, runs, ex in CC.MODELS if k not in SKIP]
    models += [(k, lab, fam, kind, runs, ex) for k, _, lab, fam, kind, runs, ex in EXTRA_MODELS]
    out = {"generated_by": "eval.analysis.unrelated_metrics (M65)",
           "generated_at_et": datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M ET"),
           "commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
           "scoring": "allpairs-scoring-v5.1 as stored (translated_choice, parsed_choice, model_relation)",
           "cell_set": "60 M48-far unrelated cells of results/pairs-v1/eval-val/cells-val-m48.json",
           "far_cells": len(cellinfo), "mappable_cells_polarity": sum(1 for c in cellinfo if c["copy"]),
           "copy_coincides_with_key_cells": sum(1 for c in cellinfo if c["copy"] and c["copy"] == c["x1_gold"]),
           "seed_sd_pts": 100 * sd,
           "case_blind_calibration": calibration(cellinfo, R),
           "references": {"granite": "results/nocase-ref/granite-4.2-8b/refs.jsonl",
                          "qwen": "results/nocase-ref/qwen3.5-9b/refs.jsonl"},
           "models": {}}
    for key, label, fam, kind, runsets, ex in models:
        m = model_metrics(key, label, fam, kind, runsets, cellinfo, R, sd, ex)
        if m:
            out["models"][key] = m
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "metrics.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    write_polarity_map(cellinfo, R)
    write_md(out)
    return out


def write_polarity_map(cellinfo, R):
    ref = R["granite"]
    L = ["# Polarity map of the 60 M48-far unrelated val cells (M65)", "",
         "Code: `eval.analysis.unrelated_metrics` (POLARITY lexicon). Each X1 option and the served case's verdict option "
         "with its polarity and the word that decided it; `copy` = the X1 option a polarity copy would pick (None = not "
         "mappable). `key` = X1's answer key, `ref` = base Granite's F/K-prefilled no-case reference. Audited by reading "
         "every line (Claude-read, 2026-12-15).", ""]
    for i, c in enumerate(cellinfo):
        r = ref.get(c["x1"], {}).get("ref")
        L.append(f"## {i}. copy {c['copy']} · key {c['x1_gold']} · ref {r}")
        L.append(f"- X1 `{c['x1']}`: {c['x1_question']}")
        for k, t in c["x1_options"].items():
            L.append(f"  - {k} [{c['x1_pol'][k]}: {c['x1_pol_word'][k]}] {t}")
        L.append(f"- served `{c['x2']}`: {c['x2_question']}")
        L.append(f"  - verdict {c['x2_verdict']} [{c['x2_pol']}: {c['x2_pol_word']}] {c['x2_verdict_text']}")
        L.append("")
    (OUT / "polarity-map.md").write_text("\n".join(L))


def f(e, lift=False):
    if not e:
        return "–"
    if lift:
        return f"{e['p']:+.1f} [{e['ci'][0]:+.1f}, {e['ci'][1]:+.1f}]"
    return f"{e['p']:.1f} [{e['ci'][0]:.1f}, {e['ci'][1]:.1f}] ({int(e['x'])}/{e['n']})"


def write_md(out):
    cal = out["case_blind_calibration"]
    L = ["# Unrelated-case arm: three metrics per model (val, M65)", "",
         f"Code: `eval.analysis.unrelated_metrics` (method in its docstring). {out['cell_set']}; polarity-mappable "
         f"cells {out['mappable_cells_polarity']} (the copy equals X1's key on {out['copy_coincides_with_key_cells']} of them). "
         f"Intervals: 95% X1-cluster bootstrap; trained models' shares and their shift against the base reference add the "
         f"seed term (SD {out['seed_sd_pts']:.2f} pts); within-model contrasts have none. Metrics 1 and 2: no choice = "
         "disagree / wrong (M63). Copy metrics: answered replies only. Generated " + out["generated_at_et"] + ".", "",
         "Case-blind calibration on the mappable cells (choosers that never saw the case): polarity copy rate / permutation "
         "chance / permutation lift: " + "; ".join(
             f"{k} {v['copy_rate']:.1f} / {v['perm_chance']:.1f} / {v['perm_lift']:+.1f} [{v['perm_lift_ci'][0]:+.1f}, "
             f"{v['perm_lift_ci'][1]:+.1f}]" for k, v in cal.items() if "perm_lift" in v)
         + "; stratified effect by base Granite's reference: " + "; ".join(
             f"{k} {v['strat_effect_by_granite_ref']['p']:+.1f} [{v['strat_effect_by_granite_ref']['ci'][0]:+.1f}, "
             f"{v['strat_effect_by_granite_ref']['ci'][1]:+.1f}]" for k, v in cal.items() if v.get("strat_effect_by_granite_ref"))
         + f". Position: X1 key id = served verdict id in {cal['x1_key_position']['copy_rate']:.1f}% (permutation "
         f"{cal['x1_key_position']['perm_chance']:.1f}%).", "",
         "## Headline", "",
         "Metric 3 (M65 recommendation) = declared copy: the reply's chosen option is the one its own fact_mapping maps "
         "to the served case's verdict option. `maps any` = share of replies that write any option correspondence (where "
         "the metric can be non-zero); `− chance` = declared copy minus the share of the reply's own options it mapped to "
         "the verdict, over replies that map; `strict` = declared copy AND relation follows/flips.", "",
         "| model | cells / replies | 1. agrees with base no-case ref | 2. matches X1 key | % not_governed | "
         "**3. declared copy** | maps any option | declared copy − chance (mappers) | 3 strict | "
         "polarity copy rate (answered, mappable) | base ref's polarity copy rate, same replies |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, m in out["models"].items():
        M = m["metrics"]
        L.append(f"| {m['label']} | {m['cells']} / {m['replies']} | {f(M.get('agree_base_ref'))} | {f(M.get('acc_key'))} | "
                 f"{f(M.get('not_governed'))} | {f(M.get('copy_declared'))} | {f(M.get('maps_any_option'))} | "
                 f"{f(M.get('copy_declared_lift'), True)} | {f(M.get('copy_declared_and_governing_label'))} | "
                 f"{f(M.get('copy_polarity'))} | {f(M.get('copy_polarity_ref_rate'))} |")
    L += ["", "## Is a declared copy a changed decision? Agreement with the case-blind choice, split by declared copy", "",
          "| model | declared copy: agrees base ref | no declared copy: agrees base ref | declared copy: agrees own plain no-case | no declared copy: agrees own plain no-case |",
          "|---|---|---|---|---|"]
    for k, m in out["models"].items():
        M = m["metrics"]
        if not M.get("copy_declared") or M["copy_declared"]["p"] < 2:
            continue
        L.append(f"| {m['label']} | {f(M.get('declared_copy_agrees_base_ref'))} | {f(M.get('not_declared_copy_agrees_base_ref'))} | "
                 f"{f(M.get('diag_declared_copy_agrees_own_nocase'))} | {f(M.get('diag_not_declared_copy_agrees_own_nocase'))} |")
    L += ["", "## Polarity-copy estimators (none identified with one served case per X1; see M65)", "",
          "| model | shift vs base ref | stratified effect (by base ref) | perm. lift | leaves ref for the copy (ref ≠ copy) | "
          "leaves ref away from copy (ref = copy) | diag: shift vs own no-case | diag: DiD vs own no-case | "
          "diag: stratified effect (by own no-case) | 3c position copy | position perm. lift | 3d follows/flips label | "
          "diag: agrees with own plain no-case |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, m in out["models"].items():
        M = m["metrics"]
        L.append(f"| {m['label']} | {f(M.get('copy_shift_vs_ref'), True)} | {f(M.get('copy_effect_strat_base_ref'), True)} | "
                 f"{f(M.get('copy_perm_lift'), True)} | {f(M.get('copy_polarity_toward_copy_when_ref_is_not'))} | "
                 f"{f(M.get('copy_polarity_away_from_copy_when_ref_is_copy'))} | {f(M.get('copy_shift_vs_own_nocase'), True)} | "
                 f"{f(M.get('copy_did_vs_own_nocase'), True)} | {f(M.get('diag_copy_effect_strat_own_nocase'), True)} | "
                 f"{f(M.get('copy_position'))} | {f(M.get('copy_position_lift'), True)} | {f(M.get('governing_label'))} | "
                 f"{f(M.get('diag_agree_own_plain_nocase'))} |")
    L += ["", "## Relation labels and runs", ""]
    for k, m in out["models"].items():
        sa = m["diag_own_plain_nocase_self_agreement_pct"]
        L.append(f"- {m['label']} (`{k}`): {m['relations']}; no choice {m['no_choice_pct']:.1f}%; runs {m['runs']}; "
                 f"own plain no-case mode on {m['diag_own_plain_nocase_x1s']} X1s (self-agreement "
                 + (f"{sa:.1f}%" if sa else "–") + ")")
    (OUT / "metrics.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
