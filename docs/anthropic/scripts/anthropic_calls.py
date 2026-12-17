"""Every Anthropic-model call in every provenance log on the box, by model, stage, max_tokens window and outcome.
Read-only; no API call. Usage (repo root): python3 docs/anthropic/scripts/anthropic_calls.py"""
import collections, datetime, glob, json, re
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
PAT = re.compile(r"anthropic|claude|haiku|sonnet|opus", re.I)
files = sorted(set(glob.glob("results/**/provenance*.jsonl", recursive=True) + glob.glob("**/provenance*.jsonl", recursive=True)))
rows = []
for f in files:
    n = 0
    for line in open(f, errors="replace"):
        if PAT.search(line):
            r = json.loads(line); r["_file"] = f; rows.append(r); n += 1
    print(f"{f}: {n} matching lines")
main = [r for r in rows if r["_file"] == "results/provenance.jsonl"]
print("\nresults/provenance.jsonl (the live log; results/versions/ holds an older copy with the same Anthropic lines):")
g = collections.defaultdict(list)
for r in main:
    t = datetime.datetime.fromisoformat(r["ts"].replace("Z", "+00:00")).astimezone(ET)
    day = (t - datetime.timedelta(hours=2)).strftime("%m-%d")      # group a run that crosses midnight
    g[(r["model"], r.get("stage"), r.get("max_tokens"), day)].append((t, r))
for k, v in sorted(g.items(), key=lambda kv: kv[1][0][0]):
    v.sort(key=lambda x: x[0])
    st = collections.Counter(r.get("stop_reason") or ("ERROR: " + r.get("error", "")[:110]) for _, r in v)
    print(f"  {k[0]} stage={k[1]} max_tokens={k[2]}: {len(v)} calls, {v[0][0]:%a %b %d %I:%M:%S %p} - {v[-1][0]:%a %b %d %I:%M:%S %p} ET;"
          f" training_bound={sorted({str(r.get('training_bound')) for _, r in v})}; outcomes {dict(st)}")
h = collections.defaultdict(lambda: [0, 0])
for r in main:
    if "haiku" in r["model"]:
        h[r["prompt_sha256"]][1 if r.get("refusal") else 0] += 1
f_ = [x for x, v in h.items() if v[1]]
print(f"\nHaiku: {sum(map(sum, h.values()))} calls, {sum(v[1] for v in h.values())} content_filtered; {len(h)} distinct prompts; "
      f"{len(f_)} distinct prompts had a filtered send, {sum(1 for x in f_ if h[x][0])} of them were answered on another send")
