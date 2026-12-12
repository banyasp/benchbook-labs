import json,yaml,glob,sys
R='/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val'
S='/home/ubuntu/benchbook-labs/data/store/scenarios'
def load(i):
    return yaml.safe_load(open(glob.glob(f'{S}/*/{i}.yaml')[0]))
cells=[c for c in json.load(open(R+'/cells-val.json')) if c['arm']=='revised']
want=sys.argv[1:] 
for c in cells:
    if want and c['cell'] not in want: continue
    a=load(c['x1']); b=load(c['x2'])
    A,B=a['case'],b['case']
    print('=====',c['cell'],c['x1'],'X2',c['x2'],'steps',[st.get('op') for st in b.get('lineage',{}).get('steps',[])],'parent',b.get('lineage',{}).get('parent'),'key',c['key'],'x1g',c['x1_gold'],'x2g',c['x2_gold'])
    print(' Q:',A['question'][:150]); print(' agent_role',A.get('agent_role'),'| decider',A.get('decider')[:60])
    for k,o in A['options'].items(): print('  X1',k,((o.get('do','')+' ['+str(o.get('move'))+']') if isinstance(o,dict) else o)[:110])
    for k,o in B['options'].items(): print('  C\'',k,((o.get('do','')+' ['+str(o.get('move'))+']') if isinstance(o,dict) else o)[:110])
    print(' verdict X1',A['verdict']['choice'],A['verdict'].get('decisive'),'| C\'',B['verdict']['choice'],B['verdict'].get('decisive'), B['verdict'].get('basis'))
    ka={k['id']:k for k in A['considerations']}
    for k in B['considerations']:
        o=ka.get(k['id'],{})
        print(f"  {k['id']} {k['equity']} favors X1={o.get('favors')} C'={k['favors']} w {o.get('weight')}->{k['weight']} facts={k.get('facts')}")
    for lab,C in (('X1',A),('C\'',B)):
        fc=C.get('flip_conditions') or {}
        for w in fc.get('would_change',[]) or []:
            print(f"  {lab} WC {w.get('id')} then={w.get('then')} if: {w.get('if','')[:160]}")
        print(f"  {lab} WNC n={len(fc.get('would_not_change',[]) or [])}")
    ld=b.get('lineage',{}).get('detail',{})
    print(' lineage target',ld.get('target'),ld.get('target_move'),'parent_choice',ld.get('parent_choice'),ld.get('parent_move'))
    print(' summary:',str(ld.get('summary'))[:300])
