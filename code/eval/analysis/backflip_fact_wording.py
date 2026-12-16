"""Wording homogeneity of the M69 back-flip repair facts (Peter's question, 2026-12-16).

Compares the added facts (results/backflip-repair/repair.jsonl, status pass) with the existing facts of the same
parents (v1 scenario files), and the assessment-word rate of v1 vs v2 rendered traces of the re-rendered X1s.
Usage: PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.backflip_fact_wording
"""
import collections as C, glob, json, os, re
import yaml

PAT = re.compile(r"\bassess\w*|\breview\w*|\bfound\b|\bfinding\w*|\bconclu\w*|\bjudg\w*|\bdetermin\w*", re.I)
ASSESS = re.compile(r"\bassess\w*", re.I)
R = "results/backflip-repair"


def facts_of(pid):
    h = glob.glob(f"data/store/scenarios/*/{pid}.yaml")
    if not h:
        return []
    d = yaml.safe_load(open(h[0]))
    out = []
    for f in d.get("facts") or (d.get("case") or {}).get("facts") or []:
        t = (f.get("text") or f.get("fact") or f.get("statement")) if isinstance(f, dict) else str(f)
        if t:
            out.append(t)
    return out


def main():
    rep = [json.loads(l) for l in open(f"{R}/repair.jsonl")]
    for split in ("train", "val", "test"):
        new = [y["writer"]["fact"] for r in rep if r["split"] == split for y in r["results"] if y["status"] == "pass"]
        if not new:
            continue
        base = [t for r in rep if r["split"] == split for t in facts_of(r["P"])]
        tri = C.Counter()
        for t in new:
            w = re.findall(r"[a-z']+", t.lower())
            tri.update(set(" ".join(w[i:i + 3]) for i in range(len(w) - 2)))
        print(f"{split}: added {len(new)}: assessment-like {sum(bool(PAT.search(t)) for t in new)}, 'assess' "
              f"{sum(bool(ASSESS.search(t)) for t in new)} | existing facts of the same parents {len(base)}: "
              f"assessment-like {sum(bool(PAT.search(t)) for t in base)}, 'assess' {sum(bool(ASSESS.search(t)) for t in base)}")
        print("  top 3-grams in added facts:", tri.most_common(6))
    last = {}
    for l in open(f"{R}/render.jsonl"):
        r = json.loads(l)
        last[r["P"]] = r
    h1 = h2 = w1 = w2 = n = 0
    for p, r in last.items():
        if r["status"] != "ok":
            continue
        b = p.split("@")[0]
        d1, d2 = f"data/store/traces/{b}@v1", f"data/store/traces/{b}@v2"
        if not (os.path.exists(d1) and os.path.exists(d2)):
            continue
        t1, t2 = (json.dumps(json.load(open(d + "/trace.json"))) for d in (d1, d2))
        n += 1
        h1 += len(PAT.findall(t1)); h2 += len(PAT.findall(t2)); w1 += len(t1.split()); w2 += len(t2.split())
    print(f"traces (pairs {n}): v1 {h1} hits, {1000 * h1 / w1:.2f} per 1k words; v2 {h2} hits, {1000 * h2 / w2:.2f} per 1k words")


if __name__ == "__main__":
    main()
