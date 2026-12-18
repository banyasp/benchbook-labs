"""Shortcut-cue check for the results pack (Claude subagent, 2026-12-18). On test (Olmo: val), per model and candidate:
the share of readable choices that pick the LONGEST option and the share that pick option position 1, against the same
shares for the key (what a perfect scorer would show) and for chance (mean 1/n_options); and accuracy split by whether the
key is the longest option. A cue-follower would pick the longest / first option above the key's rate. No LLM.
    PYTHONPATH=code nice -n 10 .venv/bin/python -m eval.analysis.results_pack_cues -> results-pack/cues.json
"""
import json

from eval.analysis import results_pack_common as rc
from eval.analysis.results_pack import load


def main():
    out = {}
    for m, split in (("granite", "test"), ("qwen", "test"), ("llama", "test"), ("olmo", "val")):
        if not (rc.DATA / f"replies-{m}-{split}.jsonl").exists():
            continue
        c, _ = load(m, split)
        for k, code, lab, cc, nc, ad in rc.cands(m, split):
            s = c[(c.cond == cc) & c.choice.notna() & (c.arm != "random")].copy()
            s["tgt_longest"] = s.tgt_longest.astype(bool)
            s["choice_longest"] = s.choice_longest.astype(float)
            if s.empty:
                continue
            r = lambda x: round(100 * float(x), 1)
            row = {"n": int(len(s)), "choice_longest": r(s.choice_longest.mean()), "key_longest": r(s.tgt_longest.mean()),
                   "choice_pos1": r((s.choice_pos == 1).mean()), "key_pos1": r((s.tgt_pos == 1).mean()),
                   "chance": r(s.chance.mean()),
                   "acc_key_longest": r(s[s.tgt_longest].ok.mean()), "acc_key_not_longest": r(s[~s.tgt_longest].ok.mean())}
            for fam in ("F", "D"):
                f = s[s.fam == fam]
                row[f"{fam}_choice_longest"] = r(f.choice_longest.mean())
                row[f"{fam}_key_longest"] = r(f.tgt_longest.mean())
            out[f"{m}|{split}|{k}"] = row
    (rc.DATA / "cues.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, v)


if __name__ == "__main__":
    main()
