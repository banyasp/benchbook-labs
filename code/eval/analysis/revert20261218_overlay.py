"""Run a module or script with repo writes redirected into an overlay dir and repo reads logged.

    python overlay.py OVERLAY_DIR LOG [--head-copies] -m module args...
    python overlay.py OVERLAY_DIR LOG [--head-copies] script.py args...

- Writes (open in w/a/x/+ mode, os.replace/rename targets) under the repo go to OVERLAY_DIR/<rel path>; the repo is
  never written.
- Reads under the repo come from OVERLAY_DIR/<rel> when that exists (so a chain of steps sees its own outputs), else
  from the repo.
- --head-copies: reads of the 1,757 reverted files come from revert-recovery-20261218/firo-HEAD-copies/ instead (the
  state every analysis between 10:39 PM ET and the restore saw).
- LOG gets one line per repo read: R <path> (or H <path> when served from the HEAD copy).
"""
import builtins
import io
import os
import runpy
import sys

REPO = "/home/ubuntu/benchbook-labs/"
OV = os.path.abspath(sys.argv[1]) + "/"
LOG = sys.argv[2]
args = sys.argv[3:]
HEAD = False
if args and args[0] == "--head-copies":
    HEAD, args = True, args[1:]
REC = "/home/ubuntu/revert-recovery-20261218/"
REVERTED = set(open(REC + "reverted-tracked.txt").read().split()) if HEAD else set()
reads = []
_open, _osopen, _replace, _rename = builtins.open, os.open, os.replace, os.rename


def _abs(p):
    if isinstance(p, int):
        return None
    return os.path.abspath(os.fsdecode(p))


def mapw(p):
    a = _abs(p)
    if a and a.startswith(REPO):
        o = OV + a[len(REPO):]
        os.makedirs(os.path.dirname(o), exist_ok=True)
        return o
    return p


def mapr(p):
    a = _abs(p)
    if a and a.startswith(REPO):
        rel = a[len(REPO):]
        o = OV + rel
        if os.path.exists(o):
            return o
        if rel in REVERTED:
            reads.append("H\t" + rel)
            return REC + "firo-HEAD-copies/" + rel
        reads.append("R\t" + rel)
    return p


def _is_w(mode):
    return any(c in mode for c in "wax+")


def open_(file, mode="r", *a, **k):
    return _open(mapw(file) if _is_w(mode) else mapr(file), mode, *a, **k)


def osopen(path, flags, *a, **k):
    w = flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND)
    return _osopen(mapw(path) if w else mapr(path), flags, *a, **k)


def replace(src, dst, *a, **k):
    return _replace(mapr(src), mapw(dst), *a, **k)


def rename(src, dst, *a, **k):
    return _rename(mapr(src), mapw(dst), *a, **k)


builtins.open = io.open = open_
os.open, os.replace, os.rename = osopen, replace, rename

import atexit  # noqa: E402


@atexit.register
def _dump():
    with _open(LOG, "w") as f:
        f.write("\n".join(sorted(set(reads))) + "\n")


if args[0] == "-m":
    sys.argv = [args[1]] + args[2:]
    runpy.run_module(args[1], run_name="__main__", alter_sys=True)
else:
    sys.argv = args
    sys.path.insert(0, os.path.dirname(os.path.abspath(args[0])))
    runpy.run_path(args[0], run_name="__main__")
