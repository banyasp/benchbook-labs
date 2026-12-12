import json,yaml,glob,sys
S='/home/ubuntu/benchbook-labs/data/store/scenarios'
cells={c['cell']:c for c in json.load(open('/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/cells-val.json')) if c['arm']=='revised'}
L=lambda i: yaml.safe_load(open(glob.glob(f'{S}/*/{i}.yaml')[0]))['case']
for cid in sys.argv[1:]:
    c=cells[cid]; A=L(c['x1']); B=L(c['x2'])
    print('=====',cid)
    for f in A['facts']: print(' F',f['id'],f.get('status'),f['fact'][:230])
    for k in B['considerations']: print(" C'",k['id'],k['favors'],k['weight'],'|',k['why'][:260])
    for w in B['flip_conditions']['would_change']: print(" WC'",w['id'],w['then'],'|',w['if'][:300])
    for w in B['flip_conditions'].get('would_not_change') or []: print(" WNC'",w.get('id'),'|',str(w.get('if'))[:200])
    print(" W':",B['reasoning']['weighing'][:500])
