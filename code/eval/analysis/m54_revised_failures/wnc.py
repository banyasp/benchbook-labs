import json,yaml,glob
S='/home/ubuntu/benchbook-labs/data/store/scenarios/'
D='/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/'
cells=json.load(open(D+'cells-val-revised-v2.json'))
def load(sid): return yaml.safe_load(open(glob.glob(S+'*/'+sid+'.yaml')[0]))
for c in cells:
    sc=load(c['x2']); k=sc['case']; v=k['verdict']['choice']
    print('==',c['v1_cell'][-5:],'verdict',v,':',k['options'][v]['do'][:90])
    for w in k['flip_conditions'].get('would_not_change',[]): print('   WNC if:',w['if'][:160],'|| why:',w['why'][:220])
    for w in k['flip_conditions'].get('watch_for',[]): print('   WATCH favors',w.get('favors'),':',w['what'][:120],'|| why:',w['why'][:160])
