"""CLI: python -m pipeline.audit {run, report, codecheck, items} (see the package docstring)."""
from __future__ import annotations

import argparse
import json

from .common import OUT_ROOT


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pipeline.audit")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="audit batches (explore -> sweep), or --pass2")
    r.add_argument("--run", default="pilot1", help="run id: results/audit/<run>/")
    r.add_argument("--kind", required=True, choices=["sft_rows", "served_cases"])
    r.add_argument("--batches", type=int, default=1, help="how many batches to run now")
    r.add_argument("--budget-usd", type=float, required=True, help="stop when this run's logged spend reaches it")
    r.add_argument("--batch-size", type=int, default=25)
    r.add_argument("--chunk", type=int, default=5, help="items per auditor call")
    r.add_argument("--workers", type=int, default=5)
    r.add_argument("--k-stop", type=int, default=3, help="zero-new-pattern batches before sweep mode")
    r.add_argument("--seed", type=int, default=7)
    r.add_argument("--pass2", action="store_true", help="re-audit batches done with an older checklist")
    r.add_argument("--no-curator", action="store_true")
    cu = sub.add_parser("curate", help="one curator step now (reopens explore if the checklist grows)")
    cu.add_argument("--run", default="pilot1")
    cu.add_argument("--kind", required=True, choices=["sft_rows", "served_cases"])
    cu.add_argument("--budget-usd", type=float, required=True)
    lk = sub.add_parser("link-check", help="engineer step: attach a codecheck function to a pattern (new version)")
    lk.add_argument("--run", default="pilot1")
    lk.add_argument("--pattern", required=True)
    lk.add_argument("--check", required=True)
    lk.add_argument("--llm-off", action="store_true", help="the auditor stops looking for it")
    lk.add_argument("--why", default="")
    p = sub.add_parser("report")
    p.add_argument("--run", default="pilot1")
    c = sub.add_parser("codecheck")
    c.add_argument("--run", default="pilot1")
    c.add_argument("--kinds", nargs="+", default=["served_cases", "sft_rows"])
    i = sub.add_parser("items", help="count auditable items, or print one rendered item")
    i.add_argument("--kind", required=True, choices=["sft_rows", "served_cases"])
    i.add_argument("--show", default=None, help="item id to render")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        from .loop import run
        run(a.run, a.kind, a.batches, a.budget_usd, batch_size=a.batch_size, chunk=a.chunk, workers=a.workers,
            k_stop=a.k_stop, seed=a.seed, pass2=a.pass2, no_curator=a.no_curator)
    elif a.cmd == "curate":
        from .loop import curate_now
        print(json.dumps(curate_now(a.run, a.kind, a.budget_usd), indent=1, ensure_ascii=False))
    elif a.cmd == "link-check":
        from .loop import link_check
        print("checklist version", link_check(a.run, a.pattern, a.check, a.llm_off, a.why))
    elif a.cmd == "report":
        from .report import write_report
        print(write_report(a.run))
    elif a.cmd == "codecheck":
        from .codecheck import run_all
        s = run_all(OUT_ROOT / a.run, tuple(a.kinds))
        print((OUT_ROOT / a.run / "codecheck" / "codecheck.md").read_text())
    elif a.cmd == "items":
        from . import items as I
        its = I.list_items(a.kind)
        if a.show:
            print(I.render(next(x for x in its if x["id"] == a.show)))
        else:
            from collections import Counter
            print(json.dumps({"n": len(its), "split": Counter(x["split"] for x in its),
                              "arm": Counter(x["arm"] for x in its)}, indent=1))


if __name__ == "__main__":
    main()
