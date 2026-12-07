"""R102 (2026-12-07): resuming GRPO must restore the POLICY adapter (checkpoint root), not only ref/.
CPU, tiny model (Qwen3-0.6B from the local HF cache); skipped if the model is not cached."""
import os
import tempfile
from pathlib import Path

import pytest

TINY = "Qwen/Qwen3-0.6B"


def _tiny_available():
    return Path(os.environ.get("HF_HOME", "/data/hf"), "hub", "models--Qwen--Qwen3-0.6B").exists()


@pytest.mark.skipif(not _tiny_available(), reason="tiny model not cached")
def test_load_policy_adapter_restores_root_not_ref():
    os.environ.setdefault("HF_HOME", "/data/hf")
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM
    from training.grpo import load_policy_adapter

    cfg = LoraConfig(r=4, lora_alpha=8, target_modules=["q_proj", "v_proj"], task_type="CAUSAL_LM")

    def fresh():
        m = AutoModelForCausalLM.from_pretrained(TINY, dtype=torch.float32)
        m = get_peft_model(m, cfg)
        m.add_adapter("ref", cfg)
        return m

    torch.manual_seed(0)
    trained = fresh()
    for n, p in trained.named_parameters():            # make the policy differ from init (lora_B starts at 0)
        if "lora_B.default" in n:
            p.data.normal_()
    with tempfile.TemporaryDirectory() as d:
        trained.save_pretrained(d, selected_adapters=["default", "ref"])   # root = default, d/ref = ref (TRL layout)
        assert (Path(d) / "adapter_model.safetensors").exists() and (Path(d) / "ref").is_dir()
        resumed = fresh()
        before = {n: p.detach().clone() for n, p in resumed.named_parameters() if "lora_" in n}
        info = load_policy_adapter(resumed, d)
        assert info["tensors"] > 0
        after = dict(resumed.named_parameters())
        want = dict(trained.named_parameters())
        for n in before:
            if ".default." in n:
                assert torch.equal(after[n].detach(), want[n].detach()), n          # policy restored
            elif ".ref." in n:
                assert torch.equal(after[n].detach(), before[n]), n                 # ref untouched by our helper
