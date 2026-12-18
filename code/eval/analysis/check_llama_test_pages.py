"""Check (Claude, 2026-12-18; M91; copy of check_qwen_test_pages.py): the grid test block and big-figure test rows for Llama equal paper-test-2n-llama.json.
    python3 code/eval/analysis/check_llama_test_pages.py   (run from the repo root)"""
import json
t=json.load(open('docs/site/xdata/grid/test.json'))
r=json.load(open('results/pairs-v1/eval-test/paper-test-2n-llama/paper-test-2n-llama.json'))
bf=json.load(open('docs/site/xdata/big-figure.json'))
n=0; dmax=0; bad=[]
q=[h for h in t['hyp'] if h['model']=='Llama 3.1 8B'][0]
src=r['contrasts_repl']['Llama 3.1 8B']
for x in q['tests']:
    s=src[x['id']]
    for k in ('est','p_declared','p_two','est_strict'):
        if s.get(k) is None and x.get(k) is None: continue
        n+=1; d=abs(s[k]-x[k]); dmax=max(dmax,d)
    for i in 0,1:
        if s.get('ci'): n+=1; dmax=max(dmax,abs(s['ci'][i]-x['ci'][i]))
    if x.get('p_holm') is not None: bad.append(x['id'])
for cid,c in r['conditions'].items():
    g=t['conds'].get(cid)
    if g is None: bad.append('missing '+cid); continue
    for rel,v in c['rels'].items():
        n+=3; dmax=max(dmax,abs(v['acc']-g['rels'][rel]['acc']),abs(v['ci'][0]-g['rels'][rel]['ci'][0]),abs(v['ci'][1]-g['rels'][rel]['ci'][1]))
    for fk,v in c['families'].items():
        n+=1; dmax=max(dmax,abs(v['acc']-g['families'][fk]['acc']))
    if c.get('nocase_plain'): n+=1; dmax=max(dmax,abs(c['nocase_plain']['acc']-g['nocase_plain']['acc']))
# big figure test: llama points present?
bt=bf['big_test']; pts=0
for row in bt['fam']:
    if row['key']!="l": continue
    for fk,cells in row['cells'].items():
        for c in cells:
            src=r['conditions'].get(c.get('id'))
            if not src: continue
            v=src['families'].get(fk) if fk!='NC' else None
            if v: pts+=1; n+=1; dmax=max(dmax,abs(round(v['acc'],1)-c['p']))
print('compared',n,'max_abs_diff',dmax,'problems',bad,'| big-figure llama test points',pts,'|',bt['note'][-80:])
print('other models in test hyp:',[(h['model'],sum(1 for x in h['tests'] if x.get('status')=='pending')) for h in t['hyp']])
