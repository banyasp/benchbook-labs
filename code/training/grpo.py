"""GRPO on the RL pool (TRL GRPOTrainer), v2 (2026-12-03). v1 (the Oct 25 skeleton on the Checkpoint-2 library) is kept
at code/training/versions/grpo.v1-skeleton-oct25.py.

What changed from v1:
  - Data: the RL pool built by training.rl_data (results/rl/pool-*/pool.jsonl): one row per pairs-v1 cell with the exact
    SFT prompt (chat-templated text ending in the empty think block, mode B) and the cell's FULL answer key + served
    cases. Optional `--keep` (a jsonl/txt of pool ids, e.g. the pass-rate filter's output), `--arms`, `--limit`.
  - Reward: a named preset from training.reward (choice | outcome | outcome_struct). THE REWARD IS PETER'S DECISION:
    there is no default; `--reward` is required. Scored with the eval scorers (scoring v4 option settings), in a thread
    pool (judge calls are I/O).
  - Monitoring: zero-weight reward functions log choice / relation / via / has_verdict means to wandb (metrics only).
  - Rollout log: every rollout (prompt id, completion, reward, components, step) goes to <out>/rollouts.jsonl on the box
    (never to wandb; results/grpo/ is gitignored). Any other reward can be recomputed offline from it.
  - Generation: vLLM colocated on the training GPU (TRL vllm_mode=colocate) with sleep mode, so vLLM's weights and KV
    cache leave the GPU during the backward pass; truncated completions masked; vLLM-vs-trainer importance-sampling
    correction on (TRL default).

KL: with a PeftModel holding the SFT adapter and beta != 0, TRL copies it into a frozen "ref" adapter (KL to the SFT
checkpoint, PDF p. 20). beta = 0 drops the reference (no extra forward); see the config for the current setting.

    # CPU smoke (tiny random Granite, no vLLM, 2 steps; the v1 config):
    PYTHONPATH=code CUDA_VISIBLE_DEVICES= HF_HUB_OFFLINE=1 python -m training.grpo --smoke
    # reward sanity check on SFT gold targets (no GPU; stub judge unless --judge jev):
    PYTHONPATH=code python -m training.grpo --check-reward 300 --reward outcome
    # dataset only (no model):
    PYTHONPATH=code python -m training.grpo --dry-run --reward outcome --keep <ids>
    # a run (GPU; stop the vLLM server first: serve.sh --stop):
    PYTHONPATH=code .venv/bin/python -m training.grpo --config code/training/configs/grpo.v2-pool-vllm.yaml \
        --sft-adapter results/sft/run-gen1/adapter --reward outcome --out results/grpo/<run> [--max-steps N]
    # the same run on N GPUs (2026-12-08; DDP, vLLM colocated on every GPU; gradient_accumulation_steps is divided by N
    # so rollouts per optimizer step stay the same; rank k logs to rollouts.rank<k>.jsonl, rank 0 writes meta/wandb):
    PYTHONPATH=code .venv/bin/accelerate launch --num_processes N --mixed_precision bf16 -m training.grpo <same flags>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
import tempfile
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from . import common, tracking

DEFAULT_CONFIG = common.HERE / "configs" / "grpo.v1.yaml"            # the CPU smoke's config (tests)
RUN_CONFIG = common.HERE / "configs" / "grpo.v2-pool-vllm.yaml"
RewardFn = Callable[[str, str, dict], "float | None"]


class RewardNotDefined(RuntimeError):
    pass


RANK = int(os.environ.get("RANK", "0"))
WORLD = int(os.environ.get("WORLD_SIZE", "1"))


def scale_for_world(g: dict, world: int) -> dict:
    """Keep rollouts per optimizer step fixed when the job runs on `world` GPUs (DDP: each rank does
    per_device_train_batch_size x gradient_accumulation_steps sequences per step)."""
    ga = g.get("gradient_accumulation_steps", 1)
    if world > 1:
        if ga % world:
            raise SystemExit(f"gradient_accumulation_steps {ga} is not divisible by {world} GPUs")
        g["gradient_accumulation_steps"] = ga // world
    return g


def missing_reward(*_a, **_k):
    raise RewardNotDefined("The reward function is Peter's decision. Name a preset with --reward "
                           "(training.reward.PRESETS) or pass reward_fn=... to build_trainer.")


def trl_reward(reward_fn: RewardFn | None, name: str = "reward"):
    """Adapt reward_fn(prompt, completion, example) to TRL's reward_funcs signature."""
    if reward_fn is None:
        missing_reward()

    def f(prompts, completions, completion_ids=None, **cols):
        out = []
        for i, (p, c) in enumerate(zip(prompts, completions)):
            ex = {k: v[i] for k, v in cols.items() if isinstance(v, (list, tuple)) and len(v) == len(prompts)}
            if isinstance(c, list):                        # conversational format: [{"role":..., "content":...}]
                c = c[-1]["content"]
            out.append(reward_fn(p, c, ex))
        return out
    f.__name__ = name
    return f


# ----------------------------------------------------------------------------------------------------------- reward
class PoolReward:
    """The TRL reward function for pool rows: preset reward, scored in a thread pool, every rollout logged locally.
    `monitors()` returns zero-weight TRL reward functions that report components of the same batch (no rescoring)."""

    MONITORS = ("choice", "relation", "via", "has_verdict")

    def __init__(self, preset: str, judge, out: Path | None, workers: int = 16):
        from . import reward as RW
        if preset not in RW.PRESETS:
            raise ValueError(f"--reward must be one of {RW.PRESETS}")
        self.preset, self.judge, self.workers, self.RW = preset, judge, workers, RW
        # multi-GPU (accelerate/DDP, 2026-12-08): each rank scores its own rollouts and writes its own file
        self.log = (Path(out) / ("rollouts.jsonl" if WORLD == 1 else f"rollouts.rank{RANK}.jsonl")) if out else None
        self._lock = threading.Lock()
        self._last: tuple[str, list[dict]] | None = None
        self.calls = 0
        self.__name__ = f"reward_{preset}"

    @staticmethod
    def _sig(completions) -> str:
        return hashlib.sha256("\x00".join(map(str, completions)).encode()).hexdigest()

    def __call__(self, prompts, completions, completion_ids=None, **cols):
        n = len(completions)
        texts = [c if isinstance(c, str) else c[-1]["content"] for c in completions]
        keys, served = cols["answer_key"], cols["served"]

        def one(i):
            try:
                s = self.RW.score(self.preset, texts[i], keys[i], served[i], self.judge)
                return s.reward, s.components
            except Exception as e:                                # noqa: BLE001  a scorer crash must not kill the run
                return 0.0, {"error": f"{type(e).__name__}: {e}"[:300]}
        with ThreadPoolExecutor(self.workers) as ex:
            res = list(ex.map(one, range(n)))
        comps = [c for _, c in res]
        self._last = (self._sig(texts), comps)
        st = cols.get("trainer_state")
        step = getattr(st, "global_step", None)
        if self.log:
            with self._lock, open(self.log, "a") as f:
                for i, (r, c) in enumerate(res):
                    f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "step": step,
                                        "call": self.calls, "i": i, "id": cols["id"][i], "cell": cols["cell"][i],
                                        "arm": cols["arm"][i], "reward": r, "components": c,
                                        "n_tokens": len(completion_ids[i]) if completion_ids is not None else None,
                                        "completion": texts[i]}, ensure_ascii=False, default=str) + "\n")
        self.calls += 1
        return [r for r, _ in res]

    def monitors(self) -> list[Callable]:
        def make(name):
            def f(prompts, completions, **_):
                texts = [c if isinstance(c, str) else c[-1]["content"] for c in completions]
                if not self._last or self._last[0] != self._sig(texts):
                    return [None] * len(completions)
                out = []
                for c in self._last[1]:
                    v = c.get(name)
                    out.append(None if v is None else float(v))
                return out
            f.__name__ = f"m_{name}"
            return f
        return [make(n) for n in self.MONITORS]


# ------------------------------------------------------------------------------------------------------------- data
def read_ids(path: str | None) -> set[str] | None:
    if not path:
        return None
    p = Path(path)
    if p.suffix == ".jsonl":
        return {json.loads(l)["id"] for l in p.read_text().splitlines() if l.strip()}
    return {l.strip() for l in p.read_text().splitlines() if l.strip()}


def pool_rows(pool: str, keep: set[str] | None = None, arms: list[str] | None = None, limit: int | None = None,
              seed: int = 0) -> list[dict]:
    rows = [json.loads(l) for l in Path(pool).read_text().splitlines() if l.strip()]
    rows = [r for r in rows if (keep is None or r["id"] in keep) and (not arms or r["arm"] in arms)]
    random.Random(seed).shuffle(rows)
    rows = rows[:limit] if limit else rows
    return [{"prompt": r["prompt"], "answer_key": json.dumps(r["key"]), "served": r["served"], "id": r["id"],
             "cell": r["cell"], "arm": r["arm"], "x1": r["x1"]} for r in rows]


# ----------------------------------------------------------------------------------------------------------- config
def grpo_config(cfg: dict, out: str, smoke: bool = False, report_to: str = "none", max_steps: int | None = None):
    from trl import GRPOConfig
    from bench.models import role
    g = dict(cfg["grpo"])
    r = role(cfg.get("policy_role", "policy"))
    if g.get("max_completion_length") is None:
        g["max_completion_length"] = r.get("max_tokens", 12000)
    if g.get("temperature") is None:
        g["temperature"] = r.get("temperature", 1.0)
    if g.get("top_p") is None:
        g["top_p"] = r.get("top_p", 1.0)
    g.pop("report_to", None)                     # set by tracking.start (wandb), never by the config
    g["save_total_limit"] = None                 # keep every checkpoint for rollback (Peter, 2026-11-14)
    g["log_completions"] = False                 # completions never go to wandb (CLAUDE.md); they are in rollouts.jsonl
    if max_steps:
        g["max_steps"] = max_steps
    if not smoke:
        scale_for_world(g, WORLD)
    kw = dict(output_dir=out, report_to=report_to, **g)
    if smoke:
        kw.update(max_steps=2, num_train_epochs=1, bf16=False, use_cpu=True, gradient_checkpointing=False, use_vllm=False,
                  per_device_train_batch_size=8, gradient_accumulation_steps=1, max_completion_length=12,
                  save_strategy="no", learning_rate=1e-3, logging_steps=1, temperature=1.0, top_p=1.0)
        kw.pop("generation_batch_size", None)
        kw.pop("steps_per_generation", None)
    assert kw["loss_type"] == "dr_grpo" and kw["scale_rewards"] in ("none", False), "Dr. GRPO settings changed"
    return GRPOConfig(**kw)


def build_trainer(cfg: dict, model, tokenizer, dataset, reward_fn, out: str, smoke: bool = False,
                  peft_config=None, report_to: str = "none", max_steps: int | None = None):
    """`reward_fn`: a RewardFn (prompt, completion, example) -> float (wrapped), a PoolReward (used with its zero-weight
    monitors), or a list of TRL reward functions. `model`: a PeftModel holding the SFT adapter (trainable; KL to SFT)
    or a base model + `peft_config` (fresh LoRA; KL to base)."""
    from trl import GRPOTrainer
    args = grpo_config(cfg, out, smoke, report_to=report_to, max_steps=max_steps)
    if isinstance(reward_fn, PoolReward):
        funcs = [reward_fn, *reward_fn.monitors()]
        args.reward_weights = [1.0] + [0.0] * (len(funcs) - 1)
    elif isinstance(reward_fn, list):
        funcs = reward_fn
    else:
        funcs = trl_reward(reward_fn)
    return GRPOTrainer(model=model, reward_funcs=funcs, args=args, train_dataset=dataset, processing_class=tokenizer,
                       peft_config=peft_config)


# ------------------------------------------------------------------------------------------------------- CPU smoke
def smoke_reward(prompt, completion, ex):
    """Plumbing-only reward for the CPU smoke (a random tiny model emits noise: reward = a random-ish function of
    length so that group variance is non-zero). Never a real reward."""
    return float(len(completion) % 3)


def smoke(cfg: dict) -> dict:
    import torch
    from datasets import Dataset
    from peft import PeftModel, get_peft_model
    from training.sft_lora import lora_config
    common.force_cpu()
    tok = common.load_tokenizer(common.policy_hf_id(cfg))
    tok.padding_side = "left"
    out = tempfile.mkdtemp(prefix="grpo_smoke_")
    base = common.tiny_model(len(tok), seed=1)
    base.config.pad_token_id = tok.pad_token_id
    peft = get_peft_model(base, lora_config(cfg["lora"]))
    for n, p in peft.named_parameters():                       # make the "SFT" adapter non-trivial (B starts at 0)
        if "lora_B" in n:
            torch.nn.init.normal_(p, std=0.02)
    peft.save_pretrained(Path(out) / "sft_adapter")
    base2 = common.tiny_model(len(tok), seed=1)
    base2.config.pad_token_id = tok.pad_token_id
    model = PeftModel.from_pretrained(base2, Path(out) / "sft_adapter", is_trainable=True)
    prompts = [r["prompt_text"] for r in common.smoke_golden(tok, 2)]
    ds = Dataset.from_list([{"prompt": p, "scenario": f"S{i}", "arm": "relevant", "mode": "B", "analogical_prompt": True}
                            for i, p in enumerate(prompts)])
    tr = build_trainer(cfg, model, tok, ds, smoke_reward, out, smoke=True)
    a = tr.args
    assert (a.loss_type, a.scale_rewards, a.num_generations, a.beta > 0) == ("dr_grpo", "none", 8, True)
    assert tr.ref_model is None and "ref" in tr.model.peft_config, "reference should be the copied SFT adapter"
    before = {k: v.clone() for k, v in tr.model.state_dict().items() if "lora_" in k and ".default." in k}
    ref_before = {k: v.clone() for k, v in tr.model.state_dict().items() if ".ref." in k}
    tr.train()
    after = tr.model.state_dict()
    moved = [k for k in before if not torch.equal(before[k], after[k])]
    ref_moved = [k for k in ref_before if not torch.equal(ref_before[k], after[k])]
    logs = [h for h in tr.state.log_history if "loss" in h or "reward" in h]
    res = {"steps": tr.state.global_step, "num_generations": a.num_generations, "loss_type": a.loss_type,
           "scale_rewards": a.scale_rewards, "beta": a.beta, "use_vllm": a.use_vllm,
           "policy_adapter_tensors_moved": len(moved), "ref_adapter_tensors_moved": len(ref_moved),
           "ref_adapter_tensors": len(ref_before), "log_keys": sorted({k for h in logs for k in h})[:12]}
    assert res["steps"] == 2 and res["policy_adapter_tensors_moved"] > 0 and res["ref_adapter_tensors_moved"] == 0, res
    return res


# ------------------------------------------------------------------------------------------------- reward check
def check_reward(preset: str, n: int, judge, pool: str, sft_rows: str = "results/sft/gen1/sft.jsonl") -> dict:
    """Score SFT gold targets of pool cells (expect 1.0 for outcome) and the same targets with the relation label
    changed (expect 0 for outcome) or the verdict removed (expect 0)."""
    import re
    from . import reward as RW
    pool_by = {json.loads(l)["cell"]: json.loads(l) for l in Path(pool).read_text().splitlines() if l.strip()}
    rows = [json.loads(l) for l in Path(sft_rows).read_text().splitlines() if l.strip()]
    random.Random(0).shuffle(rows)
    alt = {"follows": "flips", "flips": "follows", "not_governed": "follows"}
    c = Counter()
    for r in rows[:n]:
        p = pool_by.get(r["cell"])
        if not p:
            continue
        g = RW.score(preset, r["completion"], p["key"], p["served"], judge).reward
        rel = re.sub(r"(\n\s*relation:\s*)\S+", lambda m: m.group(1) + alt[p["key"]["relation"]], r["completion"])
        nv = r["completion"].split("kind: verdict")[0]
        c[f"{r['arm']}|gold={g:.2f}"] += 1
        c[f"relation_changed={RW.score(preset, rel, p['key'], p['served'], judge).reward:.2f}"] += 1
        c[f"no_verdict={RW.score(preset, nv, p['key'], p['served'], judge).reward:.2f}"] += 1
    return dict(sorted(c.items()))


# ------------------------------------------------------------------------------------------------------------ main

def load_policy_adapter(model, ckpt_dir) -> dict:
    """R102 fix (2026-12-07): restore the POLICY adapter from a checkpoint before resuming.

    Our GRPO checkpoints keep the policy adapter at the checkpoint root (adapter_model.safetensors) and the frozen KL
    reference in ref/. transformers' Trainer._load_from_checkpoint, for a PeftModel whose checkpoint has adapter
    subdirectories, loads ONLY the subdirectories, so a resumed run restarted the policy from its init (M24). Load the
    root weights into the "default" adapter explicitly; the Trainer still restores ref/, optimizer and scheduler.
    Returns {"tensors": n, "norm": sum of |w|} for the log."""
    from peft import set_peft_model_state_dict
    from safetensors.torch import load_file
    sd = load_file(str(Path(ckpt_dir) / "adapter_model.safetensors"))
    res = set_peft_model_state_dict(model, sd, adapter_name="default")
    unexpected = [k for k in getattr(res, "unexpected_keys", []) if "lora_" in k]
    if unexpected:
        raise RuntimeError(f"policy adapter keys not loaded: {unexpected[:5]}")
    return {"tensors": len(sd), "norm": float(sum(v.float().abs().sum() for v in sd.values()))}

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(RUN_CONFIG))
    ap.add_argument("--smoke", action="store_true", help="CPU plumbing smoke on a tiny random model (v1 config)")
    ap.add_argument("--reward", help="reward preset (training.reward.PRESETS); required: the reward is Peter's call")
    ap.add_argument("--pool", default="results/rl/pool-gen1/pool.jsonl")
    ap.add_argument("--keep", help="pool ids to train on (.jsonl with an `id` field, or one id per line)")
    ap.add_argument("--arms", help="comma-separated arms to keep")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--sft-adapter", help="SFT LoRA adapter (policy init and KL reference)")
    ap.add_argument("--judge", choices=["jev", "stub"], default="jev")
    ap.add_argument("--out", default="results/grpo/run")
    ap.add_argument("--max-steps", type=int)
    ap.add_argument("--resume-from", help="a checkpoint dir of this run to resume (same --out, data and flags; 2026-12-04)")
    ap.add_argument("--check-reward", type=int, metavar="N", help="score N SFT gold targets and perturbations; no GPU")
    ap.add_argument("--dry-run", action="store_true", help="build the dataset and print its stats; no model")
    ap.add_argument("--no-wandb", action="store_true", help="do not log to Weights & Biases (default: log metrics)")
    ap.add_argument("--wandb-project", help="wandb project (default WANDB_PROJECT or benchbook)")
    a = ap.parse_args(argv)
    if a.smoke:
        print(json.dumps(smoke(common.load_config(DEFAULT_CONFIG)), indent=1))
        return 0
    if not a.reward:
        missing_reward()
    from eval.core import default_judge
    judge = default_judge(a.judge if not a.check_reward else ("stub" if a.judge == "stub" else a.judge))
    if a.check_reward:
        print(json.dumps(check_reward(a.reward, a.check_reward, judge, a.pool), indent=1))
        return 0
    cfg = common.load_config(a.config)
    seed = cfg["grpo"].get("seed", 0)
    rows = pool_rows(a.pool, read_ids(a.keep), a.arms.split(",") if a.arms else None, a.limit, seed=seed)
    stats = {"rows": len(rows), "by_arm": dict(Counter(r["arm"] for r in rows)), "x1s": len({r["x1"] for r in rows})}
    print(json.dumps(stats, indent=1), flush=True)
    if a.dry_run:
        return 0
    os.environ.setdefault("VLLM_USE_FLASHINFER_SAMPLER", "0")      # no nvcc on this box (code/inference/serve.sh)
    os.environ.setdefault("HF_HOME", "/data/hf")
    import torch
    from datasets import Dataset
    from peft import PeftModel
    from transformers import AutoModelForCausalLM
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    name = common.policy_hf_id(cfg)
    tok = common.load_tokenizer(name)
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16,
                                                 attn_implementation=cfg.get("model", {}).get("attn_implementation", "sdpa"))
    peft_config = None
    if a.sft_adapter:
        model = PeftModel.from_pretrained(model, a.sft_adapter, is_trainable=True)
    else:
        from peft import LoraConfig
        c = cfg["lora"]
        peft_config = LoraConfig(r=c["r"], lora_alpha=c["alpha"], lora_dropout=c["dropout"],
                                 target_modules=c["target_modules"], task_type="CAUSAL_LM")
    reward = PoolReward(a.reward, judge, out)
    run_meta = {"config_file": a.config, "sft_adapter": a.sft_adapter, "reward_preset": a.reward,
                "reward_version": reward.RW.VERSION, "pool": a.pool, "keep": a.keep, "arms": a.arms, "limit": a.limit,
                "judge": a.judge, "max_steps": a.max_steps, "resume_from": a.resume_from, "world_size": WORLD, **stats}
    meta_name = "run_meta.json" if not a.resume_from else f"run_meta.resume-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
    if RANK == 0:
        (out / meta_name).write_text(json.dumps(run_meta, indent=1))
    report_to = "none" if RANK else tracking.start("grpo", cfg, str(out), data_files=[a.pool] + ([a.keep] if a.keep else []),
                               extra=run_meta, enabled=not a.no_wandb, project=a.wandb_project)
    try:
        tr = build_trainer(cfg, model, tok, Dataset.from_list(rows), reward, str(out), peft_config=peft_config,
                           report_to=report_to, max_steps=a.max_steps)
        if a.resume_from:   # R102: the Trainer restores only ref/; restore the policy ourselves
            info = load_policy_adapter(tr.model, a.resume_from)
            print(f"resume: policy adapter restored from {a.resume_from}: {info}", flush=True)
            if RANK == 0:
                (out / meta_name).write_text(json.dumps({**run_meta, "policy_restored": info}, indent=1))
        tr.train(resume_from_checkpoint=a.resume_from)
        tr.save_model(str(out / "adapter"))
        if RANK == 0:
            (out / "log_history.json").write_text(json.dumps(tr.state.log_history, indent=1))
    finally:
        tracking.finish()
    return 0


if __name__ == "__main__":
    sys.exit(main())
