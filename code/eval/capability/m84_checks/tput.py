# Per (run dir, task): number of models, max_connections, wall minutes (earliest start -> latest end), total output
# tokens, aggregate output tok/s. Read from Inspect log headers.
import sys, glob, os
from datetime import datetime
from inspect_ai.log import read_eval_log
for d in sys.argv[1:]:
    fs = sorted(glob.glob(os.path.join(d, '*.eval')))
    if not fs: continue
    t0=t1=None; tok=0; n=0; mc=None; ok=True; per=[]
    for f in fs:
        L = read_eval_log(f, header_only=True)
        if L.status != 'success': ok=False
        s0=datetime.fromisoformat(L.stats.started_at); s1=datetime.fromisoformat(L.stats.completed_at)
        t0 = s0 if t0 is None or s0<t0 else t0; t1 = s1 if t1 is None or s1>t1 else t1
        u = sum(x.output_tokens for x in L.stats.model_usage.values()); tok += u; n += 1; mc = L.plan.config.max_connections
        per.append(u)
    m=(t1-t0).total_seconds()/60
    print(f"{d.split('capability/')[1]:40s} models={n} conn={mc} ok={ok} wall_min={m:6.1f} out_tok={tok:9d} tok/s={tok/(m*60):7.0f} tok/model={tok//n}")
