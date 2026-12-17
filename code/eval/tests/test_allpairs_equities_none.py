"""`eval.allpairs --equities none` (rung E0; Peter 2026-12-16 ~9 PM ET; research design H0, test declaration amendment 2d).

Both checks run the eval's own sample path, `eval.allpairs.run_one`, on real val cells (`.r69h` m48 and gen2dist),
with the generation call replaced by a capture that records the exact model input and then aborts the sample (so no
model, judge or GPU is used and nothing is scored):

1. default unchanged: with equities pilot2, the new module and the pre-change copy
   (`code/eval/versions/allpairs.v5.3-before-equities-none-20261216.py`) give byte-identical inputs (the raw-harness
   prompt text for local models; the chat messages, start instruction included, for API models), for every scaffold x
   model below, case and no-case;
2. E0 = E1 minus the block: with `none`, the input is the pilot2 input with exactly the one
   `<benchbook_equities>...</benchbook_equities>` block (and the newline that joined it) removed, nothing else.

Needs the store, the cell files and the local tokenizers (HF_HOME=/data/hf, offline); skipped where they are missing.
"""
from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
CD = ROOT / "data" / "datasets" / "pairs-v1" / "backflip-repair"
OLD = ROOT / "code" / "eval" / "versions" / "allpairs.v5.3-before-equities-none-20261216.py"
os.environ.setdefault("HF_HOME", "/data/hf")
os.environ.setdefault("HF_HUB_OFFLINE", "1")

pytestmark = pytest.mark.skipif(not (CD / "cells-val-m48.r69h.json").exists() or not OLD.exists(),
                                reason="needs the val cell files and the pre-change allpairs copy")

# (scaffold, mode) as the runs use them; guided/free need mode A for local models (not used in the paper's cube)
SCAFFOLDS = [("v4box", "B"), ("v4", "B"), ("v4min", "B"), ("v4bare", "B"), ("schema", "C"), ("v4chk", "B"),
             ("v4defer", "B")]
LOCAL = ["base", "qwenraw", "olmoraw", "llamaraw"]
API = ["luna", "nova2lite"]
BLOCK = re.compile(r"<benchbook_equities>\n.*?\n</benchbook_equities>", re.S)


class _Captured(Exception):
    pass


def _old_module():
    spec = importlib.util.spec_from_file_location("eval._allpairs_before_equities_none", OLD,
                                                  submodule_search_locations=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "eval"
    spec.loader.exec_module(mod)
    return mod


def _items():
    """Real val items: 3 X1s' no-case controls, and with-case cells of several arms (gen2dist ones serve a
    served_case override), built by the module's own pairs_schedule."""
    from eval import allpairs as AP
    m48 = json.loads((CD / "cells-val-m48.r69h.json").read_text())
    g2 = json.loads((CD / "cells-val-gen2dist.r69h.json").read_text())
    pick, seen = [], set()
    for arm in ("self", "random", "revised", "same_domain_flip", "transfer"):
        c = next(c for c in m48 if c["arm"] == arm and c["x1"] not in seen)
        seen.add(c["x1"]); pick.append(c)
    pick += [next(c for c in g2 if c["arm"] == "distinguished"), next(c for c in g2 if c["arm"] == "hardneg")]
    items = AP.pairs_schedule(pick, k=1)
    ctrl = [it for it in items if it["phase"] == "control"][:3]
    return ctrl + [it for it in items if it["phase"] != "control"]


def _capture(mod, store, tmp: Path, model: str, scaffold: str, mode: str, equities: str, items):
    """Run mod.run_one on each item; return {sample_id: the exact model input}."""
    from scorers.judge import StubJudge
    out = {}
    tmp.mkdir(parents=True, exist_ok=True)
    ctx = mod.Ctx(store, tmp, model, equities, StubJudge(), 0, 8000, 4)
    ctx.mode, ctx.scaffold, ctx.modes_version = mode, scaffold, None

    async def fake_arun(ep, settings):
        out[cur[0]] = ep.prompt_text
        raise _Captured

    def fake_api(ep, role, max_tokens, start=mod.API_START, local=False):
        msgs = [dict(m) for m in ep.messages]
        msgs[-1]["content"] = msgs[-1]["content"].rstrip() + start      # as api_generate builds them
        out[cur[0]] = json.dumps(msgs, ensure_ascii=False)
        raise _Captured

    ctx.arun = fake_arun
    orig_api = mod.api_generate
    mod.api_generate = fake_api
    cur = [None]
    try:
        for it in items:
            cur[0] = mod.sid_of(it, model)
            asyncio.run(mod.run_one(ctx, it, set()))
    finally:
        mod.api_generate = orig_api
    errs = [json.loads(line)["error"] for line in (tmp / "errors.jsonl").read_text().splitlines()] \
        if (tmp / "errors.jsonl").exists() else []
    assert all(e.startswith("_Captured") for e in errs), errs[:3]       # every abort is the capture, nothing else
    assert len(out) == len(items), (len(out), len(items))
    return out


def _minus_block(text: str) -> str:
    blocks = BLOCK.findall(text)
    assert len(blocks) == 1, f"expected one equities block, found {len(blocks)}"
    b = blocks[0]
    if text.count(b + "\n<benchbook_case>") == 1:                         # case served: block + "\n" before the case
        return text.replace(b + "\n", "", 1)
    assert text.count("\n" + b) == 1                                       # no case: "\n" + block after the trace
    return text.replace("\n" + b, "", 1)


def _minus_block_json(s: str) -> str:
    msgs = json.loads(s)
    hits = [i for i, m in enumerate(msgs) if BLOCK.search(m["content"])]
    assert len(hits) == 1
    msgs[hits[0]]["content"] = _minus_block(msgs[hits[0]]["content"])
    return json.dumps(msgs, ensure_ascii=False)


@pytest.fixture(scope="module")
def env():
    from eval import allpairs as NEW
    from pipeline.store import Store
    return NEW, _old_module(), Store(), _items()


@pytest.mark.parametrize("model", LOCAL + API)
@pytest.mark.parametrize("scaffold,mode", SCAFFOLDS)
def test_pilot2_unchanged_and_none_is_pilot2_minus_block(env, tmp_path, model, scaffold, mode):
    if mode == "C" and model in ("olmoraw", "llamaraw"):
        pytest.skip("Olmo and Llama define mode B only (harness.episode.TEMPLATES)")
    NEW, OLD_MOD, store, items = env
    old = _capture(OLD_MOD, store, tmp_path / "old", model, scaffold, mode, "pilot2", items)
    new = _capture(NEW, store, tmp_path / "new", model, scaffold, mode, "pilot2", items)
    none = _capture(NEW, store, tmp_path / "none", model, scaffold, mode, "none", items)
    assert new == old                                                     # (1) byte-identical default
    strip = _minus_block_json if model in API else _minus_block
    for sid in new:
        assert "<benchbook_equities>" not in none[sid] and "benchbook_equities" not in none[sid]
        assert none[sid] == strip(new[sid]), sid                          # (2) exactly the block removed
    cfg_none = NEW.equities_on("none"), NEW.equities_on("pilot2"), NEW.equities_on(None)
    assert cfg_none == (False, True, True)


def test_known_answer_a_flag_that_is_ignored_is_caught(env, tmp_path, monkeypatch):
    """Known-answer checks of the checks above. (a) If run_one ignored `none` (equities left on), the pair's id "none"
    is looked up as an equities set and every sample errors (no silent E1 prompt). (b) A prompt that kept the block
    (the pilot2 prompt standing in for a broken E0 render) fails check (2) on every item."""
    NEW, _, store, items = env
    p2 = _capture(NEW, store, tmp_path / "p2", "base", "v4box", "B", "pilot2", items)
    monkeypatch.setattr(NEW, "equities_on", lambda e: True)
    with pytest.raises(AssertionError):
        _capture(NEW, store, tmp_path / "ignored", "base", "v4box", "B", "none", items)
    errs = (tmp_path / "ignored" / "errors.jsonl").read_text()
    assert "none" in errs and "_Captured" not in errs
    assert all(p2[s] != _minus_block(p2[s]) for s in p2)
