"""LoRA SFT with PEFT + TRL SFTTrainer on pre-masked examples from training.sft_data.

    # real run (GPU): STOP vLLM first (bash code/inference/serve.sh --stop); both need the 48 GB.
    PYTHONPATH=code python -m training.sft_lora --data data/exports/v1/sft/sft.jsonl --out results/sft/run1
    # then serve the adapter: LORA=results/sft/run1/adapter bash code/inference/serve.sh
    # CPU smoke (2 optimizer steps on a tiny random Granite; no download, no GPU):
    PYTHONPATH=code CUDA_VISIBLE_DEVICES= HF_HUB_OFFLINE=1 python -m training.sft_lora --smoke

The dataset rows are {input_ids, attention_mask, labels} with labels = -100 on everything the model did not
generate. SFTTrainer is told `dataset_kwargs={"skip_prepare_dataset": True}` so TRL keeps our labels as they are
(its default collator pads labels with -100 and uses `labels` when present).
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from . import common, sft_data, tracking

DEFAULT_CONFIG = common.HERE / "configs" / "sft_lora.v2-mode-c-v1-export.yaml"


def lora_config(c: dict):
    from peft import LoraConfig
    extra = {k: c[k] for k in ("use_rslora", "use_dora", "init_lora_weights") if k in c}   # optional (autoresearch)
    return LoraConfig(r=c["r"], lora_alpha=c["alpha"], lora_dropout=c["dropout"], target_modules=c["target_modules"],
                      task_type="CAUSAL_LM", **extra)


def sft_args(cfg: dict, out: str, smoke: bool = False, report_to: str = "none"):
    from trl import SFTConfig
    t = dict(cfg["train"])
    t.pop("report_to", None)                     # set by tracking.start (wandb), never by the config
    # Keep every checkpoint so any step can be rolled back to (Peter, 2026-11-14): a limit would make the Trainer
    # delete the oldest ones. Overridden here so an old config with save_total_limit cannot turn deletion back on.
    t["save_total_limit"] = None
    kw = dict(output_dir=out, report_to=report_to, dataset_kwargs={"skip_prepare_dataset": True},
              remove_unused_columns=False, **t)
    if smoke:
        kw.update(max_steps=2, warmup_steps=0, num_train_epochs=1, bf16=False, use_cpu=True, gradient_checkpointing=False,
                  per_device_train_batch_size=2, gradient_accumulation_steps=1, logging_steps=1, save_strategy="no",
                  learning_rate=1e-2)
    return SFTConfig(**kw)


def train(cfg: dict, examples, model, tokenizer, out: str, smoke: bool = False, eval_examples=None,
          report_to: str = "none"):
    """eval_examples: a held-out set (e.g. val-split cells) scored for loss every `eval_steps` (validation curve)."""
    from trl import SFTTrainer
    ds = sft_data.to_hf_dataset(examples)
    ev = sft_data.to_hf_dataset(eval_examples) if eval_examples else None
    args = sft_args(cfg, out, smoke, report_to=report_to)
    if ev is None:
        args.eval_strategy = "no"
    callbacks = []
    branch_step = cfg.get("_branch_save_step")       # set by main(--branch-save): save at the 70/30 branch point
    if branch_step:
        from transformers import TrainerCallback

        class SaveAtStep(TrainerCallback):
            def on_step_end(self, args, state, control, **kw):
                if state.global_step == branch_step:
                    control.should_save = True
                return control
        callbacks.append(SaveAtStep())
    trainer = SFTTrainer(model=model, args=args, train_dataset=ds, eval_dataset=ev, processing_class=tokenizer,
                         peft_config=lora_config(cfg["lora"]), callbacks=callbacks or None)
    trainer.train()
    return trainer


def smoke(cfg: dict) -> dict:
    """2 steps on CPU. Checks: loss finite, only LoRA weights moved, labels are masked outside the reply."""
    import torch
    common.force_cpu()
    name = common.policy_hf_id(cfg)
    tok = common.load_tokenizer(name)             # tokenizer only (a few MB); the model is random and tiny
    recs = common.smoke_golden(tok, 4)
    ex, rej = sft_data.build_examples(recs, tok, True, 4096)
    assert ex and not rej, rej
    for e, r in zip(ex, recs):
        assert not sft_data.check_example(tok, e, r["prompt_text"], r["completion"])
    model = common.tiny_model(len(tok))
    before = {k: v.clone() for k, v in model.state_dict().items()}
    out = tempfile.mkdtemp(prefix="sft_smoke_")
    tr = train(cfg, ex, model, tok, out, smoke=True)
    logs = [h for h in tr.state.log_history if "loss" in h]
    after = tr.model.state_dict()
    moved_base = [k for k in before if "lora_" not in k and k in after and not torch.equal(before[k], after[k].cpu())]
    lora_keys = [k for k in after if "lora_B" in k]
    moved_lora = [k for k in lora_keys if after[k].abs().sum() > 0]
    res = {"steps": tr.state.global_step, "losses": [h["loss"] for h in logs], "n_examples": len(ex),
           "trained_tokens": sum(e.n_completion for e in ex), "masked_tokens": sum(e.n_prompt for e in ex),
           "base_weights_moved": len(moved_base), "lora_B_tensors": len(lora_keys), "lora_B_moved": len(moved_lora)}
    assert res["steps"] == 2 and all(torch.isfinite(torch.tensor(l)) for l in res["losses"]), res
    assert res["base_weights_moved"] == 0 and res["lora_B_moved"] > 0, res
    tr.model.save_pretrained(Path(out) / "adapter")
    res["adapter_saved"] = str(Path(out) / "adapter")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--data", help="golden JSONL (prompt_text/completion/prefill) built from harness runs")
    ap.add_argument("--eval-data", help="held-out golden JSONL for the validation loss (e.g. val-split cells)")
    ap.add_argument("--out", default="results/sft/run")
    ap.add_argument("--no-wandb", action="store_true", help="do not log to Weights & Biases (default: log metrics)")
    ap.add_argument("--wandb-project", help="wandb project (default WANDB_PROJECT or benchbook)")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--branch-save", action="store_true",
                    help="data ordered by training.order_for_branch: save a checkpoint where meta.part 'second' begins "
                         "(needs train_sampling_strategy: sequential); with warmup_stable_decay and no num_decay_steps, "
                         "decay over the last 10%% of steps (2026-12-08)")
    a = ap.parse_args(argv)
    cfg = common.load_config(a.config)
    if a.smoke:
        print(json.dumps(smoke(cfg), indent=1))
        return 0
    data = a.data or cfg["data"].get("path")
    if not data:
        ap.error("--data is required (or --smoke)")
    import torch
    from transformers import AutoModelForCausalLM
    name = common.policy_hf_id(cfg, cfg.get("policy_role", "policy"))
    tok = common.load_tokenizer(name)
    recs = sft_data.load_jsonl(data)
    need = cfg["data"].get("require_mode")
    if need:
        wrong = sorted({(r.get("meta") or {}).get("mode") for r in recs} - {need})
        if wrong:
            raise SystemExit(f"{data} has rows in mode(s) {wrong}; this config trains mode {need} only "
                             f"(re-export with `python -m pipeline.project --mode {need}`)")
    max_len = cfg["data"]["max_length"]
    ex, rej = sft_data.build_examples(recs, tok, cfg["data"]["verify_format"], max_len)
    if a.branch_save:
        import math
        t = cfg["train"]
        if t.get("train_sampling_strategy") != "sequential":
            raise SystemExit("--branch-save needs train_sampling_strategy: sequential in the config")
        dropped = {r.get("id") for r in rej}
        parts = [((r.get("meta") or {}).get("part")) for r in recs if r.get("id") not in dropped]
        n_first = sum(p == "first" for p in parts)
        if not n_first or parts[:n_first] != ["first"] * n_first:
            raise SystemExit("--branch-save: rows are not ordered first/second (run training.order_for_branch)")
        per_step = t.get("per_device_train_batch_size", 1) * t.get("gradient_accumulation_steps", 1)
        cfg["_branch_save_step"] = math.ceil(n_first / per_step)
        total = math.ceil(len(parts) / per_step) * int(t.get("num_train_epochs", 1))
        if t.get("lr_scheduler_type") == "warmup_stable_decay":
            kw = dict(t.get("lr_scheduler_kwargs") or {})
            kw.setdefault("num_decay_steps", max(1, round(0.1 * total)))
            if kw["num_decay_steps"] > total - cfg["_branch_save_step"]:
                raise SystemExit("decay would start before the branch point; shorten num_decay_steps")
            t["lr_scheduler_kwargs"] = kw
        print(f"branch: save at step {cfg['_branch_save_step']} of {total} (first part {n_first} rows); "
              f"scheduler kwargs {t.get('lr_scheduler_kwargs')}", flush=True)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "rejects.json").write_text(json.dumps(rej, indent=1))
    drops = sft_data.report_drops(rej, len(recs), max_len)          # explicit, logged: never a silent drop
    (Path(a.out) / "dropped_max_length.json").write_text(json.dumps(drops, indent=1))
    fmt = [r for r in rej if r.get("dropped") != "max_length"]
    print(f"{len(ex)} examples kept of {len(recs)}; {len(drops['ids'])} dropped for length, {len(fmt)} for format/mask",
          file=sys.stderr)
    if len(recs) and drops["share"] > cfg["data"].get("drop_report_share_fail", 1.0):
        raise SystemExit(f"{drops['share']:.0%} of rows exceed max_length {max_len}; see {a.out}/dropped_max_length.json")
    if not ex:
        raise SystemExit("no trainable examples")
    print(f"mean prompt tokens {sum(e.n_prompt for e in ex) / len(ex):.0f}, mean reply tokens {sum(e.n_completion for e in ex) / len(ex):.0f}, "
          f"max total {max(len(e.input_ids) for e in ex)}", file=sys.stderr)
    kw = {"dtype": torch.bfloat16 if cfg["train"].get("bf16") else None}
    if (cfg.get("model") or {}).get("attn_implementation"):
        kw["attn_implementation"] = cfg["model"]["attn_implementation"]
    ev = None
    if a.eval_data or cfg["data"].get("eval_path"):
        ev, ev_rej = sft_data.build_examples(sft_data.load_jsonl(a.eval_data or cfg["data"]["eval_path"]), tok,
                                             cfg["data"]["verify_format"], max_len)
        (Path(a.out) / "eval_rejects.json").write_text(json.dumps(ev_rej, indent=1))
        print(f"{len(ev)} eval examples ({len(ev_rej)} rejected)", file=sys.stderr)
    report_to = tracking.start("sft", cfg, a.out, data_files=[data, a.eval_data or cfg["data"].get("eval_path")],
                               extra={"config_file": a.config, "n_train": len(ex), "n_eval": len(ev or []),
                                      "train_tokens": sum(e.n_completion for e in ex)},
                               enabled=not a.no_wandb, project=a.wandb_project)
    if (cfg.get("model") or {}).get("auto_class") == "image_text_to_text":
        # Qwen3.5 checkpoints are vision-language (Qwen3_5ForConditionalGeneration); load that class so parameter names
        # match the checkpoint and vLLM, and restrict LoRA to language-model modules with a target_modules regex
        from transformers import AutoModelForImageTextToText
        model = AutoModelForImageTextToText.from_pretrained(name, **kw)
    else:
        model = AutoModelForCausalLM.from_pretrained(name, **kw)
    try:
        tr = train(cfg, ex, model, tok, a.out, eval_examples=ev, report_to=report_to)
        (Path(a.out) / "log_history.json").write_text(json.dumps(tr.state.log_history, indent=1))
    finally:
        tracking.finish()
    tr.save_model(str(Path(a.out) / "adapter"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
