import json,yaml,glob,re,sys,collections
sys.path.insert(0,'/tmp/claude-1000/-home-ubuntu-benchbook-labs/2d7d1900-9171-4809-b325-41b0de4e6e6f/scratchpad')
S='/home/ubuntu/benchbook-labs/data/store/scenarios'
RR='/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/'
cells={(c['x1'],c['x2']):c for c in json.load(open(RR+'cells-val.json')) if c['arm']=='revised'}
L=lambda i: yaml.safe_load(open(glob.glob(f'{S}/*/{i}.yaml')[0]))['case']
def docs(t):
    t=t.split('</think>')[-1]; out={}
    for part in re.split(r'\n---\s*\n',t):
        try:
            d=yaml.safe_load(part)
            if isinstance(d,dict) and 'kind' in d: out[d['kind']]=d
        except Exception: pass
    return out
out={}
for run in sys.argv[1:]:
    agg=collections.Counter()
    for l in open(RR+run+'/samples.jsonl'):
        x=json.loads(l)
        if x['phase']!='revised': continue
        c=cells[(x['x1'],x['x2'])]; A=L(c['x1']); B=L(c['x2'])
        wa={k['id']:k['weight'] for k in A['considerations']}; wb={k['id']:k['weight'] for k in B['considerations']}
        d=docs(open(RR+run+'/'+x['raw_path']).read())
        mw={k.get('id'):k.get('weight') for k in (d.get('consideration_enumeration',{}).get('considerations') or []) if isinstance(k,dict)}
        nc=nx=n=0
        for b in ('matched','corresponding'):
            for it in d.get('consideration_mapping',{}).get(b) or []:
                if not isinstance(it,dict): continue
                ref=str(it.get('case','')).replace('REF1-','')
                if ref in wb and wa.get(ref)!=wb[ref]:
                    n+=1; w=mw.get(it.get('live'))
                    nc+= w==wb[ref]; nx+= w==wa[ref]
        key='right' if x['correct'] else 'wrong'
        agg[key+'_n']+=n; agg[key+'_C']+=nc; agg[key+'_X1']+=nx; agg[key+'_replies']+=1
        out[(run,c['cell'],x['idx'])]=(nc,nx,n)
    print(run,{k:v for k,v in agg.items()})
    for k in ('right','wrong'):
        if agg[k+'_n']: print('  ',k,'edited considerations:',agg[k+'_n'],'model weight = C\'',round(agg[k+'_C']/agg[k+'_n'],2),'= X1 original',round(agg[k+'_X1']/agg[k+'_n'],2))
if len(sys.argv)==2:
    for k,v in sorted(out.items()):
        print(k[1],k[2],'C\'=%d X1=%d of %d'%v)
