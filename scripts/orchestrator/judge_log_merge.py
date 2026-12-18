#!/usr/bin/env python3
"""Keep firo's Jev call ledger (results/costs/judge-calls.jsonl) whole while eval clients run on GPU boxes.

v1 (2026-12-18, Claude revert-recovery subagent; docs/ops/revert-recovery-20261218.md). Background: up to
serve_and_run_local.sh v3, pull_back() rsynced each box's own results/costs/judge-calls.jsonl over firo's every 60 s, so
firo's ledger was whichever box synced last (reproduced: a 5-line firo ledger became the box's 3 lines).

The ledger has no per-call id (records: ts to the second, model, build, usage, seconds=null). Identical lines are
common and real (about 12% of lines repeat inside one box's own log; a few hundred lines are identical across two
boxes' disjoint logs), so a union de-duplicated by line content would drop real calls. This tool merges by LINEAGE:
each box writes only its own append-only log, so a box log is copied whole (never de-duplicated), and a clobbered
firo copy is split into "a prefix of some known log" + "firo's own appends after it".

  pull-box --box gpubox-3 --host 10.0.0.1 [--ssh "ssh -i KEY ..."]
      Called by serve_and_run_local.sh v4 pull_back. Under an flock: rsync the box's whole log to
      results/costs/boxes/<box>.judge-calls.jsonl (a mirror; the box's log is append-only), then, if an offset file
      results/costs/boxes/<box>.offset exists, append the mirror's complete lines past that offset to the ledger (one
      O_APPEND write) and advance the offset. With no offset file it only mirrors (a rebuild initializes offsets).
  rebuild --base F [--box NAME=F ...] [--extra F ...] [--firo F ...] --out F [--set-offsets]
      Union by lineage: base log + every --box log whole + every --extra log whole + firo's own lines from each --firo
      copy (the part after its longest prefix shared with a base/box/extra/known log). Lines are stably sorted by ts.
      Writes --out via a temp file + rename; when --out is the live ledger, bytes appended to the old file while the
      rebuild ran are carried over. --set-offsets writes results/costs/boxes/<box>.offset = size of each --box file
      (only meaningful when those files are the mirrors in results/costs/boxes/).
  watch --pids P1,P2 --dir D
      While old serve_and_run_local.sh (v3 and earlier) jobs still replace the ledger, save each superseded ledger
      inode's tail (see cmd_watch); stops when the pids have exited.
  own --dir D --log NAME=F ... --out F
      Firo's own lines from watch's segments (exact: the part after the bytes the segment shares with its box log).
  stats F ...
      Line count and summed usage.cost of each file.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = BOXDIR = LOCK = None


def set_root(root):
    global LEDGER, BOXDIR, LOCK
    r = Path(root) if root else ROOT
    LEDGER = r / "results" / "costs" / "judge-calls.jsonl"
    BOXDIR = r / "results" / "costs" / "boxes"
    LOCK = BOXDIR / ".lock"


def lines_of(path) -> list[bytes]:
    data = Path(path).read_bytes()
    out = data.split(b"\n")
    if out and out[-1] == b"":
        out.pop()
    elif out:                       # an incomplete last line (a write in progress) is left out
        out.pop()
    return out


def stats(lines: list[bytes]) -> tuple[int, float]:
    usd = 0.0
    for ln in lines:
        try:
            usd += float(((json.loads(ln).get("usage") or {}).get("cost")) or 0)
        except Exception:                                                   # noqa: BLE001
            pass
    return len(lines), usd


def common_prefix(a: list[bytes], b: list[bytes]) -> int:
    n = min(len(a), len(b))
    lo, hi = 0, n                    # prefixes are compared in chunks: first find the first differing line by bisection
    if n and a[:n] == b[:n]:
        return n
    while lo < hi:                   # invariant: a[:lo] == b[:lo]
        mid = (lo + hi + 1) // 2
        if a[lo:mid] == b[lo:mid]:
            lo = mid
        else:
            hi = mid - 1
    return lo


def firo_own(copy: list[bytes], known: dict[str, list[bytes]]) -> tuple[list[bytes], str, int]:
    """-> (lines after the longest prefix shared with a known log, that log's name, prefix length)."""
    best, name = 0, "-"
    for k, lines in known.items():
        p = common_prefix(copy, lines)
        if p > best:
            best, name = p, k
    return copy[best:], name, best


def add_segment(own: list[bytes], seg: list[bytes]) -> int:
    """Append seg to own, skipping the longest prefix of seg that is already own's suffix (two reads of one file)."""
    for k in range(min(len(own), len(seg)), 0, -1):
        if own[-k:] == seg[:k]:
            own.extend(seg[k:])
            return len(seg) - k
    own.extend(seg)
    return len(seg)


def ts_key(line: bytes) -> str:
    try:
        return json.loads(line).get("ts") or ""
    except Exception:                                                       # noqa: BLE001
        return ""


def write_atomic(out: Path, lines: list[bytes], carry_from_live: bool):
    """Write lines to out (temp + rename). If out is a live log, append whatever was written to the old inode after we
    read it (writers open it with "a" per call, so a line landing between our read and the rename goes to the old
    inode)."""
    old_fd = old_size = None
    if carry_from_live and out.exists():
        old_fd = os.open(out, os.O_RDONLY)
        old_size = os.fstat(old_fd).st_size
    tmp = out.with_name(out.name + f".tmp-merge-{os.getpid()}")
    with open(tmp, "wb") as f:
        f.write(b"".join(ln + b"\n" for ln in lines))
    st = out.stat() if out.exists() else None
    os.replace(tmp, out)
    carried = 0
    if old_fd is not None:
        time.sleep(0.5)
        size = os.fstat(old_fd).st_size
        if size > old_size:
            os.lseek(old_fd, old_size, 0)
            extra = os.read(old_fd, size - old_size)
            extra = extra[: extra.rfind(b"\n") + 1]
            if extra:
                fd = os.open(out, os.O_WRONLY | os.O_APPEND)
                os.write(fd, extra)
                os.close(fd)
                carried = extra.count(b"\n")
        os.close(old_fd)
    if st is not None:
        os.chmod(out, st.st_mode & 0o7777)
    return carried


def read_complete(path) -> tuple[bytes, int]:
    """(bytes up to the last newline, their length) of a file, read through one fd."""
    with open(path, "rb") as f:
        data = f.read()
    data = data[: data.rfind(b"\n") + 1]
    return data, len(data)


def split_lines(data: bytes) -> list[bytes]:
    out = data.split(b"\n")
    return out[:-1] if out and out[-1] == b"" else out


def cmd_rebuild(a):
    lk = None
    if not a.dry_run:                                       # hold the lock while reading mirrors and setting offsets
        BOXDIR.mkdir(parents=True, exist_ok=True)
        lk = open(LOCK, "a")
        fcntl.flock(lk, fcntl.LOCK_EX)
    base = lines_of(a.base)
    boxes, raw = {}, {"base": None}
    for spec in a.box or []:
        name, f = spec.split("=", 1)
        data, n = read_complete(f)
        boxes[name] = (Path(f), split_lines(data), n)
        raw[name] = data
    extras = {f: lines_of(f) for f in (a.extra or [])}
    known = {"base": base, **{n: v[1] for n, v in boxes.items()}, **extras}
    for f in a.known or []:
        data, _ = read_complete(f)
        known[f] = split_lines(data)
        raw[f] = data
    own: list[bytes] = []
    report = {"sources": {}}
    for f in a.own or []:                                                   # lines already known to be firo's own
        ls = lines_of(f)
        own.extend(ls)
        report["sources"][f"own:{f}"] = dict(zip(("lines", "usd"), stats(ls)))
    seg_end = {}                                                            # ino -> end byte covered by segments
    if a.segdir:
        if raw.get("base") is None:
            raw["base"] = Path(a.base).read_bytes()
        seg_own, rows = own_from_segments(a.segdir, {k: v for k, v in raw.items() if v is not None})
        own.extend(seg_own)
        metas = sorted(Path(a.segdir).glob("seg-*.json"))
        if metas:                               # only the LAST segment can be the live file (inode numbers get reused)
            m = json.loads(metas[-1].read_text())
            seg_end[m["ino"]] = m["end"]
        report["sources"]["segments"] = dict(zip(("lines", "usd"), stats(seg_own)), count=len(rows),
                                             unmatched=[r for r in rows if r["src"] == "-"][:5])
        (Path(a.segdir) / f"own-report-{int(time.time())}.json").write_text(json.dumps(rows, indent=1))
    live_read = None
    for f in a.firo or []:
        fd = os.open(f, os.O_RDONLY)
        ino = os.fstat(fd).st_ino
        with os.fdopen(fd, "rb") as fh:
            data = fh.read()
        data = data[: data.rfind(b"\n") + 1]
        if Path(f).resolve() == LEDGER.resolve():
            live_read = (ino, len(data))
        if ino in seg_end and len(data) >= seg_end[ino]:   # the watcher already saved this inode up to seg_end
            seg = split_lines(data[seg_end[ino]:]) if len(data) > seg_end[ino] else []
            name, p = f"segments(ino {ino})", seg_end[ino]
        else:
            copy = split_lines(data)
            seg, name, p = firo_own(copy, known)
        own.extend(seg)
        report["sources"][f"firo:{f}"] = {"ino": ino, "bytes": len(data), "prefix_of": name, "prefix": p,
                                          "own_tail": len(seg), "own_usd": stats(seg)[1]}
    report["sources"]["base"] = dict(zip(("lines", "usd"), stats(base)))
    for n, (f, ls, nb) in boxes.items():
        report["sources"][f"box:{n}"] = dict(zip(("lines", "usd"), stats(ls)), file=str(f), bytes=nb)
    for f, ls in extras.items():
        report["sources"][f"extra:{f}"] = dict(zip(("lines", "usd"), stats(ls)))
    report["sources"]["firo_own_total"] = dict(zip(("lines", "usd"), stats(own)))
    merged = base + [ln for _, ls, _ in boxes.values() for ln in ls] + [ln for ls in extras.values() for ln in ls] + own
    merged.sort(key=ts_key)                                                  # stable: equal ts keep source order
    out = Path(a.out)
    report["out"] = dict(zip(("lines", "usd"), stats(merged)), file=str(out))
    if not a.dry_run:
        is_live = out.resolve() == LEDGER.resolve()
        report["carried_from_live"] = write_atomic(out, merged, carry_from_live=is_live)
        if a.save_known:                                   # this rebuild's output as written (incl. carried lines)
            with open(out, "rb") as fh:
                Path(a.save_known).write_bytes(fh.read())
        if a.set_offsets:
            for n, (f, _, nb) in boxes.items():
                (BOXDIR / f"{n}.offset").write_text(str(nb) + "\n")
            report["offsets"] = {n: nb for n, (_, _, nb) in boxes.items()}
        lk.close()
    print(json.dumps(report, indent=1))


def cmd_pull_box(a):
    BOXDIR.mkdir(parents=True, exist_ok=True)
    mirror = BOXDIR / f"{a.box}.judge-calls.jsonl"
    off_f = BOXDIR / f"{a.box}.offset"
    with open(LOCK, "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        r = subprocess.run(["rsync", "-a", "-e", a.ssh, f"ubuntu@{a.host}:{a.remote}", str(mirror)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print(f"judge_log_merge pull-box {a.box}: rsync rc {r.returncode} {r.stderr.strip()[:200]}", file=sys.stderr)
            return 0 if "No such file" in r.stderr else r.returncode
        if not off_f.exists():
            return 0                                                        # mirror only until a rebuild sets offsets
        off = int(off_f.read_text().strip() or 0)
        size = mirror.stat().st_size
        if size < off:
            print(f"judge_log_merge pull-box {a.box}: box log shrank ({size} < offset {off}); not appending, "
                  f"rebuild needed", file=sys.stderr)
            return 3
        if size == off:
            return 0
        with open(mirror, "rb") as f:
            f.seek(off)
            chunk = f.read(size - off)
        chunk = chunk[: chunk.rfind(b"\n") + 1]
        if chunk:
            fd = os.open(LEDGER, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o664)
            os.write(fd, chunk)
            os.close(fd)
            tmp = off_f.with_name(off_f.name + ".tmp")
            tmp.write_text(str(off + len(chunk)) + "\n")
            os.replace(tmp, off_f)
    return 0


def cmd_watch(a):
    """Rescue firo's own ledger lines while old pull_back()s still replace the ledger with box copies.

    Each time the ledger's inode changes, the old inode's bytes from (its size when first seen - 64 KiB) to its end are
    saved as seg-<n>.bin with seg-<n>.json {start, first_size, end}. A later `own` step finds, for each segment, where it
    stops matching the box log it was copied from (box logs are append-only), so the firo-own part is exact even for
    lines appended before the watcher saw the new inode. Stops when every pid in --pids has exited (+15 s)."""
    d = Path(a.dir)
    d.mkdir(parents=True, exist_ok=True)
    pids = [int(x) for x in a.pids.split(",") if x]
    n = n0 = len(list(d.glob("seg-*.json")))
    fd = ino = None
    first = 0

    def close_seg():
        nonlocal n
        if fd is None:
            return
        end = os.fstat(fd).st_size
        start = max(0, first - (4 << 20 if n == n0 else 65536))   # the first inode was live before we started
        os.lseek(fd, start, 0)
        buf = b""
        while len(buf) < end - start:
            chunk = os.read(fd, end - start - len(buf))
            if not chunk:
                break
            buf += chunk
        (d / f"seg-{n:05d}.bin").write_bytes(buf)
        (d / f"seg-{n:05d}.json").write_text(json.dumps({"ino": ino, "start": start, "first_size": first, "end": end,
                                                          "saved": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}))
        n += 1
        os.close(fd)

    def alive():
        return [p for p in pids if Path(f"/proc/{p}").exists()]

    done_at = None
    while True:
        try:
            st = LEDGER.stat()
        except FileNotFoundError:
            time.sleep(a.poll)
            continue
        if st.st_ino != ino:
            close_seg()
            fd = os.open(LEDGER, os.O_RDONLY)
            ino, first = os.fstat(fd).st_ino, os.fstat(fd).st_size
        if not alive():
            done_at = done_at or time.time()
            if time.time() - done_at > 15:
                close_seg()
                print(json.dumps({"stopped": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "segments": n}))
                return 0
        time.sleep(a.poll)


def own_from_segments(seg_dir, logs: dict[str, bytes]) -> tuple[list[bytes], list[dict]]:
    """Firo-own lines of every saved segment: the bytes after the point where the segment stops matching the log it
    was copied from (the candidate log, at the same byte offsets, with the longest match)."""
    own: list[bytes] = []
    rows = []
    for meta in sorted(Path(seg_dir).glob("seg-*.json")):
        m = json.loads(meta.read_text())
        seg = meta.with_suffix(".bin").read_bytes()
        best, src = -1, "-"
        for name, data in logs.items():
            ref = data[m["start"]: m["start"] + len(seg)]
            k = _byte_prefix(seg, ref)
            if k > best:
                best, src = k, name
        if best < (m["first_size"] - m["start"]) // 2:      # no known log explains the copied part: count nothing
            rows.append({"seg": meta.stem, "src": "-", "match_bytes": best, "seg_bytes": len(seg), "own_lines": 0})
            continue
        cut = seg[:best].rfind(b"\n") + 1 if best < len(seg) else len(seg)
        tail = seg[cut:]
        ls = tail.split(b"\n")
        ls = ls[:-1]                                                         # complete lines only
        own.extend(ls)
        rows.append({"seg": meta.stem, "src": src, "match_bytes": best, "seg_bytes": len(seg), "own_lines": len(ls)})
    return own, rows


def _byte_prefix(a: bytes, b: bytes) -> int:
    n = min(len(a), len(b))
    lo, hi = 0, n
    if a[:n] == b[:n]:
        return n
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if a[lo:mid] == b[lo:mid]:
            lo = mid
        else:
            hi = mid - 1
    return lo


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("pull-box")
    p.add_argument("--box", required=True)
    p.add_argument("--host", required=True)
    p.add_argument("--ssh", default="ssh")
    p.add_argument("--remote", default="/home/ubuntu/benchbook-labs/results/costs/judge-calls.jsonl")
    p = sp.add_parser("rebuild")
    p.add_argument("--base", required=True)
    p.add_argument("--box", action="append", help="NAME=FILE, a box's own whole log")
    p.add_argument("--extra", action="append", help="another disjoint whole log (e.g. an API box's)")
    p.add_argument("--firo", action="append", help="a copy of firo's ledger (own lines = the part after a known prefix)")
    p.add_argument("--known", action="append", help="other logs a firo copy may start with (e.g. an earlier rebuild)")
    p.add_argument("--own", action="append", help="a file of lines known to be firo's own (e.g. watch's rescue output)")
    p.add_argument("--out", required=True)
    p.add_argument("--set-offsets", action="store_true")
    p.add_argument("--segdir", help="watch's segment dir: add firo's own lines found in the saved segments")
    p.add_argument("--save-known", help="save the written output here (a known log for later segment matching)")
    p.add_argument("--dry-run", action="store_true")
    p = sp.add_parser("watch")
    p.add_argument("--pids", required=True, help="comma-separated pids of old pull_back writers; stop when all exit")
    p.add_argument("--dir", required=True, help="where to keep the superseded ledger copies' tails")
    p.add_argument("--poll", type=float, default=0.2)
    p = sp.add_parser("own")
    p.add_argument("--dir", required=True, help="watch's segment dir")
    p.add_argument("--log", action="append", required=True, help="NAME=FILE: a log a segment may have been copied from")
    p.add_argument("--out", required=True)
    p = sp.add_parser("stats")
    p.add_argument("files", nargs="+")
    for q in sp.choices.values():
        q.add_argument("--root", help="repo root (default: this script's repo)")
    a = ap.parse_args(argv)
    set_root(getattr(a, "root", None))
    if a.cmd == "watch":
        return cmd_watch(a)
    if a.cmd == "pull-box":
        return cmd_pull_box(a)
    if a.cmd == "own":
        logs = {spec.split("=", 1)[0]: Path(spec.split("=", 1)[1]).read_bytes() for spec in a.log}
        own, rows = own_from_segments(a.dir, logs)
        Path(a.out).write_bytes(b"".join(ln + b"\n" for ln in own))
        print(json.dumps({"own_lines": len(own), "usd": stats(own)[1], "segments": rows}, indent=1))
        return 0
    if a.cmd == "rebuild":
        return cmd_rebuild(a)
    for f in a.files:
        n, usd = stats(lines_of(f))
        print(f"{f}\t{n}\t{usd:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
