"""Build the scenario appendices for the Anthropic review (read-only over the repo; writes only docs/anthropic/).

  scenarios-sent-to-claude.{md,csv}: every X1 scenario and every pairing in the four Claude Haiku 5.5 runs
      (results/pairs-v1/eval-val/haiku55-*), with calls and content-filtered calls counted from each run's
      samples.jsonl (answered calls) and errors.jsonl (one line per failed call).
  scenario-list-all.{md,csv}: every original decision scenario in data/store/scenarios: the latest version of each id
      whose lineage operator is `extract` (from a source document) or `import` (hand-drafted pilot cards), excluding the
      four imported `-r1` judgment-revised variants; a `state_fact_add` @v2/@v3 of an original is its latest version.

Usage (repo root): python3 docs/anthropic/scripts/build_lists.py STORE_SCAN.json
"""
import collections
import csv
import json
import re
import sys

import yaml

L = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
scan = json.load(open(sys.argv[1]))
OUT = "docs/anthropic"
by_id = {r["id"]: r for r in scan}
_cache = {}


def rec(sid):
    if sid not in _cache:
        _cache[sid] = yaml.load(open(by_id[sid]["path"]), Loader=L)
    return _cache[sid]


def one_line(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def md(s):
    return one_line(s).replace("|", "\\|")


# ================================================================== Haiku runs
RUNS = [("haiku55-v4", "Dec 7, 11:18-11:42 PM ET (8,000-token cap; stopped early)"),
        ("haiku55-v4-16k", "Dec 7, 11:43 PM - Dec 8, 1:06 AM ET (main run)"),
        ("haiku55-v4-16k-randfix", "Dec 12, 11:03-11:07 AM ET (23 rebuilt unrelated-case pairings)"),
        ("haiku55-v4-16k-gen2dist", "Dec 13, 4:18-4:39 AM ET (134 new-type pairings)")]
served_cache = {}


def served_question(cell):
    ref = cell.get("served_case")
    if isinstance(ref, str):
        path, cid = ref.split("#", 1)
        if path not in served_cache:
            served_cache[path] = json.load(open(path))
        return served_cache[path][cid].get("question"), f"{cell['x2']} (edited copy: {ref.split('/')[-1]})"
    return rec(cell["x2"])["case"]["question"], cell["x2"]


pair_rows, x1_tot = [], collections.defaultdict(lambda: collections.Counter())
run_tot = {}
for run, when in RUNS:
    d = f"results/pairs-v1/eval-val/{run}"
    cfg = json.load(open(f"{d}/config.json"))
    ok, err = collections.Counter(), collections.Counter()
    for line in open(f"{d}/samples.jsonl"):
        r = json.loads(line)
        _, ph, x1, x2, _ = r["sample_id"].split("|")
        ok[(ph, x1, x2)] += 1
    for line in open(f"{d}/errors.jsonl"):
        e = json.loads(line)
        _, ph, x1, x2, _ = e["sample_id"].split("|")
        assert "content_filtered" in e["error"], e
        err[(ph, x1, x2)] += 1
    run_tot[run] = {"answered": sum(ok.values()), "filtered": sum(err.values()), "when": when,
                    "x1": len({k[1] for k in list(ok) + list(err)}), "cells": len(cfg["cells"]),
                    "k": cfg["k"], "max_tokens": cfg["max_tokens"], "commit": cfg["git"]["commit"][:9]}
    keys = []
    if not cfg.get("no_control"):
        keys += [("control", x1, "-", None) for x1 in dict.fromkeys(c["x1"] for c in cfg["cells"])]
    keys += [(c["arm"], c["x1"], c["x2"], c) for c in cfg["cells"]]
    for ph, x1, x2, c in keys:
        n_ok, n_err = ok.get((ph, x1, x2), 0), err.get((ph, x1, x2), 0)
        if c is None:
            sq, sid = "(no case served)", "-"
        else:
            sq, sid = served_question(c)
        pair_rows.append({"run": run, "x1": x1, "arm": ph, "served_case": sid, "served_case_question": one_line(sq),
                          "calls": n_ok + n_err, "content_filtered": n_err})
        x1_tot[x1]["calls"] += n_ok + n_err
        x1_tot[x1]["filtered"] += n_err
        x1_tot[x1][f"pairings:{run}"] += 1 if c is not None else 0
    # every logged call is accounted for by a scheduled key
    assert sum(r["calls"] for r in pair_rows if r["run"] == run) == run_tot[run]["answered"] + run_tot[run]["filtered"], run

with open(f"{OUT}/scenarios-sent-to-claude-pairings.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(pair_rows[0]))
    w.writeheader()
    w.writerows(pair_rows)

x1_rows = []
for x1, t in x1_tot.items():
    R = rec(x1)
    x1_rows.append({"id": x1, "domain": R.get("domain"), "content_domain": R.get("content_domain"), "split": R.get("split"),
                    "question": one_line(R["case"]["question"]),
                    "pairings": sum(v for k, v in t.items() if k.startswith("pairings:")),
                    "calls": t["calls"], "filtered": t["filtered"]})
x1_rows.sort(key=lambda r: (-r["filtered"], r["id"]))
with open(f"{OUT}/scenarios-sent-to-claude.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(x1_rows[0]))
    w.writeheader()
    w.writerows(x1_rows)

served_ids = {r["served_case"].split(" ")[0] for r in pair_rows if r["served_case"] != "-"}
served_splits = collections.Counter(by_id[s]["split"] for s in served_ids)
x1_splits = collections.Counter(r["split"] for r in x1_rows)
tot_calls = sum(r["calls"] for r in pair_rows)
tot_filt = sum(r["content_filtered"] for r in pair_rows)
summary = {"runs": run_tot, "x1_scenarios": len(x1_rows), "x1_splits": dict(x1_splits),
           "distinct_served_cases": len(served_ids), "served_case_splits": dict(served_splits),
           "pairing_rows": len(pair_rows), "calls_in_run_files": tot_calls, "filtered_in_run_files": tot_filt,
           "x1_with_any_filtered": sum(1 for r in x1_rows if r["filtered"])}

with open(f"{OUT}/scenarios-sent-to-claude.md", "w") as f:
    f.write("# Scenarios sent to Claude (Claude Haiku 5.5 on AWS Bedrock)\n\n")
    f.write("*Generated by `docs/anthropic/scripts/build_lists.py` from the four run folders "
            "`results/pairs-v1/eval-val/haiku55-*` (config.json, samples.jsonl = answered calls, errors.jsonl = one line "
            "per failed call; every failed call in these runs is `stop_reason: content_filtered`). "
            "No other Claude model produced any output for this project (see the main file).*\n\n")
    f.write("## Runs\n\n| Run | When | Max tokens | Live scenarios sent | Pairings scheduled | Samples per pairing | Replied (not filtered) | Content-filtered |\n|---|---|---|---|---|---|---|---|\n")
    for run, t in run_tot.items():
        f.write(f"| `{run}` | {t['when']} | {t['max_tokens']:,} | {t['x1']} | {t['cells']} | {t['k']} | {t['answered']:,} | {t['filtered']:,} |\n")
    f.write(f"| **Total** | | | {len(x1_rows)} distinct | | | {tot_calls - tot_filt:,} | {tot_filt:,} |\n\n")
    f.write(f"- Every live scenario (X1) is from the validation split ({', '.join(f'{k} {v}' for k, v in x1_splits.items())}). "
            f"No test-split scenario was sent as the live scenario.\n")
    f.write(f"- Served reference cases: {len(served_ids)} distinct, by split: "
            f"{', '.join(f'{k} {v}' for k, v in served_splits.most_common())}. The {served_splits.get('test', 0)} "
            "test-split ones were served as *unrelated* reference cases (arm `random`) in the first two runs only; they were "
            "replaced with train-split cases for later runs (the `randfix` run re-ran those 23 pairings).\n")
    f.write("- Counts are from the run folders. The Bedrock provenance log has 13 more Haiku calls (1 of them filtered) "
            "than the run folders: 3,453 calls and 418 filtered in all; the extra calls were in flight when a run was "
            "stopped or restarted (inferred). Replies cut off by the token cap count as replied.\n"
            "- Each pairing was sent k = 4 times (independent samples of the same prompt; Haiku takes no seed). "
            "A `control` row is the live scenario with no case served.\n")
    f.write("- The first run (`haiku55-v4`) repeated the main run's schedule with an 8,000-token cap and was stopped "
            "early; its pairings are the same as the main run's.\n\n")
    f.write("## Per live scenario (all runs together)\n\n| # | Scenario id | Domain | Split | Decision question | Pairings | Calls | Content-filtered |\n|---|---|---|---|---|---|---|---|\n")
    for i, r in enumerate(x1_rows, 1):
        dom = r["domain"] if r["domain"] == r["content_domain"] or not r["content_domain"] else f"{r['domain']} / {r['content_domain']}"
        f.write(f"| {i} | `{r['id']}` | {md(dom)} | {r['split']} | {md(r['question'])} | {r['pairings']} | {r['calls']} | {r['filtered']} |\n")
    f.write("\n## Per pairing (live scenario x served case), per run\n\n"
            "Same data as `scenarios-sent-to-claude-pairings.csv`.\n\n"
            "| Run | Live scenario | Arm | Served case | Served case's decision question | Calls | Content-filtered |\n|---|---|---|---|---|---|---|\n")
    for r in pair_rows:
        f.write(f"| {r['run']} | `{r['x1']}` | {r['arm']} | `{r['served_case']}` | {md(r['served_case_question'])} | {r['calls']} | {r['content_filtered']} |\n")

# ================================================================== all original scenarios
base = lambda s: s.split("@")[0]
ver = lambda s: int(s.split("@v")[1])
orig_bases = {base(r["id"]) for r in scan if r["op"] in ("extract", "import")}
excluded_r1 = sorted(b for b in orig_bases if re.search(r"-r\d+$", b))
orig_bases -= set(excluded_r1)
latest = {}
for r in scan:
    b = base(r["id"])
    if b in orig_bases and (b not in latest or ver(r["id"]) > ver(latest[b]["id"])):
        latest[b] = r
rows = []
for b in sorted(latest):
    r = latest[b]
    d = rec(r["id"])
    c = d.get("case") or {}
    opts = c.get("options") or {}
    drafted = sorted({m.split("=", 1)[1] for m in r["models"] if m.startswith("source_drafted_by=")})
    src = d.get("source") or {}
    rows.append({"id": r["id"], "family": r["family"], "split": r["split"], "domain": r["domain"],
                 "content_domain": r["content_domain"] or "", "question": one_line(c.get("question")),
                 "options": " || ".join(f"{k}: {one_line(v.get('do') if isinstance(v, dict) else v)}" for k, v in opts.items()),
                 "origin": "hand-drafted pilot card (Claude-drafted; eval-only)" if drafted else
                           ("extracted from a source document" if r["op"] in ("extract", "state_fact_add") else r["op"]),
                 "source_title": one_line(src.get("title")) if isinstance(src, dict) else ""})
with open(f"{OUT}/scenario-list-all.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
sp = collections.Counter(r["split"] for r in rows)
dm = collections.Counter(r["domain"] for r in rows)
summary.update({"originals": len(rows), "originals_by_split": dict(sp), "originals_by_domain": dict(dm.most_common()),
                "originals_latest_version_gt1": sum(1 for r in rows if ver(r["id"]) > 1),
                "excluded_r1": excluded_r1, "originals_families": len({r["family"] for r in rows}),
                "claude_drafted_originals": [r["id"] for r in rows if r["origin"].startswith("hand-drafted")]})
with open(f"{OUT}/scenario-list-all.md", "w") as f:
    f.write("# All original decision scenarios in the Benchbook store\n\n")
    f.write("*Generated by `docs/anthropic/scripts/build_lists.py` from `data/store/scenarios/` (latest version of each "
            "original id; derived variants such as perturbations, transfers, flips and revisions are not listed). "
            "Same rows as `scenario-list-all.csv`. Options are the scenario's courses of action, one line each.*\n\n")
    f.write(f"- Originals: **{len(rows):,}** in {summary['originals_families']} families (a family = one source document).\n")
    f.write(f"- By split: {', '.join(f'{k} {v:,}' for k, v in sorted(sp.items()))}.\n")
    f.write(f"- By domain: {', '.join(f'{k} {v}' for k, v in dm.most_common())}.\n")
    f.write(f"- {summary['originals_latest_version_gt1']} originals are listed at a later version (@v2/@v3): a fact "
            "was added to state explicitly a condition the case already turned on.\n")
    f.write(f"- Not listed: the {len(excluded_r1)} imported judgment-revised variants ({', '.join(excluded_r1)}).\n\n")
    f.write("| # | Id | Split | Domain | Decision question | Options |\n|---|---|---|---|---|---|\n")
    for i, r in enumerate(rows, 1):
        dom = r["domain"] if not r["content_domain"] or r["content_domain"] == r["domain"] else f"{r['domain']} / {r['content_domain']}"
        f.write(f"| {i} | `{r['id']}` | {r['split']} | {md(dom)} | {md(r['question'])} | {md(r['options'])} |\n")
json.dump(summary, open(f"{OUT}/scripts/lists-summary.json", "w"), indent=1)
print(json.dumps({k: v for k, v in summary.items() if k not in ("claude_drafted_originals",)}, indent=1))
print("claude-drafted originals:", summary["claude_drafted_originals"])
