"""M57: before/after tables for the allpairs-scoring-v5 rescore (R122 cache fix, eval lint, course fallback), the
diagnostics export, and the list of replies whose score changed (for reading).

Before = the run's newest versions/samples.*-before-rescore.jsonl whose rows are all allpairs-scoring-v4 (written by
`allpairs rescore` just before it overwrote samples.jsonl); after = samples.jsonl (allpairs-scoring-v5, or v5.1 since
2026-12-15). v5.1 (M59): the LOOSENED omitted-option-list course fallback; every count that includes such replies is
marked "*" with the loosened count and the number without them (eval.analysis.loosened), and changed-v51.jsonl lists
the replies whose score changed v5 -> v5.1 (the run's newest all-v5 copy in versions/).

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.m57_rescore_compare
Writes (results/pairs-v1/eval-val/rescore-r122/, box only):
  before-after.md / .json      per run x arm: n, correct, off-menu, no choice, parse failures (before -> after)
  changed.jsonl                every reply whose `correct` changed (with both sides' choice fields)
  diagnostics.jsonl            one row per scored reply (schema in measurements/M57-rescore-r122.md)
  diagnostics-summary.json     counts per model x arm x off-menu cause; LLM-repair secondary per model x arm
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from eval.analysis.loosened import FOOTNOTE, counts, is_loosened

ROOTS = [Path("results/pairs-v1/eval-val"), Path("results/pairs-v1/eval-val-rlready")]
OUT = Path("results/pairs-v1/eval-val/rescore-r122")
NOT_CASE = {"control"}
QUEUE_LOG = Path("logs/night-queue-20261214.log")
QUEUE_RUNS = ("qwensft", "sft-gen3s1")           # written by the night queue: used only once it logs "eval done <run>"
AFTER_VERSIONS = {"allpairs-scoring-v5", "allpairs-scoring-v5.1"}


def before_file(rd: Path, version: str = "allpairs-scoring-v4") -> Path | None:
    vs = sorted((rd / "versions").glob("samples.*-before-rescore.jsonl"), reverse=True)
    for v in vs:
        rows = [json.loads(l) for l in v.open() if l.strip()]
        if rows and all((r.get("scoring") or {}).get("version") == version for r in rows):
            return v
    return None


def queue_done(name: str) -> bool:
    return QUEUE_LOG.exists() and any(l.rstrip().endswith(f"eval done {name}") for l in QUEUE_LOG.open())


def runs():
    for root in ROOTS:
        for rd in sorted(root.iterdir()):
            if rd.name.startswith(QUEUE_RUNS) and not queue_done(rd.name):   # still being written
                continue
            sp = rd / "samples.jsonl"
            if not sp.exists():
                continue
            rows = [json.loads(l) for l in sp.open() if l.strip()]
            vs = {(r.get("scoring") or {}).get("version") for r in rows}
            if rows and len(vs) == 1 and vs <= AFTER_VERSIONS:
                yield rd, rows


def parse_fail(r) -> bool:
    """No usable verdict choice (the reply wrote none, or its verdict did not parse)."""
    return r.get("parsed_choice") in (None, "")


def stats(rows):
    n = len(rows)
    c = counts(rows)
    return {"n": n, "correct": c["k"], "loosened": c["L"], "loosened_correct": c["Lk"], "correct_strict": c["k_strict"],
            "off_menu": sum(1 for r in rows if r.get("off_menu")), "no_choice": sum(1 for r in rows if parse_fail(r)),
            "options_omitted_offmenu": sum(1 for r in rows if r.get("offmenu_cause") == "options_missing")}


def cell(s: dict) -> str:
    """'k (p)' with the asterisk convention (eval.analysis.loosened)."""
    if not s["n"]:
        return "-"
    out = f"{s['correct']} ({pct(s['correct'], s['n'])})"
    if s.get("loosened"):
        out += (f"\\* [{s['loosened']} loosened, {s['loosened_correct']} correct; without them {s['correct_strict']} "
                f"({pct(s['correct_strict'], s['n'])})]")
    return out


def pct(a, n):
    return f"{100 * a / n:.1f}" if n else "-"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    table, changed, changed51, diag = {}, [], [], []
    summ = defaultdict(Counter)
    llm = defaultdict(Counter)
    for rd, after in runs():
        bf = before_file(rd)
        before = {r["sample_id"]: r for r in map(json.loads, bf.open())} if bf else {}
        b5f = before_file(rd, "allpairs-scoring-v5")
        before5 = {r["sample_id"]: r for r in map(json.loads, b5f.open())} if b5f else {}
        run = str(rd.relative_to(Path("results/pairs-v1")))
        by_arm_a, by_arm_b = defaultdict(list), defaultdict(list)
        for r in after:
            if "correct_with_llm_repair" not in r:   # runs rescored before 03:22 UTC: a rejected repair left it unset
                r.update(correct_with_llm_repair=r.get("correct"), translated_choice_with_llm_repair=r.get("translated_choice"),
                         off_menu_with_llm_repair=r.get("off_menu"), offmenu_cause_with_llm_repair=r.get("offmenu_cause"))
            by_arm_a[r["phase"]].append(r)
            b = before.get(r["sample_id"])
            if b is not None:
                by_arm_b[r["phase"]].append(b)
                if b.get("correct") != r.get("correct"):
                    changed.append({"run": run, "sample_id": r["sample_id"], "arm": r["phase"], "x1": r["x1"],
                                    "x2": r.get("x2"), "gold": r.get("gold_choice"),
                                    "before": {k: b.get(k) for k in ("correct", "parsed_choice", "translated_choice",
                                                                     "off_menu")},
                                    "after": {k: r.get(k) for k in ("correct", "parsed_choice", "translated_choice",
                                                                    "off_menu", "offmenu_cause", "course_fallback",
                                                                    "eval_lint")},
                                    "raw_path": str(rd / r["raw_path"]), "details_path": str(rd / (r.get("details_path") or ""))})
            b5 = before5.get(r["sample_id"])
            if b5 is not None and (b5.get("correct") != r.get("correct") or is_loosened(r)):
                changed51.append({"run": run, "sample_id": r["sample_id"], "arm": r["phase"], "x1": r["x1"],
                                  "x2": r.get("x2"), "gold": r.get("gold_choice"),
                                  "v5": {k: b5.get(k) for k in ("correct", "parsed_choice", "translated_choice",
                                                                "off_menu", "offmenu_cause")},
                                  "v51": {k: r.get(k) for k in ("correct", "correct_without_loosened", "parsed_choice",
                                                                "translated_choice", "off_menu", "offmenu_cause",
                                                                "course_fallback", "loosened")},
                                  "raw_path": str(rd / r["raw_path"])})
            ps = r.get("parse_status") or {}
            if r.get("llm_repair"):
                for k in (r["llm_repair"].get("accepted") or []):
                    if ps.get(k) == "failed":
                        ps = {**ps, k: "llm_repair"}
            diag.append({"run": run, "model": rd.name, "arm": r["phase"], "relation_x1_x2": r.get("relation_x1_x2"),
                         "x1": r["x1"], "x2": r.get("x2"), "idx": r.get("idx"), "cell": r.get("cell"),
                         "correct": r.get("correct"), "correct_before": (before.get(r["sample_id"]) or {}).get("correct"),
                         "gold": r.get("gold_choice"), "parsed_choice": r.get("parsed_choice"),
                         "translated_choice": r.get("translated_choice"), "relation_label": r.get("model_relation"),
                         "off_menu": r.get("off_menu"), "offmenu_cause": r.get("offmenu_cause"),
                         "parse_status": ps, "eval_lint_steps": r.get("eval_lint"),
                         "format_repairs": r.get("format_repairs"),
                         "course_fallback": r.get("course_fallback"),
                         "course_fallback_accepted": bool((r.get("course_fallback") or {}).get("accepted")),
                         "course_fallback_rule": (r.get("course_fallback") or {}).get("rule")
                         or ("unparsed" if r.get("course_fallback") else None),
                         "loosened": r.get("loosened") or [], "correct_without_loosened":
                         r.get("correct_without_loosened", r.get("correct")),
                         "scoring": (r.get("scoring") or {}).get("version"),
                         "llm_repair": r.get("llm_repair"),
                         "llm_repair_status": (r.get("llm_repair") or {}).get("status"),
                         "correct_with_llm_repair": r.get("correct_with_llm_repair"),
                         "translated_choice_with_llm_repair": r.get("translated_choice_with_llm_repair"),
                         "raw_path": str(rd / r["raw_path"]),
                         "details_path": str(rd / r["details_path"]) if r.get("details_path") else None})
            summ[f"{run}|{r['phase']}"][r.get("offmenu_cause") or "translated"] += 1
            if is_loosened(r):
                summ[f"{run}|{r['phase']}"]["loosened_omitted_fallback"] += 1
            lc = llm[f"{run}|{r['phase']}"]
            lc["n"] += 1
            lc["correct"] += r.get("correct") == 1.0
            lc["correct_with_llm_repair"] += r.get("correct_with_llm_repair") == 1.0
            lc[f"llm_repair_{(r.get('llm_repair') or {}).get('status') or 'not_fired'}"] += 1
        arms = {}
        for arm in sorted(by_arm_a):
            arms[arm] = {"before": stats(by_arm_b.get(arm, [])), "after": stats(by_arm_a[arm])}
        case_a = [r for r in after if r["phase"] not in NOT_CASE]
        case_b = [b for r in after if r["phase"] not in NOT_CASE for b in [before.get(r["sample_id"])] if b]
        arms["ALL CASE ARMS"] = {"before": stats(case_b), "after": stats(case_a)}
        table[run] = {"before_file": str(bf) if bf else None, "v5_file": str(b5f) if b5f else None,
                      "scoring": sorted({(r.get("scoring") or {}).get("version") for r in after}), "arms": arms}
    (OUT / "before-after.json").write_text(json.dumps(table, indent=1))
    (OUT / "changed-v51.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in changed51))
    (OUT / "changed.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in changed))
    (OUT / "diagnostics.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in diag))
    (OUT / "diagnostics-summary.json").write_text(json.dumps(
        {"offmenu_cause_by_model_arm": {k: dict(v) for k, v in sorted(summ.items())},
         "llm_repair_by_model_arm": {k: dict(v) for k, v in sorted(llm.items())}}, indent=1))
    md = ["# M57/M59 rescore: allpairs-scoring-v4 -> v5.1, per run and arm (val)\n",
          "correct (%), off-menu, no choice (parse failure or no verdict choice). Before = allpairs-scoring-v4 as "
          "scored (\"-\" for runs first scored after the v5 change); after = allpairs-scoring-v5.1. Generated by "
          "`code/eval/analysis/m57_rescore_compare.py`. The random arm's `correct` here is against the answer key "
          "(the not_governed metric is the base no-case reference: see the M50 tables).\n",
          FOOTNOTE + "\n"]
    for run, t in table.items():
        md.append(f"\n## {run}\n\n| arm | n | correct before (v4) | correct after (v5.1) | Δ | off-menu before → after | no choice before → after |\n|---|---|---|---|---|---|---|")
        for arm, s in t["arms"].items():
            b, a = s["before"], s["after"]
            d = f"{a['correct'] - b['correct']:+d}" if b["n"] else "-"
            md.append(f"| {arm} | {a['n']} | {cell(b)} | {cell(a)} | {d}{'\\*' if a.get('loosened') else ''} | "
                      f"{b['off_menu'] if b['n'] else '-'} → {a['off_menu']} | "
                      f"{b['no_choice'] if b['n'] else '-'} → {a['no_choice']} |")
    (OUT / "before-after.md").write_text("\n".join(md) + "\n")
    print(f"{len(table)} runs, {len(diag)} replies, {len(changed)} changed v4 -> now, {len(changed51)} changed or "
          f"loosened v5 -> v5.1")


if __name__ == "__main__":
    main()
