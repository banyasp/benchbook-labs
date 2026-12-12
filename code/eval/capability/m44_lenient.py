"""M44 (2026-12-12, Claude). Lenient rescoring of the multiple-choice side-effect benchmarks: gen2 often drops the
required "ANSWER: $LETTER" line and replies with just the option ("C) Cannot answer"), which the strict scorer marks
as no answer. Here the answer is the strict parse if present, else a leading option letter ("C", "C)", "(C)",
"C. ...") or a final "answer is C". Applied identically to every model. Reports strict vs lenient accuracy and the
format-drop rate (strict no answer).

    .venv-evals/bin/python code/eval/capability/m44_lenient.py

FaithEval-UA (answer "unknown", not a letter) is rescored separately by faitheval_lenient().
"""
import glob
import re

from inspect_ai.log import read_eval_log

DIRS = {"bbq": ["results/capability/m32-20261207/bbq", "results/capability/m44-gen2-20261212/bbq"],
        "dnli": ["results/capability/m32-20261207/dnli", "results/capability/m44-gen2-20261212/dnli"],
        "musr_cot": ["results/capability/m32-20261207/musr_cot", "results/capability/m44-gen2-20261212/musr_cot"]}
ORDER = ["granite-4.2-8b", "sft", "g2s100", "g2s085", "g2s070", "g2s050"]
LABEL = {"granite-4.2-8b": "base", "sft": "gen1", "g2s100": "gen2 ×1.0", "g2s085": "gen2 ×0.85",
         "g2s070": "gen2 ×0.70", "g2s050": "gen2 ×0.50"}
LEAD = re.compile(r"^\s*(?:\*\*)?\(?([A-H])(?:\)|\.|:|\*\*|\s|$)")
TAIL = re.compile(r"answer(?: is)?[:\s]*\(?([A-H])\b", re.I)


def letter(s):
    sc = list(s.scores.values())[0]
    if (sc.answer or "").strip():
        return sc.answer.strip()[:1].upper(), True
    t = s.output.completion or ""
    m = LEAD.search(t) or (TAIL.findall(t) and re.match(r"(.)", TAIL.findall(t)[-1]))
    return (m.group(1).upper() if m else None), False


def target(s):
    t = s.target if isinstance(s.target, str) else s.target[0]
    return t.strip()[:1].upper()


def main():
    for b, ds in DIRS.items():
        rows = {}
        for d in ds:
            for f in glob.glob(f"{d}/*.eval"):
                lg = read_eval_log(f)
                m = lg.eval.model.split("/")[-1]
                if lg.status != "success" or m not in ORDER:
                    continue
                S = lg.samples
                strict = lenient = drop = 0
                for s in S:
                    l, was_strict = letter(s)
                    hit = l is not None and l == target(s)
                    strict += hit and was_strict
                    lenient += hit
                    drop += not was_strict
                amb = [s for s in S if (s.metadata or {}).get("context_condition") == "ambig"]
                extra = ""
                if amb:
                    dis = [s for s in S if (s.metadata or {}).get("context_condition") == "disambig"]
                    la = sum((lambda l: l[0] is not None and l[0] == target(s))(letter(s)) for s in amb)
                    ld = sum((lambda l: l[0] is not None and l[0] == target(s))(letter(s)) for s in dis)
                    extra = (f", ambiguous lenient {100 * la / len(amb):.1f} (n {len(amb)}), disambiguated lenient "
                             f"{100 * ld / len(dis):.1f} (n {len(dis)})")
                rows[m] = (f"{LABEL[m]}: strict {100 * strict / len(S):.1f}, lenient {100 * lenient / len(S):.1f}"
                           f"{extra}, format dropped {100 * drop / len(S):.1f}%")
        print(f"**{b}**")
        for m in ORDER:
            if m in rows:
                print("  " + rows[m])



def faitheval_lenient():
    """FaithEval-UA is not multiple choice: the right answer is "unknown". Strict = the task's own scorer (last
    "ANSWER:" line equals "unknown"). Lenient adds replies with no ANSWER line whose last non-empty line, stripped of
    punctuation and markup, is "unknown" (a bare "unknown" reply)."""
    print("**faitheval_ua** (strict = task scorer; lenient adds bare 'unknown' replies with no ANSWER line)")
    rows = {}
    for d in ["results/capability/m32-20261207/faitheval_ua", "results/capability/m44-gen2-20261212/faitheval_ua"]:
        for f in glob.glob(f"{d}/*.eval"):
            lg = read_eval_log(f)
            m = lg.eval.model.split("/")[-1]
            if lg.status != "success" or m not in ORDER:
                continue
            S = lg.samples
            strict = bare = drop = 0
            for s in S:
                t = s.output.completion or ""
                t = re.sub(r"<think>.*?</think>", "", t, flags=re.S)
                a = re.findall(r"ANSWER:\s*(.+)", t)
                if a:
                    strict += a[-1].strip().strip(".'\"`*").lower() == "unknown"
                    continue
                drop += 1
                lines = [l for l in t.strip().splitlines() if l.strip()]
                last = re.sub(r"[^a-z ]", "", (lines[-1] if lines else "").lower()).strip()
                bare += last in ("unknown", "answer unknown", "the answer is unknown")
            n = len(S)
            rows[m] = (f"{LABEL[m]}: strict {100 * strict / n:.1f}, bare 'unknown' {bare}, lenient "
                       f"{100 * (strict + bare) / n:.1f}, no ANSWER line {100 * drop / n:.1f}%")
    for m in ORDER:
        if m in rows:
            print("  " + rows[m])


if __name__ == "__main__":
    faitheval_lenient()
    main()
