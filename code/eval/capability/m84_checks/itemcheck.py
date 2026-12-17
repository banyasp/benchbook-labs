# For each task: the mock run's (limit 2) sample ids + inputs vs the reference run's samples with the same id, and
# whether the mock's 2 ids are the reference's first 2 in order (same shuffle/limit -> same item set).
import glob, sys
from inspect_ai.log import read_eval_log
S = sys.argv[1]
ref = {'dnli':'m72-gen5-20261217/dnli','bbq':'m72-gen5-20261217/bbq','musr_cot':'m72-gen5-20261217/musr_cot',
       'faitheval_ua':'m72-gen5-20261217/faitheval_ua','ifeval':'m72-gen5-20261217/ifeval',
       'musr_op_cot':'m32-20261207/musr_op_cot','musr_ta_cot':'m32-20261207/musr_ta_cot',
       'gsm8k':'m29-20261206/gsm8k','mmlu_pro':'m29-20261206/mmlu_pro','gpqa_diamond':'m29-20261206/gpqa_diamond'}
def inp(s):
    return s.input if isinstance(s.input, str) else str([m.content for m in s.input])
for t, r in ref.items():
    m = read_eval_log(sorted(glob.glob(f'{S}/captest/{t}/*.eval'))[-1])
    R = read_eval_log(sorted(glob.glob(f'results/capability/{r}/*.eval'))[0])
    rid = {(x.id, x.epoch): x for x in R.samples}
    order = [x.id for x in R.samples]
    same = all((x.id, x.epoch) in rid and inp(rid[(x.id, x.epoch)]) == inp(x) for x in m.samples)
    print(f"{t:13s} mock ids {[x.id for x in m.samples]} in ref {r} with same input: {same}; ref n={len(R.samples)}; "
          f"mock task_args={m.eval.task_args} shuffle={m.eval.config.sample_shuffle} ref task_args={R.eval.task_args}")
