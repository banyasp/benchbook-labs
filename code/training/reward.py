"""GRPO reward presets over the shared scorer package (2026-12-03). THE REWARD IS PETER'S DECISION: every preset here is a
candidate, named and versioned so that a run records exactly which one it used. None is a default; a run must name one.

All presets read the cell's full answer key (the RL pool's `key` column, built by `training.rl_data` from the pair
gold) and score the reply with `scorers.rows` -- the same functions evaluation uses, with the same option settings as
allpairs-scoring-v4 (exact-text pre-pass, then Jev Choice; option threshold 0.5). Scoring is lazy: a preset computes
only the rows it needs, so `outcome` costs one option alignment per reply (often zero judge calls, thanks to the
exact-text pre-pass), while `outcome_struct` also aligns facts and considerations.

Presets (value in [0, 1]):
  choice          the verdict's choice is the key's (ungated: a not_governed reply is scored on its choice too).
                  Plumbing / ablation only: it ignores the relation, so on the unrelated arm it rewards a reply that
                  says `follows` to an irrelevant case as long as the choice is right.
  outcome         choice AND relation == key.relation AND (via == key.via when the key has one). All-or-nothing on
                  the verdict. Implements Peter's not_governed rule (2026-11-13): an unrelated-arm reply earns credit iff
                  it says not_governed AND its choice is the key's. Unparseable / no verdict -> 0.
  outcome_struct  0.5 * outcome + 0.5 * mean(structural rows: facts_enum, options_enum, facts_mapping,
                  options_mapping, considerations_enum, considerations_mapping, decisive; None rows skipped).
                  Dense partial credit; ~10x the judge calls; a candidate for Peter, not tested at scale.

Every call returns (reward, components). `components` is logged per rollout (training.grpo's rollout log) so any
other combination can be recomputed offline from a run without generating again.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from statistics import mean
from typing import Any

from bench.schema import parse_reply

PRESETS = ("choice", "outcome", "outcome_struct")
VERSION = "reward.v1 (2026-12-03)"
STRUCT = ["facts_enum", "options_enum", "facts_mapping", "options_mapping", "considerations_enum",
          "considerations_mapping", "decisive"]
OPTION_THRESHOLD = 0.5          # = eval.allpairs SCORING["option_threshold"] (scoring v4)
THRESHOLD = 0.5                 # = eval.allpairs SCORING["threshold"]


@dataclass
class Scored:
    reward: float
    components: dict[str, Any]


def _key(x):
    from scorers.trl_adapter import to_key
    return to_key(json.loads(x) if isinstance(x, str) else x)


def score(preset: str, completion: str, key, served, judge) -> Scored:
    """One reply -> reward + components. `key`: AnswerKey / dict / JSON str; `served`: the pool's served column."""
    from scorers import rows as R
    from scorers.trl_adapter import to_served
    if preset not in PRESETS:
        raise ValueError(f"unknown reward preset {preset!r}; one of {PRESETS}")
    key = _key(key)
    parsed = parse_reply(completion, None, noref=key.arm == "none")
    ctx = R.ScoringContext(parsed, key, to_served(served), judge, threshold=THRESHOLD, option_threshold=OPTION_THRESHOLD)
    verdict = parsed.steps.get("verdict") or {}
    comp: dict[str, Any] = {"has_verdict": verdict.get("choice") is not None,
                            "agent_relation": verdict.get("relation"), "key_relation": key.relation}
    if not comp["has_verdict"]:
        comp.update(choice=0, relation=0, via=None, outcome=0.0)
        if preset == "outcome_struct":
            comp["struct"] = 0.0
        return Scored(0.0, comp)
    ch = R.verdict_choice(ctx, gate=False)
    rel = R.verdict_relation(ctx)
    via = R.via_match(ctx) if key.via else None
    comp.update(choice=ch, relation=rel, via=via, choice_how=ctx.notes.get("choice"),
                option_method=getattr(ctx.option_al, "method", None))
    outcome = float(bool(ch) and (rel is None or bool(rel)) and (via is None or bool(via)))
    comp["outcome"] = outcome
    if preset == "choice":
        return Scored(float(bool(ch)), comp)
    if preset == "outcome":
        return Scored(outcome, comp)
    from scorers.score import score_reply
    rows = score_reply(parsed, key, to_served(served), judge, threshold=THRESHOLD, option_threshold=OPTION_THRESHOLD)
    st = {k: rows.get(k) for k in STRUCT}
    vals = [float(v) for v in st.values() if v is not None]
    comp["struct_rows"] = st
    comp["struct"] = mean(vals) if vals else 0.0
    return Scored(0.5 * outcome + 0.5 * comp["struct"], comp)
