"""Guard for Haiku P0 (box) API runs (M83, main's rule, message received before 11:45 AM ET on 2026-12-17): every 60 s, count the answered and
blocked (RefusalError) attempts of the last 5 minutes over every haiku55-v4boxB-r69h* run (val and test); if blocked
exceeds 2% of attempts (with at least 20 attempts in the window), stop every Haiku P0 process (chains and direct runs)
and print PAUSE. Prints a status line every 10 minutes. Counts only (no correctness field is read).

    nohup python3 scripts/haiku_p0_guard.py >> logs/haiku-p0-guard.log 2>&1 &
"""
import glob
import json
import os
import signal
import subprocess
import time

ROOT = "/home/ubuntu/benchbook-labs"
RUNS = sorted(glob.glob(f"{ROOT}/results/pairs-v1/eval-*/haiku55-v4boxB-r69h*"))
WIN, LIMIT, MIN_N = 300, 0.02, 20


def et():
    return subprocess.run(["date", "+%a %Y-%m-%d %I:%M:%S %p ET"], env={**os.environ, "TZ": "America/New_York"},
                          capture_output=True, text=True).stdout.strip()


def window(now):
    a = b = 0
    for run in glob.glob(f"{ROOT}/results/pairs-v1/eval-*/haiku55-v4boxB-r69h*"):
        for name, is_block in (("samples.jsonl", False), ("errors.jsonl", True)):
            p = f"{run}/{name}"
            if not os.path.exists(p):
                continue
            with open(p) as f:
                for line in f:
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if now - r.get("ts", 0) > WIN:
                        continue
                    if is_block:
                        b += r.get("error", "").startswith("RefusalError")
                    else:
                        a += 1
    return a, b


def pause():
    pids = subprocess.run(["pgrep", "-f", "api_baselines_r69h.sh haiku55 P0|eval-(val|test)/haiku55-v4boxB-r69h"],
                          capture_output=True, text=True).stdout.split()
    sids = set()
    for pid in pids:
        try:
            sids.add(os.getsid(int(pid)))
        except ProcessLookupError:
            pass
    for sid in sids:
        subprocess.run(["pkill", "-TERM", "-s", str(sid)])
    return pids


def main():
    last = 0
    while True:
        now = time.time()
        a, b = window(now)
        n = a + b
        if n >= MIN_N and b / n > LIMIT:
            pids = pause()
            print(f"{et()} PAUSE Haiku P0: last 5 min answered {a} blocked {b} ({100 * b / n:.1f}%) > 2%; "
                  f"stopped pids {pids}", flush=True)
            return
        if now - last >= 600:
            print(f"{et()} ok: last 5 min answered {a} blocked {b}", flush=True)
            last = now
        time.sleep(60)


if __name__ == "__main__":
    main()
