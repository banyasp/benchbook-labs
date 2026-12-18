#!/usr/bin/env python3
"""GPU-queue endgame projection (Claude, GPU-queue endgame subagent, 2026-12-18 ~12:20 AM ET). Read-only.

Projects when the running Olmo test parts and the queued work finish, when each box goes idle and stops, and the dollar
cost of the remaining GPU-box time, for three plans:
  new    : cap2p-* parts (<= ~1 h, longest first), cheap-first placement, --idle-min 10
  old    : the 7 cap2-* monoliths, old placement order (firo, gpubox-1, gpubox-2, gpubox-3..8), --idle-min 20
  drain  : cap2p-* parts on firo + the six g6e.xlarge only (gpubox-1/2 stop after their Olmo jobs), --idle-min 10
Each plan runs twice: capability durations at the LOWER and the UPPER bound of estimate_v3_8k.py (Granite token counts).

Inputs (all INFERRED estimates, see the md):
  running jobs  : docs/ops/orchestrator/state.json (start, box, GPU) + samples.jsonl lines vs expected lines
                  ((in-set cells + X1 controls) x k 4) -> linear ETA from the job's own rate since start
  pending Olmo  : expected lines / the median rate of the running Olmo parts + 5 min serve start
  capability    : per task lower / upper hours from code/eval/capability/m84_checks/estimate_v3_8k.py's rates,
                  + 0.1 h serve start per part (monolith: the M84 amendment-2 table)
  dispatch      : a freed GPU is refilled 2 min later (60 s tick + probe); a box stops idle-min + 2 min after its last
                  job ends (+ the pre-stop sync, ~1 min measured in dry-runs) and only when no job is pending
Prices: g6e.12xlarge $10.49/h, g6e.xlarge $1.861/h (us-east-1 on-demand list prices as given by main: ~$10.5, ~$1.9);
firo is always on and not counted.

    python3 scripts/orchestrator/endgame_projection.py [--now EPOCH] > docs/ops/gpu-queue-endgame-20261218.out.txt
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/home/ubuntu/benchbook-labs")
ET = ZoneInfo("America/New_York")
T = ROOT / "results/pairs-v1/eval-test"
CD = ROOT / "data/datasets/pairs-v1/backflip-repair"
PRICE = {"g6e.12xlarge": 10.49, "g6e.xlarge": 1.861}
BOXES = json.loads((ROOT / "docs/ops/boxes.json").read_text())
BOXES = {k: v for k, v in BOXES.items() if isinstance(v, dict)}


def hhmm(t: float) -> str:
    return dt.datetime.fromtimestamp(t, ET).strftime("%a %-I:%M %p")


def part_x1s(cells_file: Path, i: int, n: int) -> tuple[int, int]:
    cells = json.load(open(cells_file))
    x1s = sorted({c["x1"] for c in cells if c.get("in_set") is not False})
    lo, hi = (i - 1) * len(x1s) // n, i * len(x1s) // n
    keep = set(x1s[lo:hi])
    return sum(1 for c in cells if c["x1"] in keep and c.get("in_set") is not False), len(keep)


def lines(p: Path) -> int:
    try:
        with open(p, "rb") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


# --------------------------------------------------------------------------- capability task hours (estimate_v3_8k.py)
def cap_hours() -> dict[str, tuple[float, float]]:
    src = (ROOT / "code/eval/capability/m84_checks/estimate_v3_8k.py").read_text().split("# known-answer check 1")[0]
    g: dict = {}
    exec(src, g)                                                   # defines tok, Rsat, R1, f1, fmed (no prints)
    tok, Rsat, f1, fmed = g["tok"], g["Rsat"], g["f1"], g["fmed"]
    for t, (p, n) in dict(mmlu_pro=(0.301, 1000), gpqa_diamond=(0.69, 198), gsm8k=(0.04, 500)).items():
        tok[t] = tok[t] + p * n * (8192 - 4096)                    # as estimate_v3_8k.py
    return {t: (tok[t] / Rsat[t] / 3600, tok[t] / (Rsat[t] * f1.get(t, fmed)) / 3600) for t in tok}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--now", type=float, default=None)
    a = ap.parse_args()
    now = a.now or time.time()
    st = json.loads((ROOT / "docs/ops/orchestrator/state.json").read_text())["jobs"]
    print(f"# projection at {hhmm(now)} ET (state.json updated {json.loads((ROOT / 'docs/ops/orchestrator/state.json').read_text())['updated']})")

    # ---- running jobs: linear ETA
    run = []
    rates = []
    for jid, s in sorted(st.items()):
        if s.get("status") != "running":
            continue
        if "olmosft3b-v4min-m49" in jid:
            i, n = map(int, jid.rsplit("-p", 1)[1].split("of"))
            rd = T / f"olmosft3b-gen5-v4minB-r69h-p{i}of{n}"
            c, x = part_x1s(CD / "cells-test-m49.r69h-rf4.json", i, n)
            exp = (c + x) * 4
        elif jid == "t-lp1-v4-gen2dist-p1of1":
            rd = T / "llamasft-gen5p1-v4B-r69h-gen2dist-p1of1"
            exp = part_x1s(CD / "cells-test-gen2dist.r69h.json", 1, 1)[0] * 4
        else:
            print(f"!! unknown running job {jid}: assumed to end at its est_end")
            run.append((jid, s["box"], s["gpus"][0], s.get("est_end") or now)); continue
        done = lines(rd / "samples.jsonl")
        el = now - s["started"]
        rate = done / el if el > 0 else 0
        if "olmo" in jid:
            rates.append(rate)
        eta = now + (exp - done) / rate if rate > 0 else s.get("est_end", now)
        run.append((jid, s["box"], s["gpus"][0], eta))
        print(f"running {jid:34s} {s['box']:9s} gpu {s['gpus'][0]}  {done:4d}/{exp:4d}  {rate * 60:.2f}/min  ETA {hhmm(eta)}")
    r_med = statistics.median(rates)
    print(f"median Olmo rate {r_med * 60:.2f} lines/min (n={len(rates)})")

    # ---- pending Olmo parts (priority 80.5, file order)
    olmo = []
    for i in (15, 16):
        c, x = part_x1s(CD / "cells-test-m49.r69h-rf4.json", i, 16)
        olmo.append((f"t-olmosft3b-v4min-m49-p{i}of16", (c + x) * 4))
    for i in range(1, 5):
        olmo.append((f"t-olmosft3b-v4min-gen2dist-p{i}of4", part_x1s(CD / "cells-test-gen2dist.r69h.json", i, 4)[0] * 4))
    for i in (1, 2):                                               # --control-only on M's X1s: one control per X1, k 4
        olmo.append((f"t-olmosft3b-v4box-nocase-p{i}of2", part_x1s(CD / "cells-test-m49.r69h-rf4.json", i, 2)[1] * 4))
    olmo = [(j, e / r_med / 3600 + 5 / 60) for j, e in olmo]
    for j, h in olmo:
        print(f"pending {j:36s} {h:.2f} h (expected lines / median rate + 5 min)")

    # ---- capability work
    H = cap_hours()
    R8 = ["dnli", "bbq", "musr_cot", "faitheval_ua", "ifeval", "musr_op_cot", "musr_ta_cot", "gsm8k"]
    R3 = ["musr_op_cot", "musr_ta_cot", "gsm8k"]
    models = ["granite-4.2-8b", "gen5", "gen5p1", "qwen3.5-9b", "qwensft", "qwenp1", "llama-3.1-8b-instruct", "llamasft",
              "llamap1", "olmo-3-7b-instruct", "olmosft"]

    def parts(b):                                                  # b = 0 lower, 1 upper; priority order
        out = []
        for grp in (["mmlu_pro"], ["gpqa_diamond"], None):
            for m in models:
                ts = grp or (R3 if m == "gen5" else R8)
                out.append((f"cap2p-{m}-{'+'.join(ts) if grp else 'rest%d' % len(ts)}", sum(H[t][b] for t in ts) + 0.1))
        return out
    mono = [("cap2-granite-gen5", (3.1, 6.6)), ("cap2-granite-gen5p1", (1.7, 3.5)), ("cap2-qwen35", (3.3, 7.1)),
            ("cap2-qwen35-p1", (1.7, 3.5)), ("cap2-llama31", (3.3, 7.1)), ("cap2-llama31-p1", (1.7, 3.5)),
            ("cap2-olmo3b", (3.3, 7.1))]                           # M84 amendment 2 table (includes serve start)
    for b in (0, 1):
        print(f"capability GPU-h, {'lower' if b == 0 else 'upper'}: parts {sum(h for _, h in parts(b)):.1f} "
              f"({len(parts(b))} parts, {min(h for _, h in parts(b)):.2f}-{max(h for _, h in parts(b)):.2f} h each), "
              f"monoliths {sum(h[b] for _, h in mono):.1f}")

    # ---- simulation
    def sim(plan: str, b: int):
        idle_min = 20 if plan == "old" else 10
        gb = [k for k in BOXES if k.startswith("gpubox-")]
        order = ["firo"] + gb                                      # SCHED order
        if plan in ("new", "drain"):
            order = sorted(order, key=lambda x: 1 if BOXES[x]["gpus"] > 1 else 0)
        free = {}                                                  # (box, gpu) -> time free
        last_end = {bx: now for bx in BOXES}
        for bx in BOXES:
            for g in range(BOXES[bx]["gpus"]):
                free[(bx, str(g))] = now
        for jid, bx, g, eta in run:
            free[(bx, str(g))] = eta
            last_end[bx] = max(last_end[bx], eta)
        queue = list(olmo) + (parts(b) if plan != "old" else [(j, h[b]) for j, h in mono])
        placed = []
        could_until = {bx: now for bx in BOXES}                    # idle rule: up while a pending job could go there
        for jid, h in queue:
            allowed = [bx for bx in order if not (plan == "drain" and jid.startswith("cap") and BOXES[bx]["gpus"] > 1)]
            # list scheduling: the earliest-free GPU; ties broken by the placement order
            cand = sorted(((free[(bx, g)], allowed.index(bx), bx, g) for (bx, g) in free if bx in allowed))
            t0, _, bx, g = cand[0]
            t0 += 120
            free[(bx, g)] = t0 + h * 3600
            last_end[bx] = max(last_end[bx], t0 + h * 3600)
            for x in allowed:
                could_until[x] = max(could_until[x], t0)
            placed.append((jid, bx, g, t0, t0 + h * 3600))
        stops, cost = {}, 0.0
        for bx in BOXES:
            if bx == "firo":
                continue
            busy_until = max(last_end[bx], could_until[bx])
            stop = busy_until + (idle_min + 2 + 1) * 60
            stops[bx] = stop
            cost += (stop - now) / 3600 * PRICE[BOXES[bx]["type"]]
        end_all = max(e for *_, e in placed)
        return placed, stops, cost, end_all

    res = {}
    for plan in ("new", "old", "drain"):
        for b in (0, 1):
            placed, stops, cost, end_all = sim(plan, b)
            res[(plan, b)] = (stops, cost, end_all)
            print(f"\n## plan {plan}, capability {'lower' if b == 0 else 'upper'} bound: all work done {hhmm(end_all)} ET; "
                  f"remaining gpubox cost ${cost:,.0f}")
            olmo_end = max([e for j, *_, e in placed if "olmo" in j and not j.startswith("cap")] + [eta for *_, eta in run])
            print(f"  Olmo wave (running + pending Olmo parts) done {hhmm(olmo_end)} ET")
            for bx, t in sorted(stops.items(), key=lambda kv: kv[1]):
                print(f"  {bx:9s} ({BOXES[bx]['type']}) stops ~{hhmm(t)} ET  (${(t - now) / 3600 * PRICE[BOXES[bx]['type']]:,.0f})")
            big = [p for p in placed if BOXES[p[1]]["gpus"] > 1]
            print(f"  queued jobs placed on 4-GPU boxes: {len(big)}"
                  + (f"; the last ends {hhmm(max(p[4] for p in big))} ET" if big else ""))
    print("\n## summary (cost of gpubox time from now; firo excluded)")
    for plan in ("new", "old", "drain"):
        print(f"  {plan:5s}: lower ${res[(plan, 0)][1]:,.0f} (done {hhmm(res[(plan, 0)][2])}), "
              f"upper ${res[(plan, 1)][1]:,.0f} (done {hhmm(res[(plan, 1)][2])})")


if __name__ == "__main__":
    main()
