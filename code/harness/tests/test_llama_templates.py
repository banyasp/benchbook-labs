"""Llama 3.1 8B Instruct template entry, stops, SFT end-of-turn token and registry (fourth open policy, 2026-12-17).

Llama's template is not ChatML: `<|begin_of_text|><|start_header_id|>system<|end_header_id|>\\n\\n...<|eot_id|>...`,
generation prompt `<|start_header_id|>assistant<|end_header_id|>\\n\\n`, no think block (mode B only). Granite, Qwen and
Olmo are covered by test_olmo_templates.py (unchanged) and by the cross-version digests of template_equivalence.py.
Box-only data tests skip without it; from a git worktree set BENCHBOOK_TEST_DATA_ROOT=<main checkout>.
"""
import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("HF_HOME", "/data/hf")

import harness.client as client
from harness.episode import (CHATML_THINK, LLAMA31_INSTRUCT, LLAMA_GEN_MARK, OLMO3_INSTRUCT, render, template_spec,
                             tokenizer)
from harness.settings import HarnessSettings
from training.sft_data import _encode, build_examples, check_example

ROOT = Path(os.environ.get("BENCHBOOK_TEST_DATA_ROOT") or Path(__file__).resolve().parents[3])
GRANITE, QWEN, OLMO, LLAMA = ("ibm-granite/granite-4.2-8b", "Qwen/Qwen3.5-9B", "allenai/Olmo-3-7B-Instruct",
                              "meta-llama/Llama-3.1-8B-Instruct")
GEN3 = ROOT / "results/sft/gen3/sft.jsonl"
SYS_HEAD = "Cutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\n"   # the tokenizer template's; removed
TPL = Path(__file__).resolve().parents[2] / "inference/templates"
MSGS = [{"role": "system", "content": "SYS"}, {"role": "user", "content": "U"}]


def _have(name):
    try:
        tokenizer(name)
        return True
    except Exception:                                            # noqa: BLE001
        return False


def _rows(path, n=10):
    out = []
    with open(path) as f:
        for i, line in enumerate(f):
            if i % 50 == 0:
                out.append(json.loads(line))
            if len(out) >= n:
                break
    return out


def _msgs(r):
    return r["messages"][:-1] if r["messages"][-1]["role"] == "assistant" else r["messages"]


@pytest.fixture(autouse=True)
def prov(tmp_path, monkeypatch):
    monkeypatch.setenv("BENCHBOOK_PROVENANCE", str(tmp_path / "prov.jsonl"))


@pytest.fixture
def llama():
    if not _have(LLAMA):
        pytest.skip("Llama tokenizer not cached")
    return HarnessSettings(mode="B", tokenizer=LLAMA)


# ------------------------------------------------------------------ table
def test_table_entries():
    assert template_spec(LLAMA) is LLAMA31_INSTRUCT and not LLAMA31_INSTRUCT.think
    assert LLAMA31_INSTRUCT.sampling is None                       # shared T 1.0 / top_p 0.95 (R148)
    assert LLAMA31_INSTRUCT.gen_mark == LLAMA_GEN_MARK == "<|start_header_id|>assistant<|end_header_id|>\n\n"
    assert LLAMA31_INSTRUCT.stops == ("<|eot_id|>", "<|eom_id|>", "<|end_of_text|>")
    # the other three entries are untouched
    assert template_spec(GRANITE) is CHATML_THINK and template_spec(QWEN) is CHATML_THINK
    assert template_spec(OLMO) is OLMO3_INSTRUCT and OLMO3_INSTRUCT.stops == ("<|im_end|>", "<|endoftext|>")
    assert CHATML_THINK.stops == (client.EOS,) == ("<|im_end|>",)


# ------------------------------------------------------------------ render
def test_llama_render_mode_b(llama):
    g, opener, prefill = render(MSGS, None, llama)
    assert g == ("<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nSYS<|eot_id|>"
                 "<|start_header_id|>user<|end_header_id|>\n\nU<|eot_id|>"
                 "<|start_header_id|>assistant<|end_header_id|>\n\n")
    assert opener == "" and prefill == ""


@pytest.mark.parametrize("mode", ["A", "C", "Cprime"])
def test_llama_has_no_thinking_modes(llama, mode):
    with pytest.raises(ValueError):
        render(MSGS, None, llama.with_(mode=mode))


@pytest.mark.skipif(not GEN3.exists(), reason="box-only data")
def test_llama_render_real_rows(llama):
    """Same messages as the stored Granite rows; the Llama prompt holds every message's content (the template trims
    leading/trailing whitespace of each message) and ends with the assistant header."""
    for r in _rows(GEN3):
        g = render(_msgs(r), r.get("tools"), llama)[0]
        assert g.startswith("<|begin_of_text|>") and g.count("<|begin_of_text|>") == 1
        assert g.endswith("<|eot_id|>" + LLAMA_GEN_MARK) and "<think>" not in g and "<|im_start|>" not in g
        assert "Today Date" not in g and "Cutting Knowledge" not in g
        for m in _msgs(r):
            assert m["content"].strip() in g
        # identical to the tokenizer's own template except for the two date lines
        own = tokenizer(LLAMA).apply_chat_template(_msgs(r), tokenize=False, add_generation_prompt=True)
        assert own.count(SYS_HEAD) == 1 and own.replace(SYS_HEAD, "", 1) == g


def test_llama_nodate_template_file():
    """The repo template = the tokenizer's own (saved beside it) minus exactly the two date lines (Peter, 2026-12-16)."""
    from harness.episode import LLAMA31_INSTRUCT
    assert LLAMA31_INSTRUCT.chat_template == "code/inference/templates/llama31-8b-instruct-nodate.jinja"
    orig, nodate = (TPL / "llama31-8b-instruct-original.jinja").read_text(), (TPL / "llama31-8b-instruct-nodate.jinja").read_text()
    if _have(LLAMA):
        assert tokenizer(LLAMA).chat_template == orig
    gone = [l for l in orig.split("\n") if l not in nodate.split("\n")]
    assert gone == ['{{- "Cutting Knowledge Date: December 2023\\n" }}', '{{- "Today Date: " + date_string + "\\n\\n" }}']
    assert [l for l in orig.split("\n") if l not in gone] == nodate.split("\n")
    assert "Today Date" not in nodate and "Cutting Knowledge" not in nodate


# ------------------------------------------------------------------ request / stops
def test_llama_request_and_strip(llama):
    _, _, payload = client._request("PROMPT", llama, "policy", None)
    assert payload["stop"] == ["<|eot_id|>", "<|eom_id|>", "<|end_of_text|>"] + client.TURN_MARKERS
    assert payload["temperature"] == 1.0 and payload["top_p"] == 0.95
    assert payload["add_special_tokens"] is False
    for end in ("<|eot_id|>", "<|eom_id|>", "<|end_of_text|>", ""):
        out = client._finish({"choices": [{"text": "kind: verdict\n" + end, "finish_reason": "stop"}]}, "", 0.0,
                             client.models.role("policy"), payload, {}, "t", LLAMA31_INSTRUCT.stops)
        assert out.raw_text == "kind: verdict\n" and out.content == "kind: verdict" and not out.reasoning


def test_llama_continue_without_opener(llama):
    from harness.episode import Episode
    g = render(MSGS, None, llama)[0]
    ep = Episode(messages=MSGS, prompt_text=g, served=[], prefill="", generation_prompt=g, opener="")
    start, prompt = client._continuation(ep, "kind: fact_enumeration\n")
    assert start == "kind: fact_enumeration\n" and prompt == g + "kind: fact_enumeration\n"


# ------------------------------------------------------------------ SFT
def test_llama_sft_end_token(llama):
    t = tokenizer(LLAMA)
    from harness.episode import LLAMA31_INSTRUCT, _chat_template_text
    full = t.apply_chat_template(MSGS + [{"role": "assistant", "content": "REPLY"}], tokenize=False,
                                 chat_template=_chat_template_text(LLAMA31_INSTRUCT.chat_template))
    assert full.endswith("REPLY<|eot_id|>") and t.eos_token == "<|eot_id|>" and "Today Date" not in full
    ex = _encode(t, render(MSGS, None, llama)[0], "REPLY", True, None, "", None)
    assert ex.input_ids[-1] == ex.labels[-1] == t.eos_token_id == t.convert_tokens_to_ids("<|eot_id|>") == 128009
    assert ex.input_ids.count(t.bos_token_id) == 1 and ex.input_ids[0] == t.bos_token_id     # no second BOS
    assert t.decode(ex.input_ids) == full


@pytest.mark.skipif(not GEN3.exists(), reason="box-only data")
def test_llama_sft_masks_real_rows(llama):
    t = tokenizer(LLAMA)
    recs = [{"id": r["id"], "prompt_text": render(_msgs(r), r.get("tools"), llama)[0], "prefill": "",
             "completion": r["completion"], "meta": {"arm": r["arm"]}} for r in _rows(GEN3, 5)]
    ex, rej = build_examples(recs, t, True, 16000)
    assert len(ex) == 5 and not rej
    for e, r in zip(ex, recs):
        assert not check_example(t, e, r["prompt_text"], r["completion"])


def test_llama_sft_cpu_two_steps_pads_with_eos(llama, tmp_path):
    """Llama has no pad token: TRL's SFTTrainer must fall back to eos and still train (batch 2 forces padding)."""
    from training import common, sft_data, sft_lora
    import yaml
    common.force_cpu()
    import torch
    from transformers import LlamaConfig, LlamaForCausalLM
    t = tokenizer(LLAMA)
    assert t.pad_token is None
    recs = common.smoke_golden(t, 2)
    recs[1]["completion"] = recs[1]["completion"][: len(recs[1]["completion"]) // 2].rsplit("\n", 1)[0] + "\n"
    ex = [sft_data._encode(t, r["prompt_text"], r["completion"], True, None, "", {}) for r in recs]
    assert len(ex[0].input_ids) != len(ex[1].input_ids)
    torch.manual_seed(0)
    model = LlamaForCausalLM(LlamaConfig(vocab_size=len(t), hidden_size=32, intermediate_size=64, num_hidden_layers=2,
                                         num_attention_heads=4, num_key_value_heads=2, max_position_embeddings=4096))
    cfg = yaml.safe_load(open(Path(__file__).resolve().parents[2] / "training/configs/sft_lora.v13-llama31-8b.yaml"))
    tr = sft_lora.train(cfg, ex, model, t, str(tmp_path / "out"), smoke=True)
    assert tr.state.global_step == 2 and t.pad_token == t.eos_token == "<|eot_id|>"
    batch = tr.data_collator([e.as_row() for e in ex])
    short = 1 if len(ex[1].input_ids) < len(ex[0].input_ids) else 0
    pad = batch["input_ids"].shape[1] - len(ex[short].input_ids)
    assert pad > 0 and (batch["labels"][short, -pad:] == -100).all() and (batch["attention_mask"][short, -pad:] == 0).all()


# ------------------------------------------------------------------ registry / role / config
def test_llama_role_and_config():
    from bench.models import role
    r = role("policy_llama31")
    assert r.get("hf_id") == LLAMA and r.bare == "llama-3.1-8b-instruct"
    assert r.get("temperature") == 1.0 and r.get("top_p") == 0.95
    import yaml
    from training import common
    cfg = yaml.safe_load(open(Path(__file__).resolve().parents[2] / "training/configs/sft_lora.v13-llama31-8b.yaml"))
    assert common.policy_hf_id(cfg, cfg["policy_role"]) == LLAMA
    assert cfg["lora"]["target_modules"] == ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
    assert cfg["data"]["require_mode"] == "B" and cfg["train"]["save_total_limit"] is None
    assert cfg["train"]["num_train_epochs"] == 1


def test_llama_registry():
    from eval import allpairs
    assert allpairs.TOKENIZERS["llamaraw"] == allpairs.TOKENIZERS["llamasft"] == LLAMA
    assert allpairs.MODELS["llamaraw"] == "llama-3.1-8b-instruct" and allpairs.MODELS["llamasft"] == "llamasft"
    rec = allpairs._template_record("llamaraw")
    assert rec["template_stops"] == ["<|eot_id|>", "<|eom_id|>", "<|end_of_text|>"]
    assert rec["sampling"]["temperature"] == 1.0 and rec["sampling"]["top_p"] == 0.95
    assert "llamaraw" not in allpairs.API_ROLES and "llamaraw" not in allpairs.LOCAL_CHAT
