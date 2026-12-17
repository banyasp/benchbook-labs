"""Scan every scenario record in data/store/scenarios (all files, all versions) for: id, family, split, domain,
lineage operator / parent / anchor, every `model` value anywhere in the record (lineage writers, provenance steps,
field authorship), and any literal mention of Anthropic / Claude / Haiku / Sonnet / Opus.
Read-only. Usage: python3 docs/anthropic/scripts/scan_store.py OUT.json   (run from the repo root)"""
import glob, json, re, sys, collections
import yaml
L = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
PAT = re.compile(r"anthropic|claude|haiku|sonnet|opus", re.I)
out = []
for f in sorted(glob.glob("data/store/scenarios/*/*.yaml")):
    txt = open(f).read()
    d = yaml.load(txt, Loader=L)
    if not isinstance(d, dict) or "id" not in d:
        continue
    models = set()
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and k in ("model", "author", "authored_by", "by", "source_drafted_by"):
                    models.add(f"{k}={v}")
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk({k: v for k, v in d.items() if k != "case"})
    walk(d.get("case") or {})
    lin = d.get("lineage") if isinstance(d.get("lineage"), dict) else {}
    out.append(dict(path=f, id=d["id"], family=d.get("family"), split=d.get("split"), domain=d.get("domain"),
                    content_domain=d.get("content_domain"), status=d.get("status"), op=lin.get("operator"),
                    parent=lin.get("parent"), anchor=lin.get("anchor"), models=sorted(models),
                    anthropic_mentions=sorted({txt[max(0, m.start() - 50):m.end() + 50].replace("\n", " ").strip()
                                                for m in PAT.finditer(txt)})))
json.dump(out, open(sys.argv[1], "w"), indent=0)
print("records", len(out))
c = collections.Counter(m for r in out for m in r["models"])
print("model/author values (count of records):")
for k, v in c.most_common():
    print(f"  {v:6d}  {k}")
print("records with any Anthropic/Claude mention:", sum(bool(r["anthropic_mentions"]) for r in out))
