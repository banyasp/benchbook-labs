"""GPU queue planner for the paper (2026-12-16). Deterministic list scheduling with backfill.
t = hours after Wed 2026-12-16 7:00 PM ET. Each job: hours = replies / rate + 0.1 h server start (INFERRED).
Usage: python3 gpuq.py selftest | python3 gpuq.py plan OUT.json
"""
import json, sys, datetime as dt

T0 = dt.datetime(2026, 12, 16, 19, 0)  # ET
SERVE = 0.1
# rates, replies per GPU-hour
R = dict(g_v4min=700, g_nc=1189, g_v4=570, g_base=300, g_base_nc=500, g_box=700, q_base=1139, q_sft=937, olmo=560)
RATE_SRC = dict(
    g_v4min="VERIFIED: sft-gen4-v4minB manifest, 2,184 replies in 11,231 s",
    g_nc="VERIFIED: sft-solo-v4minB-nocase manifest, 244 in 739 s",
    g_v4="INFERRED: gen1 under v4 (sft-final-v4B-gen2dist, 536 replies over 0.94 h of sample timestamps) carried to gen5",
    g_base="INFERRED: base-v4B-revcomp, 244 replies in 48.3 min (logs/revcomp-gpu.log); base Granite writes 3,442 tokens a reply vs SFT 2,355",
    g_base_nc="INFERRED: base case rate x 3,442/2,044 (case vs control completion tokens, base-v4B)",
    g_box="INFERRED: the v4min rate (research-design-v1 §6); the box smoke gives the real rate",
    q_base="VERIFIED: qwenraw-v4B manifest, 2,184 in 6,904 s",
    q_sft="VERIFIED: qwensft-v4minB manifest, 2,184 in 8,396 s",
    olmo="INFERRED: 1.25x Granite SFT time (policy-models-v1 §5.3)")
VAL_CASE, VAL_NC = 2364, 300      # .r69h in set: (469 + 122) x 4; 75 X1 x 4
TEST_CASE, TEST_NC = 11192, 1496  # .r69h in set: (2,251 + 547) x 4; 374 X1 x 4


def h(*parts):
    return round(sum(n / R[r] for n, r in parts) + SERVE, 2)


REPLIES = dict(BOXSMOKE=120, OLMOSMOKE=40, G5MAIN=2184, G5G2D=536, G5BOXNC=300, G5V4=2176, G5V4G2D=488, G5REV=304, G5STY=156,
               G5CHG=212, BASEBOX=2664, BASEPATCH=232, G5BOXC=2364, QSFTVAL=2664, QBASEBOX=2664, QSFTBOX=2664, QPATCH=232,
               OBASE=2664, OSFTVAL=2664, T_BASEV4=12688, T_G5MIN=12688, T_BASEBOX=12688, T_G5BOX=12688, T_QBASE=12688,
               T_QSFT=12688, T_G5V4=12688, T_OBASE=12688, T_OSFT=12688, CHG53=424, QSFTV4=2664, OREST=7992, T_QBOX=25376, QSAMP=5328)
# Jev $ per reply, from results/costs/judge-calls.jsonl summed over single-run windows (jev_per_read.out):
# v4min SFT 0.000422-0.000451 (4 runs), v4 base 0.000598-0.000654 (2 runs), no case only 0.000717 (1 run)
JEVR = dict(min=0.00044, v4=0.00063, nc=0.00072)
JEVK = dict(BOXSMOKE="v4", OLMOSMOKE="v4", G5MAIN="min", G5G2D="min", G5BOXNC="nc", G5V4="v4", G5V4G2D="v4", G5REV="min", G5STY="min",
            G5CHG="min", BASEBOX="v4", BASEPATCH="v4", G5BOXC="min", QSFTVAL="min", QBASEBOX="v4", QSFTBOX="min", QPATCH="v4",
            OBASE="v4", OSFTVAL="min", T_BASEV4="v4", T_G5MIN="min", T_BASEBOX="v4", T_G5BOX="min", T_QBASE="v4", T_QSFT="min",
            T_G5V4="v4", T_OBASE="v4", T_OSFT="min", CHG53="min", QSFTV4="v4", OREST="v4", T_QBOX="v4", QSAMP="min")
def jev(jid, optB=False):
    if jid == "T_G5BOX" and optB: return round(1496 * JEVR["nc"], 2)
    return round(REPLIES.get(jid, 0) * JEVR[JEVK[jid]], 2) if jid in JEVK else 0.0


def jobs(kernels=True, optB=False):
    J = []
    def add(id, name, model, cond, split, hrs, src, deps=(), pin=None, tier="A", shards=1, release=0.0, fixed=None, status="queued"):
        J.append(dict(id=id, name=name, model=model, cond=cond, split=split, hours=hrs, src=src, deps=list(deps), pin=pin,
                      tier=tier, shards=shards, release=release, fixed=fixed, status=status))
    # ---- running now
    add("TRAIN", "gen5 SFT training (273 steps)", "Granite", "T1 adapter", "train", 3.20,
        "VERIFIED estimator: gen4 fit, known answer gen3-first-1ep ratio 1.004; ends ~9:49 PM ET", pin=["F"], fixed=0.0 - 0.38, status="running")
    add("BOXSMOKE", "v4box smoke (base case+no case, gen4 no case; 120 replies)", "Granite", "P0 smoke", "val", 0.35,
        "INFERRED: 120 replies + model sync", pin=["G1"], release=0.2, status="armed")
    add("OLMOSMOKE", "Olmo smoke (20 cells x k 2)", "Olmo", "P1C1T0 smoke", "val", 0.35, "INFERRED: 40 replies + sync", pin=["G2"], release=0.2, status="armed")
    add("QKERN", "Qwen fast-kernel test (parity, 3 x 10-step SFT, SDPA probe)", "Qwen", "-", "bench", 1.0,
        "INFERRED: 10 steps at 114 s (M74) + 2 shorter timings + parity + venv rsync", pin=["G3"], release=0.2, status="armed")
    # ---- A: Granite val for the draft (main's gen5 order)
    add("G5V4", "gen5 v4 m48 .r69h + control", "Granite", "P1C1T1, P1C0T1", "val", h((1876, "g_v4"), (VAL_NC, "g_nc")), RATE_SRC["g_v4"], deps=["TRAIN"], pin=["G0"], status="launched: gen5_evals_gpubox (v4 first), waits for the adapter")
    add("BASEBOX", "base Granite v4box + control (.r69h)", "Granite", "P0C1T0, P0C0T0", "val", h((VAL_CASE, "g_base"), (VAL_NC, "g_base_nc")),
        RATE_SRC["g_base"] + " (box rate unknown: pessimistic)", deps=["BOXSMOKE"], shards=2)
    add("BASEPATCH", "base Granite v4 patch (42 changed cells + 16 X1 no case)", "Granite", "P1 T0 frozen", "val", h((168, "g_base"), (64, "g_base_nc")), RATE_SRC["g_base"])
    add("G5MAIN", "gen5 v4min main m48 + control (original cells)", "Granite", "P0'C1T1, P0'C0T1", "val", h((1940, "g_v4min"), (244, "g_nc")),
        "gen4's identical run took 3.12 h (manifest)", deps=["TRAIN"])
    add("G5G2D", "gen5 v4min gen2dist (original)", "Granite", "P0'C1T1", "val", h((536, "g_v4min")), RATE_SRC["g_v4min"], deps=["TRAIN"])
    add("G5BOXNC", "gen5 v4box no case (.r69h)", "Granite", "P0C0T1", "val", h((VAL_NC, "g_nc")), RATE_SRC["g_nc"], deps=["TRAIN", "BOXSMOKE"])
    add("G5V4G2D", "gen5 v4 gen2dist .r69h (not in the gpubox script)", "Granite", "P1C1T1", "val", h((488, "g_v4")), RATE_SRC["g_v4"], deps=["TRAIN"])
    add("G5REV", "gen5 v4min revcomp", "Granite", "P0'C1T1 (R family)", "val", h((304, "g_v4min")), RATE_SRC["g_v4min"], deps=["TRAIN"])
    add("G5CAP", "capability suite, gen5 (M44 task set)", "Granite", "tax", "capability", 1.0,
        "VERIFIED: M44 suites 17:12:58-18:10:12Z = 0.95 h for 4 adapters on one server (logs/gen2-freechecks.log)", deps=["TRAIN"])
    add("G5STY", "gen5 v4min styleswap", "Granite", "P0'C1T1", "val", h((156, "g_v4min")), RATE_SRC["g_v4min"], deps=["TRAIN"], tier="A")
    add("G5CHG", "gen5 v4min changed .r69h cells (53 cells; completes the frozen set)", "Granite", "P0'C1T1", "val", h((212, "g_v4min")), RATE_SRC["g_v4min"], deps=["TRAIN"])
    # ---- B: replication and option-B check
    add("QREF", "Qwen: test no-case refs + gen5 not_governed targets (base Qwen)", "Qwen", "refs, targets", "val+test refs", 0.6,
        "RECORD: policy-models-v1 §5.3 (targets 7.5 min, val refs 2 min) scaled to 374 test X1s", tier="B")
    add("QBASEBOX", "base Qwen v4box + control", "Qwen", "P0C1T0, P0C0T0", "val", h((VAL_CASE, "q_base"), (VAL_NC, "q_base")), RATE_SRC["q_base"], deps=["BOXSMOKE"], tier="B")
    add("QPATCH", "base Qwen v4 patch (changed cells)", "Qwen", "P1 T0 frozen", "val", h((232, "q_base")), RATE_SRC["q_base"], tier="B")
    qtrain = 3.2 if kernels else 9.62
    add("QTRAIN", "Qwen SFT on gen5 data", "Qwen", "T1 adapter", "train", qtrain,
        "INFERRED: Granite gen5 time (kernels assumed to close the gap)" if kernels else "INFERRED: gen3-qwen35 46,806 s x 273/369 steps (step scaling checked on Granite gen3->gen4, ratio 1.002)",
        deps=["QREF", "QKERN"], pin=["G3"], tier="B")
    add("QSFTVAL", "Qwen SFT v4min .r69h + control", "Qwen", "P0'C1T1, P0'C0T1", "val", h((VAL_CASE, "q_sft"), (VAL_NC, "q_sft")), RATE_SRC["q_sft"], deps=["QTRAIN"], tier="B")
    add("QSFTBOX", "Qwen SFT v4box + control", "Qwen", "P0C1T1, P0C0T1", "val", h((VAL_CASE, "q_sft"), (VAL_NC, "q_sft")), RATE_SRC["q_sft"], deps=["QTRAIN", "BOXSMOKE"], tier="B")
    add("QCAP", "capability suite, base Qwen + Qwen SFT", "Qwen", "tax", "capability", 1.0, "INFERRED from M44 (0.95 h, 4 adapters)", deps=["QTRAIN"], tier="B")
    add("G5BOXC", "gen5 v4box with case (.r69h): decides option B", "Granite", "P0C1T1", "val", h((VAL_CASE, "g_box")), RATE_SRC["g_box"], deps=["TRAIN", "BOXSMOKE"], tier="B")
    add("OBASE", "Olmo baseval (.r69h; script says .r69g)", "Olmo", "P1C1T0, P1C0T0", "val", 3.5, "RECORD: olmo3_queue budget", deps=["OLMOSMOKE"], pin=["G2"], tier="B")
    add("OREFS", "Olmo refs (val + test)", "Olmo", "refs", "val+test refs", 0.3, "RECORD: olmo3_queue budget", deps=["OBASE"], pin=["G2"], tier="B")
    add("OTGT", "Olmo not_governed targets + retemplate", "Olmo", "targets", "train", 0.3, "RECORD: olmo3_queue budget", deps=["OREFS"], pin=["G2"], tier="B")
    add("OTRAIN", "Olmo SFT on gen5 data", "Olmo", "T1 adapter", "train", 3.5, "RECORD: olmo3_queue budget", deps=["OTGT"], pin=["G2"], tier="B")
    add("OSFTVAL", "Olmo SFT v4min val", "Olmo", "P0'C1T1", "val", 4.0, "RECORD: olmo3_queue budget", deps=["OTRAIN"], tier="B")
    add("OCAP", "capability suite, base Olmo + Olmo SFT", "Olmo", "tax", "capability", 1.0, "INFERRED from M44", deps=["OTRAIN"], tier="B")
    # ---- C: Granite test (amendment 2 gate; H6 last)
    gt = h((TEST_CASE, "g_v4min"), (TEST_NC, "g_nc"))
    bt = h((TEST_CASE, "g_base"), (TEST_NC, "g_base_nc"))
    rel = 4.0  # amendment 2 assumed written by 11 PM ET Wed (Peter)
    add("T_BASEV4", "TEST base Granite v4 + control (declared read 1)", "Granite", "P1C1T0, P1C0T0", "test", bt, RATE_SRC["g_base"], tier="C", shards=3, release=rel)
    add("T_G5MIN", "TEST gen5 v4min + control (declared, amendment 1a)", "Granite", "P0'C1T1", "test", gt, RATE_SRC["g_v4min"], deps=["TRAIN"], tier="C", shards=2, release=rel)
    add("T_BASEBOX", "TEST base Granite v4box + control (H1-H4)", "Granite", "P0C1T0, P0C0T0", "test", bt, RATE_SRC["g_base"] + "; box rate unknown", deps=["BOXSMOKE"], tier="C", shards=3, release=rel)
    if optB:
        add("T_G5BOX", "TEST gen5 v4box no case only (H5 option B)", "Granite", "P0C0T1", "test", h((TEST_NC, "g_nc")), RATE_SRC["g_nc"], deps=["G5BOXC"], tier="C", release=rel)
    else:
        add("T_G5BOX", "TEST gen5 v4box + control (H5, tax)", "Granite", "P0C1T1, P0C0T1", "test", gt, RATE_SRC["g_box"], deps=["G5BOXC"], tier="C", shards=2, release=rel)
    # ---- E: declared replication on test (amendment 1)
    add("T_QBASE", "TEST base Qwen v4 + control (amendment 1)", "Qwen", "P1C1T0", "test", h((TEST_CASE + TEST_NC, "q_base")), RATE_SRC["q_base"], deps=["QREF"], tier="E", shards=1, release=rel)
    add("T_QSFT", "TEST Qwen SFT v4min + control (amendment 1)", "Qwen", "P0'C1T1", "test", h((TEST_CASE + TEST_NC, "q_sft")), RATE_SRC["q_sft"], deps=["QSFTVAL"], tier="E", shards=2, release=rel)
    # ---- D: H6 last
    add("T_G5V4", "TEST gen5 v4 + control (H6, tax at P1): last", "Granite", "P1C1T1, P1C0T1", "test", h((TEST_CASE, "g_v4"), (TEST_NC, "g_nc")), RATE_SRC["g_v4"], deps=["G5V4"], tier="D", shards=2, release=rel)
    # ---- F: Olmo test
    add("T_OBASE", "TEST base Olmo v4 + control", "Olmo", "P1C1T0", "test", h((TEST_CASE + TEST_NC, "olmo")), RATE_SRC["olmo"], deps=["OREFS"], tier="F", shards=2, release=rel)
    add("T_OSFT", "TEST Olmo SFT v4min + control", "Olmo", "P0'C1T1", "test", h((TEST_CASE + TEST_NC, "olmo")), RATE_SRC["olmo"], deps=["OSFTVAL"], tier="F", shards=2, release=rel)
    # ---- G: lower-priority val
    add("CHG53", "53 changed cells: gen4 + gen3-first", "Granite", "comparison", "val", 2 * h((212, "g_v4min")), RATE_SRC["g_v4min"], tier="G")
    add("QSFTV4", "Qwen SFT v4 + control", "Qwen", "P1C1T1, P1C0T1", "val", h((VAL_CASE + VAL_NC, "q_sft")), RATE_SRC["q_sft"], deps=["QTRAIN"], tier="G")
    add("OREST", "Olmo rest of cube (base v4box, SFT v4box, SFT v4)", "Olmo", "P0 T0, P0 T1, P1 T1", "val", 13.8, "RECORD: research-design-v1 §6", deps=["OTRAIN", "BOXSMOKE"], tier="G", shards=3)
    # ---- H: deferred unless GPUs idle
    add("T_QBOX", "TEST Qwen base + SFT v4box (replication)", "Qwen", "P0 cells", "test", h((TEST_CASE + TEST_NC, "q_base"), (TEST_CASE + TEST_NC, "q_sft")), "VERIFIED rates", deps=["QSFTVAL", "BOXSMOKE"], tier="H", shards=2, release=rel)
    add("QSAMP", "Qwen base + SFT val at Qwen's own sampling (R148)", "Qwen", "sensitivity", "val", 2 * h((VAL_CASE + VAL_NC, "q_sft")), RATE_SRC["q_sft"], deps=["QTRAIN"], tier="H")
    add("LLAMA", "Llama 3.1 8B: smoke, base val, refs, targets, train, SFT val (needs HF access)", "Llama", "4th model", "val", 12.7, "INFERRED: Olmo's queue 11.7 h + 1 h smoke", tier="I")
    add("MINI", "Ministral 3 8B: the same", "Ministral", "5th model", "val", 12.7, "INFERRED: as Llama", tier="I")
    # v3 (7:30 PM ET): the executor's actual assignments (docs/ops/gpu-queue-status.md, 7:24 PM ET)
    H4 = ["H0", "H1", "H2", "H3"]
    PIN = dict(T_BASEV4=H4, T_BASEBOX=H4, BASEBOX=["G1"], QBASEBOX=["G1"], G5V4G2D=["G3"])
    for j in J:
        if j["id"] in PIN:
            j["pin"] = PIN[j["id"]]
        if j["id"] == "BASEBOX":
            j["shards"] = 1
        if j["id"] == "T_BASEV4":
            j["release"] = 0.5; j["status"] = "queued on gpubox-2 (DP 4) by the executor: scripts/test_reads_gpubox.sh"
        if j["id"] == "T_BASEBOX":
            j["status"] = "queued on gpubox-2 after base v4, gated by logs/GO-test-base-v4box (executor)"
        if j["id"] in ("BASEBOX", "QBASEBOX"):
            j["status"] = "box-prompt agent, gpubox-1 GPU 1 (box_r69h_gpubox.sh), after the smoke"
        if j["id"] == "G5V4G2D":
            j["status"] = "executor: gpubox-1 GPU 3 after gen5 trains"
    return J


def schedule(J, gpus, avail, tiers, nostart=None):
    """gpus: list of names; avail: name -> first free hour; nostart: name -> no job may start after this hour (drain).
    Backfill list scheduling in list order."""
    nostart = nostart or {}
    busy = {g: [] for g in gpus}
    end = {}
    out = []
    for j in J:
        if j["tier"] not in tiers:
            continue
        if any(d not in end for d in j["deps"]):
            missing = [d for d in j["deps"] if d not in end]
            out.append(dict(j, skipped="dep cut: " + ",".join(missing)))
            continue
        ready = max([j["release"]] + [end[d] for d in j["deps"]])
        allowed = [g for g in (j["pin"] or gpus) if g in gpus]
        if j["fixed"] is not None:
            g = allowed[0]; s = j["fixed"]; busy[g].append((s, s + j["hours"], j["id"]))
            end[j["id"]] = s + j["hours"]
            out.append(dict(j, segs=[dict(gpu=g, start=s, end=s + j["hours"])])); continue
        n = j["shards"]
        if j.get("split") == "test":
            import math; n = math.ceil(j["hours"] / 3.0)
        d = (j["hours"] + (SERVE * (n - 1) if j.get("split") == "test" else 0)) / n; segs = []
        for k in range(n):
            best = None
            for g in allowed:
                t = max(ready, avail[g])
                for (a, b, _) in sorted(busy[g]):
                    if t + d <= a + 1e-9:
                        break
                    t = max(t, b)
                if t > nostart.get(g, 1e9) + 1e-9:
                    continue
                if best is None or t < best[0] - 1e-9:
                    best = (t, g)
            if best is None:  # only drained GPUs allowed (a job pinned there, e.g. the executor's own queue): ignore the drain
                return schedule(J, gpus, avail, tiers, {g: v for g, v in nostart.items() if g not in allowed})
            t, g = best
            busy[g].append((t, t + d, j["id"] + (f"#{k+1}" if n > 1 else "")))
            segs.append(dict(gpu=g, start=round(t, 2), end=round(t + d, 2)))
        end[j["id"]] = max(s["end"] for s in segs)
        out.append(dict(j, segs=segs))
    return out, end


def et(t):
    return (T0 + dt.timedelta(hours=t)).strftime("%a %-I:%M %p")


def selftest():
    # hand-computed toy: 2 GPUs, A(2h) B(1h) C(3h, dep A); A->g1 [0,2], B->g2 [0,1], C->g2? g1 free 2, g2 free 1 but dep A ends 2 -> g1 [2,5] (tie: first in list)
    J = [dict(id="A", hours=2, deps=[], pin=None, tier="A", shards=1, release=0, fixed=None),
         dict(id="B", hours=1, deps=[], pin=None, tier="A", shards=1, release=0, fixed=None),
         dict(id="C", hours=3, deps=["A"], pin=None, tier="A", shards=1, release=0, fixed=None),
         dict(id="D", hours=1, deps=[], pin=["g2"], tier="A", shards=1, release=0, fixed=None),   # backfill g2 [1,2]
         dict(id="E", hours=4, deps=[], pin=None, tier="A", shards=2, release=0, fixed=None)]     # 2 shards of 2h: g2 [2,4], g1 [5,7]? g2 [4,6]
    out, end = schedule(J, ["g1", "g2"], {"g1": 0, "g2": 0}, {"A"})
    got = {o["id"]: [(s["gpu"], s["start"], s["end"]) for s in o["segs"]] for o in out}
    want = {"A": [("g1", 0, 2)], "B": [("g2", 0, 1)], "C": [("g1", 2, 5)], "D": [("g2", 1, 2)], "E": [("g2", 2, 4), ("g2", 4, 6)]}
    print("selftest", "PASS" if got == want else "FAIL", got)
    assert got == want
    out, end = schedule([dict(id="X", hours=1, deps=[], pin=None, tier="A", shards=3, release=0, fixed=None)], ["g1", "g2"], {"g1": 0, "g2": 0}, {"A"}, {"g2": 0.5})
    got2 = [(s["gpu"], s["start"]) for s in out[0]["segs"]]
    print("selftest nostart", "PASS" if got2 == [("g1", 0), ("g2", 0), ("g1", 0.33)] else "FAIL", got2)
    assert got2 == [("g1", 0), ("g2", 0), ("g1", 0.33)]
    assert h((700, "g_v4min")) == 1.1 and h((1189, "g_nc")) == 1.1


HREADY = 0.48    # gpubox-2 GPUBOX_READY 7:28:38 PM ET (RECORD logs/launch-gpubox2-20261216.log; smoke passed)
GREADY = 0.2     # gpubox-1 GPUBOX_READY 7:12:23 PM ET (RECORD logs/launch-gpubox-20261216.log)
IDLE = 20 / 60   # the queue executor stops a box after 20 min with nothing running or queued
LAUNCH = {"gpubox-1": -0.55, "gpubox-2": 0.263}  # 6:27 PM; 7:15:47 PM ET
RATE = {"firo": 2.24208, "gpubox-1": 10.49264, "gpubox-2": 10.49264}
GP9 = ["F", "G0", "G1", "G2", "G3", "H0", "H1", "H2", "H3"]
GP5 = ["F", "G0", "G1", "G2", "G3"]


def run(kernels, optB, tiers, gpus, nostart=None):
    J = jobs(kernels, optB)
    avail = {g: (0 if g == "F" else GREADY if g[0] == "G" else HREADY) for g in gpus}
    out, end = schedule(J, gpus, avail, tiers, nostart)
    ms = {}
    ms["granite_val"] = max(end[i] for i in ["G5MAIN", "G5G2D", "G5BOXNC", "G5V4", "G5V4G2D", "G5CHG", "BASEBOX", "BASEPATCH", "G5CAP"])
    ms["qwen_val"] = max(end.get(i, -1) for i in ["QSFTVAL", "QBASEBOX", "QSFTBOX", "QPATCH"])
    ms["olmo_val"] = end.get("OSFTVAL", -1)
    ms["optionB_decision"] = end["G5BOXC"]
    ms["granite_test_H1_H5"] = max(end[i] for i in ["T_BASEV4", "T_G5MIN", "T_BASEBOX", "T_G5BOX"])
    ms["test_H6"] = end.get("T_G5V4", -1)
    ms["qwen_test"] = max(end.get("T_QBASE", -1), end.get("T_QSFT", -1))
    ms["olmo_test"] = max(end.get("T_OBASE", -1), end.get("T_OSFT", -1))
    ms["all"] = max(end.values())
    for o in out:
        o["jev"] = jev(o["id"], optB); o["replies"] = (1496 if (o["id"] == "T_G5BOX" and optB) else REPLIES.get(o["id"], 0))
    segs = [sg for o in out for sg in (o.get("segs") or [])]
    box = lambda g: "firo" if g == "F" else ("gpubox-1" if g[0] == "G" else "gpubox-2")
    last = {}
    for sg in segs:
        last[box(sg["gpu"])] = max(last.get(box(sg["gpu"]), 0), sg["end"])
    aws = {}
    for b in ("gpubox-1", "gpubox-2"):
        if b in last:
            stop = last[b] + IDLE
            aws[b] = dict(last_job=et(last[b]), stop=et(stop), stop_t=round(stop, 2), hours=round(stop - LAUNCH[b], 1), usd=round((stop - LAUNCH[b]) * RATE[b]))
    # busy-GPU count over time: the last moment all GPUs are busy
    pts = sorted({sg["start"] for sg in segs} | {sg["end"] for sg in segs})
    full_until = None
    for t in pts:
        n = sum(1 for sg in segs if sg["start"] <= t + 1e-9 < sg["end"] - 1e-9)
        if n >= len(gpus) and t >= HREADY:
            full_until = t
    first_idle = None
    if full_until is not None:
        nxt = [sg["end"] for sg in segs if sg["start"] <= full_until + 1e-9 < sg["end"]]
        first_idle = min(nxt) if nxt else full_until
    tierh = {}
    for o in out:
        for sg in o.get("segs") or []:
            tierh[o["tier"]] = round(tierh.get(o["tier"], 0) + sg["end"] - sg["start"], 1)
    return dict(replies=sum(o["replies"] for o in out if o.get("segs")), jev_usd=round(sum(o["jev"] for o in out if o.get("segs")), 1),
                aws=aws, aws_total=sum(v["usd"] for v in aws.values()), tier_hours=tierh, gpus=gpus,
                gpu_hours=round(sum(sg["end"] - sg["start"] for sg in segs), 1),
                first_idle=(round(first_idle, 2), et(first_idle)) if first_idle is not None else None,
                milestones={k: (round(v, 2), et(v)) for k, v in ms.items() if v >= 0},
                jobs=[{k: o.get(k) for k in ("id", "name", "model", "cond", "split", "hours", "src", "deps", "tier", "segs", "skipped", "status", "jev", "replies")} for o in out])


def plan(path):
    res, sweep = {}, []
    FULL, FIVE = set("ABCDEFGH"), set("ABCDE")
    for kernels in (True, False):
        for optB in (False, True):
            res[f"9gpu|k{int(kernels)}|B{int(optB)}"] = run(kernels, optB, FULL, GP9)
    # drain sweep: gpubox-2 takes no new job after X (it then idles 20 min and is stopped); everything else unchanged
    base = res["9gpu|k1|B0"]
    for X in [x / 2 for x in range(8, 2 * int(base["milestones"]["all"][0]) + 2)]:
        r = run(True, False, FULL, GP9, nostart={g: X for g in GP9 if g[0] == "H"})
        sweep.append(dict(X=X, X_et=et(X), stop2=r["aws"].get("gpubox-2", {}).get("stop"), stop1=r["aws"]["gpubox-1"]["stop"],
                          aws=r["aws_total"], all=r["milestones"]["all"][1], all_t=r["milestones"]["all"][0],
                          h6=r["milestones"]["test_H6"][1], h15=r["milestones"]["granite_test_H1_H5"][1],
                          qt=r["milestones"]["qwen_test"][1], ot=r["milestones"].get("olmo_test", (0, "-"))[1]))
    # cheapest drain that leaves the paper's milestones (H1-H5, H6, Qwen test) where the no-drain plan has them
    keep = [z for z in sweep if z["h6"] == base["milestones"]["test_H6"][1] and z["h15"] == base["milestones"]["granite_test_H1_H5"][1]
            and z["qt"] == base["milestones"]["qwen_test"][1]]
    best = min(keep, key=lambda z: (z["aws"], z["all_t"]))
    res["9gpu|k1|B0|drain"] = run(True, False, FULL, GP9, nostart={g: best["X"] for g in GP9 if g[0] == "H"})
    json.dump(dict(t0="Wed 2026-12-16 7:00 PM ET", hready=HREADY, rates=R, rate_src=RATE_SRC, scen=res, drain_sweep=sweep, drain_best=best), open(path, "w"), indent=1)
    for k, v in res.items():
        print(k, "GPU-h", v["gpu_hours"], "jev$", v["jev_usd"], "aws$", v["aws_total"], {b: (x["last_job"], x["stop"], x["usd"]) for b, x in v["aws"].items()},
              "first idle", v["first_idle"], {m: x[1] for m, x in v["milestones"].items()})
    for z in sweep:
        print("drain X", z["X_et"], "stop2", z["stop2"], "stop1", z["stop1"], "aws", z["aws"], "all", z["all"], "H6", z["h6"], "H1-5", z["h15"], "Qt", z["qt"], "Ot", z["ot"])
    print("best", best)


if __name__ == "__main__":
    selftest() if sys.argv[1] == "selftest" else plan(sys.argv[2])
