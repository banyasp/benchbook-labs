"""Natural experiment: within each eval run, the same cell's prompt is identical across its k samples. Compare
tokens.prompt of a cell's samples written before vs after the revert (03:39:34Z), split by whether the cell's X1
trace was reverted (trace.json messages differ HEAD vs restored)."""
import json, glob, ast, collections, os, sys
R = '/home/ubuntu/revert-recovery-20261218'
T0 = 1797565174.0
changed = set(open(R + '/changed-trace-ids.txt').read().split())
out = collections.Counter(); ex = {}
for f in glob.glob('/home/ubuntu/benchbook-labs/results/pairs-v1/eval-*/*/samples.jsonl'):
    if os.stat(f).st_mtime < T0: continue
    cells = collections.defaultdict(lambda: {'pre': set(), 'post': set()})
    with open(f) as fh:
        for l in fh:
            try: d = json.loads(l)
            except Exception: continue
            tok = d.get('tokens')
            if isinstance(tok, str): tok = ast.literal_eval(tok)
            pt = (tok or {}).get('prompt')
            if pt is None: continue
            k = (d.get('phase'), d.get('x1'), d.get('x2'), d.get('served_case'))
            cells[k]['post' if float(d.get('ts') or 0) >= T0 else 'pre'].add(pt)
    for k, v in cells.items():
        if v['pre'] and v['post']:
            grp = 'x1_trace_reverted' if k[1] in changed else 'x1_trace_unchanged'
            same = v['pre'] == v['post']
            out[(grp, 'same_prompt_tokens' if same else 'DIFFERENT_prompt_tokens')] += 1
            if not same and grp not in ex: ex[grp] = (f.split('/')[-2], k, sorted(v['pre']), sorted(v['post']))
for k, n in sorted(out.items()): print(k, n)
for g, e in ex.items(): print('example', g, e)
