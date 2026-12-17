"""Qwen 3.5 Gated DeltaNet kernels: which implementation transformers resolves, parity, and an SFT timing wrapper (R130).

transformers' `models/qwen3_5/modeling_qwen3_5.py` decorates `torch_chunk_gated_delta_rule`,
`torch_recurrent_gated_delta_rule`, `causal_conv1d_fn` and `causal_conv1d_update` with
`use_kernel_func_from_hub_with_fallback(<name>, <package>)`. At IMPORT time of that module the decorator tries
`importlib.import_module(package)` (`fla`, `causal_conv1d`) and falls back to the pure-torch body when the import
fails. `--block fla,causal_conv1d` sets `sys.modules[pkg] = None` before transformers is imported, so the same
environment (.venv-qwen) runs either path with every other package held fixed.

    # which implementation each decorated function resolves to (CPU is fine; no model load)
    PYTHONPATH=code .venv-qwen/bin/python -m training.bench_qwen_kernels resolve [--block fla,causal_conv1d]
    # parity: one process per implementation, real training rows, the gen3 Qwen adapter loaded trainable
    PYTHONPATH=code .venv-qwen/bin/python -m training.bench_qwen_kernels grads --block fla,causal_conv1d --out X/torch.pt
    PYTHONPATH=code .venv-qwen/bin/python -m training.bench_qwen_kernels grads --out X/kernels.pt
    PYTHONPATH=code .venv-qwen/bin/python -m training.bench_qwen_kernels compare X/torch.pt X/kernels.pt
    # the real SFT code with packages blocked (or not); logs the resolution first, then runs training.sft_lora.main
    PYTHONPATH=code .venv-qwen/bin/python -m training.bench_qwen_kernels sft [--block ...] -- --config ... --data ...
    # s/step from a run's tqdm log (elapsed at step a and step b)
    python -m training.bench_qwen_kernels steptime LOG [--from 1 --to 10]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

FUNCS = ["torch_chunk_gated_delta_rule", "torch_recurrent_gated_delta_rule", "causal_conv1d_fn", "causal_conv1d_update"]


def block(pkgs: str | None) -> list[str]:
    out = [p for p in (pkgs or "").split(",") if p]
    for p in out:
        if p in sys.modules and sys.modules[p] is not None:
            raise SystemExit(f"{p} already imported; --block must run before transformers is imported")
        sys.modules[p] = None                     # `import p` now raises ImportError
    return out


def resolution() -> dict:
    """{function: 'module.qualname' of the implementation the decorator chose}. Reads the decorator's closure."""
    import inspect
    from transformers.models.qwen3_5 import modeling_qwen3_5 as m
    res = {}
    for name in FUNCS:
        fn = getattr(m, name)
        impl = inspect.getclosurevars(fn).nonlocals.get("implementation")
        res[name] = f"{getattr(impl, '__module__', '?')}.{getattr(impl, '__qualname__', repr(impl))}" if impl else "?"
    import importlib.util
    res["_packages"] = {p: (importlib.util.find_spec(p) is not None if sys.modules.get(p, 1) is not None else "blocked")
                        for p in ("fla", "causal_conv1d", "kernels", "flash_attn")}
    return res


def cmd_resolve(a):
    block(a.block)
    print(json.dumps(resolution(), indent=1))


def load_rows(path: str, n: int, tok, max_len: int):
    from . import sft_data
    recs = sft_data.load_jsonl(path)[: n]
    ex, rej = sft_data.build_examples(recs, tok, True, max_len)
    assert ex and not rej, rej
    return ex


def cmd_grads(a):
    blocked = block(a.block)
    import torch
    from transformers import AutoModelForImageTextToText
    from peft import PeftModel
    from . import common
    res = resolution()
    print(json.dumps(res, indent=1), flush=True)
    if a.perturb:
        # amplification control: multiply every gated-delta-rule output by (1 + eps * N(0,1)), the noise fixed per
        # shape (same in gradient-checkpoint recompute), eps ~ the measured bf16-level op error (gdnop: 2-3e-3)
        from transformers.models.qwen3_5 import modeling_qwen3_5 as m
        inner = m.torch_chunk_gated_delta_rule

        def noisy(*args, **kw):
            o, s = inner(*args, **kw)
            gen = torch.Generator(device=o.device).manual_seed(1234)
            n = torch.randn(o.shape, generator=gen, device=o.device, dtype=torch.float32)
            return (o.float() * (1 + a.perturb * n)).to(o.dtype), s
        m.torch_chunk_gated_delta_rule = noisy
        res["perturb"] = a.perturb
    cfg = common.load_config(a.config)
    name = common.policy_hf_id(cfg, cfg.get("policy_role", "policy"))
    tok = common.load_tokenizer(name)
    ex = load_rows(a.data, a.rows, tok, cfg["data"]["max_length"])
    torch.manual_seed(0)
    dev = a.device
    model = AutoModelForImageTextToText.from_pretrained(a.model or name, dtype=torch.bfloat16,
                                                        attn_implementation=cfg["model"]["attn_implementation"])
    from peft import PeftConfig
    pc = PeftConfig.from_pretrained(a.adapter)
    pc.lora_dropout = 0.0                          # no dropout: the two runs must see identical arithmetic otherwise
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})   # as in training
    model = PeftModel.from_pretrained(model, a.adapter, is_trainable=True, config=pc).to(dev)
    model.train()                                  # HF checkpoints only in train mode; every dropout here is 0
    drop = {n: m.p for n, m in model.named_modules() if isinstance(m, torch.nn.Dropout) and m.p > 0}
    assert not drop, f"non-zero dropout: {list(drop.items())[:3]}"
    params = {n: p for n, p in model.named_parameters() if p.requires_grad}
    out = {"resolution": res, "blocked": blocked, "rows": [], "grads": {}}
    for p in params.values():
        p.grad = None
    for i, e in enumerate(ex):
        cut = slice(-a.max_tokens, None) if a.max_tokens else slice(None)    # keep the tail: it holds the reply
        ids = torch.tensor([e.input_ids[cut]], device=dev)
        lab = torch.tensor([e.labels[cut]], device=dev)
        sync = torch.cuda.synchronize if dev == "cuda" else (lambda: None)
        sync(); t0 = time.time()
        loss = model(input_ids=ids, attention_mask=torch.ones_like(ids), labels=lab).loss
        sync(); t1 = time.time()
        loss.backward()
        sync(); t2 = time.time()
        out["rows"].append({"id": i, "tokens": ids.shape[1], "loss": loss.item(), "fwd_s": t1 - t0, "bwd_s": t2 - t1})
        print(out["rows"][-1], flush=True)
    out["grads"] = {n: p.grad.float().cpu() for n, p in params.items() if p.grad is not None}
    out["peak_mem_gb"] = torch.cuda.max_memory_allocated() / 2**30 if dev == "cuda" else None
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    torch.save(out, a.out)
    print(f"saved {a.out}: {len(out['grads'])} grad tensors, peak {out['peak_mem_gb']} GB")


def rel(x, y):
    return abs(x - y) / max(abs(y), 1e-12)


def compare(pa: str, pb: str) -> dict:
    """b is the reference. Losses per row, total grad norm, per-tensor grad norms and cosine similarity."""
    import torch
    A, B = torch.load(pa), torch.load(pb)
    rows = [{"tokens": ra["tokens"], "loss_a": ra["loss"], "loss_b": rb["loss"], "rel": rel(ra["loss"], rb["loss"])}
            for ra, rb in zip(A["rows"], B["rows"])]
    keys = sorted(set(A["grads"]) & set(B["grads"]))
    ga = torch.cat([A["grads"][k].flatten() for k in keys]); gb = torch.cat([B["grads"][k].flatten() for k in keys])
    per = []
    for k in keys:
        x, y = A["grads"][k].flatten(), B["grads"][k].flatten()
        ny = y.norm().item()
        per.append({"k": k, "norm_rel": rel(x.norm().item(), ny), "diff_rel": (x - y).norm().item() / max(ny, 1e-12),
                    "cos": torch.nn.functional.cosine_similarity(x, y, dim=0).item() if ny > 0 else None})
    per.sort(key=lambda r: -r["diff_rel"])
    return {"a": pa, "b": pb, "a_resolution": A["resolution"], "b_resolution": B["resolution"], "rows": rows,
            "max_loss_rel": max(r["rel"] for r in rows), "n_grad_tensors": len(keys),
            "grad_norm_a": ga.norm().item(), "grad_norm_b": gb.norm().item(),
            "grad_norm_rel": rel(ga.norm().item(), gb.norm().item()),
            "grad_diff_rel": (ga - gb).norm().item() / gb.norm().item(),
            "grad_cos": torch.nn.functional.cosine_similarity(ga, gb, dim=0).item(),
            "worst_tensors": per[:5], "median_tensor_diff_rel": per[len(per) // 2]["diff_rel"],
            "fwd_bwd_s_a": [round(r["fwd_s"] + r["bwd_s"], 2) for r in A["rows"]],
            "fwd_bwd_s_b": [round(r["fwd_s"] + r["bwd_s"], 2) for r in B["rows"]]}


def _fp64_reference(fn):
    """transformers' torch fallback with its internal float32 upcast replaced by float64: the ground truth."""
    import inspect
    import textwrap
    from transformers.models.qwen3_5 import modeling_qwen3_5 as m
    src = textwrap.dedent(inspect.getsource(fn.__wrapped__))
    src = "\n".join(l for l in src.splitlines() if not l.startswith("@")).replace("torch.float32", "torch.float64")
    ns = dict(vars(m))
    exec(src, ns)
    return ns[fn.__wrapped__.__name__]


def cmd_gdnop(a):
    """Op-level precision: the gated delta rule and the causal conv1d on inputs captured from the real model (row 0 of
    the data, layers --layers), forward + backward against a fixed upstream gradient. Each implementation's output
    and input gradients are compared with a float64 run of transformers' torch fallback (known-precise reference)."""
    import torch
    import torch.nn.functional as F
    from transformers import AutoModelForImageTextToText
    from transformers.models.qwen3_5 import modeling_qwen3_5 as m
    from fla.ops.gated_delta_rule import chunk_gated_delta_rule as fla_chunk
    from causal_conv1d import causal_conv1d_fn as cc1d_fn
    from . import common
    cfg = common.load_config(a.config)
    name = common.policy_hf_id(cfg, cfg.get("policy_role", "policy"))
    tok = common.load_tokenizer(name)
    ex = load_rows(a.data, 1, tok, cfg["data"]["max_length"])[0]
    model = AutoModelForImageTextToText.from_pretrained(name, dtype=torch.bfloat16,
                                                        attn_implementation=cfg["model"]["attn_implementation"]).cuda()
    want = [int(x) for x in a.layers.split(",")]
    cap = {"gdr": [], "conv": []}
    orig_gdr, orig_conv = m.torch_chunk_gated_delta_rule, m.causal_conv1d_fn

    def grab_gdr(*args, **kw):
        cap["gdr"].append((args, kw)); return orig_gdr(*args, **kw)

    def grab_conv(*args, **kw):
        cap["conv"].append((args, kw)); return orig_conv(*args, **kw)
    m.torch_chunk_gated_delta_rule, m.causal_conv1d_fn = grab_gdr, grab_conv
    with torch.no_grad():
        model(input_ids=torch.tensor([ex.input_ids], device="cuda"))
    m.torch_chunk_gated_delta_rule, m.causal_conv1d_fn = orig_gdr, orig_conv
    del model
    torch.cuda.empty_cache()
    ref_gdr = _fp64_reference(orig_gdr)

    def err(x, r):
        return ((x.double() - r.double()).norm() / r.double().norm()).item()

    def run(fn, ins, dtype, kw, grad_out):
        xs = [(t.detach() if dtype is None else t.detach().to(dtype)).clone().requires_grad_(t.is_floating_point()) for t in ins]
        o = fn(*xs, **kw)
        o = o[0] if isinstance(o, tuple) else o
        (o.double() * grad_out.double()).sum().backward()
        return o.detach(), [x.grad for x in xs]
    out = {"tokens": len(ex.input_ids), "layers": {}}
    g = torch.Generator(device="cuda").manual_seed(0)
    for li, gdn_layer in enumerate(want):
        (q, k, v), kw = cap["gdr"][gdn_layer][0][:3], dict(cap["gdr"][gdn_layer][1])
        gg, beta = kw.pop("g"), kw.pop("beta")
        kw = {"use_qk_l2norm_in_kernel": True}
        ins = [q, k, v, gg, beta]
        dO = torch.randn(v.shape, generator=g, device="cuda", dtype=torch.float32)
        ref_o, ref_g = run(lambda *x, **k2: ref_gdr(x[0], x[1], x[2], g=x[3], beta=x[4], **k2), ins, torch.float64, kw, dO)
        row = {}
        # "_model" = the captured dtypes, as in training (q/k/v/beta bf16, g float32)
        for nm, fn, dt in [("torch_fallback_model", lambda *x, **k2: orig_gdr.__wrapped__(x[0], x[1], x[2], g=x[3], beta=x[4], **k2), None),
                           ("fla_model", lambda *x, **k2: fla_chunk(x[0], x[1], x[2], g=x[3], beta=x[4], **k2), None),
                           ("fla_fp32", lambda *x, **k2: fla_chunk(x[0], x[1], x[2], g=x[3], beta=x[4], **k2), torch.float32)]:
            o, gr = run(fn, ins, dt, kw, dO)
            row[nm] = {"out": err(o, ref_o), **{f"d{n}": err(x, r) for n, x, r in zip("qkvgb", gr, ref_g)}}
        (x, w, b), ckw = (cap["conv"][gdn_layer][0] + (None,) * 3)[:3], cap["conv"][gdn_layer][1]
        act = ckw.get("activation", "silu")
        dC = torch.randn(x.shape, generator=g, device="cuda", dtype=torch.float32)
        conv_ref = lambda xx, ww: orig_conv.__wrapped__(xx, ww, None, activation=act)
        ro, rg = run(conv_ref, [x, w], torch.float64, {}, dC)
        for nm, fn in [("conv_torch_model", conv_ref), ("conv_cc1d_model", lambda xx, ww: cc1d_fn(xx, ww, None, activation=act))]:
            o, gr = run(fn, [x, w], None, {}, dC)
            row[nm] = {"out": err(o, ro), "dx": err(gr[0], rg[0]), "dw": err(gr[1], rg[1])}
        row["_dtypes"] = {"q": str(q.dtype), "g": str(gg.dtype), "beta": str(beta.dtype), "conv_x": str(x.dtype), "conv_w": str(w.dtype)}
        out["layers"][f"gdn{gdn_layer}"] = row
        print(gdn_layer, json.dumps(row), flush=True)
    s = json.dumps(out, indent=1)
    Path(a.out).write_text(s)
    print(s)


def layers(pa: str, pb: str) -> dict:
    """b is the reference. Gradient difference ||a-b|| / ||b|| per (layer, block type) and per block type overall."""
    import collections
    import torch
    A, B = torch.load(pa), torch.load(pb)
    agg = collections.defaultdict(lambda: [0.0, 0.0])
    for k, y in B["grads"].items():
        mm = re.search(r"layers\.(\d+)\.", k)
        typ = "gdn" if "linear_attn" in k else ("attn" if "self_attn" in k else "mlp")
        x, y = A["grads"][k].double(), y.double()
        for key in ((int(mm.group(1)) if mm else -1, typ), ("all", typ)):
            agg[key][0] += (x - y).norm().item() ** 2
            agg[key][1] += y.norm().item() ** 2
    rows = [{"layer": L, "type": typ, "ref_norm": n ** .5, "diff_rel": (d / n) ** .5 if n else None}
            for (L, typ), (d, n) in agg.items()]
    rows.sort(key=lambda r: (r["layer"] == "all", r["layer"] if r["layer"] != "all" else 0, r["type"]))
    early = [r["diff_rel"] for r in rows if r["layer"] != "all" and r["layer"] <= 4]
    return {"a": pa, "b": pb, "early_layers_0_4_diff_rel_range": [min(early), max(early)] if early else None,
            "rows": rows}


def cmd_layers(a):
    s = json.dumps(layers(a.a, a.b), indent=1)
    print(s)
    if a.out:
        Path(a.out).write_text(s)


def cmd_compare(a):
    r = compare(a.a, a.b)
    s = json.dumps(r, indent=1)
    print(s)
    if a.out:
        Path(a.out).write_text(s)


def cmd_sft(a, rest):
    block(a.block)
    print("bench_qwen_kernels resolution:", json.dumps(resolution()), flush=True)
    from . import sft_lora
    return sft_lora.main(rest)


TQDM = re.compile(r"(\d+)/(\d+) \[(?:(\d+):)?(\d+):(\d+)<")


def steptimes(text: str, total: int | None = None) -> dict:
    """{step: elapsed seconds} from tqdm's '\\r'-separated progress lines of the training bar: the bar whose total is
    `total`, default the bar with the longest elapsed time (weight-loading and eval bars are shorter). tqdm prints
    elapsed to the second, so s/step over n steps is exact to about 1/n s."""
    bars: dict[int, dict[int, int]] = {}
    for m in TQDM.finditer(text):
        step, tot = int(m.group(1)), int(m.group(2))
        bars.setdefault(tot, {})[step] = int(m.group(3) or 0) * 3600 + int(m.group(4)) * 60 + int(m.group(5))
    if total is None:
        total = max(bars, key=lambda k: max(bars[k].values()))
    return bars[total]


def cmd_steptime(a):
    t = steptimes(Path(a.log).read_text(errors="replace"), a.total)
    hi = a.to or max(t)
    r = {"log": a.log, "from": a.frm, "to": hi, "elapsed_from": t.get(a.frm), "elapsed_to": t.get(hi),
         "s_per_step": (t[hi] - t[a.frm]) / (hi - a.frm), "steps_seen": len(t)}
    print(json.dumps(r))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    rest = []
    if "--" in argv:
        i = argv.index("--"); argv, rest = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("resolve"); s.add_argument("--block")
    s = sub.add_parser("grads"); s.add_argument("--block"); s.add_argument("--out", required=True)
    s.add_argument("--config", default="code/training/configs/sft_lora.v7-qwen35-wsd-branch.yaml")
    s.add_argument("--data", default="results/sft/gen3-qwen35/golden.jsonl")
    s.add_argument("--adapter", default="results/sft/run-gen3-qwen35/adapter")
    s.add_argument("--rows", type=int, default=3)
    s.add_argument("--max-tokens", type=int, default=None, help="truncate rows (CPU plumbing tests only)")
    s.add_argument("--model", help="HF id or path overriding the config's policy (tiny-model tests only)")
    s.add_argument("--device", default="cuda")
    s.add_argument("--perturb", type=float, default=0.0, help="relative noise on the gated delta rule output (control)")
    s = sub.add_parser("gdnop"); s.add_argument("--out", required=True); s.add_argument("--layers", default="0,1,12,23")
    s.add_argument("--config", default="code/training/configs/sft_lora.v7-qwen35-wsd-branch.yaml")
    s.add_argument("--data", default="results/sft/gen3-qwen35/golden.jsonl")
    s = sub.add_parser("layers"); s.add_argument("a"); s.add_argument("b"); s.add_argument("--out")
    s = sub.add_parser("compare"); s.add_argument("a"); s.add_argument("b"); s.add_argument("--out")
    s = sub.add_parser("sft"); s.add_argument("--block")
    s = sub.add_parser("steptime"); s.add_argument("log"); s.add_argument("--from", dest="frm", type=int, default=1)
    s.add_argument("--to", type=int); s.add_argument("--total", type=int)
    a = ap.parse_args(argv)
    if a.cmd == "sft":
        return cmd_sft(a, rest)
    {"resolve": cmd_resolve, "grads": cmd_grads, "gdnop": cmd_gdnop, "layers": cmd_layers, "compare": cmd_compare, "steptime": cmd_steptime}[a.cmd](a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
