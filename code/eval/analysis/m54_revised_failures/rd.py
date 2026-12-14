import json,re,sys,yaml
D='/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/'
rows=json.load(open('/home/ubuntu/benchbook-labs/results/revised-v2/failures-rows.json'))
m,ver,cell,idx=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4])
r=[r for r in rows if r['m']==m and r['ver']==ver and r['cell']=='PV1-full-'+cell and r['idx']==idx][0]
fn=r['sid'].replace('|','_').replace('@','_')
raw=open(D+r['run']+'/raw/'+fn+'.txt').read().split('</think>')[-1]
print('###',m,ver,cell,idx,'corr',r['corr'],'trans',r['trans'],'gold',r['gold'],'x1g',r['x1gold'],'rel',r['rel'])
parts=re.split(r'\n---\s*\n',raw)
for p in parts:
    k=re.search(r'kind:\s*(\w+)',p)
    k=k.group(1) if k else '?'
    if k=='fact_enumeration':
        o=re.search(r'options:(.*)',p,re.S); print('OPTIONS:',o.group(1).strip()[:800] if o else '')
    elif k=='fact_mapping':
        n=re.search(r'note:(.*?)\n[a-z_]+:',p,re.S); print('FM NOTE:',n.group(1).strip()[:900] if n else ''); 
        for b in ('live_only','case_only'):
            x=re.search(b+r':(.*)',p); print(' ',b,x.group(1)[:200] if x else '')
    elif k=='consideration_enumeration':
        for l in p.splitlines():
            mm=re.search(r'id: (LIVE-C\d+).*?favors: (\[.*?\]), weight: (\w+)',l)
            if mm: print('  CE',mm.groups())
    elif k=='consideration_mapping':
        print('CM:',p[:1800])
    elif k in('applicability',):
        print('APPLIC:',p[:1200])
    elif k=='reasoning':
        print('REASONING:',p[:3500])
    elif k=='verdict':
        print('VERDICT:',p[:500])
