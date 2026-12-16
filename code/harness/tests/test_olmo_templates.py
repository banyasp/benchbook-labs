"""Per-template rendering, stop strings and SFT end-of-turn token (Olmo 3 7B Instruct onboarding, 2026-12-16).

Granite and Qwen must be unchanged: their prompts are pinned to the stored, already-trained rows (results/sft/gen3 for
Granite: the retemplate byte-equality check; results/sft/gen3-qwen35 golden for Qwen). Those files are box-only data
(not in git); the tests skip without them. From a git worktree, set BENCHBOOK_TEST_DATA_ROOT=<main checkout>. Tokenizers load from /data/hf (HF_HOME).
"""
import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("HF_HOME", "/data/hf")

import harness.client as client
from harness.episode import CHATML_THINK, GEN_MARK, OLMO3_INSTRUCT, render, template_spec, tokenizer
from harness.settings import HarnessSettings
from training.sft_data import _encode

ROOT = Path(os.environ.get("BENCHBOOK_TEST_DATA_ROOT") or Path(__file__).resolve().parents[3])   # data root (box)
GRANITE, QWEN, OLMO = "ibm-granite/granite-4.2-8b", "Qwen/Qwen3.5-9B", "allenai/Olmo-3-7B-Instruct"
GEN3, GEN3Q = ROOT / "results/sft/gen3/sft.jsonl", ROOT / "results/sft/gen3-qwen35/golden.jsonl"
N = int(os.environ.get("TEMPLATE_TEST_ROWS", "40"))


def _have(name):
    try:
        tokenizer(name)
        return True
    except Exception:                                            # noqa: BLE001
        return False


def _rows(path, n=N):
    out = []
    with open(path) as f:
        for i, line in enumerate(f):
            if i % 50 == 0:                                      # spread over the file
                out.append(json.loads(line))
            if len(out) >= n:
                break
    return out


def _msgs(r):
    return r["messages"][:-1] if r["messages"][-1]["role"] == "assistant" else r["messages"]


MSGS = [{"role": "system", "content": "SYS"}, {"role": "user", "content": "U"}]


@pytest.fixture(autouse=True)
def prov(tmp_path, monkeypatch):
    """client._finish logs every call; keep test calls out of results/provenance.jsonl."""
    monkeypatch.setenv("BENCHBOOK_PROVENANCE", str(tmp_path / "prov.jsonl"))


# ------------------------------------------------------------------ table
def test_table_defaults():
    assert template_spec(GRANITE) is CHATML_THINK and template_spec(QWEN) is CHATML_THINK
    assert CHATML_THINK.stops == (client.EOS,) and CHATML_THINK.sampling is None and CHATML_THINK.gen_mark == GEN_MARK
    assert template_spec(OLMO) is OLMO3_INSTRUCT and not OLMO3_INSTRUCT.think
    assert OLMO3_INSTRUCT.sampling is None          # shared sampling for every open model (Peter, R148, 2026-12-16)


# ------------------------------------------------------------------ Granite / Qwen pinned to stored rows
@pytest.mark.skipif(not GEN3.exists(), reason="box-only data")
def test_granite_render_equals_stored_prompt():
    """training.retemplate's byte-equality check, on a sample of gen3 rows."""
    st = HarnessSettings(mode="B")
    for r in _rows(GEN3):
        assert render(_msgs(r), r.get("tools"), st)[0] == r["prompt"], r["id"]


@pytest.mark.skipif(not (GEN3.exists() and GEN3Q.exists()), reason="box-only data")
def test_qwen_render_equals_stored_golden():
    q = {}
    with open(GEN3Q) as f:
        for line in f:
            r = json.loads(line)
            q[r["id"]] = r["prompt_text"]
    st = HarnessSettings(mode="B", tokenizer=QWEN)
    n = 0
    for r in _rows(GEN3):
        if r["id"] in q and r["arm"] not in ("random", "lookalike"):
            assert render(_msgs(r), r.get("tools"), st)[0] == q[r["id"]], r["id"]
            n += 1
    assert n >= 10


@pytest.mark.parametrize("tok", [GRANITE, QWEN])
def test_granite_qwen_request_unchanged(monkeypatch, tok):
    st = HarnessSettings(mode="B", tokenizer=tok)
    _, url, payload = client._request("PROMPT", st, "policy", None)
    assert payload["stop"] == ["<|im_end|>"] + client.TURN_MARKERS
    assert payload["temperature"] == 1.0 and payload["top_p"] == 0.95       # role `policy` (config/models.yaml)
    out = client._finish({"choices": [{"text": "abc<|im_end|>", "finish_reason": "stop"}]}, "<think></think>", 0.0,
                         client.models.role("policy"), payload, {}, "t", template_spec(tok).stops)
    assert out.generated == "abc" and out.raw_text == "<think></think>abc"


@pytest.mark.parametrize("tok", [GRANITE, QWEN])
def test_sft_end_token_is_template_closer(tok):
    """The SFT encoder appends eos_token_id; for each template that is the token closing the final assistant turn."""
    if not _have(tok):
        pytest.skip("tokenizer not cached")
    t = tokenizer(tok)
    full = t.apply_chat_template(MSGS + [{"role": "assistant", "content": "REPLY"}], tokenize=False, enable_thinking=False)
    closer = full.split("REPLY", 1)[1].rstrip("\n")
    assert t.convert_tokens_to_ids(closer) == t.eos_token_id
    ex = _encode(t, "P", "REPLY", True, None, "", None)
    assert ex.input_ids[-1] == t.eos_token_id and ex.labels[-1] == t.eos_token_id


# ------------------------------------------------------------------ Olmo
@pytest.fixture
def olmo():
    if not _have(OLMO):
        pytest.skip("Olmo tokenizer not cached")
    return HarnessSettings(mode="B", tokenizer=OLMO)


def test_olmo_render_mode_b(olmo):
    g, opener, prefill = render(MSGS, None, olmo)
    assert g == "<|im_start|>system\nSYS<|im_end|>\n<|im_start|>user\nU<|im_end|>\n<|im_start|>assistant\n"
    assert opener == "" and prefill == ""


@pytest.mark.parametrize("mode", ["A", "C", "Cprime"])
def test_olmo_has_no_thinking_modes(olmo, mode):
    with pytest.raises(ValueError):
        render(MSGS, None, olmo.with_(mode=mode))


@pytest.mark.skipif(not GEN3.exists(), reason="box-only data")
def test_olmo_render_real_rows(olmo):
    """Same messages as the stored Granite rows; the Olmo prompt holds every message's content verbatim."""
    for r in _rows(GEN3, 10):
        g = render(_msgs(r), r.get("tools"), olmo)[0]
        assert g.endswith("<|im_end|>\n<|im_start|>assistant\n") and "<think>" not in g[-200:]
        for m in _msgs(r):
            assert m["content"] in g


def test_olmo_request_and_strip(olmo):
    _, _, payload = client._request("PROMPT", olmo, "policy", None)
    assert payload["stop"] == ["<|im_end|>", "<|endoftext|>"] + client.TURN_MARKERS
    assert payload["temperature"] == 1.0 and payload["top_p"] == 0.95     # role `policy`, as Granite and Qwen (R148)
    assert client._request("P", olmo.with_(temperature=0.0), "policy", None)[2]["temperature"] == 0.0
    for end in ("<|im_end|>", "<|endoftext|>", ""):
        out = client._finish({"choices": [{"text": "kind: verdict\n" + end, "finish_reason": "stop"}]}, "", 0.0,
                             client.models.role("policy"), payload, {}, "t", OLMO3_INSTRUCT.stops)
        assert out.raw_text == "kind: verdict\n"


def test_olmo_continue_without_opener(olmo):
    from harness.episode import Episode
    ep = Episode(messages=MSGS, prompt_text="G", served=[], prefill="", generation_prompt="G", opener="")
    start, prompt = client._continuation(ep, "kind: fact_enumeration\n")
    assert start == "kind: fact_enumeration\n" and prompt == "Gkind: fact_enumeration\n"


def test_olmo_sft_end_token(olmo):
    t = tokenizer(OLMO)
    full = t.apply_chat_template(MSGS + [{"role": "assistant", "content": "REPLY"}], tokenize=False)
    assert full.endswith("REPLY<|endoftext|>") and t.eos_token == "<|endoftext|>"
    ex = _encode(t, render(MSGS, None, olmo)[0], "REPLY", True, None, "", None)
    assert ex.input_ids[-1] == t.eos_token_id == t.convert_tokens_to_ids("<|endoftext|>")
    assert t.decode(ex.input_ids) == full


def test_olmo_role_is_instruct():
    from bench.models import role
    r = role("policy_olmo3i")
    assert r.get("hf_id") == OLMO and r.bare == "olmo-3-7b-instruct"
    assert r.get("temperature") == 1.0 and r.get("top_p") == 0.95


def test_olmo_registry():
    from eval import allpairs
    assert allpairs.TOKENIZERS["olmoraw"] == allpairs.TOKENIZERS["olmosft"] == OLMO
    assert allpairs.MODELS["olmoraw"] == "olmo-3-7b-instruct" and allpairs.MODELS["olmosft"] == "olmosft"
    rec = allpairs._template_record("olmoraw")
    assert rec["sampling"]["temperature"] == 1.0 and rec["sampling"]["top_p"] == 0.95
