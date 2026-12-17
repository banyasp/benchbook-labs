import sys, glob, os
from datetime import datetime
from inspect_ai.log import read_eval_log
for d in sys.argv[1:]:
    for f in sorted(glob.glob(os.path.join(d, '*.eval'))):
        try:
            L = read_eval_log(f, header_only=True)
        except Exception as e:
            print(d, os.path.basename(f), 'ERR', e); continue
        st = L.stats
        s0 = datetime.fromisoformat(st.started_at) if st.started_at else None
        s1 = datetime.fromisoformat(st.completed_at) if st.completed_at else None
        dur = (s1 - s0).total_seconds()/60 if s0 and s1 else None
        acc = None
        if L.results and L.results.scores:
            sc = L.results.scores[0]
            acc = {k: round(v.value, 4) for k, v in sc.metrics.items()}
        ta = L.eval.task_args
        cfg = L.plan.config if L.plan else None
        toks = {m: (u.output_tokens) for m, u in (st.model_usage or {}).items()}
        print(f"{os.path.basename(d):22s} {L.eval.model.split('/')[-1]:16s} {L.status:9s} n={L.results.total_samples if L.results else None} "
              f"lim={L.eval.config.limit} shuf={L.eval.config.sample_shuffle} ep={L.eval.config.epochs} args={ta} "
              f"maxtok={cfg.max_tokens if cfg else None} start={st.started_at[:16] if st.started_at else None} min={dur and round(dur,1)} out_tok={toks} acc={acc}")
