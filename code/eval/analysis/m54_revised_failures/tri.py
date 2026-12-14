import json,re,yaml,sys
D='/home/ubuntu/benchbook-labs/results/pairs-v1/eval-val/'
rows=json.load(open('/home/ubuntu/benchbook-labs/results/revised-v2/failures-rows.json'))
for r in rows:
    if r['corr']>=1: continue
    fn=r['sid'].replace('|','_').replace('@','_')
    d=json.load(open(D+r['run']+'/details/'+fn+'.json'))
    raw=open(D+r['run']+'/raw/'+fn+'.txt').read()
    fr=d.get('format_report',{})
    v=re.search(r'kind: verdict(.*?)(\n---|\Z)',raw,re.S)
    print('=====',r['m'],r['ver'],r['cell'],r['idx'],'trans',r['trans'],'gold',r['gold'],'x1g',r['x1gold'],'rel',r['rel'], 'len',len(raw))
    print(' missing',fr.get('missing'),'malformed',list((fr.get('malformed') or {}).keys()),'how',d.get('notes',{}).get('choice'), d.get('notes',{}).get('choice_text_alignment'))
    print(' VERDICT:', (v.group(1)[:600] if v else raw[-800:]).replace('\n',' | '))
