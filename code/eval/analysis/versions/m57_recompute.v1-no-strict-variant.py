"""M57: re-run the val analysis scripts behind M49-M54 and the paper's val numbers on the rescored samples
(allpairs-scoring-v5), WITHOUT touching their usual outputs (docs/figures, results/distance, the m50/m53 reports):
every file a script writes (Path.write_text, Figure.savefig) is redirected into
results/pairs-v1/eval-val/rescore-r122/recomputed/<script>/<file name>, and its stdout is saved there as stdout.txt.
The old outputs stay where they are (they are the allpairs-scoring-v4 versions).

    PYTHONPATH=code .venv/bin/python -m eval.analysis.m57_recompute     (matplotlib is in .venv; read-only use)
"""
from __future__ import annotations

import contextlib
import io
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/pairs-v1/eval-val/rescore-r122/recomputed"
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


def main():
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.figure import Figure
    real_write, real_bytes, real_save = Path.write_text, Path.write_bytes, Figure.savefig
    only = set(sys.argv[1:])
    for mod, argv in SCRIPTS:
        if only and mod.split(".")[-1] not in only:
            continue
        d = OUT / mod.split(".")[-1]
        d.mkdir(parents=True, exist_ok=True)
        redirected = []

        def to_d(p):
            p = Path(p)
            if str(p.resolve()).startswith(str(OUT)):
                return p
            redirected.append(str(p))
            return d / p.name

        Path.write_text = lambda self, *a, **k: real_write(to_d(self), *a, **k)          # noqa: E731
        Path.write_bytes = lambda self, *a, **k: real_bytes(to_d(self), *a, **k)         # noqa: E731
        Figure.savefig = lambda self, fname, *a, **k: real_save(self, to_d(fname), *a, **k)  # noqa: E731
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
        real_write(d / "stdout.txt", buf.getvalue())
        real_write(d / "redirected.txt", "\n".join(redirected) + "\n")
        print(f"{mod}: {status}; {len(redirected)} outputs redirected to {d}")


if __name__ == "__main__":
    main()
