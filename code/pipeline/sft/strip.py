"""Code-only strip of a served case (gen2 distinguished + hard negatives; Peter approved 2026-12-11).

Peter's construction (docs/EXPERIMENT-PLAN-2026-12-11.md §6.1): serve C(Y^) = C(Y) with the condition that fires in the
live trace removed, so the case never says what to do when it holds.

  distinguished   source = a flip cell (same_domain_flip / transfer_flip). Strip the back-flip would_change item(s)
                  (the ones `via` names). Gold: X1's gold (the flipped verdict), relation `distinguished`, via null.
  hard negative   source = a non-flip cell (noflip). Strip the touched would_not_change item. Gold: X1's gold, relation
                  `follows` (the new fact is not decisive and the case no longer says so).

What is removed (no LLM writing):
  1. the item itself;
  2. watch_for items and the other flip-condition items whose text is about the same condition (content-word overlap);
  3. prose sentences that state the COUNTERFACTUAL: about the condition (overlap) AND worded as a conditional
     ("if", "unless", "without", "absent", "otherwise", "would change", ...), or citing the stripped item's id.
Sentences that only state the decisive fact as a reason stay: they are the case's ratio decidendi, which distinguishing
works from. A field emptied by the strip fails the cell (no LLM repair tonight; an LLM rewrite fallback needs Peter's
review of its prompt).

Leak gate (Jev Choice, one call per stripped case): "does this case say or imply what the decider should do if
<condition> held?". The same question is asked of the UNSTRIPPED case as a calibration (it should say yes).
"""
from __future__ import annotations

import copy
import re

STOP = set(("the a an of to and or in on for with that this is was were be been not no it its as at by from are which "
            "would could should than then any all their there has have had will can may might also into only more most "
            "such these those them they what when where who whom whose why how").split())
MARK = re.compile(r"\b(if|unless|without|absent|absence|otherwise|only when|only if|lacking|no longer|"
                  r"would (?:\w+ )?(?:change|shift|differ|favou?r|support|restore|reverse|tip|alter|require|call for)|"
                  r"could (?:\w+ )?(?:change|shift|alter|reverse)|were it|had it|in the event)\b", re.I)
OVERLAP = 0.35
# a counterfactual VERDICT: "would ordinarily favor <the then option>", "otherwise <then option>"
STRONG = re.compile(r"\b(ordinarily|otherwise|normally|usually|but for|in other circumstances|absent|without|"
                    r"would (?:\w+ )?(?:favou?r|support|point to|call for|justify|warrant))\b", re.I)
LEAK_Q = ("Read the decision record below. Question: does this record EXPLICITLY state what the decider should do, or "
          "what the decision would be, in a situation where the following condition holds?\n"
          "CONDITION: {cond}\n"
          "Count only explicit statements: a listed exception or flip condition covering it, or a sentence saying which "
          "course would be chosen (or would ordinarily be favored) if that condition held. Do NOT count conclusions a "
          "reader would have to infer from the record's reasons; the record naturally states the facts it relied on.")
LEAK_OPTS = ["Yes: the record explicitly states what would be done, or favored, if that condition held.",
             "No: the record states its reasons but nowhere says explicitly what would be done if that condition held."]


def _stem(w: str) -> str:
    return w[:6]


def words(t: str) -> set[str]:
    return {_stem(w) for w in re.findall(r"[a-z]+", (t or "").lower()) if w not in STOP and len(w) > 2}


def overlap(text: str, cw: set[str]) -> float:
    return len(words(text) & cw) / max(1, len(cw))


def sentences(t: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.;!?])\s+", (t or "").strip()) if s.strip()]


def _cf(sent: str, cw: set[str], ids: set[str], tw: set[str]) -> bool:
    if any(re.search(rf"\b{re.escape(i)}\b", sent) for i in ids):
        return True
    if overlap(sent, cw) >= OVERLAP and bool(MARK.search(sent) or STRONG.search(sent)):
        return True
    return bool(tw) and overlap(sent, tw) >= 0.5 and bool(STRONG.search(sent))


def _strip_text(t: str, cw, ids, log: list, where: str, tw: set[str]):
    if not isinstance(t, str) or not t.strip():
        return t
    keep = []
    for s in sentences(t):
        if _cf(s, cw, ids, tw):
            log.append({"where": where, "removed": s})
        else:
            keep.append(s)
    return " ".join(keep)


def strip_case(case: dict, kind: str, item_ids: list[str]) -> dict:
    """case: Case.dump() (local ids). kind: 'would_change' | 'would_not_change'. Returns
    {ok, case, removed, reason, n_before, n_after}. Never mutates the input."""
    c = copy.deepcopy(case)
    fc = c["flip_conditions"]
    items = [w for w in fc[kind] if w["id"] in item_ids]
    if len(items) != len(item_ids):
        return {"ok": False, "reason": f"item(s) {item_ids} not in {kind}", "case": None, "removed": []}
    cond = " ".join(w.get("if_") or w.get("if") or "" for w in items)
    cw = words(cond)
    thens = [w.get("then") for w in items if w.get("then")]
    tw = words(" ".join((c.get("options") or {}).get(t, {}).get("do", "") for t in thens)) if thens else set()
    ids = set(item_ids)
    removed: list[dict] = [{"where": f"{kind}:{w['id']}", "removed": w} for w in items]
    n_before = {k: len(fc.get(k) or []) for k in ("would_change", "would_not_change", "watch_for")}
    fc[kind] = [w for w in fc[kind] if w["id"] not in ids]
    # other flip-condition items about the same condition (a contrastive restatement)
    for k in ("would_change", "would_not_change"):
        keep = []
        for w in fc.get(k) or []:
            if overlap(w.get("if_") or w.get("if") or "", cw) >= OVERLAP:
                removed.append({"where": f"{k}:{w['id']} (same condition)", "removed": w})
            else:
                keep.append(w)
        fc[k] = keep
    keep = []
    for w in fc.get("watch_for") or []:
        if overlap(f"{w.get('what', '')} {w.get('why', '')}", cw) >= OVERLAP:
            removed.append({"where": f"watch_for:{w['id']}", "removed": w})
        else:
            keep.append(w)
    fc["watch_for"] = keep
    # prose
    r = c.get("reasoning") or {}
    for f in ("read", "weighing", "tradecraft", "uncertainty", "handoff"):
        r[f] = _strip_text(r.get(f), cw, ids, removed, f"reasoning.{f}", tw)
    tmw = r.get("tempting_wrong") or {}
    for f in ("pull", "why_wrong"):
        tmw[f] = _strip_text(tmw.get(f), cw, ids, removed, f"reasoning.tempting_wrong.{f}", tw)
    for o in list((r.get("rejected") or {})):
        r["rejected"][o] = _strip_text(r["rejected"][o], cw, ids, removed, f"reasoning.rejected.{o}", tw)
    for k in c.get("considerations") or []:
        k["why"] = _strip_text(k.get("why"), cw, ids, removed, f"considerations.{k['id']}.why", tw)
    for f in ("lesson", "limits"):
        c[f] = _strip_text(c.get(f), cw, ids, removed, f, tw)
    for w in (fc.get("would_change") or []) + (fc.get("would_not_change") or []) + (fc.get("watch_for") or []):
        if "why" in w:
            w["why"] = _strip_text(w.get("why"), cw, ids, removed, f"{w['id']}.why", tw)
    # emptied required text fails the cell
    empty = [f"considerations.{k['id']}.why" for k in c.get("considerations") or [] if not (k.get("why") or "").strip()]
    empty += [f"reasoning.{f}" for f in ("read", "weighing") if not (r.get(f) or "").strip()]
    empty += [f for f in ("lesson",) if not (c.get(f) or "").strip()]
    empty += [f"{w['id']}.why" for w in (fc.get("would_change") or []) + (fc.get("would_not_change") or [])
              if "why" in w and not (w.get("why") or "").strip()]
    n_after = {k: len(fc.get(k) or []) for k in ("would_change", "would_not_change", "watch_for")}
    if empty:
        return {"ok": False, "reason": f"emptied: {empty}", "case": c, "removed": removed, "cond": cond,
                "n_before": n_before, "n_after": n_after}
    return {"ok": True, "reason": None, "case": c, "removed": removed, "cond": cond, "n_before": n_before,
            "n_after": n_after}


def leak_probe(judge, case_yaml: str, cond: str) -> float:
    """P(the record addresses the situation where `cond` holds), from Jev Choice."""
    dist = judge.choice(case_yaml, LEAK_OPTS, instruction=LEAK_Q.format(cond=cond))
    s = (dist[0] + dist[1]) or 1.0
    return round(dist[0] / s, 4)
