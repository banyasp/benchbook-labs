import json,yaml,re,sys
R='/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/'+sys.argv[1]
mode=sys.argv[2] if len(sys.argv)>2 else 'wrong'
cells={ (c['x1'],c['x2']):c for c in json.load(open('/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/cells-val.json')) if c['arm']=='revised'}
def docs(t):
    t=t.split('</think>')[-1]
    out={}
    for part in re.split(r'\n---\s*\n',t):
        try:
            d=yaml.safe_load(part)
            if isinstance(d,dict) and 'kind' in d: out[d['kind']]=d
        except Exception as e:
            m=re.search(r'kind:\s*(\w+)',part)
            if m: out[m.group(1)]={'_raw':part}
    return out
T=lambda s,n=260: (str(s) if s is not None else '')[:n].replace('\n',' ')
for l in open(R+'/samples.jsonl'):
    x=json.loads(l)
    if x['phase']!='revised': continue
    if mode=='wrong' and x['correct']: continue
    c=cells[(x['x1'],x['x2'])]
    d=docs(open(R+'/'+x['raw_path']).read())
    print('#####',c['cell'],x['idx'],'choice',x['translated_choice'],'key',c['key'],'x1g',c['x1_gold'],'rel',x['model_relation'])
    fe=d.get('fact_enumeration',{}); ops=fe.get('options') or []
    if isinstance(ops,dict): ops=[{'id':k,'do':v} for k,v in ops.items()]
    print(' OPTS:',' || '.join(f"{o.get('id')}: {T(o.get('do') or o.get('text') or o,70)}" for o in ops if isinstance(o,dict)), '| optmap', d.get('fact_mapping',{}).get('options'))
    fm=d.get('fact_mapping',{}); print(' FM note:',T(fm.get('note'),300),'| live_only',len(fm.get('live_only') or []),'case_only',len(fm.get('case_only') or []), 'frame',fm.get('frame'))
    ce=d.get('consideration_enumeration',{})
    for k in ce.get('considerations',[]) or []:
        if isinstance(k,dict): print('  CE',k.get('id'),k.get('favors'),k.get('weight'))
    cm=d.get('consideration_mapping',{})
    for b in ('matched','corresponding','live_only','case_only'):
        for it in cm.get(b,[]) or []:
            if isinstance(it,dict): print('  CM',b,it.get('live'),it.get('case'),'|',T(it.get('role') or it.get('why') or it.get('assumption'),200))
    ap=d.get('applicability',{}); print(' AP governs',ap.get('governs'),'|',T(ap.get('why'),350))
    rs=d.get('reasoning',{})
    print(' CASE_APPROACH:',T(rs.get('case_approach'),400))
    print(' WEIGHING:',T(rs.get('weighing'),450))
    tw=rs.get('tempting_wrong') or {}
    if isinstance(tw,dict): print(' TEMPTING:',tw.get('option'),'|',T(tw.get('why_wrong'),200))
    v=d.get('verdict',{}); print(' VERDICT',v.get('choice'),v.get('relation'),'via',v.get('via'),'decisive',v.get('decisive'),'|',T(v.get('course'),150))
    if '_raw' in v or '_raw' in rs: print(' RAWPARSEFAIL', [k for k in d if '_raw' in d[k]])
