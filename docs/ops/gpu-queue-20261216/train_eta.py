"""SFT wall-time estimator: wall = overhead + steps*s_step + n_eval*s_eval, fit on gen4, tested on gen3-first-1ep."""
import json, datetime as dt
def hist(r): return json.load(open(f'results/sft/{r}/log_history.json'))
def fit(r, wall):
    h = hist(r); rt = [x for x in h if 'train_runtime' in x][-1]['train_runtime']
    ev = [x for x in h if 'eval_runtime' in x]; steps = max(x.get('step', 0) for x in h)
    s_eval = sum(x['eval_runtime'] for x in ev) / len(ev)
    return dict(steps=steps, n_eval=len(ev), s_eval=s_eval, s_step=(rt - len(ev) * s_eval) / steps, overhead=wall - rt, runtime=rt)
g4 = fit('run-gen4', 11831)            # queue log: train 2026-12-15T18:34:45Z -> train done 21:51:56Z
g3 = fit('run-gen3-first-1ep', 10966)  # queue log: train 2026-12-13T18:56:14Z -> train done 21:59:00Z
pred = lambda p, steps, n_eval: p['overhead'] + steps * p['s_step'] + n_eval * p['s_eval']
print('gen4 fit', {k: round(v, 2) for k, v in g4.items()})
print('known answer gen3-first-1ep: predicted', round(pred(g4, g3['steps'], g3['n_eval'])), 'actual wall 10966 ratio',
      round(pred(g4, g3['steps'], g3['n_eval']) / 10966, 4), '(n_eval', g3['n_eval'], ')')
w = pred(g4, 273, 6); start = dt.datetime(2026, 12, 16, 23, 37, 29)
print('gen5 predicted wall s', round(w), 'h', round(w / 3600, 2), 'ends UTC', (start + dt.timedelta(seconds=w)).strftime('%F %T'),
      '= ET', (start + dt.timedelta(seconds=w) - dt.timedelta(hours=5)).strftime('%a %I:%M %p'))
# Qwen at gen5 size, step-scaled from gen3-qwen35 (369 steps) and checked the same way on Granite gen3 -> gen4
q = hist('run-gen3-qwen35'); qrt = [x for x in q if 'train_runtime' in x][-1]['train_runtime']
gr = [x for x in hist('run-gen3') if 'train_runtime' in x][-1]['train_runtime']
print('step-scaling known answer: Granite gen3 -> gen4 predicted', round(gr * 282 / 369), 'actual', round(g4['runtime']), 'ratio', round(gr * 282 / 369 / g4['runtime'], 4))
print('Qwen gen5 (no kernels) predicted h', round(qrt * 273 / 369 / 3600, 2))
