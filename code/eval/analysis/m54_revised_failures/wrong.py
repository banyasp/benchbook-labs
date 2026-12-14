import json,collections
D='/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/'
cells=json.load(open(D+'cells-val-revised-v2.json'))
v1x2={c['v1_x2']:c for c in cells}
v2x2={c['x2']:c for c in cells}
def load(run,phase=None):
    out=[]
    for l in open(D+run+'/samples.jsonl'):
        s=json.loads(l)
        if phase and s['phase']!=phase: continue
        out.append(s)
    return out
rows=[]
for run,ver,phase,m in [('base-v4B-revv2','v2',None,'base'),('sft-gen3-v4minB-revv2','v2',None,'gen3'),('base-v4B','v1','revised','base'),('sft-gen3-v4minB','v1','revised','gen3')]:
    ss=load(run,phase)
    ss=[s for s in ss if (s['x2'] in (v2x2 if ver=='v2' else v1x2))]
    print(run,ver,len(ss),sum(s['correct'] for s in ss))
    for s in ss:
        c=(v2x2 if ver=='v2' else v1x2)[s['x2']]
        rows.append(dict(m=m,ver=ver,run=run,sid=s['sample_id'],cell=c['cell'].replace('-v2',''),x1=s['x1'],x2=s['x2'],idx=s['idx'],corr=s['correct'],parsed=s['parsed_choice'],trans=s['translated_choice'],gold=s['gold_choice'],x1gold=c['x1_gold'],off=s['off_menu'],rel=s['model_relation'],band=c['v2_band'],m1=c['v1_margin'],m2=c['v2_margin']))
json.dump(rows,open('/home/ubuntu/benchbook-labs/results/revised-v2/failures-rows.json','w'))
for r in rows:
    if r['corr']<1: print(r['m'],r['ver'],r['cell'],r['idx'],'parsed',r['parsed'],'trans',r['trans'],'gold',r['gold'],'x1gold',r['x1gold'],'off',r['off'],r['rel'],r['band'],r['m1'],r['m2'])
