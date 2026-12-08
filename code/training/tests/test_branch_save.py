"""2026-12-08: the 70/30 branch design on CPU with the tiny model. Checks that with a sequential sampler and a
warmup_stable_decay schedule the trainer saves a checkpoint at the requested branch step, and that the LR is flat
(stable) at the branch point and decays only afterwards."""
import math
import tempfile
from pathlib import Path

import yaml


def test_branch_checkpoint_and_wsd():
    import torch  # noqa: F401
    from training import common, sft_data, sft_lora
    cfg = yaml.safe_load(open("code/training/configs/sft_lora.v5-wsd-branch.yaml"))
    common.force_cpu()
    tok = common.load_tokenizer(common.policy_hf_id(cfg))   # tokenizer only; the model is random and tiny
    model = common.tiny_model(len(tok))
    recs = common.smoke_golden(tok, 10)
    ex, rej = sft_data.build_examples(recs, tok, True, 4096)
    assert ex and not rej, rej
    t = cfg["train"]
    t.update(per_device_train_batch_size=1, gradient_accumulation_steps=1, num_train_epochs=1, bf16=False, use_cpu=True,
             gradient_checkpointing=False, logging_steps=1, save_strategy="no", warmup_steps=1, learning_rate=1e-2,
             eval_strategy="no")
    total = len(ex)
    cfg["_branch_save_step"] = math.ceil(0.7 * total)
    t["lr_scheduler_kwargs"] = {**t.get("lr_scheduler_kwargs", {}), "num_decay_steps": 2}
    out = tempfile.mkdtemp(prefix="branch_test_")
    tr = sft_lora.train(cfg, ex, model, tok, out)
    ck = Path(out) / f"checkpoint-{cfg['_branch_save_step']}"
    assert ck.exists(), sorted(p.name for p in Path(out).iterdir())
    lrs = [h["learning_rate"] for h in tr.state.log_history if "learning_rate" in h]
    b = cfg["_branch_save_step"]
    assert abs(lrs[b - 1] - 1e-2) < 1e-9, lrs           # still at peak (stable) at the branch step
    assert lrs[-1] < lrs[b - 1], lrs                     # decayed after it
