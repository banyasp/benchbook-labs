"""Cross-version check: Granite, Qwen and Olmo prompts, stop strings, sampling and SFT encodings from two code trees.

Run once per tree (PYTHONPATH=<tree>/code) and compare the two digests; equal digests mean the trees produce the same
bytes and tokens for these rows. Written for the Olmo 3 onboarding (2026-12-16): the reference tree is main before the
merge, the candidate is the olmo-onboarding worktree. v2 (Llama 3.1 onboarding, 2026-12-17; v1 in versions/): Olmo added
(mode B only: it has no thinking modes; its SFT encodings are built from gen3 rows rendered by the tree's own harness,
since no Olmo golden file exists yet), and the registry list covers olmoraw/olmosft. Run the same script file against
both trees (copy it out of the candidate tree), so the digests differ only if the trees' code differs.

    PYTHONPATH=<tree>/code .venv/bin/python -m harness.tests.template_equivalence --data-root /home/ubuntu/benchbook-labs \
        --out <file.json> [--every 10]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

os.environ.setdefault("HF_HOME", "/data/hf")
TOKS = {"granite": "ibm-granite/granite-4.2-8b", "qwen": "Qwen/Qwen3.5-9B", "olmo": "allenai/Olmo-3-7B-Instruct"}
MODES = {"granite": ("B", "A", "C"), "qwen": ("B", "A", "C"), "olmo": ("B",)}


def _h(x) -> str:
    return hashlib.sha256(json.dumps(x, ensure_ascii=False).encode()).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--every", type=int, default=10, help="use every n-th row of each file")
    a = ap.parse_args(argv)
    os.environ["BENCHBOOK_PROVENANCE"] = a.out + ".prov.jsonl"     # keep _finish's log out of results/provenance.jsonl
    import harness.client as client
    import harness.episode as episode
    from harness.settings import HarnessSettings
    from training.sft_data import build_examples, load_jsonl
    from eval import allpairs
    root = Path(a.data_root)
    out = {"code": str(Path(episode.__file__).resolve().parents[1]), "render": {}, "request": {}, "sft": {}, "registry": {}}
    rows = [json.loads(l) for i, l in enumerate(open(root / "results/sft/gen3/sft.jsonl")) if i % a.every == 0]
    for key, tok in TOKS.items():
        hs = []
        for mode in MODES[key]:
            st = HarnessSettings(mode=mode, tokenizer=tok)
            for r in rows:
                msgs = r["messages"][:-1] if r["messages"][-1]["role"] == "assistant" else r["messages"]
                hs.append(_h(list(episode.render(msgs, r.get("tools"), st))))
        out["render"][key] = {"n": len(hs), "sha": _h(hs)}
        req = {}
        for flat in ("flattened", "native"):
            st = HarnessSettings(mode="B", tokenizer=tok, tool_messages=flat)
            _, url, payload = client._request("P", st, "policy", 7)
            req[flat] = {k: v for k, v in payload.items() if k != "prompt"}
        st = HarnessSettings(mode="B", tokenizer=tok)
        ends = client.template_spec(tok).stops if hasattr(client, "template_spec") else None
        fin = []
        for text in ("abc<|im_end|>", "abc", "abc<|endoftext|>", "<|im_end|>abc<|im_end|>"):
            resp = {"choices": [{"text": text, "finish_reason": "stop"}]}
            args = (resp, "<think></think>", 0.0, client.models.role("policy"), {"prompt": "P", "max_tokens": 1}, {}, "t")
            c = client._finish(*args, ends) if ends is not None else client._finish(*args)
            fin.append([c.raw_text, c.generated, c.content])
        out["request"][key] = {"payload": req, "finish": fin}
    golds = {"granite": root / "results/sft/gen3/golden.jsonl", "qwen": root / "results/sft/gen3-qwen35/golden.jsonl"}
    from transformers import AutoTokenizer
    for key, path in golds.items():
        recs = [r for i, r in enumerate(load_jsonl(path)) if i % a.every == 0]
        ex, rej = build_examples(recs, AutoTokenizer.from_pretrained(TOKS[key]), True, 16000)
        out["sft"][key] = {"n": len(ex), "rejects": len(rej),
                           "sha": _h([[e.input_ids, e.labels, e.n_prompt, e.n_completion] for e in ex])}
    st = HarnessSettings(mode="B", tokenizer=TOKS["olmo"])      # Olmo: rendered here (no stored Olmo golden yet)
    recs = [{"id": r["id"], "prompt_text": episode.render(r["messages"][:-1] if r["messages"][-1]["role"] == "assistant"
                                                          else r["messages"], r.get("tools"), st)[0],
             "prefill": "", "completion": r["completion"], "meta": {"arm": r.get("arm")}} for r in rows]
    ex, rej = build_examples(recs, AutoTokenizer.from_pretrained(TOKS["olmo"]), True, 16000)
    out["sft"]["olmo"] = {"n": len(ex), "rejects": len(rej),
                          "sha": _h([[e.input_ids, e.labels, e.n_prompt, e.n_completion] for e in ex])}
    out["registry"] = {k: [allpairs.MODELS.get(k), allpairs.TOKENIZERS.get(k)] for k in
                       ("base", "sft", "qwenraw", "qwensft", "qwen35", "olmo3", "olmoraw", "olmosft", "luna")}
    out["template_record"] = {k: allpairs._template_record(k) for k in ("olmoraw", "olmosft")}
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "request"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
