"""Do mode A and mode B give the same API messages (luna) for v4 / v4box case and no-case items? No API calls."""
import json, sys, hashlib
from eval import allpairs as ap
from pipeline.store import Store
store = Store()
cells = json.load(open("data/datasets/pairs-v1/backflip-repair/cells-val-m48.r69h.json"))
cells, _ = ap.filter_in_set(cells)
g2 = json.load(open("data/datasets/pairs-v1/backflip-repair/cells-val-gen2dist.r69h.json"))
g2, _ = ap.filter_in_set(g2)
items = ap.pairs_schedule(cells[:400:40], 1) + ap.pairs_schedule(g2[:100:25], 1, no_control=True)
for scaf in ("v4", "v4box"):
    same = diff = 0
    for it in items[:14]:
        msgs = {}
        for mode in ("A", "B"):
            ctx = ap.Ctx(store, None, "luna", "pilot2", None, 0, 8000, 1)
            base, key, meta = ctx.pair_and_key(it["x1"])
            pair = base if it["x2"] is None else ap.case_pair(base, it["x2"])
            sc = ap.SCAFFOLDS[scaf]
            st = ctx.Settings(mode=mode, analogical_prompt=sc["analogical"], max_tokens=8000, seed=0, model=ap.MODELS["luna"],
                              format_spec=sc["format_spec"], modes_version=sc["modes_version"])
            ep = ctx.build(pair, store, st, ar_prompt=sc["analogical"],
                           **({"case": ap.served_case(it["served_case"])} if it.get("served_case") else {}))
            msgs[mode] = hashlib.sha256(json.dumps(ep.messages, sort_keys=True).encode()).hexdigest()[:12]
        if msgs["A"] == msgs["B"]: same += 1
        else: diff += 1
    print(scaf, "items", min(14, len(items)), "identical A/B", same, "different", diff)

import difflib
it = items[1]
out = {}
for mode in ("A", "B"):
    ctx = ap.Ctx(store, None, "luna", "pilot2", None, 0, 8000, 1)
    base, key, meta = ctx.pair_and_key(it["x1"])
    pair = ap.case_pair(base, it["x2"])
    sc = ap.SCAFFOLDS["v4"]
    st = ctx.Settings(mode=mode, analogical_prompt=True, max_tokens=8000, seed=0, model=ap.MODELS["luna"], format_spec="v4", modes_version="v1")
    ep = ctx.build(pair, store, st, ar_prompt=True)
    out[mode] = "\n".join(f"[{m['role']}] {m['content']}" for m in ep.messages).splitlines()
for l in difflib.unified_diff(out["A"], out["B"], lineterm="", n=0):
    print(l[:300])
