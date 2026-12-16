"""Which SDPA backend each attention call of a model gets in training (R130 follow-up, 2026-12-16).

Builds the model from its real config with fewer layers (the layer-type pattern kept), random bf16 weights on the GPU,
runs one forward+backward on a sequence of --seq tokens through the real HF modeling code with attn_implementation
sdpa, and records every `F.scaled_dot_product_attention` call (q/k shapes, mask kind, is_causal). Each distinct call
signature is then re-run alone under `sdpa_kernel([backend])` for FLASH / EFFICIENT / MATH, forward+backward, to see
which backends accept it and how long each takes. PyTorch's default dispatch prefers FLASH, then EFFICIENT, then MATH.

    PYTHONPATH=code CUDA_VISIBLE_DEVICES=3 .venv-qwen/bin/python -m training.bench_attn_backends \
        --model ibm-granite/granite-4.2-8b allenai/Olmo-3-7B-Instruct --seq 8192
"""
from __future__ import annotations

import argparse
import json
import time


def probe(hf_id: str, seq: int, layers: int, reps: int) -> dict:
    import torch
    import torch.nn.functional as F
    from torch.nn.attention import SDPBackend, sdpa_kernel
    from transformers import AutoConfig, AutoModelForCausalLM
    cfg = AutoConfig.from_pretrained(hf_id)
    tc = cfg.get_text_config() if hasattr(cfg, "get_text_config") else cfg
    lt = getattr(tc, "layer_types", None)
    if lt:                                         # keep the pattern: the first `layers` entries incl. every type
        keep = lt[:layers]
        for t in set(lt) - set(keep):
            keep[-1] = t
        tc.layer_types = keep
    tc.num_hidden_layers = len(tc.layer_types) if lt else layers
    torch.manual_seed(0)
    model = AutoModelForCausalLM.from_config(tc, dtype=torch.bfloat16, attn_implementation="sdpa").cuda()
    model.gradient_checkpointing_enable()
    model.train()
    calls, orig = [], F.scaled_dot_product_attention

    def rec(q, k, v, attn_mask=None, dropout_p=0.0, is_causal=False, scale=None, enable_gqa=False, **kw):
        calls.append({"q": tuple(q.shape), "k": tuple(k.shape), "v": tuple(v.shape), "dtype": str(q.dtype),
                      "mask": None if attn_mask is None else f"{attn_mask.dtype}{tuple(attn_mask.shape)}",
                      "is_causal": bool(is_causal), "enable_gqa": bool(enable_gqa), "scale": scale,
                      "_args": (q.detach(), k.detach(), v.detach(), None if attn_mask is None else attn_mask.detach(),
                                is_causal, scale, enable_gqa)})
        return orig(q, k, v, attn_mask=attn_mask, dropout_p=dropout_p, is_causal=is_causal, scale=scale,
                    enable_gqa=enable_gqa, **kw)
    F.scaled_dot_product_attention = rec
    torch.nn.functional.scaled_dot_product_attention = rec
    try:
        ids = torch.randint(0, tc.vocab_size, (1, seq), device="cuda")
        out = model(input_ids=ids, attention_mask=torch.ones_like(ids), labels=ids)
        out.loss.backward()
    finally:
        F.scaled_dot_product_attention = orig
    del model, out
    torch.cuda.empty_cache()
    sigs = {}
    for c in calls:
        key = json.dumps({k: v for k, v in c.items() if k != "_args"}, sort_keys=True)
        sigs.setdefault(key, c)
    res = []
    for key, c in sigs.items():
        q, k, v, m, causal, scale, gqa = c["_args"]
        row = {k2: v2 for k2, v2 in c.items() if k2 != "_args"}
        row["n_calls"] = sum(1 for x in calls if json.dumps({a: b for a, b in x.items() if a != "_args"},
                                                            sort_keys=True) == key)
        for name, be in [("flash", SDPBackend.FLASH_ATTENTION), ("efficient", SDPBackend.EFFICIENT_ATTENTION),
                         ("math", SDPBackend.MATH), ("default", None)]:
            qq, kk, vv = (t.clone().requires_grad_(True) for t in (q, k, v))
            try:
                ctx = sdpa_kernel([be]) if be is not None else sdpa_kernel(list(SDPBackend))
                with ctx:
                    ts = []
                    for _ in range(reps + 1):
                        torch.cuda.synchronize(); t0 = time.time()
                        o = orig(qq, kk, vv, attn_mask=m, is_causal=causal, scale=scale, enable_gqa=gqa)
                        o.sum().backward()
                        torch.cuda.synchronize(); ts.append(time.time() - t0)
                row[name] = round(min(ts[1:]) * 1000, 2)           # ms, fwd+bwd, best of reps after a warm-up
            except Exception as e:                                  # backend not eligible for these inputs
                row[name] = f"n/a: {type(e).__name__}: {str(e).splitlines()[0][:120]}"
            torch.cuda.empty_cache()
        res.append(row)
    return {"model": hf_id, "seq": seq, "layers_built": tc.num_hidden_layers, "layer_types": getattr(tc, "layer_types", None),
            "sdpa_calls": len(calls), "signatures": res}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", nargs="+", required=True)
    ap.add_argument("--seq", type=int, default=8192)
    ap.add_argument("--layers", type=int, default=4)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    out = []
    for m in a.model:
        try:
            r = probe(m, a.seq, a.layers, a.reps)
        except Exception as e:
            r = {"model": m, "error": f"{type(e).__name__}: {e}"}
        print(json.dumps(r, indent=1), flush=True)
        out.append(r)
    if a.out:
        open(a.out, "w").write(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
