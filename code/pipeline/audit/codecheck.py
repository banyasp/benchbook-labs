"""Deterministic checks over ALL train/val items (no LLM, free). Each check implements a checklist pattern that the
curator (or the seed) flagged as mechanical. Register a new check in CHECKS and set the pattern's `code_check`.

    PYTHONPATH=code .venv/bin/python -m pipeline.audit codecheck --run <run-id>

Writes results/audit/<run>/codecheck/{findings.jsonl, summary.json, codecheck.md}. Read-only on data.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Callable

from . import items as I
from .common import M33_DIR, append_jsonl, read_jsonl, scenario, write_json

STOP = set("""a an the and or of to in on for by with at from as is are was were be been being that this these those
it its their his her he she they them we you your our not no nor but if then than so such into onto over under about
after before during between within without whether which who whom whose what when where why how should would could
may might must can do does did done do any all each other some more most less least own same only also very per
regarding concerning""".split())
SAME_DOMAIN_ARMS = {"self", "noflip", "same_domain_flip", "revised"}   # neighbor rewrites its options (by design)
FLIP_ARMS = {"same_domain_flip", "transfer_flip"}
LIVE_ID = re.compile(r"\bLIVE-[FCO]\d+\b")
REF_ID = re.compile(r"\bREF1-(?:F|C|O|flip|noflip|watch)\d+\b")


def words(s: str) -> set[str]:
    out = set()
    for w in re.findall(r"[a-z][a-z0-9'\-]+|\$?\d[\d,.]*", (s or "").lower().replace("‑", "-")):
        w = w.strip("'-.,")
        if len(w) < 3 or w in STOP:
            continue
        out.add(w[:-1] if w.endswith("s") and len(w) > 4 else w)
    return out


def ntext(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").lower().replace("‑", "-")).strip(" .")


def opt_texts(case: dict) -> dict[str, str]:
    return {k: ntext(o.get("do")) for k, o in (case.get("options") or {}).items()}


@dataclass
class Check:
    id: str
    pattern: str
    kinds: tuple
    fn: Callable
    describe: str
    precision: str


def _f(check, it, severity, evidence, **detail):
    return {"check": check, "item": it["id"], "kind": it["kind"], "arm": it["arm"], "domain": it["domain"],
            "split": it["split"], "cell": it.get("cell"), "severity": severity, "evidence": evidence[:300],
            "detail": detail}


# ------------------------------------------------------------------ P01 / O37
QFIX = I.CELLS_FULL.parent / "question-fix-v1.jsonl"     # O37 labels from pipeline.ops.question_fix (Luna, 2026-12-07)
_QF = None


def _qfix() -> dict:
    global _QF
    if _QF is None:
        _QF = {r["x2"]: r for r in read_jsonl(QFIX)} if QFIX.exists() else {}
    return _QF


def o37_lexical_terms(q: str, case2: dict) -> list[str]:
    """Content words of the question found nowhere in X2's situation or facts (frame words excluded). Evaluated
    against Luna's question_fix labels on 627 train/val flips: recall 0.87, precision 0.14 (a triage hint only)."""
    allx2 = words(" ".join(f["fact"] for f in case2.get("facts") or []) + " " + str(case2.get("situation")))
    frame = words(" ".join(str(case2.get(k) or "") for k in ("decider", "agent", "setting")))
    return sorted(words(q) - allx2 - frame)


def o37_question_stale(it):
    """P01 / O37. Flip arms only. Tier `verbatim`: the served question equals X1's question (exact, structural).
    Tier `contradiction`: verbatim AND GPT-6 Luna's question_fix detect pass (data/datasets/pairs-v1/
    question-fix-v1.jsonl) labelled that question inconsistent with the case's facts. Tier `fixed_in_store`: the store
    question was rewritten on 2026-12-07 but this item (an SFT row) still carries the old one, or (served cases) the
    store now differs from the label's old question. For sft_rows the question is read from the trained prompt."""
    if it["arm"] not in FLIP_ARMS:
        return []
    c1 = scenario(it["x1"])["case"]
    if it["kind"] == "sft_rows":
        import yaml
        c2 = (yaml.safe_load(I.split_prompt(I.sft_row(it)["prompt_text"])["case"]) or {}).get("case") or {}
    else:
        c2 = scenario(it["x2"])["case"]
    q1, q2 = ntext(c1.get("question")), ntext(c2.get("question"))
    lab = _qfix().get(it["x2"])
    hint = o37_lexical_terms(c2.get("question") or "", c2)
    if q1 != q2:
        if lab and not lab["consistent"] and it["kind"] == "served_cases":
            return [_f("o37_question_stale", it, "low", f"question (fixed 2026-12-07): {c2.get('question')}",
                       tier="fixed_in_store", old=lab["old"])]
        return []
    if lab and not lab["consistent"] and ntext(lab["old"]) == q2:
        return [_f("o37_question_stale", it, "high", f"question: {c2.get('question')}", tier="contradiction",
                   conflict=lab.get("conflict"), lexical_terms=hint)]
    return [_f("o37_question_stale", it, "low", f"question: {c2.get('question')}", tier="verbatim",
               lexical_terms=hint, labelled=bool(lab))]


# ------------------------------------------------------------------ P05 options
def option_set_mismatch(it):
    """Same-domain arms keep X1's option set (possibly permuted). Flags X2 option texts not in X1's and vice versa."""
    if it["arm"] not in SAME_DOMAIN_ARMS or it["x1"] == it["x2"]:
        return []
    o1, o2 = opt_texts(scenario(it["x1"])["case"]), opt_texts(scenario(it["x2"])["case"])
    a, b = set(o1.values()), set(o2.values())
    if a == b:
        return []
    only1, only2 = sorted(a - b), sorted(b - a)
    sev = "high" if len(o1) != len(o2) else "medium"
    return [_f("option_set_mismatch", it, sev, f"X1 only: {only1[:1]} | X2 only: {only2[:1]}", n_x1=len(o1),
               n_x2=len(o2), x1_only=only1, x2_only=only2)]


# ------------------------------------------------------------------ P04 gold structure of served pairs
def flip_gold_structure(it):
    """same_domain_flip: X2's verdict text == X1's would_change[phi].then text; X2 has a would_change whose then is
    X1's gold (the back-flip the live agent must cite). noflip / neighbor / revised-free arms: X2 choice text == X1's."""
    if it["arm"] not in SAME_DOMAIN_ARMS or it["x1"] == it["x2"] or it["arm"] == "revised":
        return []
    c1, c2 = scenario(it["x1"])["case"], scenario(it["x2"])["case"]
    o1, o2 = opt_texts(c1), opt_texts(c2)
    ch1, ch2 = (c1.get("verdict") or {}).get("choice"), (c2.get("verdict") or {}).get("choice")
    out = []
    if it["arm"] == "same_domain_flip":
        wc = {w["id"]: w for w in (c1.get("flip_conditions") or {}).get("would_change") or []}
        phi = wc.get(it.get("phi"))
        if phi is None:
            out.append(_f("flip_gold_structure", it, "high", f"phi {it.get('phi')} not in X1 would_change",
                          problem="phi_missing"))
        elif o1.get(phi.get("then")) != o2.get(ch2):
            out.append(_f("flip_gold_structure", it, "high",
                          f"X1 {it['phi']} THEN '{o1.get(phi.get('then'))}' vs X2 choice '{o2.get(ch2)}'",
                          problem="x2_choice_not_phi_then"))
        back = [w for w in (c2.get("flip_conditions") or {}).get("would_change") or []
                if o2.get(w.get("then")) == o1.get(ch1)]
        if not back:
            out.append(_f("flip_gold_structure", it, "high",
                          f"no X2 would_change leads back to X1 gold '{o1.get(ch1)}'", problem="no_backflip"))
    elif o1.get(ch1) != o2.get(ch2):
        out.append(_f("flip_gold_structure", it, "high", f"X1 choice '{o1.get(ch1)}' vs X2 choice '{o2.get(ch2)}'",
                      problem="verdict_changed_on_nonflip_arm"))
    return out


# ------------------------------------------------------------------ P08 / R92
def _decisive_bad(case):
    v = case.get("verdict") or {}
    ks = {k["id"]: k for k in case.get("considerations") or []}
    return [d for d in v.get("decisive") or [] if d in ks and v.get("choice") not in (ks[d].get("favors") or [])]


def decisive_favors_other(it):
    out = []
    for role in ("x1", "x2"):
        if role == "x2" and it["x1"] == it["x2"]:
            continue
        bad = _decisive_bad(scenario(it[role])["case"])
        if bad:
            out.append(_f("decisive_favors_other", it, "high", f"{role} decisive {bad} do not favor the verdict",
                          record=role, scenario=it[role], ids=bad))
    return out


# ------------------------------------------------------------------ P06 / M33 lookup
_M33 = None


def _m33():
    """x2 scenario id -> {solver: [correct, ...]} for the M33 flip sets (S2 blind, S3 conditioned)."""
    global _M33
    if _M33 is None:
        cells = {c["cell"]: c for c in json.loads(I.CELLS_FULL.read_text())}
        out = defaultdict(lambda: defaultdict(list))
        for p in sorted(M33_DIR.glob("solves-*.jsonl")):
            if "-p0-" in p.name:
                continue
            solver = p.stem[len("solves-"):]
            for r in read_jsonl(p):
                st, _, cell = r["item"].partition("|")
                if st in ("S2", "S3") and cell in cells and r.get("choice") is not None:
                    out[cells[cell]["x2"]][f"{solver}:{st}"].append(bool(r.get("correct")))
        _M33 = out
    return _M33


def m33_contested_lookup(it):
    """Flags items whose served X2 (a flip) was solved against its construction gold in M33: by conditioned Luna
    (S3), or by at least half of all M33 solver runs. Coverage: only the ~300 flips M33 sampled."""
    if it["arm"] not in FLIP_ARMS:
        return []
    rec = _m33().get(it["x2"])
    if not rec:
        return []
    allv = [c for v in rec.values() for c in v]
    luna_s3 = rec.get("luna:S3")
    wrong = len(allv) - sum(allv)
    if (luna_s3 and not all(luna_s3)) or (allv and wrong / len(allv) >= 0.5):
        return [_f("m33_contested_lookup", it, "medium", f"M33 solvers against construction gold: {wrong}/{len(allv)}"
                   + (f"; conditioned Luna wrong" if luna_s3 and not all(luna_s3) else ""),
                   votes={k: v for k, v in rec.items()})]
    return []


# ------------------------------------------------------------------ P07 option length cue
def option_length_cue(it):
    """The answer key's option is uniquely the longest of X1's options (a per-item cue; read the aggregate rate
    against chance in the summary)."""
    c1 = scenario(it["x1"])["case"]
    L = {k: len(o.get("do") or "") for k, o in (c1.get("options") or {}).items()}
    key = it.get("key")
    if key not in L or len(L) < 2:
        return []
    m = max(L.values())
    if L[key] == m and list(L.values()).count(m) == 1:
        others = [v for k, v in L.items() if k != key]
        ratio = round(L[key] / (sum(others) / len(others)), 2)
        if ratio >= 1.5:
            return [_f("option_length_cue", it, "low", f"gold {key} is {ratio}x the mean distractor length",
                       ratio=ratio, n_options=len(L))]
    return []


# ------------------------------------------------------------------ SFT target checks
def _target(it):
    return I.parse_completion(I.sft_row(it)["completion"])


def live_ids_in_case_approach(it):
    r = (_target(it).get("reasoning") or {})
    ca = str(r.get("case_approach") or "")
    ids = sorted(set(LIVE_ID.findall(ca)))
    return [_f("live_ids_in_case_approach", it, "low", f"case_approach cites {ids}: {ca[:160]}", ids=ids)] if ids else []


EXPECTED_REL = {"self": "follows", "neighbor": "follows", "noflip": "follows", "transfer": "follows",
                "same_domain_flip": "flips", "transfer_flip": "flips", "random": "not_governed", "revised": "follows"}


def relation_structure(it):
    """Target verdict: relation fits the arm; choice is 'LIVE-' + the answer key; flips: via ids exist in the served
    case's would_change and the choice maps (fact_mapping.options) to the via item's THEN; follows: the choice maps
    to the case's own choice; not_governed: via is null."""
    t = _target(it)
    v, fm = t.get("verdict") or {}, t.get("fact_mapping") or {}
    case = I.split_prompt(I.sft_row(it)["prompt_text"])["case"]
    try:
        import yaml
        cd = (yaml.safe_load(case) or {}).get("case") or {}
    except Exception:  # noqa: BLE001
        cd = {}
    out = []
    rel, exp = v.get("relation"), EXPECTED_REL.get(it["arm"])
    if not v:
        return [_f("relation_structure", it, "high", "target has no parseable verdict", problem="no_verdict",
                   errors=t.get("_errors"))]
    if rel != exp:
        out.append(_f("relation_structure", it, "high", f"relation {rel} on arm {it['arm']} (expected {exp})",
                      problem="relation_vs_arm"))
    if v.get("choice") != f"LIVE-{it.get('key')}":
        out.append(_f("relation_structure", it, "high", f"choice {v.get('choice')} vs key LIVE-{it.get('key')}",
                      problem="choice_vs_key"))
    omap = fm.get("options") or {}
    mapped = omap.get(v.get("choice"))
    wc = {w["id"]: w for w in (cd.get("flip_conditions") or {}).get("would_change") or []}
    via = v.get("via") or []
    via = [via] if isinstance(via, str) else via
    if rel == "flips":
        if not via:
            out.append(_f("relation_structure", it, "high", "flips with empty via", problem="flips_no_via"))
        for x in via:
            if x not in wc:
                out.append(_f("relation_structure", it, "high", f"via {x} is not a would_change id of the case",
                              problem="via_dangling"))
            elif wc[x].get("then") != mapped:
                out.append(_f("relation_structure", it, "high",
                              f"choice {v.get('choice')} maps to {mapped}, via {x} THEN {wc[x].get('then')}",
                              problem="choice_not_via_then"))
    elif rel == "follows":
        cc = (cd.get("verdict") or {}).get("choice")
        if mapped != cc:
            out.append(_f("relation_structure", it, "high", f"follows, but choice maps to {mapped} and the case chose {cc}",
                          problem="follows_choice_differs"))
    if rel in ("follows", "not_governed") and via:
        out.append(_f("relation_structure", it, "medium", f"{rel} with via {via}", problem="via_on_nonflip"))
    return out


def dangling_ids(it):
    """Target references REF1 ids the served case does not define, or LIVE ids it never enumerates."""
    row = I.sft_row(it)
    case = I.split_prompt(row["prompt_text"])["case"]
    defined_ref = set(REF_ID.findall(case))
    comp = row["completion"]
    t = _target(it)
    fe, ce = t.get("fact_enumeration") or {}, t.get("consideration_enumeration") or {}
    live_def = {f.get("id") for f in fe.get("facts") or [] if isinstance(f, dict)}
    live_def |= set((fe.get("options") or {}).keys())
    live_def |= {k.get("id") for k in ce.get("considerations") or [] if isinstance(k, dict)}
    bad_ref = sorted(set(REF_ID.findall(comp)) - defined_ref)
    bad_live = sorted(set(LIVE_ID.findall(comp)) - live_def) if live_def else []
    if bad_ref or bad_live:
        return [_f("dangling_ids", it, "medium", f"undefined ids: {bad_ref + bad_live}", ref=bad_ref, live=bad_live)]
    return []


def target_decisive_favors_other(it):
    """P08 on the SFT target: a verdict.decisive LIVE-C id whose consideration does not favor the chosen option."""
    t = _target(it)
    v = t.get("verdict") or {}
    ks = {k.get("id"): k for k in (t.get("consideration_enumeration") or {}).get("considerations") or []
          if isinstance(k, dict)}
    dec = v.get("decisive") or []
    dec = [dec] if isinstance(dec, str) else dec
    bad = [d for d in dec if d in ks and v.get("choice") not in (ks[d].get("favors") or [])]
    if bad:
        return [_f("target_decisive_favors_other", it, "high",
                   f"target decisive {bad} do not favor {v.get('choice')}: " +
                   "; ".join(f"{d} favors {ks[d].get('favors')}" for d in bad), ids=bad)]
    return []


CHECKS = [
    Check("o37_question_stale", "P01", ("served_cases", "sft_rows"), o37_question_stale,
          "flip arm; served question == X1 question (tier verbatim, exact); contradiction = verbatim + Luna's "
          "question_fix label", "verbatim exact; contradiction = Luna's precision (verified rewrites 114/120)"),
    Check("option_set_mismatch", "P05", ("served_cases",), option_set_mismatch,
          "same-domain arm; X1 and X2 option text sets differ (normalized)", "exact on text; wording-only drift "
          "is flagged too (medium)"),
    Check("flip_gold_structure", "P04", ("served_cases",), flip_gold_structure,
          "served pair gold vs construction: phi THEN, back-flip, unchanged verdict on non-flip same-domain arms",
          "exact on option text; misses meaning-preserving rewordings (would be false positives)"),
    Check("decisive_favors_other", "P08", ("served_cases",), decisive_favors_other,
          "a verdict.decisive consideration does not favor the verdict's choice (X1 or X2)", "exact"),
    Check("m33_contested_lookup", "P06", ("served_cases", "sft_rows"), m33_contested_lookup,
          "the flip X2 was solved against its construction gold in M33", "lookup; covers only M33's sample"),
    Check("option_length_cue", "P07", ("served_cases", "sft_rows"), option_length_cue,
          "the key option is uniquely longest and >= 1.5x the mean distractor", "per-item cue; read aggregates"),
    Check("target_decisive_favors_other", "P08", ("sft_rows",), target_decisive_favors_other,
          "the target's verdict.decisive lists a LIVE consideration that does not favor its choice", "exact"),
    Check("live_ids_in_case_approach", "P03", ("sft_rows",), live_ids_in_case_approach,
          "LIVE-[FCO]n in the target's reasoning.case_approach", "exact"),
    Check("relation_structure", "P04", ("sft_rows",), relation_structure,
          "target relation/choice/via vs arm, key, the served case's flip conditions and the options map", "exact"),
    Check("dangling_ids", "P11", ("sft_rows",), dangling_ids,
          "target cites REF1 ids the case lacks or LIVE ids it never enumerates", "exact (regex)"),
]


def o37_rule_eval() -> dict:
    """How good is a code-only O37 rule? Reference: Luna's question_fix labels (pre-fix question `old`) on the
    train/val same_domain_flip X2s. Rules: verbatim (all flagged); lexical (o37_lexical_terms non-empty);
    removed-term (a content word the flip removed from an edited fact appears in the question, frame words excluded)."""
    lab = _qfix()
    pairs = {}
    for it in I.list_items("served_cases"):
        if it["arm"] == "same_domain_flip" and it["x2"] in lab:
            pairs[it["x2"]] = it["x1"]
    res = {}
    for name in ("verbatim", "lexical", "removed_term"):
        tp = fp = fn = 0
        for x2, x1 in pairs.items():
            c1, c2 = scenario(x1)["case"], dict(scenario(x2)["case"])
            q = lab[x2]["old"]
            y = not lab[x2]["consistent"]
            if name == "verbatim":
                flag = True
            elif name == "lexical":
                flag = bool(o37_lexical_terms(q, c2))
            else:
                f1 = {f["id"]: f["fact"] for f in c1.get("facts") or []}
                f2 = {f["id"]: f["fact"] for f in c2.get("facts") or []}
                rem = set()
                for k in f1:
                    if k in f2 and ntext(f1[k]) != ntext(f2[k]):
                        rem |= words(f1[k]) - words(f2[k])
                frame = words(" ".join(str(c2.get(k) or "") for k in ("decider", "agent", "setting")))
                flag = bool((words(q) & rem) - frame)
            tp += flag and y
            fp += flag and not y
            fn += (not flag) and y
        res[name] = {"flagged": tp + fp, "precision": round(tp / max(1, tp + fp), 3),
                     "recall": round(tp / max(1, tp + fn), 3)}
    return {"n_x2": len(pairs), "inconsistent_by_luna": sum(not lab[x]["consistent"] for x in pairs), "rules": res}


def run_all(rd, kinds=("served_cases", "sft_rows")) -> dict:
    out_dir = rd / "codecheck"
    out_dir.mkdir(parents=True, exist_ok=True)
    fpath = out_dir / "findings.jsonl"
    if fpath.exists():                      # a re-run replaces the previous result, kept under versions/
        v = out_dir / "versions"
        v.mkdir(exist_ok=True)
        n = len(list(v.glob("findings.*.jsonl"))) + 1
        fpath.rename(v / f"findings.v{n}.jsonl")
    summary = {"checks": {}, "items": {}}
    for kind in kinds:
        its = I.list_items(kind)
        summary["items"][kind] = {"n": len(its), "by_arm": Counter(i["arm"] for i in its),
                                  "by_split": Counter(i["split"] for i in its)}
        for ch in CHECKS:
            if kind not in ch.kinds:
                continue
            res = []
            for it in its:
                try:
                    res += ch.fn(it)
                except Exception as e:  # noqa: BLE001 - a broken item is itself a finding
                    res.append(_f(ch.id, it, "medium", f"check raised {type(e).__name__}: {e}"[:200], problem="error"))
            for r in res:
                r["pattern"] = ch.pattern
            append_jsonl(fpath, res)
            key = f"{kind}:{ch.id}"
            eligible = [i for i in its]
            s = {"pattern": ch.pattern, "flagged_items": len({r["item"] for r in res}), "findings": len(res),
                 "of_items": len(eligible), "by_severity": Counter(r["severity"] for r in res),
                 "by_arm": Counter(r["arm"] for r in res), "describe": ch.describe, "precision": ch.precision}
            tiers = Counter((r["detail"].get("tier") or r["detail"].get("problem")) for r in res
                            if r["detail"].get("tier") or r["detail"].get("problem"))
            if tiers:
                s["by_tier_or_problem"] = tiers
            scen = {r["detail"].get("scenario") for r in res if r["detail"].get("scenario")}
            if scen:
                s["distinct_scenarios"] = len(scen)
            summary["checks"][key] = s
    # aggregate cue: unique-longest gold rate vs chance, per arm (items de-duplicated by X1)
    summary["option_length"] = _length_aggregate()
    summary["o37_rule_eval"] = o37_rule_eval() if _qfix() else None
    write_json(out_dir / "summary.json", summary)
    (out_dir / "codecheck.md").write_text(summary_md(summary))
    return summary


def _length_aggregate():
    seen = {}
    for it in I.list_items("served_cases"):
        if it["x1"] in seen:
            continue
        c = scenario(it["x1"])["case"]
        L = {k: len(o.get("do") or "") for k, o in (c.get("options") or {}).items()}
        g = (c.get("verdict") or {}).get("choice")
        if g not in L or len(L) < 2:
            continue
        m = max(L.values())
        uniq = list(L.values()).count(m) == 1
        seen[it["x1"]] = (uniq and L[g] == m, 1 / len(L) if uniq else 0.0, (c["options"][g].get("move") or "?"),
                          [o.get("move") for o in c["options"].values()])
    n = len(seen)
    moves_gold = Counter(v[2] for v in seen.values())
    moves_all = Counter(m for v in seen.values() for m in v[3])
    return {"x1_scenarios": n, "gold_unique_longest": sum(v[0] for v in seen.values()),
            "chance_expected": round(sum(v[1] for v in seen.values()), 1),
            "gold_move": dict(moves_gold), "all_option_moves": dict(moves_all)}


def summary_md(s: dict) -> str:
    L = ["# Deterministic checks (no LLM)", "", "| kind:check | pattern | flagged items / items | findings | severity |"
         " tiers / problems | by arm |", "|---|---|---|---|---|---|---|"]
    for k, v in s["checks"].items():
        ds = f" ({v['distinct_scenarios']} scenarios)" if v.get("distinct_scenarios") else ""
        L.append(f"| {k} | {v['pattern']} | {v['flagged_items']} / {v['of_items']}{ds} | {v['findings']} | "
                 f"{dict(v['by_severity'])} | {dict(v.get('by_tier_or_problem') or {})} | {dict(v['by_arm'])} |")
    ol = s["option_length"]
    L += ["", f"Option-length cue (X1 scenarios in train/val cells, n={ol['x1_scenarios']}): gold is uniquely the "
          f"longest option in {ol['gold_unique_longest']} (chance {ol['chance_expected']}).",
          f"Gold option move: {ol['gold_move']}; all options' moves: {ol['all_option_moves']}."]
    ev = s.get("o37_rule_eval")
    if ev:
        L += ["", f"O37 code-only rules vs Luna's question_fix labels ({ev['n_x2']} train/val flip X2s, "
              f"{ev['inconsistent_by_luna']} inconsistent): " + "; ".join(
                  f"{k}: flags {v['flagged']}, precision {v['precision']}, recall {v['recall']}"
                  for k, v in ev["rules"].items())]
    return "\n".join(L) + "\n"
