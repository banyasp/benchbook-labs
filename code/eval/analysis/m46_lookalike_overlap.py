"""M46 (2026-12-12, Claude). Code only. How related are the served cases of gen2's lookalike (and random) training rows
to their live scenario, measured by the equities of the considerations?

For each gen2 training row of an arm: Jaccard overlap of X1's and X2's consideration equities, whether they share the
equity of a decisive consideration, and whether the pair would pass design v2.4's decoy rule (equity Jaccard <= 0.2 and
no shared decisive equity, context/DATA-PIPELINE-DESIGN-v2.md). transfer and neighbor are the related reference
points (same considerations by construction). TF-IDF similarity from data/datasets/pairs-v1/cells-lookalike.json.

    python3 code/eval/analysis/m46_lookalike_overlap.py     (run from the repo root)
"""
import json,glob,yaml,statistics as st
from collections import Counter
L=getattr(yaml,'CSafeLoader',yaml.SafeLoader)
_c={}
def case(i):
    if i not in _c:
        _c[i]=yaml.load(open(glob.glob(f"data/store/scenarios/*/{i}.yaml")[0]),Loader=L)
    return _c[i]
def eq(i):
    c=case(i)['case']; ks=c.get('considerations') or []
    dec=set((c.get('verdict') or {}).get('decisive') or [])
    return {k.get('equity') for k in ks}, {k.get('equity') for k in ks if k.get('id') in dec}
cells={}
for f in ['results/sft/gen2/new/cells.json','results/sft/gen1/cells.json']:
    for c in json.load(open(f)): cells.setdefault(c['cell'],c)
rows=[json.loads(l)['meta'] for l in open('results/sft/gen2/golden.jsonl')]
look=json.load(open('data/datasets/pairs-v1/cells-lookalike.json')); sim={(c['x1'],c['x2']):c['sim'] for c in look}
eqvocab=Counter()
for arm in ['lookalike','random','transfer','neighbor']:
    J=[];shared=0;n=0;decoy=0;S=[]
    for m in rows:
        if m['arm']!=arm: continue
        c=cells.get(m['cell'])
        if not c: continue
        a,ad=eq(c['x1']); b,bd=eq(c['x2'])
        eqvocab.update(a)
        j=len(a&b)/len(a|b) if a|b else 0; J.append(j); n+=1
        sd=bool(ad&bd); shared+=sd
        decoy+= (j<=0.2 and not sd)
        if (c['x1'],c['x2']) in sim: S.append(sim[(c['x1'],c['x2'])])
    print(f"{arm:10s} rows {n:4d} | equity Jaccard median {st.median(J):.2f} mean {st.mean(J):.2f} | share a decisive equity {shared}/{n} {100*shared/n:.0f}% | pass design-v2.4 decoy rule (J<=0.2, no shared decisive) {decoy}/{n} {100*decoy/n:.0f}%" + (f" | tfidf median {st.median(S):.3f}" if S else ""))
print('distinct equities seen:', len(eqvocab), eqvocab.most_common(8))
