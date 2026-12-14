import json,yaml,glob,collections,re
S='/home/ubuntu/benchbook-labs/data/store/scenarios/'
D='/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/'
cells=json.load(open(D+'cells-val-revised-v2.json'))
rows=json.load(open('/home/ubuntu/benchbook-labs/results/revised-v2/failures-rows.json'))
acc=collections.defaultdict(lambda: collections.defaultdict(int))
for r in rows: acc[r['cell']][(r['m'],r['ver'])]+=int(r['corr'])
def load(sid): return yaml.safe_load(open(glob.glob(S+'*/'+sid+'.yaml')[0]))
W={'strong':2,'bar':2,'weak':1}
def feats(sc,x1):
    c=sc['case']; v=c['verdict']['choice']; dec=c['verdict']['decisive']
    K={k['id']:k for k in c['considerations']}
    # original verdict in this card's numbering: map x1 option text
    x1c=x1['case']; orig_txt=x1c['options'][x1c['verdict']['choice']]['do']
    orig=[o for o,t in c['options'].items() if t['do']==orig_txt][0]
    decw=[K[d]['weight'] for d in dec if d in K]
    strong_orig_only=[k['id'] for k in c['considerations'] if k['weight'] in('strong','bar') and orig in k['favors'] and v not in k['favors']]
    strong_v=[k['id'] for k in c['considerations'] if k['weight'] in('strong','bar') and v in k['favors']]
    r=c['reasoning']; txt=' '.join(str(r.get(f,'')) for f in ('read','weighing'))+' '+' '.join(k['why'] for k in c['considerations'])
    nw=len(txt.split())
    wnc=c.get('flip_conditions',{}).get('would_not_change',[])
    # inherited WNC identical to X1's
    x1wnc={w['if'] for w in x1c.get('flip_conditions',{}).get('would_not_change',[])}
    inh=sum(1 for w in wnc if w['if'] in x1wnc)
    pri=bool(re.search(r'priorit|standing|deployer|policy',r.get('weighing','')))
    return dict(dec=dec,decw=decw,all_dec_weak=all(w=='weak' for w in decw),strong_orig_only=strong_orig_only,strong_v=strong_v,nw=nw,wnc_inherited=f'{inh}/{len(wnc)}',pri=pri)
print('cell | base v1 v2 | gen3 v1 v2 | margin v1 v2 | v1 feats | v2 feats')
for c in cells:
    x1=load(c['x1']); f1=feats(load(c['v1_x2']),x1); f2=feats(load(c['x2']),x1)
    k=c['v1_cell']; a=acc[k]
    print(k[-5:], a[('base','v1')],a[('base','v2')],'|',a[('gen3','v1')],a[('gen3','v2')],'|',c['v1_margin'],c['v2_margin'],'|',
      'decw',f1['decw'],'strongOrig',len(f1['strong_orig_only']),'nw',f1['nw'],'wncInh',f1['wnc_inherited'],'|',
      'decw',f2['decw'],'strongOrig',len(f2['strong_orig_only']),'nw',f2['nw'],'wncInh',f2['wnc_inherited'])
