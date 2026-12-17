"""Per-model Bedrock policy usage and estimated cost from results/provenance.jsonl since a UTC ts (allpairs-policy)."""
import json, sys, collections
since = sys.argv[1]
P = {"bedrock/us.openai.gpt-6-luna": dict(i=0.10, o=0.50, cr=0.01, cw=0.10),
     "bedrock/us.amazon.nova-2-lite-v1:0": dict(i=0.33, o=2.75, cr=0.0825, cw=0.33),
     "bedrock/us.anthropic.claude-haiku-5-5": dict(i=0.10, o=0.50, cr=0.01, cw=0.125)}
agg = collections.defaultdict(collections.Counter)
with open("results/provenance.jsonl") as f:
    for line in f:
        if "allpairs-policy" not in line or '"bedrock/' not in line: continue
        r = json.loads(line)
        if r.get("ts", "") < since or r["model"] not in P: continue
        u = r.get("usage") or {}; a = agg[r["model"]]
        i, o = int(u.get("inputTokens") or 0), int(u.get("outputTokens") or 0)
        cr, cw = int(u.get("cacheReadInputTokens") or 0), int(u.get("cacheWriteInputTokens") or 0)
        p = P[r["model"]]
        a["n"] += 1; a["refusal"] += bool(r.get("refusal")); a["in"] += i; a["out"] += o; a["cr"] += cr; a["cw"] += cw
        a["usd_e6"] += round((i * p["i"] + o * p["o"] + cr * p["cr"] + cw * p["cw"]))
        a["usd_table_e6"] += round((r.get("cost_usd") or 0) * 1e6)
for m, a in agg.items():
    n = a["n"]
    print(m, "calls", n, "refusals", a["refusal"], "in/call %.0f out/call %.0f cr/call %.0f cw/call %.0f" % (a["in"]/n, a["out"]/n, a["cr"]/n, a["cw"]/n),
          "USD %.3f (per call %.5f); price-table USD %.3f" % (a["usd_e6"]/1e6, a["usd_e6"]/1e6/n, a["usd_table_e6"]/1e6))
