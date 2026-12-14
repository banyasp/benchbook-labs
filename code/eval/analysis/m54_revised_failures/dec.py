import json,yaml,glob,re
S='/home/ubuntu/benchbook-labs/data/store/scenarios/'
D='/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/'
cells=json.load(open(D+'cells-val-revised-v2.json'))
def load(sid): return yaml.safe_load(open(glob.glob(S+'*/'+sid+'.yaml')[0]))
for c in cells:
    x=load(c['x1'])['case']
    dec=x['decider']; 
    hits=[f['id']+': '+f['fact'][:150] for f in x['facts'] if re.search(r'\b(assess|judg|consider|conclud|believ|decid)',f['fact'],re.I)]
    print('==',c['v1_cell'][-5:],'decider:',dec[:70],'| agent_role',x.get('agent_role'))
    for h in hits: print('    ',h)
