"""Jev $ per reply from results/costs/judge-calls.jsonl, summed over the wall window of single eval runs
(manifest stamp = end time; start = end - seconds). Also daily totals. Read-only."""
import json, datetime as dt, collections, bisect
W = [  # run, end stamp (UTC), seconds, replies, kind
 ("sft-gen4-v4minB", "20261216T013812", 11231.0, 2184, "val v4min case+ctl"),
 ("sft-gen4-v4minB-gen2dist", "20261216T022514", 2817.9, 536, "val v4min case"),
 ("sft-gen3first1ep-v4minB", "20261214T074701", 10891.5, 2184, "val v4min case+ctl"),
 ("sft-gen3s1-v4minB", "20261215T150900", 11055.9, 2184, "val v4min case+ctl"),
 ("qwensft-v4minB", "20261215T065843", 8395.5, 2184, "val v4min case+ctl"),
 ("qwenraw-v4B", "20261214T145752", 6904.4, 2184, "val v4 case+ctl (base Qwen)"),
 ("base-v4B-revcomp", "20261215T155942", 2896.0, 304, "val v4 base Granite"),
 ("sft-solo-v4minB-nocase", "20261213T143339", 739.0, 244, "no case only"),
 ("luna-v4", "20261207T224136", 5578.1, 2184, "val v4 Luna (API)"),
]
ts, cost = [], []
day = collections.Counter(); tot = 0.0
for l in open("results/costs/judge-calls.jsonl"):
    d = json.loads(l); c = (d.get("usage") or {}).get("cost") or 0.0
    t = dt.datetime.strptime(d["ts"][:19], "%Y-%m-%dT%H:%M:%S")
    ts.append(t); cost.append(c); tot += c
    day[(t - dt.timedelta(hours=5)).date().isoformat()] += c
order = sorted(range(len(ts)), key=ts.__getitem__); ts = [ts[i] for i in order]; cost = [cost[i] for i in order]
cum = [0.0]
for c in cost: cum.append(cum[-1] + c)
print(f"all-time ${tot:.2f} over {len(ts)} calls")
for d in sorted(day)[-8:]: print("ET day", d, f"${day[d]:.2f}")
for run, end, sec, n, kind in W:
    e = dt.datetime.strptime(end, "%Y%m%dT%H%M%S"); s = e - dt.timedelta(seconds=sec)
    i, j = bisect.bisect_left(ts, s), bisect.bisect_right(ts, e)
    usd = cum[j] - cum[i]
    print(f"{run:28s} {kind:30s} calls {j-i:6d} ${usd:7.3f}  per reply ${usd/n:.6f}  calls/reply {(j-i)/n:.2f}")
