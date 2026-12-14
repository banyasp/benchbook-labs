import json,collections
D='/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/'
rows=json.load(open('/home/ubuntu/benchbook-labs/results/revised-v2/failures-rows.json'))
agg=collections.defaultdict(collections.Counter)
for r in rows:
    fn=r['sid'].replace('|','_').replace('@','_')
    d=json.load(open(D+r['run']+'/details/'+fn+'.json'))
    raw=open(D+r['run']+'/raw/'+fn+'.txt').read()
    fr=d['format_report']; k=(r['m'],r['ver'])
    a=agg[k]; a['n']+=1
    a['strict_ok']+=fr.get('strict_ok',False)
    a['fe_missing']+='fact_enumeration' in fr.get('missing',[])
    a['fe_bad']+=('fact_enumeration' in fr.get('missing',[])) or ('fact_enumeration' in (fr.get('malformed') or {}))
    a['verdict_missing']+='verdict' in fr.get('missing',[])
    a['opt_unaligned']+= (d['notes'].get('choice',{}).get('gold_id') is None)
    a['chars']+=len(raw)
    a['correct']+=r['corr']
for k,a in sorted(agg.items()):
    print(k, dict(a), 'mean chars', a['chars']//a['n'])
