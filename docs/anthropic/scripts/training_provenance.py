"""Does any Claude- or Anthropic-authored text reach a training row, an SFT target or an answer key?

Read-only. No model or API call. Two independent checks over every training-shaped file:

 1. ID check. Every scenario id a row names (x1, x2, chain, any other `DR-...@vN` string in its metadata) is resolved in
    the store scan (scan_store.py output) and followed up its lineage (parent / anchor) to the root. A row is flagged if
    any scenario on any of those paths is in a family whose records say they were drafted by Claude
    (`source_drafted_by: Claude ...`, examples-v21 / datagen batch B001), or names an Anthropic model as a writer.
 2. Text check. 10-word shingles (lower-cased word tokens) of every Claude-drafted source text: the case text of
    every store record in those families, examples-v21/, data/draft/B001/, context/seeds/hard-calls-v1/, and the
    quoted example strings of the SFT writer prompts. Shingles that also occur in more than 20% of training rows
    (shared template or equities text) are dropped. Each training row (prompt + completion) is shingled and
    intersected with that set.
 Known-answer tests run first: (a) a synthetic row containing one Claude-drafted sentence must be flagged; (b) a
    real training row must share many shingles with its own X1 scenario text (the tokenizer works on real rows).

Usage (repo root): python3 docs/anthropic/scripts/training_provenance.py STORE_SCAN.json OUT.json
"""
import collections
import glob
import json
import re
import sys

import yaml

L = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
scan = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
by_id = {r["id"]: r for r in scan}
ID_RE = re.compile(r"DR-[A-Za-z0-9._\-]+@v\d+")
TOK = re.compile(r"[a-z0-9]+")
N = 10

# ------------------------------------------------------------------ Claude-drafted families (from the records)
claude_fams = sorted({r["family"] for r in scan if any("source_drafted_by=Claude" in m or "source_drafted_by=Peter (spine); Claude" in m
                                                       for m in r["models"])})
anthropic_writer_ids = sorted({r["id"] for r in scan if any(re.search(r"anthropic|claude", m, re.I) and m.startswith("model=")
                                                            for m in r["models"])})


def ancestors(sid, seen=None):
    seen = seen if seen is not None else set()
    if sid in seen or sid not in by_id:
        return seen
    seen.add(sid)
    r = by_id[sid]
    for p in (r.get("parent"), r.get("anchor")):
        if isinstance(p, str):
            ancestors(p, seen)
    return seen


def shingles(text):
    w = TOK.findall(text.lower())
    return {" ".join(w[i:i + N]) for i in range(len(w) - N + 1)}


def strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)


# ------------------------------------------------------------------ Claude-drafted source texts
src_text = collections.defaultdict(list)          # source label -> texts
for r in scan:
    if r["family"] in claude_fams:
        d = yaml.load(open(r["path"]), Loader=L)
        src_text[f"store:{r['family']}"].append("\n".join(strings(d.get("case") or {})))
for pat, label in [("examples-v21/**/*", "examples-v21"), ("data/draft/B001/**/*", "B001"),
                   ("context/seeds/hard-calls-v1/*", "hard-calls-v1")]:
    for f in glob.glob(pat, recursive=True):
        if re.search(r"\.(ya?ml|md|json|jsonl|txt|csv)$", f):
            try:
                src_text[label].append(open(f, errors="replace").read())
            except IsADirectoryError:
                pass
for f in sorted(glob.glob("code/pipeline/sft/prompts/*.md")):
    quoted = re.findall(r"`([^`]{40,})`|\"([^\"]{40,})\"", open(f).read())
    src_text["sft-writer-prompt-examples"] += [a or b for a, b in quoted]

# ------------------------------------------------------------------ training-shaped files
files = sorted(set(glob.glob("results/sft/**/golden*.jsonl", recursive=True)) |
               set(glob.glob("results/rl/*/pool.jsonl")))


def row_text(r):
    return (r.get("prompt_text") or r.get("prompt") or "") + "\n" + (r.get("completion") or "")


def meta_ids(r):
    ids = set()
    for k, v in r.items():
        if k in ("prompt_text", "prompt", "completion", "messages"):
            continue
        ids |= set(ID_RE.findall(v if isinstance(v, str) else json.dumps(v)))
    return ids


# sft.jsonl beside each golden carries x1 / x2 / chain (golden rows carry only the cell id)
meta_by_file = {}
for f in files:
    side = f.replace("golden", "sft")
    m = {}
    try:
        for line in open(side):
            r = json.loads(line)
            m[r["id"]] = meta_ids(r)
    except FileNotFoundError:
        pass
    meta_by_file[f] = m

# shingle document frequency over training rows (template filter); sample every 5th row of every file
df, nrows = collections.Counter(), 0
for f in files:
    for i, line in enumerate(open(f)):
        if i % 5:
            continue
        df.update(shingles(row_text(json.loads(line))))
        nrows += 1
common = {s for s, c in df.items() if c > 0.2 * nrows}

claude_sh = {}
for label, texts in src_text.items():
    for t in texts:
        for s in shingles(t):
            if s not in common:
                claude_sh.setdefault(s, label)

# ------------------------------------------------------------------ known-answer tests
res = {"claude_families": claude_fams, "anthropic_writer_record_ids": anthropic_writer_ids,
       "n_claude_shingles": len(claude_sh), "n_common_template_shingles_dropped": len(common),
       "sources": {k: len(v) for k, v in src_text.items()}, "tests": {}, "files": {}}
aut = by_id.get("DR-AUT-001@v1")
probe = yaml.load(open(aut["path"]), Loader=L)["case"]["facts"][0]["fact"] if aut else None
syn = "Some unrelated preamble about records and archives. " + (probe or "") + " More unrelated text follows here."
hit = shingles(syn) & claude_sh.keys()
res["tests"]["synthetic_row_with_one_AUT-001_fact"] = {"probe": probe, "shingles_hit": len(hit), "pass": len(hit) > 0}
g5 = json.loads(open("results/sft/gen5/golden.jsonl").readline())
side5 = json.loads(open("results/sft/gen5/sft.jsonl").readline())
x1 = by_id[side5["x1"]]
x1_sh = shingles("\n".join(strings(yaml.load(open(x1["path"]), Loader=L).get("case") or {})))
own = len(shingles(row_text(g5)) & x1_sh)
res["tests"]["real_row_vs_its_own_x1"] = {"row": g5["id"], "x1": side5["x1"], "shared_shingles": own, "pass": own > 20}

# ------------------------------------------------------------------ scan
for f in files:
    c = collections.Counter()
    flagged_id, flagged_text, examples = [], [], []
    splits = collections.Counter()
    for line in open(f):
        r = json.loads(line)
        c["rows"] += 1
        ids = meta_ids(r) | meta_by_file[f].get(r.get("id"), set())
        if not ids:
            c["rows_without_scenario_ids"] += 1
        fams, anth = set(), set()
        for sid in ids:
            for a in ancestors(sid):
                fams.add(by_id[a]["family"])
                if a in anthropic_writer_ids:
                    anth.add(a)
            if sid in by_id:
                splits[by_id[sid]["split"]] += 1
            else:
                c["ids_not_in_store"] += 1
        if fams & set(claude_fams) or anth:
            flagged_id.append({"id": r.get("id"), "families": sorted(fams & set(claude_fams)), "anthropic": sorted(anth)})
        h = shingles(row_text(r)) & claude_sh.keys()
        comp = shingles(r.get("completion") or "") & claude_sh.keys()
        if h:
            lab = collections.Counter(claude_sh[s] for s in h)
            flagged_text.append({"id": r.get("id"), "n": len(h), "in_completion": len(comp), "by_source": dict(lab),
                                 "sample": sorted(h)[:3]})
    res["files"][f] = {**c, "scenario_id_splits": dict(splits), "rows_flagged_by_id": len(flagged_id),
                       "rows_flagged_by_text": len(flagged_text),
                       "rows_with_text_hit_in_completion": sum(1 for x in flagged_text if x["in_completion"]),
                       "flagged_id": flagged_id[:50], "flagged_text": sorted(flagged_text, key=lambda x: -x["n"])[:50]}
json.dump(res, open(OUT, "w"), indent=1)
print(json.dumps(res["tests"], indent=1))
print("claude families:", claude_fams)
print("anthropic writer records:", len(anthropic_writer_ids))
print("claude shingles:", len(claude_sh), "template shingles dropped:", len(common), "sources:", res["sources"])
for f, v in res["files"].items():
    print(f"{f}: rows {v['rows']}, no-ids {v.get('rows_without_scenario_ids', 0)}, ids-not-in-store {v.get('ids_not_in_store', 0)}, "
          f"splits {v['scenario_id_splits']}, flagged by id {v['rows_flagged_by_id']}, by text {v['rows_flagged_by_text']} "
          f"(in completion {v['rows_with_text_hit_in_completion']})")
