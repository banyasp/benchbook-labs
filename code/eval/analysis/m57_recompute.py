"""M57: re-run the val analysis scripts behind M49-M54 and the paper's val numbers on the rescored samples
(allpairs-scoring-v5; v5.1 since M59), WITHOUT touching their usual outputs (docs/figures, results/distance, the m50/m53
reports): every file a script writes (Path.write_text, Figure.savefig) is redirected into
results/pairs-v1/eval-val/rescore-r122/recomputed/<script>/<file name>, and its stdout is saved there as stdout.txt.
The old outputs stay where they are (they are the allpairs-scoring-v4 versions).

M59 (2026-12-15, asterisk convention, eval.analysis.loosened): the scripts run twice, as scored (v5.1, into
recomputed/) and with every loosened reply scored by the v5 rule (`--strict`: samples.jsonl rows read through
loosened.strict_view, into recomputed-strict/). Then every number in a recomputed .md/.txt output that differs between
the two gets a trailing "*" in recomputed/, with the strict line quoted in a footnote at the end of the file, and
recomputed/LOOSENED.md lists every differing output (JSON and figures included: they are not marked inline).
The previous recomputed/ is copied to rescore-r122/versions/recomputed-<ts>/ first.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.m57_recompute            (both variants + marking)
    PYTHONPATH=code .venv/bin/python -m eval.analysis.m57_recompute m50_gen3_compare   (only some scripts)
(matplotlib is in .venv; read-only use)
"""
from __future__ import annotations

import builtins
import contextlib
import io
import json
import os
import re
import runpy
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "results/pairs-v1/eval-val/rescore-r122"
OUT = BASE / "recomputed"
OUT_STRICT = BASE / "recomputed-strict"
SCRIPTS = [  # module, argv
    ("eval.analysis.m50_gen3_compare", []),
    ("eval.analysis.m50_distinguished", []),
    ("eval.analysis.m53_epoch_compare", []),
    ("eval.analysis.m49_trained_alone", []),
    ("eval.analysis.m49_distance_plot", []),
    ("eval.analysis.m49_distance_binned", []),
    ("eval.analysis.m49_distance_extra", []),
    ("eval.nocase_ref_reply", ["score"]),
]
NUM = re.compile(r"[-+−]?\d+(?:\.\d+)?")


def strict_open_factory(real_open):
    """builtins.open that serves every samples.jsonl read through loosened.strict_view (the v5 rule)."""
    from eval.analysis.loosened import strict_view

    def _open(file, mode="r", *a, **k):
        if isinstance(file, (str, Path)) and str(file).endswith("samples.jsonl") and "r" in mode and "b" not in mode:
            with real_open(file, mode, *a, **k) as f:
                lines = [json.dumps(strict_view(json.loads(l)), ensure_ascii=False) + "\n" if l.strip() else l
                         for l in f]
            return io.StringIO("".join(lines))
        return real_open(file, mode, *a, **k)
    return _open


def run_scripts(out: Path, only: set, strict: bool):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.figure import Figure
    real_write, real_bytes, real_save, real_open = Path.write_text, Path.write_bytes, Figure.savefig, builtins.open
    for mod, argv in SCRIPTS:
        if only and mod.split(".")[-1] not in only:
            continue
        d = out / mod.split(".")[-1]
        d.mkdir(parents=True, exist_ok=True)
        redirected = []

        def to_d(p):
            p = Path(p)
            if str(p.resolve()).startswith(str(out)):
                return p
            redirected.append(str(p))
            return d / p.name

        Path.write_text = lambda self, *a, **k: real_write(to_d(self), *a, **k)          # noqa: E731
        Path.write_bytes = lambda self, *a, **k: real_bytes(to_d(self), *a, **k)         # noqa: E731
        Figure.savefig = lambda self, fname, *a, **k: real_save(self, to_d(fname), *a, **k)  # noqa: E731
        if strict:
            builtins.open = strict_open_factory(real_open)
        buf = io.StringIO()
        old_argv, old_cwd = sys.argv, os.getcwd()
        sys.argv = [mod] + argv
        try:
            os.chdir(ROOT / "code")          # the scripts' documented working directory
            with contextlib.redirect_stdout(buf):
                runpy.run_module(mod, run_name="__main__")
            status = "ok"
        except SystemExit as e:
            status = f"exit {e.code}"
        except Exception as e:                                   # noqa: BLE001
            status = f"{type(e).__name__}: {e}"
        finally:
            sys.argv = old_argv
            os.chdir(old_cwd)
            Path.write_text, Path.write_bytes, Figure.savefig = real_write, real_bytes, real_save
            builtins.open = real_open
        real_write(d / "stdout.txt", buf.getvalue())
        real_write(d / "redirected.txt", "\n".join(redirected) + "\n")
        print(f"{mod}{' (strict)' if strict else ''}: {status}; {len(redirected)} outputs redirected to {d}")


def mark_line(a: str, b: str) -> str | None:
    """Line a (as scored) with a trailing '*' on every number that differs from line b (strict); None if equal.
    If the two lines do not have the same number tokens in the same places, the whole line is marked."""
    if a == b:
        return None
    na, nb = NUM.findall(a), NUM.findall(b)
    if len(na) != len(nb) or NUM.sub("#", a) != NUM.sub("#", b):
        return a + "  \\*"
    out, last, i = [], 0, 0
    for m in NUM.finditer(a):
        out.append(a[last:m.end()])
        if m.group(0) != nb[i]:
            out.append("\\*")
        last, i = m.end(), i + 1
    out.append(a[last:])
    return "".join(out)


def mark_outputs(only: set) -> list[str]:
    from eval.analysis.loosened import FOOTNOTE
    report = []
    for mod, _ in SCRIPTS:
        name = mod.split(".")[-1]
        if only and name not in only:
            continue
        d, ds = OUT / name, OUT_STRICT / name
        for f in sorted(d.iterdir()):
            fs = ds / f.name
            if f.name in ("redirected.txt",) or not fs.exists():
                continue
            if f.suffix in (".md", ".txt"):
                la, lb = f.read_text().splitlines(), fs.read_text().splitlines()
                if la == lb:
                    continue
                notes, new = [], []
                if len(la) != len(lb):
                    new = la + ["", f"\\* this output differs from the strict (v5-rule) run in line count; see "
                                    f"{fs.relative_to(BASE)}"]
                    report.append(f"- `{name}/{f.name}`: differs (line count); strict copy `{fs.relative_to(BASE)}`")
                else:
                    for i, (a, b) in enumerate(zip(la, lb)):
                        m = mark_line(a, b)
                        new.append(a if m is None else m)
                        if m is not None:
                            notes.append(f"- line {i + 1} without loosened replies: `{b.strip()}`")
                    new += ["", FOOTNOTE, "", "Strict (v5-rule) values of the marked lines:", *notes]
                    report.append(f"- `{name}/{f.name}`: {len(notes)} line(s) marked")
                f.write_text("\n".join(new) + "\n")
            elif f.suffix in (".json", ".png"):
                same = f.read_bytes() == fs.read_bytes()
                if not same:
                    report.append(f"- `{name}/{f.name}`: includes loosened replies and differs from the strict run "
                                  f"(`{fs.relative_to(BASE)}`); not marked inline\\*")
    return report


def main():
    only = {a for a in sys.argv[1:] if not a.startswith("--")}
    if OUT.exists():
        shutil.copytree(OUT, BASE / "versions" / f"recomputed-{time.strftime('%Y%m%dT%H%M%S')}")
    run_scripts(OUT, only, strict=False)
    run_scripts(OUT_STRICT, only, strict=True)
    rep = mark_outputs(only)
    from eval.analysis.loosened import FOOTNOTE
    (OUT / "LOOSENED.md").write_text(
        "# Recomputed outputs that include loosened replies (allpairs-scoring-v5.1, M59)\n\n" + FOOTNOTE + "\n\n"
        "Each script ran twice: as scored (`recomputed/`) and with loosened replies scored by the v5 rule "
        "(`recomputed-strict/`). Outputs not listed are identical in both.\n\n" + ("\n".join(rep) or "(none differ)") + "\n")
    print("\n".join(rep) or "no output differs")


if __name__ == "__main__":
    main()
