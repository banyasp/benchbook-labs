"""Asterisk convention for loosened scoring rules (Peter, 2026-12-15 ~12:45 AM ET: "put an asterisk annotation wherever
you put those results so that the provenance/data lineage never loses track of the fact that we had to loosen the
rules a bit").

allpairs-scoring-v5.1 adds ONE loosened rule: the course fallback for a reply whose fact_enumeration parsed but lists no
options (sample field `loosened` = ["course_fallback_omitted_options"] when that fallback was accepted;
`correct_without_loosened` = the v5 score, 0). Every table or figure that counts such a reply marks the number with a
trailing "*" and footnotes how many replies in that cell used the omitted-list fallback, and also gives the number
without them (the v5 rule: those replies are off-menu, so wrong). Never merge silently.

    from eval.analysis.loosened import is_loosened, strict_view, frac_star
"""
from __future__ import annotations

OMITTED = "course_fallback_omitted_options"
STAR = "*"
FOOTNOTE = ("\\* includes replies scored by the LOOSENED omitted-option-list course fallback (allpairs-scoring-v5.1, "
            "Peter 2026-12-15): the reply's fact_enumeration lists no options, so its choice id was matched through "
            "the verdict's course text (one Jev Choice call, p >= 0.9). Bracket: [L loosened, of which C correct; "
            "without them k'/n]. Without them = the v5 rule (those replies off-menu, counted wrong).")


def is_loosened(r: dict) -> bool:
    return OMITTED in (r.get("loosened") or [])


def strict_view(r: dict) -> dict:
    """The row as the v5 (non-loosened) rule scores it: a loosened reply is off-menu, so wrong."""
    if not is_loosened(r):
        return r
    return {**r, "correct": r.get("correct_without_loosened", 0.0), "translated_choice": None, "off_menu": True,
            "offmenu_cause": "options_missing", "loosened": []}


def counts(rows, ok=lambda r: r.get("correct") == 1.0) -> dict:
    """n, k (as scored, v5.1), L (loosened replies), Lk (loosened and correct), k_strict (without loosened)."""
    n = len(rows)
    k = sum(1 for r in rows if ok(r))
    lo = [r for r in rows if is_loosened(r)]
    lk = sum(1 for r in lo if ok(r))
    return {"n": n, "k": k, "L": len(lo), "Lk": lk, "k_strict": k - lk}


def frac_star(rows, ok=lambda r: r.get("correct") == 1.0, pct: bool = True) -> str:
    """'k/n (p%)' with a trailing '*' and a bracket [L loosened, C correct; without them k'/n (p'%)] when any reply in
    rows used the loosened rule; plain otherwise."""
    c = counts(rows, ok)
    return fmt(c, pct)


def fmt(c: dict, pct: bool = True) -> str:
    n, k = c["n"], c["k"]
    if not n:
        return "-"
    s = f"{k}/{n}" + (f" ({100 * k / n:.1f}%)" if pct else "")
    if c.get("L"):
        ks = c["k_strict"]
        s += (f"{STAR} [{c['L']} loosened, {c['Lk']} correct; without them {ks}/{n}"
              + (f" ({100 * ks / n:.1f}%)" if pct else "") + "]")
    return s
