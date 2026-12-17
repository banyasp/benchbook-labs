#!/usr/bin/env python3
"""Writes the INITIAL docs/ops/orchestrator/jobs.yaml from the 9-GPU plan (docs/ops/gpu-queue-20261216.md, tiers A-I)
(Claude, GPU-queue executor, 2026-12-16). After the first write, edit jobs.yaml directly (add / cancel / hold jobs);
re-running this refuses to overwrite unless --force (the old file is then kept in docs/ops/orchestrator/versions/).

Priorities: lower = sooner. 1-9 tracked (other agents), 10-19 tier A val, 20-29 tier B, 30-39 tier C test (Granite H1-H5
+ declared read 1), 40-44 tier E (Qwen test), 45 tier D (H6, last of the primary), 50+ F-I (held placeholders).
Test reads are split by X1 into 1-GPU parts (scripts/test_once_runbook.sh PART=i/n -> run <stem>-p<i>of<n>).
"""
import shutil
import sys
import time
from pathlib import Path

import yaml

ROOT = Path("/home/ubuntu/benchbook-labs")
OUT = ROOT / "docs/ops/orchestrator/jobs.yaml"
B = "data/datasets/pairs-v1/backflip-repair"
V = "results/sft/gen5/val-r69h"
EVV = "results/pairs-v1/eval-val"
GRANITE = {"MODEL": "ibm-granite/granite-4.2-8b", "NAME": "granite-4.2-8b"}
QWEN = {"MODEL": "Qwen/Qwen3.5-9B", "NAME": "qwen3.5-9b"}
OLMO = {"MODEL": "allenai/Olmo-3-7B-Instruct", "NAME": "olmo-3-7b-instruct"}
GEN5 = {**GRANITE, "LORA": "results/sft/run-gen5/adapter", "LORA_NAME": "sft"}
GEN5_READY = {"files": ["results/sft/run-gen5/adapter/adapter_config.json"],
              "not_running": ["training.sft_lora.*run-gen5"]}
SR = "scripts/orchestrator/serve_and_run.sh"
EV = "bash scripts/orchestrator/ev.sh"
jobs = []


def track(id, pri, owner, **t):
    jobs.append({"id": id, "priority": pri, "owner": owner, "track": t})


def gpu(id, pri, env, cmds, est, deps=None, box="any", gpus=1, retries=2, progress=None, hold=False, note=None):
    j = {"id": id, "priority": pri, "owner": "orchestrator", "gpus": gpus, "box": box, "script": SR, "args": cmds,
         "env": env, "est_hours": est, "max_retries": retries}
    if deps: j["deps"] = deps
    if progress: j["progress"] = progress
    if hold: j["hold"] = True
    if note: j["note"] = note
    jobs.append(j)


def local(id, pri, command, est, deps=None, retries=1, hold=False, note=None):
    j = {"id": id, "priority": pri, "owner": "orchestrator", "gpus": 0, "command": command, "est_hours": est,
         "max_retries": retries}
    if deps: j["deps"] = deps
    if hold: j["hold"] = True
    if note: j["note"] = note
    jobs.append(j)


def test_parts(prefix, pri, read, stem, env, n_m49, n_g2d, est_m49, est_g2d, deps=None, hold=False, note=None):
    for which, n, est in (("m49", n_m49, est_m49), ("gen2dist", n_g2d, est_g2d)):
        s = stem + ("-r69h" if which == "m49" else "-r69h-gen2dist")
        for i in range(1, n + 1):
            run = f"{s}-p{i}of{n}"
            gpu(f"{prefix}-{which}-p{i}of{n}", pri, env, [f"PART={i}/{n} bash scripts/test_once_runbook.sh {read} {which}"],
                est, deps=deps, hold=hold, note=note,
                progress=[f"results/pairs-v1/eval-test/{run}/samples.jsonl", f"logs/eval-test-{run}.log"])


# ---- tracked: other agents' jobs (read-only; reserve their GPUs) ----
track("trk-gen5-train", 1, "gen5 agent", pgrep="training.sft_lora.*run-gen5",
      done_file="results/sft/run-gen5/adapter/adapter_config.json", note="firo GPU (never scheduled by the orchestrator)")
track("trk-gen5-evals-firo", 2, "gen5 agent", pgrep="gen5_evals_20261217.sh", done_when_gone=True)
track("trk-gen5-evals-gpubox", 3, "gen5 agent", pgrep="gen5_evals_gpubox_20261217", done_when_gone=True,
      reserve={"box": "gpubox-1", "gpus": [0]}, reserve_until_et="2026-12-17 09:00")
track("trk-box-smoke", 4, "box-prompt agent", pgrep="box_smoke_gpubox.sh",
      done_file="results/pairs-v1/eval-val/box-smoke-20261216.json", reserve={"box": "gpubox-1", "gpus": [1]})
track("trk-box-r69h", 5, "box-prompt agent", pgrep="box_r69h_gpubox.sh", done_when_gone=True,
      reserve={"box": "gpubox-1", "gpus": [0, 1]}, reserve_until_et="2026-12-17 06:00",
      note="base-v4boxB-r69h (+gen2dist on GPU 0 until 9:15 PM), qwenraw-v4boxB-r69h(+gen2dist): plan's base v4box VAL jobs",
      release_log=["logs/box-r69h-20261216.log", "all done; GPU 1 released"])
track("trk-olmo-smoke", 6, "Olmo agent", pgrep="olmo3_smoke_gpubox.sh",
      done_file=f"{EVV}/olmoraw-v4B-smoke20-r69g/format-smoke.json", reserve={"box": "gpubox-1", "gpus": [2]})
track("trk-qwen-kernels", 7, "Qwen kernel agent", pgrep="qwen_kernels", done_when_gone=True,
      reserve={"box": "gpubox-1", "gpus": [3]}, reserve_until_et="2026-12-16 21:00")

# ---- tier A: Granite val for the draft ----
gpu("basepatch", 10, GRANITE, [
    f"{EV} {EVV}/base-v4B-r69hpatch base v4 {V}/cells-val-m48-changed.json",
    f"{EV} {EVV}/base-v4B-r69hpatch-gen2dist base v4 {V}/cells-val-gen2dist-changed.json --no-control"], 0.8,
    progress=[f"{EVV}/base-v4B-r69hpatch*/samples.jsonl"])
gpu("g5-v4-gen2dist-val", 11, GEN5, [
    f"{EV} {EVV}/sft-gen5-v4B-r69h-gen2dist sft v4 {B}/cells-val-gen2dist.r69h.json --no-control"], 1.0,
    deps=GEN5_READY, progress=[f"{EVV}/sft-gen5-v4B-r69h-gen2dist/samples.jsonl"])
gpu("g5-v4box-val-m48", 12, GEN5, [
    f"{EV} {EVV}/sft-gen5-v4boxB-r69h sft v4box {B}/cells-val-m48.r69h.json --no-control"], 3.0,
    deps=GEN5_READY, progress=[f"{EVV}/sft-gen5-v4boxB-r69h/samples.jsonl"],
    note="P0C1T1 val (cube cell; option B withdrawn, amendment 2b); P0C0T1 val = firo's sft-gen5-v4boxB-nocase-r69h")
gpu("g5-v4box-val-gen2dist", 12, GEN5, [
    f"{EV} {EVV}/sft-gen5-v4boxB-r69h-gen2dist sft v4box {B}/cells-val-gen2dist.r69h.json --no-control"], 0.8,
    deps=GEN5_READY, progress=[f"{EVV}/sft-gen5-v4boxB-r69h-gen2dist/samples.jsonl"])

# ---- tier B: replication prerequisites ----
gpu("qwen-base-val", 20, QWEN, [
    f"{EV} {EVV}/qwenraw-v4B-r69hpatch qwenraw v4 {V}/cells-val-m48-changed.json",
    f"{EV} {EVV}/qwenraw-v4B-r69hpatch-gen2dist qwenraw v4 {V}/cells-val-gen2dist-changed.json --no-control",
    "mkdir -p results/nocase-ref/qwen3.5-9b/versions && cp -n results/nocase-ref/qwen3.5-9b/refs.jsonl "
    "results/nocase-ref/qwen3.5-9b/versions/refs.v1-val-only-20261216.jsonl; .venv/bin/python -m eval.nocase_ref run "
    f"--model qwen3.5-9b --tokenizer Qwen/Qwen3.5-9B --k 5 --workers 24 --cells {B}/cells-test-m49.r69h-rf4.json "
    f"--cells {B}/cells-test-random-m48.r69h.json >> logs/nocase-ref-qwen-test.log 2>&1 && "
    ".venv/bin/python -m eval.nocase_ref summary --model qwen3.5-9b >> logs/nocase-ref-qwen-test.log 2>&1",
    "G=results/sft/gen5-ng-qwen35; { [ -e $G/cells.json ] || .venv/bin/python -m pipeline.sft.onpolicy_swap prep "
    "--src results/sft/gen5 --run $G >> logs/gen5-ng-qwen35.log 2>&1; } && .venv/bin/python -m pipeline.sft.gen3_ng wv "
    "--run $G --model qwen3.5-9b --tokenizer Qwen/Qwen3.5-9B --workers 24 >> logs/gen5-ng-qwen35-wv.log 2>&1"], 1.2,
    progress=[f"{EVV}/qwenraw-v4B-r69hpatch*/samples.jsonl", "results/nocase-ref/qwen3.5-9b/refs.jsonl",
              "results/sft/gen5-ng-qwen35/wv.jsonl", "logs/gen5-ng-qwen35-wv.log", "logs/nocase-ref-qwen-test.log"],
    note="QPATCH + QREF (Qwen test no-case refs, gen5 not_governed targets from base Qwen)")
local("qwen-gen5-data", 21,
      "[ ! -e results/sft/gen5-qwen35 ] && .venv/bin/python -m pipeline.sft.onpolicy_swap assemble --src results/sft/gen5 "
      "--wv results/sft/gen5-ng-qwen35/wv.jsonl --out results/sft/gen5-qwen35 --tag qwen35 && PYTHONPATH=code "
      ".venv/bin/python -m training.retemplate --in results/sft/gen5-qwen35/sft.jsonl --tokenizer Qwen/Qwen3.5-9B "
      "--out results/sft/gen5-qwen35/golden.jsonl", 0.1, deps={"jobs": ["qwen-base-val"]})
jobs[-1]["command"] = "export PYTHONPATH=code; " + jobs[-1]["command"]
gpu("qwen-sft-train", 22, QWEN, [], 9.6, deps={"jobs": ["qwen-gen5-data"]}, hold=True,
    note="HOLD: needs the kernel agent's report (.venv-qwen or not) and a box-side training runner (not written yet)")
gpu("qwen-sft-val", 23, {**QWEN, "LORA": "results/sft/run-gen5-qwen35/adapter", "LORA_NAME": "qwensft"}, [
    f"{EV} {EVV}/qwensft-gen5-v4minB-r69h qwensft v4min {B}/cells-val-m48.r69h.json",
    f"{EV} {EVV}/qwensft-gen5-v4minB-r69h-gen2dist qwensft v4min {B}/cells-val-gen2dist.r69h.json --no-control",
    f"{EV} {EVV}/qwensft-gen5-v4boxB-r69h qwensft v4box {B}/cells-val-m48.r69h.json",
    f"{EV} {EVV}/qwensft-gen5-v4boxB-r69h-gen2dist qwensft v4box {B}/cells-val-gen2dist.r69h.json --no-control"], 5.8,
    deps={"jobs": ["qwen-sft-train"]}, hold=True, note="HOLD until qwen-sft-train exists")
gpu("olmo-baseval", 25, OLMO, [
    f"{EV} {EVV}/olmoraw-v4B-r69h olmoraw v4 {B}/cells-val-m48.r69h.json",
    f"{EV} {EVV}/olmoraw-v4B-r69h-gen2dist olmoraw v4 {B}/cells-val-gen2dist.r69h.json --no-control"], 3.5,
    deps={"jobs": ["trk-olmo-smoke"], "files": ["logs/GO-olmo"]}, progress=[f"{EVV}/olmoraw-v4B-r69h*/samples.jsonl"],
    note="Olmo queue v2 stage baseval on .r69h; gate logs/GO-olmo = smoke format checked (executor/main)")
gpu("olmo-refs-targets", 26, OLMO, [
    ".venv/bin/python -m eval.nocase_ref run --model olmo-3-7b-instruct --tokenizer allenai/Olmo-3-7B-Instruct --k 5 "
    f"--workers 24 --cells {B}/cells-val-m48.r69h.json --cells {B}/cells-test-m49.r69h-rf4.json "
    f"--cells {B}/cells-test-random-m48.r69h.json >> logs/nocase-ref-olmo3.log 2>&1",
    "G=results/sft/gen5-ng-olmo3; { [ -e $G/cells.json ] || .venv/bin/python -m pipeline.sft.onpolicy_swap prep "
    "--src results/sft/gen5 --run $G >> logs/gen5-ng-olmo3.log 2>&1; } && .venv/bin/python -m pipeline.sft.gen3_ng wv "
    "--run $G --model olmo-3-7b-instruct --tokenizer allenai/Olmo-3-7B-Instruct --workers 24 >> logs/gen5-ng-olmo3-wv.log 2>&1"],
    0.6, deps={"jobs": ["olmo-baseval"]}, progress=["results/nocase-ref/olmo-3-7b-instruct/refs.jsonl",
                                                    "results/sft/gen5-ng-olmo3/wv.jsonl", "logs/gen5-ng-olmo3-wv.log"])
local("olmo-gen5-data", 27,
      "export PYTHONPATH=code; [ ! -e results/sft/gen5-olmo3 ] && .venv/bin/python -m pipeline.sft.onpolicy_swap assemble "
      "--src results/sft/gen5 --wv results/sft/gen5-ng-olmo3/wv.jsonl --out results/sft/gen5-olmo3 --tag olmo3 && "
      ".venv/bin/python -m training.retemplate --in results/sft/gen5-olmo3/sft.jsonl --tokenizer allenai/Olmo-3-7B-Instruct "
      "--out results/sft/gen5-olmo3/golden.jsonl && .venv/bin/python -m training.retemplate --in results/sft/gen2/val/sft.jsonl "
      "--tokenizer allenai/Olmo-3-7B-Instruct --out results/sft/gen2-val-olmo3/golden.jsonl", 0.1,
      deps={"jobs": ["olmo-refs-targets"]})
gpu("olmo-sft-train", 28, OLMO, [], 3.5, deps={"jobs": ["olmo-gen5-data"]}, hold=True,
    note="HOLD: box-side training runner not written yet (config sft_lora.v11-olmo3-7b.yaml)")
gpu("olmo-sft-val", 29, {**OLMO, "LORA": "results/sft/run-gen5-olmo3/adapter", "LORA_NAME": "olmosft"}, [
    f"{EV} {EVV}/olmosft-gen5-v4minB-r69h olmosft v4min {B}/cells-val-m48.r69h.json",
    f"{EV} {EVV}/olmosft-gen5-v4minB-r69h-gen2dist olmosft v4min {B}/cells-val-gen2dist.r69h.json --no-control"], 4.0,
    deps={"jobs": ["olmo-sft-train"]}, hold=True)

# ---- tier C: Granite test (declared read 1 + H1-H5) ----
test_parts("t-base-v4", 30, "base-v4", "base-v4B", GRANITE, 8, 2, 4.4, 3.6)
test_parts("t-g5-v4min", 31, "gen5-v4min", "sft-gen5-v4minB", GEN5, 8, 2, 1.9, 1.6, deps=GEN5_READY)
test_parts("t-base-v4box", 32, "base-v4box", "base-v4boxB", GRANITE, 8, 2, 4.4, 3.6, deps={"jobs": ["trk-box-smoke"]},
           note="after the val box smoke (main 7:5x PM ET: passed, 0 loosened, 0 placeholder copies)")
test_parts("t-g5-v4box", 34, "gen5-v4box", "sft-gen5-v4boxB", GEN5, 8, 2, 1.9, 1.6, deps={"jobs": ["g5-v4box-val-m48"]},
           note="amendment 2b: declared, never skipped or substituted; after gen5's v4box val run")
# ---- tier E: Qwen test (amendment 1) ----
test_parts("t-qwenbase-v4", 40, "qwenbase-v4", "qwenraw-v4B", QWEN, 4, 1, 2.6, 2.0, deps={"jobs": ["qwen-base-val"]})
test_parts("t-qwensft-v4min", 41, "qwensft-v4min",
           "qwensft-v4minB", {**QWEN, "LORA": "results/sft/run-gen5-qwen35/adapter", "LORA_NAME": "qwensft"}, 4, 1, 3.0, 2.4,
           deps={"jobs": ["qwen-sft-val"]}, hold=True, note="HOLD until the Qwen retrain exists")
# ---- tier D: H6 last ----
test_parts("t-g5-v4", 45, "gen5-v4", "sft-gen5-v4B", GEN5, 8, 2, 2.4, 2.0,
           deps={"jobs": ["g5-v4-gen2dist-val", "trk-gen5-evals-gpubox"]}, note="H6 (last)")
# ---- tiers F-I: placeholders (held) ----
test_parts("t-qwenbase-v4box", 50, "qwenbase-v4box", "qwenraw-v4boxB", QWEN, 4, 1, 2.6, 2.0, hold=True,
           note="tier H replication; HOLD until main releases it")
for jid, pri, note in [("olmo-test", 52, "tier F: TEST base Olmo v4 + Olmo SFT v4min (runbook reads not written yet)"),
                       ("olmo-rest-of-cube", 54, "tier G: Olmo base v4box, SFT v4box, SFT v4 val"),
                       ("qwen-sft-v4-val", 55, "tier G: Qwen SFT v4 + control val"),
                       ("qwen-own-sampling", 56, "tier H: Qwen at its own sampling (R148 sensitivity)"),
                       ("capability-qwen-olmo", 57, "tier B: capability suite, base + SFT Qwen and Olmo"),
                       ("llama31-8b", 90, "tier I placeholder: Llama 3.1 8B Instruct (HF access approved; onboarding "
                                          "assigned by main; non-ChatML template, policy-models-v1 §6)"),
                       ("ministral3-8b", 91, "tier I placeholder: Ministral 3 8B")]:
    gpu(jid, pri, {}, [], 1.0, hold=True, note=note)

if __name__ == "__main__":
    if OUT.exists() and "--force" not in sys.argv:
        sys.exit(f"{OUT} exists; edit it directly (or --force, which keeps the old one in versions/)")
    if OUT.exists():
        (OUT.parent / "versions").mkdir(exist_ok=True)
        shutil.copy(OUT, OUT.parent / "versions" / f"jobs.{time.strftime('%Y%m%dT%H%M%S')}.yaml")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    head = ("# Orchestrator job queue (scripts/orchestrator/README.md). Generated once by scripts/orchestrator/make_jobs.py\n"
            "# from docs/ops/gpu-queue-20261216.md; edit HERE from now on. Lower priority = sooner. Add `cancel: true` to\n"
            "# cancel (a running job is killed), `hold: true` to park. Tracked jobs (owner != orchestrator) are read-only.\n")
    OUT.write_text(head + yaml.safe_dump({"jobs": jobs}, sort_keys=False, width=200))
    print(f"wrote {OUT}: {len(jobs)} jobs")
