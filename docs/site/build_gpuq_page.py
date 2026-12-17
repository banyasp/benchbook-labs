"""GPU queue page from the LIVE orchestrator (Claude, 2026-12-16 ~8 PM ET; Peter's feedback relayed by main).

    python3 docs/site/build_gpuq_page.py --live      # regenerate docs/site/gpu-queue.html (then run docs/site/apply_nav.py)

Reads docs/ops/orchestrator/{jobs.yaml,state.json} (the queue, its running jobs and claims), simulates the rest of the
queue with the orchestrator's rules (priority order with backfill, 1-GPU jobs on gpubox-1/2 only, tracked reservations,
job / file / not_running deps, held jobs parked), and writes the page. Durations: each job's `est_hours` (jobs.yaml);
running jobs end at their `est_end`; tracked jobs (other agents) use the end times written below with their source.
Every future time is an estimate. Read-only on everything except docs/site/gpu-queue.html.
Template: docs/ops/gpu-queue-20261216/gpuq_live_template.html. Earlier static plans: docs/ops/gpu-queue-20261216/.
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import sys
import time
from zoneinfo import ZoneInfo

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
J = lambda *p: os.path.join(ROOT, *p)
ET = ZoneInfo("America/New_York")
NOW = time.time()
T0 = dt.datetime(2026, 12, 16, 19, 0, tzinfo=ET).timestamp()     # page time origin: Wed 7:00 PM ET
H = lambda ep: (ep - T0) / 3600.0
EP = lambda s: dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=ET).timestamp()
fmt = lambda h: dt.datetime.fromtimestamp(T0 + h * 3600, ET).strftime("%a %-I:%M %p")
GPUS = ["F", "G0", "G1", "G2", "G3", "H0", "H1", "H2", "H3"]
BOXG = {"gpubox-1": ["G0", "G1", "G2", "G3"], "gpubox-2": ["H0", "H1", "H2", "H3"]}
GID = lambda box, n: ("G" if box == "gpubox-1" else "H") + str(n)
TRAIN_END = EP("2026-12-16 21:49")  # gen5 training estimator (docs/ops/gpu-queue-20261216/train_eta.out; ratio 1.004 on a known run)
JEV = dict(min=0.00044, v4=0.00063, nc=0.00072)   # $/reply, docs/ops/gpu-queue-20261216/jev_per_read.out

# ---------- plain-English vocabulary
MODEL = {"base": "Granite 4.2 8B (base, untrained)", "sft": "Granite gen5 (our SFT of Granite 4.2 8B)",
         "qwenraw": "Qwen 3.5 9B (base, untrained)", "qwensft": "Qwen 3.5 9B (our SFT)", "olmoraw": "Olmo 3 7B (base, untrained)",
         "olmosft": "Olmo 3 7B (our SFT)", "llamaraw": "Llama 3.1 8B Instruct (base, untrained)", "llamasft": "Llama 3.1 8B (our SFT)", "g5": "Granite gen5 (our SFT of Granite 4.2 8B)", "qwenbase": "Qwen 3.5 9B (base, untrained)"}
PROMPT = {"v4": "detailed method + format instructions (P1)", "v4box": "short prompt with a verdict box (P0)",
          "v4min": "training prompt, one line (P0′, what gen5 was trained on)"}
ARMS_M = ("served: own case, neighbor, transfer, non-flip edit, cross-domain neighbor and non-flip, the three flip kinds, "
          "revised case, unrelated case")
ARMS_D = "served: distinguished cases and hard negatives (look-alike cases that should still be followed)"
PURPOSE = {
    "H1": "H1: does the detailed prompt alone help? (no case, untrained)",
    "H2": "H2: does a case alone help where the model should follow it? (short prompt, untrained)",
    "H3": "H3: does a case alone make the model copy it where it should depart? (short prompt, untrained)",
    "H4": "H4: does the detailed prompt plus a case start to tell flips apart? (untrained)",
    "H5": "H5: does training plus a case beat the detailed prompt plus a case?",
    "H6": "H6: does the detailed prompt still help a trained model? (run last)",
    "TAX": "Alignment tax: does training cost no-case accuracy or general skills?",
    "REF": "Reference: the trained model with its own training prompt (declared test read 1)",
    "QWEN": "Replication on Qwen 3.5 9B",
    "OLMO": "Replication on Olmo 3 7B",
    "LLAMA": "Replication on Llama 3.1 8B",
    "DRAFT": "Val results for the draft",
}
HYP = [("DRAFT", "Val results for the draft", "every Granite cell of the prompt × case × training cube on the validation set"),
       ("H1", "H1 · the detailed prompt alone", "detailed vs short prompt, no case, untrained model (P1C0T0 vs P0C0T0); no-case accuracy, expect > 0"),
       ("H2", "H2 · a case alone, should-follow arms", "case vs no case, short prompt, untrained (P0C1T0 vs P0C0T0); should-follow arms, expect > 0"),
       ("H3", "H3 · a case alone, should-depart arms", "case vs no case, short prompt, untrained (P0C1T0 vs P0C0T0); should-depart arms, expect < 0 (copying)"),
       ("H4", "H4 · prompt + case start to discern", "detailed vs short prompt, with a case, untrained (P1C1T0 vs P0C1T0); should-depart arms, expect > 0"),
       ("H5", "H5 · training + case beats prompt + case", "trained with short prompt vs untrained with detailed prompt, both with a case (P0C1T1 vs P1C1T0); should-depart arms, expect > 0"),
       ("H6", "H6 · the detailed prompt on a trained model", "detailed vs short prompt, trained, with a case (P1C1T1 vs P0C1T1); should-depart arms, two-sided; run last"),
       ("TAX", "Alignment-tax check", "trained vs untrained with no case, at both prompts (P0C0T1 vs P0C0T0, P1C0T1 vs P1C0T0) + the general capability suite"),
       ("REF", "gen5 with its training prompt (reference)", "trained model, one-line training prompt (P0′C1T1), declared test read 1"),
       ("QWEN", "Replication: Qwen 3.5 9B", "base and our SFT of Qwen, val and test"),
       ("OLMO", "Replication: Olmo 3 7B", "base and our SFT of Olmo, val and test"),
       ("LLAMA", "Replication: Llama 3.1 8B", "base and our SFT of Llama, val (gated on its smoke)")]


def cells_of(path):
    try:
        c = json.load(open(J(path)))
        c = c["cells"] if isinstance(c, dict) else c
        ins = [x for x in c if x.get("in_set", True)]
        return len(ins), len({x["x1"] for x in ins})
    except Exception:
        return None, None


def hyps_for(model, sc, case, split):
    """Which objectives a run feeds, from its model / prompt / case."""
    if model.startswith("llama"):
        return ["LLAMA"]
    m = "g" if model in ("base", "sft", "g5") else ("q" if model.startswith("qwen") else "o")
    trained = model in ("sft", "g5", "qwensft", "olmosft")
    if m == "q":
        return ["QWEN"]
    if m == "o":
        return ["OLMO"]
    hs = []
    if not trained and sc == "v4":
        hs += ["H1", "TAX"] if case != "case" else []
        hs += ["H4", "H5"] if case != "nocase" else []
    if not trained and sc == "v4box":
        hs += ["H1", "H2", "H3", "TAX"] if case != "case" else []
        hs += ["H2", "H3", "H4"] if case != "nocase" else []
    if trained and sc == "v4box":
        hs += ["TAX"] if case != "case" else []
        hs += ["H5", "H6"] if case != "nocase" else []
    if trained and sc == "v4":
        hs += ["TAX"] if case != "case" else []
        hs += ["H6"] if case != "nocase" else []
    if trained and sc == "v4min":
        hs += ["REF"]
    if split == "val":
        hs.append("DRAFT")
    return sorted(set(hs), key=[h[0] for h in HYP].index)


def cube(model, sc, case):
    p = {"v4": "P1", "v4box": "P0", "v4min": "P0′"}.get(sc, "?")
    t = "T1" if model in ("sft", "g5", "qwensft", "olmosft") else "T0"
    return {"case": f"{p}C1{t}", "nocase": f"{p}C0{t}", "both": f"{p}C1{t} + {p}C0{t}"}[case]


def describe_ev(args, env):
    """Parse `ev.sh RUN MODEL SCAFFOLD CELLS [--no-control|--control-only]` lines of a job."""
    runs = []
    for a in args or []:
        m = re.search(r"ev\.sh (\S+) (\S+) (\S+) (\S+)(.*)", a)
        if m:
            run, model, sc, cells, rest = m.groups()
            case = "nocase" if "--control-only" in rest else ("case" if "--no-control" in rest else "both")
            runs.append(dict(run=run, model=model, sc=sc, cells=cells, case=case))
    return runs


def info(j):
    """Plain-English description of an orchestrator or tracked job."""
    jid, env, args = j["id"], j.get("env") or {}, j.get("args") or []
    d = dict(model="-", prompt="-", case="-", data="-", purpose=[], cube="", replies=0, jev=0.0)
    mt = re.match(r"t-(base|g5|qwenbase|qwensft)-(v4box|v4min|v4)-(m49|gen2dist)-p(\d+)of(\d+)", jid)
    if mt:
        model, sc, cset, k, n = mt.groups()
        n = int(n)
        tot, x1 = cells_of(f"data/datasets/pairs-v1/backflip-repair/cells-test-{'m49.r69h-rf4' if cset == 'm49' else 'gen2dist.r69h'}.json")
        case = "both" if cset == "m49" else "case"
        cs = round((tot or 0) / n)
        d.update(model=MODEL[model], prompt=PROMPT[sc],
                 case=(ARMS_M + "; plus a no-case control on the same scenarios") if cset == "m49" else ARMS_D,
                 data=f"TEST set, frozen repaired cells (.r69h): part {k} of {n}, about {cs} of {tot} cells × 4 replies" + (f" + their no-case controls" if case == "both" else ""),
                 cube=cube(model, sc, case), split="test")
        d["purpose"] = hyps_for(model if model not in ("g5",) else "sft", sc, case, "test")
        d["replies"] = cs * 4 + ((x1 or 0) // n * 4 if case == "both" else 0)
        d["jev"] = round(d["replies"] * (JEV["v4"] if (sc == "v4" or model in ("base", "qwenbase")) else JEV["min"]), 2)
        return d
    runs = describe_ev(args, env)
    if runs:
        r0 = runs[0]
        model = r0["model"]
        parts, rep, jev, hs, cubes = [], 0, 0.0, [], []
        for r in runs:
            n, x1 = cells_of(r["cells"])
            split = "test" if "test" in r["cells"] else "val"
            what = ("changed (repaired) cells only" if "changed" in r["cells"] else "smoke sample" if "smoke" in r["cells"]
                    else "frozen repaired cells (.r69h)" if "r69h" in r["cells"] else "original cells")
            nr = (n or 0) * 4 if r["case"] != "nocase" else 0
            nr += (x1 or 0) * 4 if r["case"] != "case" else 0
            rep += nr
            jev += nr * (JEV["nc"] if r["case"] == "nocase" else JEV["v4"] if (r["sc"] == "v4" or model in ("base", "qwenraw", "olmoraw")) else JEV["min"])
            parts.append(f"{'VALIDATION' if split == 'val' else 'TEST'} set, {what}: {n} cells" + (f" ({x1} scenarios)" if r['case'] == 'nocase' else "") + " × 4 replies"
                         + (", no-case control included" if r["case"] == "both" else ", no case only" if r["case"] == "nocase" else ""))
            hs += hyps_for(model, r["sc"], r["case"], split)
            cubes.append(cube(model, r["sc"], r["case"]))
        arm = ARMS_D if "gen2dist" in r0["cells"] else ("served: the repaired flip and distinguished cells" if "changed" in r0["cells"] else ARMS_M)
        d.update(model=MODEL.get(model, model), prompt=PROMPT.get(r0["sc"], r0["sc"]),
                 case="no case" if all(r["case"] == "nocase" for r in runs) else arm + ("; plus a no-case control" if any(r["case"] == "both" for r in runs) else ""),
                 data="; ".join(parts), cube=" / ".join(dict.fromkeys(cubes)), purpose=sorted(set(hs), key=[h[0] for h in HYP].index),
                 replies=rep, jev=round(jev, 2), split="val")
        if jid == "qwen-base-val":
            d["data"] += "; then Qwen's no-case references for the test set and its own not_governed SFT targets for gen5 data"
        return d
    # other orchestrator jobs: training, data prep, holds
    low = jid.lower()
    mdl = "Qwen 3.5 9B" if "qwen" in low else "Olmo 3 7B" if "olmo" in low else "Llama 3.1 8B" if "llama" in low else "Ministral 3 8B" if "ministral" in low else "Granite 4.2 8B"
    d.update(model=mdl, purpose=["QWEN"] if "qwen" in low else ["OLMO"] if "olmo" in low else ["LLAMA"] if "llama" in low else [], split="train" if "train" in low else "prep")
    d["data"] = j.get("note") or "-"
    return d


def tracked_blocks():
    """Other agents' jobs: where they run and until when (sources in `src`)."""
    st = 0.0
    return [
        dict(id="trk-gen5-train", gpu="F", s=EP("2026-12-16 18:37"), e=TRAIN_END, kind="train", title="gen5 training (Granite, our SFT)",
             model="Granite gen5 (being trained)", prompt="-", case="-", data="2,183 training rows, 273 steps, 1 epoch", purpose=["DRAFT", "H5", "H6", "TAX", "REF"],
             src="end: estimator fit on gen4, checked on gen3-first-1ep (ratio 1.004); start 6:37:29 PM (logs/gen5-queue-20261216.log)",
             cmd="python -m training.sft_lora --config code/training/configs/sft_lora.v10-gen5-1ep.yaml ... --out results/sft/run-gen5", log="logs/run-gen5.log", owner="gen5 agent"),
        dict(id="trk-gen5-evals-firo", gpu="F", s=TRAIN_END, e=TRAIN_END + 5.8 * 3600, kind="val", title="gen5 val evals on firo (training prompt, box no-case, capability)",
             model="Granite gen5 (our SFT)", prompt="training prompt, one line (P0′); short prompt with verdict box (P0) for the no-case run",
             case="own case through unrelated (all .r69h arms) + distinguished/hard negatives; one run with no case", data="VALIDATION set, frozen repaired cells: m48 + control (2,164 replies), gen2dist (488), box no-case (300), revcomp, styleswap; capability suite (δ-NLI, BBQ, MuSR, FaithEval, IFEval)",
             purpose=["DRAFT", "TAX", "REF"], src="est.: 2,164/700 + 488/700 + 300/1,189 + 304/700 + 156/700 replies/h + 1.0 h capability (M44) ≈ 5.8 h",
             cmd="bash scripts/gen5_evals_20261217.sh", log="logs/eval-sft-gen5-v4minB-r69h*.log, results/capability/m72-gen5-20261217/", owner="gen5 agent", cube="P0′C1T1, P0′C0T1, P0C0T1"),
        dict(id="trk-box-r69h-gpu0", gpu="G0", s=NOW - 0.3 * 3600, e=EP("2026-12-16 20:30"), kind="val", title="Qwen base, short prompt, distinguished cells (box-prompt agent)",
             model="Qwen 3.5 9B (base, untrained)", prompt=PROMPT["v4box"], case=ARMS_D, data="VALIDATION set, gen2dist .r69h", purpose=["QWEN"],
             src="claim file on gpubox-1 GPU 0: expected release ~8:30 PM ET, hard stop 9:15 PM", cmd="box_r69h_gpubox.sh (box-prompt agent)", log="logs/box-r69h-20261216.log", owner="box-prompt agent", cube="P0C1T0"),
        dict(id="trk-gen5-evals-gpubox", gpu="G0", s=TRAIN_END, e=TRAIN_END + 3.6 * 3600, kind="val", title="gen5 val, detailed prompt, with and without a case (gpubox-1 GPU 0)",
             model="Granite gen5 (our SFT)", prompt=PROMPT["v4"], case=ARMS_M + "; plus a no-case control",
             data="VALIDATION set, frozen repaired cells (.r69h): 469 cells × 4 replies + 75 scenarios × 4 with no case", purpose=["DRAFT", "H6", "TAX"],
             src="est.: 1,876 replies at 570/h + 300 at 1,189/h + 0.1 h start ≈ 3.6 h (gen1-under-v4 rate)",
             cmd="bash scripts/gen5_evals_gpubox_20261217.sh (first run: sft-gen5-v4B-r69h)", log="logs/eval-sft-gen5-v4B-r69h.log", owner="gen5 agent", cube="P1C1T1 + P1C0T1"),
        dict(id="trk-gen5-evals-gpubox-cmp", gpu="G0", s=TRAIN_END + 3.6 * 3600, e=TRAIN_END + 9.0 * 3600, kind="val", title="gen5 vs gen4 comparison runs on the original cells (same script)",
             model="Granite gen5 (our SFT); then gen4 and gen3-first adapters", prompt=PROMPT["v4min"],
             case="original (pre-repair) cells: main arms + control, distinguished/hard negatives, revised compositions, style swaps; gen4 and gen3-first on the 53 repaired cells",
             data="VALIDATION set, original cells (comparison with earlier generations; not a cube cell on the frozen set)", purpose=[],
             src="est.: 2,184 + 536 + 304 + 156 replies at 700/h + 2 × 212 at 700/h ≈ 5.4 h; the orchestrator holds GPU 0 for this script until Thu 9:00 AM",
             cmd="bash scripts/gen5_evals_gpubox_20261217.sh (runs 2-7)", log="logs/gen5-evals-gpubox-20261217.log", owner="gen5 agent", cube=""),
        dict(id="trk-box-r69h-gpu1", gpu="G1", s=NOW - 0.3 * 3600, e=EP("2026-12-17 02:00"), kind="val", title="Granite base then Qwen base, short prompt, val (box-prompt agent)",
             model="Granite 4.2 8B (base, untrained), then Qwen 3.5 9B (base)", prompt=PROMPT["v4box"], case=ARMS_M + "; plus a no-case control",
             data="VALIDATION set, frozen repaired cells (.r69h), m48 + control", purpose=["DRAFT", "H1", "H2", "H3", "H4", "TAX", "QWEN"],
             src="claim file on gpubox-1 GPU 1: expected release ~2:00 AM ET (rough)", cmd="box_r69h_gpubox.sh (box-prompt agent)", log="logs/box-r69h-20261216.log", owner="box-prompt agent", cube="P0C1T0, P0C0T0"),
        dict(id="trk-qwen-kernels", gpu="G3", s=EP("2026-12-16 19:12"), e=EP("2026-12-16 21:00"), kind="smoke", title="Qwen fast-kernel test",
             model="Qwen 3.5 9B (benchmark only)", prompt="-", case="-", data="parity + 10-step training timings with and without kernels", purpose=["QWEN"],
             src="reservation until 9:00 PM ET (jobs.yaml)", cmd="bash scripts/qwen_kernels_gpubox.sh", log="logs/qwen-kernels-gpubox-20261216.log", owner="Qwen kernel agent", cube=""),
    ]


def simulate():
    Y = yaml.safe_load(open(J("docs/ops/orchestrator/jobs.yaml")))["jobs"]
    S = json.load(open(J("docs/ops/orchestrator/state.json")))
    sj = S["jobs"]
    order = {j["id"]: i for i, j in enumerate(Y)}
    blocks, end, held = [], {}, []
    free = {g: NOW for g in GPUS}
    for t in tracked_blocks():
        blocks.append(dict(t, status="running (other agent)" if t["s"] <= NOW else "queued (other agent)", tracked=True))
        free[t["gpu"]] = max(free[t["gpu"]], t["e"])
    end["trk-gen5-train"] = TRAIN_END
    end["trk-gen5-evals-gpubox"] = TRAIN_END + 9.0 * 3600
    end["trk-gen5-evals-firo"] = TRAIN_END + 5.8 * 3600
    for j in Y:
        s = sj.get(j["id"], {})
        if j.get("track"):
            if s.get("status") == "done":
                end[j["id"]] = NOW
            continue
        if s.get("status") == "done":
            end[j["id"]] = s.get("ended", NOW)
            if s.get("started") and s.get("box"):
                for g in s.get("gpus") or []:
                    blocks.append(dict(id=j["id"], gpu=GID(s["box"], g), s=s["started"], e=s.get("ended", NOW), status="done", job=j))
        elif s.get("status") in ("running", "retrying") and s.get("box"):
            e = max(s.get("est_end") or NOW, NOW + 60)
            for g in s.get("gpus") or []:
                gg = GID(s["box"], g)
                blocks.append(dict(id=j["id"], gpu=gg, s=s["started"], e=e, status="running", job=j))
                free[gg] = max(free[gg], e)
            end[j["id"]] = e
    pend = [j for j in Y if not j.get("track") and j["id"] not in end and not j.get("cancel")]
    for j in pend:
        if j.get("hold"):
            held.append(j)
    pend = [j for j in pend if not j.get("hold")]

    def ready_at(j):
        d = j.get("deps") or {}
        t = NOW
        for x in d.get("jobs") or []:
            if x not in end:
                return None
            t = max(t, end[x])
        for f in d.get("files") or []:
            if f.endswith("run-gen5/adapter/adapter_config.json") and not os.path.exists(J(f)):
                t = max(t, TRAIN_END)
            elif not os.path.exists(J(f)):
                return None
        if d.get("not_running"):
            t = max(t, TRAIN_END if NOW < TRAIN_END else NOW)
        if d.get("after_et"):
            t = max(t, EP(d["after_et"]))
        return t

    pend.sort(key=lambda j: (j["priority"], order[j["id"]]))
    stuck = []
    for _ in range(2000):
        if not pend:
            break
        # next start time: earliest moment some ready job can take a free GPU; pick by priority at that moment
        cands = []
        for j in pend:
            r = ready_at(j)
            if r is None:
                continue
            if int(j.get("gpus", 1)) == 0:
                cands.append((r, j, None))
                continue
            gs = [g for g in GPUS if g != "F"]
            box = j.get("box")
            if box in BOXG:
                gs = BOXG[box]
            if j.get("gpu_ids"):
                gs = [GID(box, x) for x in j["gpu_ids"]]
            g = min(gs, key=lambda g: (max(free[g], r), GPUS.index(g)))
            cands.append((max(free[g], r), j, g))
        if not cands:
            stuck = pend
            break
        tmin = min(c[0] for c in cands)
        c = min([c for c in cands if c[0] <= tmin + 1e-6], key=lambda c: (c[1]["priority"], order[c[1]["id"]]))
        t, j, g = c
        dur = float(j.get("est_hours") or 1.0) * 3600
        if g is None:
            end[j["id"]] = t + dur
        else:
            blocks.append(dict(id=j["id"], gpu=g, s=t, e=t + dur, status="planned", job=j))
            free[g] = t + dur
            end[j["id"]] = t + dur
        pend.remove(j)
    return blocks, end, held, stuck, S


def build():
    blocks, end, held, stuck, S = simulate()
    Y = {j["id"]: j for j in yaml.safe_load(open(J("docs/ops/orchestrator/jobs.yaml")))["jobs"]}
    jobs = {}
    for b in blocks:
        if b.get("tracked"):
            jj = dict(b)
            jj.update(segs=[[b["gpu"], H(b["s"]), H(b["e"])]], hours=round((b["e"] - b["s"]) / 3600, 2), jev=0, deps=[], est=b["src"], script=b["cmd"])
            jj.pop("job", None)
            jobs[b["id"]] = jj
            continue
        j = b["job"]
        if b["id"] not in jobs:
            inf = info(j)
            kind = ("train" if "train" in b["id"] else "test" if b["id"].startswith("t-") else "smoke" if "smoke" in b["id"] or "test-train" in b["id"]
                    else "prep" if (int(j.get("gpus", 1)) == 0 or "data" in b["id"] or "refs" in b["id"]) else "val")
            title = b["id"]
            jobs[b["id"]] = dict(id=b["id"], title=title, kind=kind, model=inf["model"], prompt=inf["prompt"], case=inf["case"], data=inf["data"],
                                 cube=inf["cube"], purpose=inf["purpose"], jev=inf["jev"], status=b["status"], owner=j.get("owner", "orchestrator"),
                                 est=f"{j.get('est_hours')} GPU-h per jobs.yaml est_hours" + (" (running: end = the orchestrator's est_end)" if b["status"] == "running" else ""),
                                 hours=float(j.get("est_hours") or 0) * int(j.get("gpus", 1) or 1), deps=list((j.get("deps") or {}).get("jobs") or []),
                                 depfiles=list((j.get("deps") or {}).get("files") or []), cmd=" ; ".join(j.get("args") or [j.get("command") or ""]) if (j.get("args") or j.get("command")) else (j.get("script") or "-"),
                                 script=j.get("script") or "-", log=f"logs/orch/{b['id']}.a<attempt>.log", note=j.get("note") or "", segs=[], priority=j.get("priority"))
        jobs[b["id"]]["segs"].append([b["gpu"], round(H(b["s"]), 3), round(H(b["e"]), 3)])
    for jj in jobs.values():
        jj["title"] = TITLE(jj)
    hyps = []
    for hid, title, con in HYP:
        ids = [k for k, v in jobs.items() if hid in v["purpose"] and v["status"] != "done"]
        val = [k for k in ids if jobs[k]["kind"] != "test"]
        tst = [k for k in ids if jobs[k]["kind"] == "test"]
        mx = lambda L: max((max(s[2] for s in jobs[k]["segs"]) for k in L), default=None)
        heldn = [h["id"] for h in held if hid in info(h)["purpose"] or (hid == "QWEN" and "qwen" in h["id"]) or (hid == "OLMO" and "olmo" in h["id"])]
        hyps.append(dict(id=hid, title=title, con=con, val=val, test=tst, val_eta=mx(val), test_eta=mx(tst), held=heldn))
    # boxes: last job + 20 min idle (orchestrator rule)
    last = {b: max((s[2] for v in jobs.values() for s in v["segs"] if s[0] in g), default=None) for b, g in BOXG.items()}
    launch = {"gpubox-1": EP("2026-12-16 18:27"), "gpubox-2": EP("2026-12-16 19:15")}
    boxes = {b: dict(last=last[b], stop=last[b] + 1 / 3, usd=round(((T0 + (last[b] + 1 / 3) * 3600) - launch[b]) / 3600 * 10.49264)) for b in BOXG if last[b] is not None}
    gh = round(sum((s[2] - max(s[1], H(NOW))) for v in jobs.values() for s in v["segs"] if s[2] > H(NOW) and v["status"] != "done"), 1)
    jev = round(sum(v["jev"] for v in jobs.values() if v["status"] != "done"), 1)
    G = graph(Y, S, end, jobs)
    D = dict(t0=T0 * 1000, now=H(NOW), graph=G, gen=dt.datetime.fromtimestamp(NOW, ET).strftime("%a %Y-%m-%d %-I:%M %p ET"),
             state_updated=S.get("updated", "?"), gpus=GPUS, jobs=list(jobs.values()), hyps=hyps, boxes=boxes, gh=gh, jev=jev,
             held=[dict(id=h["id"], hours=h.get("est_hours"), note=h.get("note") or "") for h in held],
             stuck=[dict(id=s["id"], why=json.dumps(s.get("deps"))) for s in stuck])
    tpl = open(J("docs/ops/gpu-queue-20261216/gpuq_live_template.html")).read()
    page = tpl.replace("{{DATA}}", json.dumps(D, separators=(",", ":")).replace("</", "<\\/")).replace("{{GEN}}", D["gen"]).replace("{{STATE}}", D["state_updated"])
    open(J("docs/site/gpu-queue.html"), "w").write(page)
    print("wrote docs/site/gpu-queue.html", D["gen"], "jobs", len(jobs), "GPU-h left", gh, "Jev", jev,
          {b: (fmt(v["last"]), fmt(v["stop"]), v["usd"]) for b, v in boxes.items()},
          {h["id"]: (fmt(h["val_eta"]) if h["val_eta"] is not None else None, fmt(h["test_eta"]) if h["test_eta"] is not None else None, h["held"][:3]) for h in hyps},
          "stuck", [s["id"] for s in stuck])


GATES = {"logs/GO-olmo": "Gate GO-olmo: opens when the Olmo smoke passes (the executor writes it)",
         "logs/GO-llama": "Gate GO-llama: opens when the Llama smoke passes (the executor writes it)",
         "results/sft/run-gen5/adapter/adapter_config.json": "gen5 adapter on disk: written when gen5 training ends"}
TRACK_TITLE = {"trk-gen5-train": "gen5 training (Granite, our SFT)", "trk-gen5-evals-firo": "gen5 val evals on firo (gen5 agent)",
               "trk-gen5-evals-gpubox": "gen5 val evals on gpubox-1 GPU 0 (gen5 agent)", "trk-box-smoke": "Short-prompt smoke (box-prompt agent)",
               "trk-box-r69h": "Short-prompt val runs, Granite and Qwen base (box-prompt agent)", "trk-olmo-smoke": "Olmo smoke, first try (Olmo agent)",
               "trk-qwen-kernels": "Qwen fast-kernel test (Qwen kernel agent)"}


def graph(Y, S, end, jobs):
    """Dependency digraph: jobs (test parts collapsed per read), gate files, processes waited on, outcomes."""
    import subprocess
    sj = S["jobs"]
    grp = lambda i: re.sub(r"-p\d+of\d+$", "", i)
    nodes, edges = {}, set()

    def status_of(j):
        st = (sj.get(j["id"]) or {}).get("status")
        if j.get("cancel"):
            return "cancelled"
        if j.get("hold") or st == "hold":
            return "held"
        if st in ("running", "retrying"):
            return "running"
        if st == "done":
            return "done"
        if st == "failed":
            return "failed"
        why = (sj.get(j["id"]) or {}).get("why") or ""
        if st == "pending" and "waiting for GPUs" in why:
            return "ready"
        return "blocked" if st in ("blocked", "pending") or why else "ready"

    for j in Y.values():
        gid = grp(j["id"]) if not j.get("track") else j["id"]
        st = status_of(j) if not j.get("track") else ((sj.get(j["id"]) or {}).get("status") or "running")
        st = {"pending": "ready"}.get(st, st)
        n = nodes.get(gid)
        if n is None:
            inf = info(j) if not j.get("track") else dict(model="-", prompt="-", case="-", data=(j.get("track") or {}).get("note") or "-", purpose=[], cube="", jev=0)
            tj = jobs.get(j["id"])
            title = TRACK_TITLE.get(j["id"]) or (re.sub(r" · part \d+/\d+$", "", tj["title"]) if tj else TITLE(dict(id=j["id"])))
            if gid != j["id"] and not tj:
                title = re.sub(r" · part \d+/\d+$", "", TITLE(dict(id=j["id"])))
            n = nodes[gid] = dict(id=gid, type="job", title=title, status=st, parts=[], model=inf["model"], prompt=inf["prompt"], case=inf["case"],
                                  data=inf["data"], cube=inf["cube"], purpose=list(inf["purpose"]), jev=0.0, hours=0.0, eta=None, owner=j.get("owner", "orchestrator"),
                                  note=j.get("note") or "", cmd=" ; ".join(j.get("args") or [j.get("command") or ""]) if (j.get("args") or j.get("command")) else (j.get("script") or "-"))
        n["parts"].append(dict(id=j["id"], status=st))
        n["jev"] += float(inf["jev"]) if not j.get("track") and (inf := info(j)) else 0.0
        n["hours"] += float(j.get("est_hours") or 0) * int(j.get("gpus", 1) or 1)
        e = end.get(j["id"])
        if e is not None:
            n["eta"] = max(n["eta"] or -1e9, H(e))
        for d in (j.get("deps") or {}).get("jobs") or []:
            edges.add((grp(d) if not Y.get(d, {}).get("track") else d, gid))
        for f in (j.get("deps") or {}).get("files") or []:
            fid = "file:" + f
            if fid not in nodes:
                ex = os.path.exists(J(f))
                nodes[fid] = dict(id=fid, type="file", title=GATES.get(f, "File " + f), status="done" if ex else "blocked", parts=[],
                                  eta=(H(TRAIN_END) if "run-gen5/adapter" in f and not ex else (H(NOW) if ex else None)), purpose=[], note=f)
            edges.add((fid, gid))
        for pat in (j.get("deps") or {}).get("not_running") or []:
            if "run-gen5" in pat and "sft_lora" in pat:
                edges.add(("trk-gen5-train", gid)); continue
            if "eval-test/base-v4B-r69h-p" in pat and any(k.startswith("t-base-v4-m49-p") for k in Y):
                edges.add(("t-base-v4-m49", gid)); continue
            m = re.search(r"eval-(?:val|test)/(\S+?) ?$", pat)
            pid = "proc:" + (m.group(1) if m else pat)
            if pid not in nodes:
                live = subprocess.run(["pgrep", "-f", pat], capture_output=True).returncode == 0
                nodes[pid] = dict(id=pid, type="proc", title="Waits until no process runs " + (m.group(1) if m else pat), status="running" if live else "done",
                                  parts=[], eta=None if live else H(NOW), purpose=[], note=pat)
            edges.add((pid, gid))
        if j.get("track") and (j["track"].get("done_file") in GATES):
            edges.add((j["id"], "file:" + j["track"]["done_file"]))
    for n in nodes.values():
        if n["type"] == "job" and len(n["parts"]) > 1:
            sts = [p["status"] for p in n["parts"]]
            n["done_parts"] = sum(s == "done" for s in sts)
            n["status"] = ("done" if all(s == "done" for s in sts) else "running" if "running" in sts else "failed" if "failed" in sts
                           else "held" if all(s == "held" for s in sts) else "ready" if "ready" in sts else "blocked")
            n["title"] += f" ({n['done_parts']}/{len(sts)} parts done)"
    # adapter file produced by training (file deps exist even where no job lists it as done_file)
    if "file:results/sft/run-gen5/adapter/adapter_config.json" in nodes and "trk-gen5-train" in nodes:
        edges.add(("trk-gen5-train", "file:results/sft/run-gen5/adapter/adapter_config.json"))
    for k in ("trk-gen5-evals-firo", "trk-gen5-evals-gpubox"):   # these scripts wait for the gen5 adapter
        if k in nodes and "file:results/sft/run-gen5/adapter/adapter_config.json" in nodes:
            edges.add(("file:results/sft/run-gen5/adapter/adapter_config.json", k))
    # tracked jobs' purposes (from the timeline's tracked blocks)
    tp = {"trk-gen5-train": ["DRAFT", "H5", "H6", "TAX", "REF"], "trk-gen5-evals-firo": ["DRAFT", "TAX", "REF"], "trk-gen5-evals-gpubox": ["DRAFT", "H6", "TAX"],
          "trk-box-r69h": ["DRAFT", "H1", "H2", "H3", "H4", "TAX", "QWEN"], "trk-qwen-kernels": ["QWEN"]}
    tend = {}
    for b in tracked_blocks():
        if b["id"].endswith("-cmp"):   # gen4-comparison runs after the frozen-cell run: not evidence for any outcome
            continue
        k = re.sub(r"-gpu\d$", "", b["id"])
        tend[k] = max(tend.get(k, -1e9), H(b["e"]))
    for k, v in tp.items():
        if k in nodes:
            nodes[k]["purpose"] = v
            if nodes[k]["status"] != "done":
                nodes[k]["eta"] = tend.get(k, nodes[k]["eta"])
    if "trk-gen5-evals-gpubox" in nodes:
        nodes["trk-gen5-evals-gpubox"]["note"] = ("ETA shown = its frozen-cell run (detailed prompt). The same script then runs gen4-comparison jobs on the "
                                                   "original cells until about " + fmt(H(end["trk-gen5-evals-gpubox"])) + "; the H6 test reads wait for the whole script.")
    for hid, title, con in HYP:
        oid = "out:" + hid
        ins = [n["id"] for n in nodes.values() if n["type"] == "job" and hid in (n.get("purpose") or []) and n["status"] != "cancelled"]
        etas = [nodes[i]["eta"] for i in ins]
        nodes[oid] = dict(id=oid, type="outcome", title=title, status="done" if ins and all(nodes[i]["status"] == "done" for i in ins) else "blocked",
                          eta=(max(etas) if etas and all(e is not None for e in etas) else None), parts=[], purpose=[hid], note=con, con=con)
        for i in ins:
            edges.add((i, oid))
    # drop cancelled jobs that nothing waits on (superseded placeholders, e.g. llama31-8b cancelled 8:15 PM ET)
    for k in [k for k, n in nodes.items() if n["status"] == "cancelled" and not any(a == k for a, b in edges)]:
        del nodes[k]
    # layering: longest path from sources
    preds = {k: [] for k in nodes}
    for a, b in edges:
        if a in nodes and b in nodes:
            preds[b].append(a)
    layer = {}

    def L(k, stack=()):
        if k in layer:
            return layer[k]
        if k in stack:
            return 0
        layer[k] = 0 if not preds[k] else 1 + max(L(p, stack + (k,)) for p in preds[k])
        return layer[k]
    for k in nodes:
        L(k)
    mxl = max(layer.values())
    for k, n in nodes.items():
        n["layer"] = mxl + 1 if n["type"] == "outcome" else layer[k]
    return dict(nodes=list(nodes.values()), edges=[[a, b] for a, b in sorted(edges) if a in nodes and b in nodes])


def TITLE(j):
    if j.get("tracked"):
        return j["title"]
    m = re.match(r"t-(base|g5|qwenbase|qwensft)-(v4box|v4min|v4)-(m49|gen2dist)-p(\d+)of(\d+)", j["id"])
    if m:
        who = {"base": "Granite base", "g5": "Granite gen5", "qwenbase": "Qwen base", "qwensft": "Qwen SFT"}[m.group(1)]
        pr = {"v4": "detailed prompt", "v4box": "short box prompt", "v4min": "training prompt"}[m.group(2)]
        return f"TEST · {who} · {pr} · {'main arms' if m.group(3) == 'm49' else 'distinguished + hard negatives'} · part {m.group(4)}/{m.group(5)}"
    t = {"basepatch": "Granite base · detailed prompt · val patch (repaired flip cells)", "g5-v4-gen2dist-val": "Granite gen5 · detailed prompt · val, distinguished + hard negatives",
         "g5-v4box-val-m48": "Granite gen5 · short box prompt · val, main arms (with case)", "g5-v4box-val-gen2dist": "Granite gen5 · short box prompt · val, distinguished + hard negatives",
         "qwen-base-val": "Qwen base · detailed prompt · val patch + test references + SFT targets", "qwen-gen5-data": "Qwen · build its gen5 training data (CPU)",
         "qwen-sft-train": "Qwen · SFT on gen5 data", "qwen-sft-val": "Qwen SFT · val", "olmo-baseval": "Olmo base · detailed prompt · val",
         "olmo-refs-targets": "Olmo · no-case references + SFT targets", "olmo-gen5-data": "Olmo · build its gen5 training data (CPU)",
         "olmo-sft-train": "Olmo · SFT on gen5 data", "olmo-sft-val": "Olmo SFT · val", "olmo-smoke-r69h": "Olmo · smoke (20 cells)"}
    return t.get(j["id"], j["id"])


if __name__ == "__main__":
    # 2026-12-17 ~12:40 PM ET (main's architecture, Peter 12:25 PM ET): gpu-queue.html is now a static renderer of
    # docs/site/gpu-queue-data.json. `--live` builds that data file (the old HTML writer is kept as build() /
    # --legacy-html, and in versions/build_gpuq_page.v2-hardcoded-9gpu-before-data-split.py). Refresh = this, then
    # publish ONLY gpu-queue-data.json. This module's info()/TITLE()/HYP are imported by build_gpuq_data.py.
    if "--legacy-html" in sys.argv:
        build(); sys.exit(0)
    if "--live" not in sys.argv:
        print(__doc__); sys.exit(2)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_gpuq_data
    build_gpuq_data.build()
