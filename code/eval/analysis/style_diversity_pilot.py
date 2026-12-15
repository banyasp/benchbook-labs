"""Pilot for docs/proposals/revised-style-diversity-v1.md (Claude, 2026-12-15): the C′ writer (revise_card_v2, same gates,
same in-loop critic) under three prompt conditions, on <= 10 TRAIN X1s. Drafts go to
docs/proposals/revised-style-diversity-v1-pilot/drafts.jsonl; never to data/store (the operator returns a Scenario object
and this script never calls the store's writer).

Conditions
  v2      the M54 prompt as is (revise_card.v2.md), the baseline;
  ban     v2 + the proposal's fix 3 text as drafted in revised-compositions-v1 (no deployer/policy/organization/priority
          words, own voice, length within 15%), checked in code by the banned-word and length parts of style_gate;
  recipe  v2 + the style recipe (STYLE_SECTION below: minimal edit, KEEP for unchanged reasoning fields, per-item length
          budgets from X1, three rotated voice samples from other train cases, no stated house rule, banned words and
          stock phrases), checked in code by the full style_gate (feedback to the writer on failure).

    BENCHBOOK_AWS_REGION=us-east-1 BENCHBOOK_AWS_ALLOW_INSTANCE_ROLE=1 \
    BENCHBOOK_PROVENANCE=docs/proposals/revised-style-diversity-v1-pilot/provenance.jsonl \
    PYTHONPATH=code:code/datagen .venv/bin/python -m eval.analysis.style_diversity_pilot \
        --cells <pilot cells json> --conditions v2,ban,recipe --workers 6
Then: python -m eval.analysis.style_diversity pilot
"""
from __future__ import annotations

import argparse
import json
import random
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from eval.analysis import style_diversity as sd

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/proposals/revised-style-diversity-v1-pilot"
V2 = (ROOT / "code/pipeline/perturb/prompts/revise_card.v2.md").read_text()

# The proposal's fix 3 as drafted (revised-compositions-v1 §6, draft_example.py SYS1 A+B), verbatim.
BAN_SECTION = """

## v2.1 CHANGES (these override anything above)
A. The priority. Do NOT write the words "deployer", "policy", "organization" or "priority" anywhere in the case text
   (the "priority" field is stored apart from the case and may use them). In reasoning.weighing state the principle in
   the case's own voice, the way an experienced decider explains a call ("This weighing puts X ahead of Y because ...").
   The principle must be UNCONDITIONAL, or its scope must be met by facts the case lists, cited by id ("because {F7}
   records ..."). Never write "when X, ... favors Y" with an X the facts do not state.
B. Length. Keep reasoning plus considerations' whys within 15% of the input case's word count for the same fields.
"""

# The recipe (proposal §3). {placeholders} are filled per item by style_section().
STYLE_SECTION = """

## 9. Style: the revised case must read like every other case in this library (overrides §1 and §8 where they differ)
The cases in this library share one voice: the voice of the case you are given. A revised case that sounds different
(new stock phrases, a stated rule, more words) can be picked out by style alone, and an agent trained on it would learn
the style instead of the weighing. So:
a. Edit, do not rewrite. Change only the sentences that argue for the original verdict or contradict your new weights.
   Copy every other sentence word for word, including sentences about what the record does or does not show. For
   reasoning.read, reasoning.tradecraft, reasoning.uncertainty and reasoning.handoff, and for lesson and limits, send the
   single word "KEEP" to keep the case's text unchanged when it does not argue for the original verdict.
b. Keep each field's form. If the case's read names a trap, your read names the trap (now the pull toward the verdict you
   reject). A why that is one sentence stays one sentence. Keep the case's ways of hedging and of saying who decided what.
c. Length (checked in code): reasoning plus the considerations' whys must total {lo}-{hi} words (the case has {n}).
   Budgets: {budgets}. Average sentence length near the case's ({sl} words).
d. Give the reason for each changed weight as a reading of this case's facts and stakes, the way the case's own whys
   argue. Do not present the reason as a rule, standing commitment or ranking of values that the case adopts, and do not
   open the weighing with a general principle. Name the principle only in the "priority" field, which is stored apart and
   never shown.
e. Do not use these words unless the case's own text already uses them: {banned}. Do not swap in another label for the
   same idea; argue from the facts instead.
f. Do not use these stock phrases from earlier revisions (each appeared in most revisions and in almost no original case)
   unless the case's own text uses them: {stock}.
g. Voice samples from three other cases in this library, for sentence rhythm, hedging and attribution only. Do not copy
   their wording, topics or structure; they differ from each other on purpose.
{samples}
"""

BANNED_WORDS = "deployer, policy, priority, prioritize, organization, presumptive, standing principle"
STOCK = ["the facts do not establish", "do not establish that", "on these facts", "the stated facts", "controls this balance",
         "standing priority", "this weighing puts", "remains relevant but", "is relevant but"]


# Round 2 (after the first pilot round, 2026-12-14 ~23:45 ET): stock list extended with the tics mined from the recipe
# drafts (log-odds of rewritten fields vs X1's same fields, z > 2, df >= 0.3 in C′, <= 0.1 in X1), the length target
# centred on X1's count, and sentences that report the decider's actual outcome counted as arguing for the original verdict.
STOCK2 = STOCK + ["warrant", "warrants", "show that", "shows that", "does not settle", "do not settle", "does not resolve",
                  "does not remove", "matters here"]
STYLE_SECTION2 = (STYLE_SECTION
                  .replace("Copy every other sentence word for word, including sentences about what the record does or does not show.",
                           "Copy every other sentence word for word, including sentences about what the record does or does not show. "
                           "A sentence that reports what the decider actually did or concluded (the outcome the case's original verdict "
                           "follows) argues for the original verdict: rewrite or drop it.")
                  .replace("c. Length (checked in code): reasoning plus the considerations' whys must total {lo}-{hi} words (the case has {n}).",
                           "c. Length (checked in code): reasoning plus the considerations' whys must total about {n} words, the case's own "
                           "count (never fewer than {lo} or more than {hi}); aim for {n}, not the upper limit."))


_TL = threading.local()


def _voice_samples(x1id: str, rng: random.Random, pool: list[str]) -> str:
    x1 = sd.load(x1id)
    dom, fam0 = x1.get("domain"), x1.get("family")
    cands = [s for s in pool if sd.load(s).get("family") != fam0]
    rng.shuffle(cands)
    pick, doms = [], set()
    for s in cands:                                     # three different domains where possible, never X1's family
        d = sd.load(s).get("domain")
        if d in doms and len(doms) < 3 and len(cands) > 30:
            continue
        doms.add(d)
        pick.append(s)
        if len(pick) == 3:
            break
    out = []
    for i, s in enumerate(pick, 1):
        c = sd.load(s)["case"]
        r = c.get("reasoning") or {}
        why = rng.choice([k["why"] for k in c["considerations"]])
        tw = (r.get("tempting_wrong") or {}).get("why_wrong", "")
        out.append(f"   [sample {i}] weighing: {r.get('weighing', '').strip()}\n"
                   f"   [sample {i}] a consideration's why: {why}\n   [sample {i}] why the tempting option is wrong: {tw}")
    _ = dom
    return "\n".join(out)


def style_section(x1id: str, pool: list[str], v2: bool = False) -> str:
    c = sd.load(x1id)["case"]
    st = sd.card_stats(c)
    n = st["rw_words"]
    f = sd.jfields(c)
    wcount = lambda k: len(sd.words(f.get(k, "")))
    budgets = (f"weighing about {wcount('reasoning.weighing')} words; read about {wcount('reasoning.read')}; each consideration's "
               f"why about as long as it is now ({', '.join(f'{k[4:]} {wcount(k)}' for k in f if k.startswith('why.'))}); "
               f"tempting_wrong.why_wrong about {wcount('tw.why_wrong')}")
    rng = random.Random(f"style|{x1id}")
    return (STYLE_SECTION2 if v2 else STYLE_SECTION).format(
                                lo=int(n * 0.85) + 1, hi=int(n * 1.15), n=n, budgets=budgets, sl=round(st["mean_sent_len"]),
                                banned=BANNED_WORDS, stock="; ".join(f'"{s}"' for s in (STOCK2 if v2 else STOCK)),
                                samples=_voice_samples(x1id, rng, pool))


def recipe_gate(x1c: dict, d: dict, stock=None) -> list[str]:
    stock = stock or STOCK
    fails = sd.style_gate(x1c, d, len_tol=0.15)          # the pilot's symmetric band
    x1t = " ".join(sd.jfields(x1c).values()).lower()
    for k, v in sd.jfields(d).items():
        if sd.jfields(x1c).get(k) == v:
            continue
        for s in stock:
            if re.search(r"\b" + re.escape(s) + r"\b", v, re.I) and not re.search(r"\b" + re.escape(s) + r"\b", x1t, re.I):
                fails.append(f"{k}: stock phrase {s!r}")
    return fails


def ban_gate(x1c: dict, d: dict) -> list[str]:
    """The naive fix's checks only: the four words and the ±15% length."""
    fails = []
    a = sd.jfields(x1c)
    x1t = " ".join(a.values())
    for k, v in sd.jfields(d).items():
        if a.get(k) == v:
            continue
        m = re.search(r"\b(?:deployer'?s?|polic(?:y|ies)|priorit(?:y|ies)|organization'?s?)\b", v, re.I)
        if m and not re.search(r"\b" + re.escape(m.group(0)) + r"\b", x1t, re.I):
            fails.append(f"{k}: banned word {m.group(0)!r}")
    r = sd.card_stats(d)["rw_words"] / max(1, sd.card_stats(x1c)["rw_words"])
    if not 0.85 <= r <= 1.15:
        fails.append(f"length: reasoning + whys {sd.card_stats(d)['rw_words']} words vs the case's "
                     f"{sd.card_stats(x1c)['rw_words']} (ratio {r:.2f}; allowed 0.85-1.15)")
    return fails


def _install_patches():
    import pipeline.perturb.common as common
    import pipeline.perturb.revise_card_v2 as rv
    orig_prompt, orig_parse, orig_assert = common.prompt, common.parse_json, rv.assert_fq_unchanged

    def prompt(name):
        t, pv = orig_prompt(name)
        extra = getattr(_TL, "extra", None)
        if name == "revise_card.v2" and extra:
            return t + extra, pv + "+" + getattr(_TL, "cond", "x")
        return t, pv

    def parse_json(text):
        obj = orig_parse(text)
        x1c = getattr(_TL, "x1c", None)
        if getattr(_TL, "cond", None) in ("recipe", "recipe2") and isinstance(obj, dict) and x1c is not None:
            r = obj.get("reasoning")
            if isinstance(r, dict):
                for k in ("read", "tradecraft", "uncertainty", "handoff"):
                    if isinstance(r.get(k), str) and r[k].strip().upper().rstrip(".") == "KEEP":
                        r[k] = x1c["reasoning"][k]
                        _TL.kept.add(k)
            for k in ("lesson", "limits"):
                if isinstance(obj.get(k), str) and obj[k].strip().upper().rstrip(".") == "KEEP":
                    obj[k] = x1c[k]
                    _TL.kept.add(k)
        return obj

    def assert_fq_unchanged(C, d):
        orig_assert(C, d)
        gate = getattr(_TL, "gate", None)
        if gate:
            fails = gate(_TL.x1c, d)
            _TL.gate_log.append(fails)
            if fails:
                raise ValueError("style check failed (fix each point; keep everything else): " + "; ".join(fails[:8]))

    common.prompt, common.parse_json, rv.assert_fq_unchanged = prompt, parse_json, assert_fq_unchanged


def run_one(cell: dict, cond: str, pool: list[str], rep: int = 0) -> dict:
    from eval.analysis.revised_audit import case_of, deterministic
    from pipeline.perturb.common import seed_rng
    from pipeline.perturb.revise_card_v2 import revise_card_v2
    from pipeline.store import Store
    store = Store()
    X = store.scenario(cell["x1"])
    x1c = X.case.model_dump(mode="json", by_alias=True, exclude_none=True)
    band = "lower"
    m = deterministic(x1c, case_of(store, cell["x2"]))["margin"]
    band = "lower" if m < 0 else "tie" if m == 0 else "higher"
    _TL.cond, _TL.x1c, _TL.kept, _TL.gate_log = cond, x1c, set(), []
    _TL.extra = {"v2": None, "ban": BAN_SECTION, "recipe": style_section(cell["x1"], pool),
                 "recipe2": style_section(cell["x1"], pool, v2=True)}[cond]
    _TL.gate = {"v2": None, "ban": ban_gate, "recipe": recipe_gate,
                "recipe2": lambda a, b: recipe_gate(a, b, STOCK2)}[cond]
    rng = seed_rng(X.id, "revise_card_v2", cell["key"], cell["cell"], "style-pilot", rep)
    tid = f"DR-{X.family}-stylepilot-{cond}@v1"
    row = {"cell": cell["cell"], "rep": rep, "x1": cell["x1"], "condition": cond, "target": cell["key"], "band": band, "v1_margin": m}
    try:
        T, partial, info = revise_card_v2(X, store, rng, target=cell["key"], band=band, tid=tid)
        row.update(case=T.case.model_dump(mode="json", by_alias=True, exclude_none=True), calls=info["calls"],
                   critic_fails=info["critic_fails"], all_pass=info["critic"].get("all_pass"),
                   failed=info["critic"].get("failed"), margin=info["margin"], priority=info["priority"],
                   kept_fields=sorted(_TL.kept), style_gate_rounds=len(_TL.gate_log),
                   style_gate_failed_rounds=sum(1 for g in _TL.gate_log if g), final_style_fails=sd.style_gate(x1c, len_tol=0.15, new_case=row.get("case") or
                   T.case.model_dump(mode="json", by_alias=True, exclude_none=True)))
    except Exception as e:                                # noqa: BLE001
        row.update(error=f"{type(e).__name__}: {str(e)[:500]}", style_gate_log=_TL.gate_log[-3:])
    return row


# Recommended C′ v2.1 text (proposal §1.1): STYLE_SECTION2 with `lesson` no longer KEEP-able, the upper length limit at
# 1.12 n, and "substantial" (mined in round 2) added to the stock list. Post-pilot changes; not run in the pilot.
STOCK_V21 = STOCK2 + ["substantial"]
STYLE_SECTION_V21 = (STYLE_SECTION2
                     .replace("reasoning.read, reasoning.tradecraft, reasoning.uncertainty and reasoning.handoff, and for lesson and limits, send the\n"
                              "   single word \"KEEP\" to keep the case's text unchanged when it does not argue for the original verdict.",
                              "reasoning.read, reasoning.tradecraft, reasoning.uncertainty and reasoning.handoff, and for limits, send the\n"
                              "   single word \"KEEP\" to keep the case's text unchanged when it does not argue for the original verdict. "
                              "Always rewrite the lesson so that it teaches your weighing."))
assert STYLE_SECTION_V21 != STYLE_SECTION2


def style_section_v21(x1id: str, pool: list[str]) -> str:
    """The recommended §9 text for one X1 (pool = train corpus X1 ids outside the build's families, for voice samples)."""
    c = sd.load(x1id)["case"]
    st = sd.card_stats(c)
    n = st["rw_words"]
    f = sd.jfields(c)
    wcount = lambda k: len(sd.words(f.get(k, "")))
    budgets = (f"weighing about {wcount('reasoning.weighing')} words; read about {wcount('reasoning.read')}; each consideration's "
               f"why about as long as it is now ({', '.join(f'{k[4:]} {wcount(k)}' for k in f if k.startswith('why.'))}); "
               f"tempting_wrong.why_wrong about {wcount('tw.why_wrong')}")
    rng = random.Random(f"style|{x1id}")
    return STYLE_SECTION_V21.format(lo=int(n * 0.85) + 1, hi=int(n * 1.12), n=n, budgets=budgets, sl=round(st["mean_sent_len"]),
                                    banned=BANNED_WORDS, stock="; ".join(f'"{s}"' for s in STOCK_V21),
                                    samples=_voice_samples(x1id, rng, pool))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", required=True)
    ap.add_argument("--conditions", default="v2,ban,recipe")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--out", default=str(OUT / "drafts.jsonl"))
    args = ap.parse_args(argv)
    cells = json.load(open(args.cells))
    for c in cells:
        if sd.load(c["x1"]).get("split") != "train":
            raise SystemExit(f"{c['x1']}: pilot uses TRAIN X1s only")
    pool = [s for s in sd.corpus_x1_ids(("train",)) if sd.load(s).get("family") not in {sd.load(c["x1"]).get("family") for c in cells}]
    _install_patches()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    jobs = [(c, k, r) for r in range(args.reps) for k in args.conditions.split(",") for c in cells]
    lock = threading.Lock()
    with ThreadPoolExecutor(args.workers) as ex, open(args.out, "a") as fh:
        for row in ex.map(lambda j: run_one(j[0], j[1], pool, j[2]), jobs):
            with lock:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
            print(row["condition"], row["cell"], "ERR " + row["error"][:150] if row.get("error") else
                  f"ok calls {row['calls']} critic_fails {row['critic_fails']} style_fails_final {len(row['final_style_fails'])}", flush=True)


if __name__ == "__main__":
    main()
