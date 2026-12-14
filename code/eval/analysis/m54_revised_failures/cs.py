import json,yaml,sys,glob
S='/home/ubuntu/benchbook-labs/data/store/scenarios/'
D='/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/'
cells={c['v1_cell']:c for c in json.load(open(D+'cells-val-revised-v2.json'))}
def load(sid):
    fam=sid.split('@')[0]
    f=glob.glob(S+'*/'+sid+'.yaml')
    return yaml.safe_load(open(f[0]))
def card(sc,full=True):
    c=sc['case']; out=[]
    for k,v in c['options'].items(): out.append(f"  {k}: {v['do']}")
    return '\n'.join(out)
def show_k(sc,label):
    c=sc['case']
    print(f'--- {label} {sc["id"]}')
    for k in c['considerations']:
        print(f"  {k['id']} {k['equity']} favors={k['favors']} weight={k['weight']} facts={k['facts']}\n     why: {k['why']}")
    r=c.get('reasoning',{})
    for f in ('read','weighing','uncertainty'):
        print(f'  {f}: {r.get(f)}')
    tw=r.get('tempting_wrong'); print('  tempting_wrong:',tw)
    print('  rejected:',r.get('rejected'))
    print('  VERDICT:',c['verdict'])
    fc=c.get('flip_conditions',{})
    for w in fc.get('would_change',[]): print('  WC',w)
    for w in fc.get('would_not_change',[]): print('  WNC',w)
    for w in fc.get('watch_for',[]): print('  WATCH',w)
    print('  lesson:',c.get('lesson')); print('  limits:',c.get('limits'))
    pr=sc.get('lineage',{}).get('detail',{}).get('priority')
    if pr: print('  [lineage priority]:',pr)
if __name__=='__main__':
    cell=sys.argv[1]; what=sys.argv[2:] or ['x1','v1','v2']
    c=cells[cell]
    x1=load(c['x1']); v1=load(c['v1_x2']); v2=load(c['x2'])
    print('CELL',cell,'x1',c['x1'],'x1_gold',c['x1_gold'],'key',c['key'],'band',c['v2_band'],c['v1_margin'],c['v2_margin'],'fails',c['v2_failed_gates'])
    print('X1 options:\n'+card(x1)); print('v1 options:\n'+card(v1)); print('v2 options:\n'+card(v2))
    if 'facts' in what:
        print('X1 question:',x1['case']['question']); print('X1 situation:',x1['case']['situation'])
        for f in x1['case']['facts']: print('  ',f['id'],f['kind'],f['status'],f['fact'])
    for w,s in (('x1',x1),('v1',v1),('v2',v2)):
        if w in what: show_k(s,w)
