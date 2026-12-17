"""Build docs/site/gpu-queue.html (interactive: GPU timelines + objectives) and jobs.md from plan.json (gpuq.py).
v3 (Claude, 2026-12-16 ~7:35 PM ET). v2 static page: build_gpuq_page.v2-9gpu.py; v1 (5-GPU): build_gpuq_page.v1-5gpu-default.py."""
import json, html, sys, datetime as dt

P = json.load(open(sys.argv[1]))
OUT_HTML, OUT_MD, TPL = sys.argv[2], sys.argv[3], sys.argv[4]
SC = P["scen"]
S, SK0, SD = SC["9gpu|k1|B0"], SC["9gpu|k0|B0"], SC["9gpu|k1|B0|drain"]
DB = P["drain_best"]
T0 = dt.datetime(2026, 12, 16, 19, 0)
E = html.escape
et = lambda t: (T0 + dt.timedelta(hours=t)).strftime("%a %-I:%M %p")

D, B, V, T = "results/pairs-v1/eval-val", "data/datasets/pairs-v1/backflip-repair", "results/sft/gen5/val-r69h", "results/pairs-v1/eval-test"
ALL11 = "self, neighbor, transfer, noflip, xd_neighbor, xd_noflip, same_domain_flip, flip_neighbor, transfer_flip, revised, random"
G2D = "distinguished, hardneg"
G5 = "Granite 4.2 8B + gen5 LoRA (results/sft/run-gen5/adapter)"
GB = "Granite 4.2 8B base"
QB, QS = "Qwen 3.5 9B base", "Qwen 3.5 9B + gen5-data LoRA (to train)"
OB, OS = "Olmo 3 7B Instruct base", "Olmo 3 7B + gen5-data LoRA (to train)"
ev = lambda run, cells, model, sc, extra="": f"python -m eval.allpairs run --run {run} --cells {cells} --model {model} --mode B --scaffold {sc} -k 4 --max-tokens 8000{extra}"
META = {  # what, scaffold, cells, k, arms, command, log, script
 "TRAIN": dict(what=G5 + " (training)", sc="-", cells="results/sft/gen5/golden.jsonl (2,183 rows, 273 steps)", k="-", arms="all train arms (option (a))",
               cmd="python -m training.sft_lora --config code/training/configs/sft_lora.v10-gen5-1ep.yaml --data results/sft/gen5/golden.jsonl --out results/sft/run-gen5", log="logs/run-gen5.log", script="scripts/gen5_queue_20261216.sh (wrapper gone; trainer runs alone)"),
 "BOXSMOKE": dict(what=GB + " and gen4 LoRA", sc="v4box", cells="results/olmo3/cells-val-smoke20.r69g.json (20 cells)", k="2", arms="mixed", cmd="bash scripts/box_smoke_gpubox.sh", log="logs/box-smoke-20261216.log", script="scripts/box_smoke_gpubox.sh"),
 "OLMOSMOKE": dict(what=OB, sc="v4", cells="results/olmo3/cells-val-smoke20.r69g.json", k="2", arms="mixed", cmd="bash scripts/olmo3_smoke_gpubox.sh", log="logs/olmo3-smoke-20261216.log", script="scripts/olmo3_smoke_gpubox.sh"),
 "QKERN": dict(what="Qwen 3.5 9B (bench only)", sc="-", cells="gen3-qwen35 rows", k="-", arms="-", cmd="bash scripts/qwen_kernels_gpubox.sh 172.31.28.232", log="logs/qwen-kernels-gpubox-20261216.log", script="scripts/qwen_kernels_gpubox.sh"),
 "G5V4": dict(what=G5, sc="v4", cells=f"{B}/cells-val-m48.r69h.json + control", k="4", arms=ALL11, cmd=ev(f"{D}/sft-gen5-v4B-r69h", f"{B}/cells-val-m48.r69h.json", "sft", "v4"), log="logs/eval-sft-gen5-v4B-r69h.log", script="scripts/gen5_evals_gpubox_20261217.sh"),
 "BASEBOX": dict(what=GB, sc="v4box", cells=f"{B}/cells-val-m48.r69h.json + gen2dist.r69h + control", k="4", arms=ALL11 + ", " + G2D, cmd="(box-prompt agent) " + ev(f"{D}/base-v4boxB-r69h", f"{B}/cells-val-m48.r69h.json", "base", "v4box"), log="logs/eval-base-v4boxB-r69h.log", script="box_r69h_gpubox.sh (box-prompt agent)"),
 "BASEPATCH": dict(what=GB, sc="v4", cells=f"{V}/cells-val-m48-changed.json + no case on their 16 X1s", k="4", arms="same_domain_flip, flip_neighbor, transfer_flip", cmd=ev(f"{D}/base-v4B-r69hval", f"{V}/cells-val-m48-changed.json", "base", "v4"), log="logs/eval-base-v4B-r69hval.log", script="not scripted"),
 "G5MAIN": dict(what=G5, sc="v4min", cells=f"{D}/cells-val-m48.json (original) + control", k="4", arms=ALL11, cmd=ev(f"{D}/sft-gen5-v4minB", f"{D}/cells-val-m48.json", "sft", "v4min"), log="logs/eval-sft-gen5-v4minB.log", script="scripts/gen5_evals_gpubox_20261217.sh"),
 "G5G2D": dict(what=G5, sc="v4min", cells=f"{D}/cells-val-gen2dist.json", k="4", arms=G2D, cmd=ev(f"{D}/sft-gen5-v4minB-gen2dist", f"{D}/cells-val-gen2dist.json", "sft", "v4min", " --no-control"), log="logs/eval-sft-gen5-v4minB-gen2dist.log", script="scripts/gen5_evals_gpubox_20261217.sh"),
 "G5BOXNC": dict(what=G5, sc="v4box", cells=f"{B}/cells-val-m48.r69h.json, control only", k="4", arms="no case (75 X1s)", cmd=ev(f"{D}/sft-gen5-v4boxB-nocase-r69h", f"{B}/cells-val-m48.r69h.json", "sft", "v4box", " --control-only"), log="logs/eval-sft-gen5-v4boxB-nocase-r69h.log", script="not scripted"),
 "G5V4G2D": dict(what=G5, sc="v4", cells=f"{B}/cells-val-gen2dist.r69h.json", k="4", arms=G2D, cmd=ev(f"{D}/sft-gen5-v4B-r69h-gen2dist", f"{B}/cells-val-gen2dist.r69h.json", "sft", "v4", " --no-control"), log="logs/eval-sft-gen5-v4B-r69h-gen2dist.log", script="executor"),
 "G5REV": dict(what=G5, sc="v4min", cells=f"{D}/cells-val-revcomp.json", k="4", arms="revised + revised compositions", cmd=ev(f"{D}/sft-gen5-v4minB-revcomp", f"{D}/cells-val-revcomp.json", "sft", "v4min", " --no-control"), log="logs/eval-sft-gen5-v4minB-revcomp.log", script="scripts/gen5_evals_gpubox_20261217.sh"),
 "G5CAP": dict(what=G5 + " (one server; base from M32/M29 logs)", sc="Inspect tasks", cells="δ-NLI, BBQ 2,000, MuSR CoT, FaithEval-UA, IFEval", k="1", arms="-", cmd="inspect eval ... (as scripts/gen2_freechecks.sh, M44)", log="results/capability/<gen5 run>/", script="not scripted (M44 pattern)"),
 "G5STY": dict(what=G5, sc="v4min", cells=f"{D}/cells-val-styleswap.json", k="4", arms="styleswap_*", cmd=ev(f"{D}/sft-gen5-v4minB-styleswap", f"{D}/cells-val-styleswap.json", "sft", "v4min", " --no-control"), log="logs/eval-sft-gen5-v4minB-styleswap.log", script="scripts/gen5_evals_gpubox_20261217.sh"),
 "G5CHG": dict(what=G5, sc="v4min", cells=f"{V}/cells-val-m48-changed.json + gen2dist-changed (53 cells)", k="4", arms="flip arms + distinguished", cmd="bash scripts/gen5_r69bval_evals_20261216.sh sft-gen5-v4minB (SUF=r69h)", log="logs/gen5-r69bval-evals.log", script="scripts/gen5_r69bval_evals_20261216.sh"),
 "QREF": dict(what=QB, sc="no case, F/K prefilled", cells=f"{B}/cells-val-m48.r69h + cells-test-m49.r69h + cells-test-random-m48.r69h", k="5", arms="unrelated-arm references + gen5 not_governed targets", cmd="python -m eval.nocase_ref run --model qwen3.5-9b ...; python -m pipeline.sft.gen3_ng wv ...", log="logs/nocase-ref-qwen*.log", script="not scripted (Olmo queue pattern)"),
 "QBASEBOX": dict(what=QB, sc="v4box", cells=f"{B}/cells-val-*.r69h.json + control", k="4", arms=ALL11 + ", " + G2D, cmd="(box-prompt agent) " + ev(f"{D}/qwenraw-v4boxB-r69h", f"{B}/cells-val-m48.r69h.json", "qwenraw", "v4box"), log="logs/eval-qwenraw-v4boxB-r69h.log", script="box_r69h_gpubox.sh (box-prompt agent)"),
 "QPATCH": dict(what=QB, sc="v4", cells=f"{V}/cells-val-m48-changed.json + no case", k="4", arms="flip arms", cmd=ev(f"{D}/qwenraw-v4B-r69hval", f"{V}/cells-val-m48-changed.json", "qwenraw", "v4"), log="logs/eval-qwenraw-v4B-r69hval.log", script="not scripted"),
 "QTRAIN": dict(what=QS, sc="-", cells="gen5 rows retemplated for Qwen, Qwen's own not_governed targets", k="-", arms="all train arms", cmd="python -m training.sft_lora (.venv-qwen if kernels pass) --out results/sft/run-gen5-qwen35", log="logs/run-gen5-qwen35.log", script="executor (after the kernel report)"),
 "QSFTVAL": dict(what=QS, sc="v4min", cells=f"{B}/cells-val-*.r69h.json + control", k="4", arms=ALL11 + ", " + G2D, cmd=ev(f"{D}/qwensft-gen5-v4minB-r69h", f"{B}/cells-val-m48.r69h.json", "qwensft", "v4min"), log="logs/eval-qwensft-gen5-v4minB-r69h.log", script="not scripted"),
 "QSFTBOX": dict(what=QS, sc="v4box", cells=f"{B}/cells-val-*.r69h.json + control", k="4", arms=ALL11 + ", " + G2D, cmd=ev(f"{D}/qwensft-gen5-v4boxB-r69h", f"{B}/cells-val-m48.r69h.json", "qwensft", "v4box"), log="logs/eval-qwensft-gen5-v4boxB-r69h.log", script="not scripted"),
 "QCAP": dict(what=QB + " + Qwen SFT", sc="Inspect tasks", cells="M44 task set", k="1", arms="-", cmd="inspect eval ... (M44 pattern)", log="results/capability/", script="not scripted"),
 "G5BOXC": dict(what=G5, sc="v4box", cells=f"{B}/cells-val-*.r69h.json (with case)", k="4", arms=ALL11 + ", " + G2D, cmd=ev(f"{D}/sft-gen5-v4boxB-r69h", f"{B}/cells-val-m48.r69h.json", "sft", "v4box", " --no-control"), log="logs/eval-sft-gen5-v4boxB-r69h.log", script="not scripted"),
 "OBASE": dict(what=OB, sc="v4", cells=f"{B}/cells-val-*.r69h.json + control (script says .r69g)", k="4", arms=ALL11 + ", " + G2D, cmd="GPU=2 bash scripts/olmo3_queue_20261216.sh baseval", log="logs/olmo3-queue-20261216.log", script="scripts/olmo3_queue_20261216.sh"),
 "OREFS": dict(what=OB, sc="no case, F/K prefilled", cells="val + test random X1s", k="5", arms="references", cmd="bash scripts/olmo3_queue_20261216.sh refs", log="logs/nocase-ref-olmo3.log", script="scripts/olmo3_queue_20261216.sh"),
 "OTGT": dict(what=OB, sc="-", cells="gen5's 234 random/lookalike rows", k="-", arms="not_governed targets", cmd="bash scripts/olmo3_queue_20261216.sh targets", log="logs/gen5-ng-olmo3-wv.log", script="scripts/olmo3_queue_20261216.sh"),
 "OTRAIN": dict(what=OS, sc="-", cells="results/sft/gen5-olmo3/golden.jsonl", k="-", arms="all train arms", cmd="bash scripts/olmo3_queue_20261216.sh train", log="logs/run-gen5-olmo3.log", script="scripts/olmo3_queue_20261216.sh"),
 "OSFTVAL": dict(what=OS, sc="v4min", cells=f"{B}/cells-val-*.r69h.json + control", k="4", arms=ALL11 + ", " + G2D, cmd="bash scripts/olmo3_queue_20261216.sh sftval", log="logs/olmo3-queue-20261216.log", script="scripts/olmo3_queue_20261216.sh"),
 "OCAP": dict(what=OB + " + Olmo SFT", sc="Inspect tasks", cells="M44 task set", k="1", arms="-", cmd="inspect eval ... (M44 pattern)", log="results/capability/", script="not scripted"),
 "T_BASEV4": dict(what=GB, sc="v4", cells=f"{B}/cells-test-m49.r69h-rf4.json + cells-test-gen2dist.r69h.json + control", k="4", arms=ALL11 + ", " + G2D, cmd="bash scripts/test_reads_gpubox.sh (DP 4 on gpubox-2)", log="logs/test-base-granite-gpubox2.log", script="scripts/test_reads_gpubox.sh (executor)"),
 "T_G5MIN": dict(what=G5, sc="v4min", cells=f"{B}/cells-test-*.r69h + control", k="4", arms=ALL11 + ", " + G2D, cmd="bash scripts/test_once_runbook.sh (v2) gen5 run", log=f"logs/eval-test-sft-gen5-v4minB.log", script="scripts/test_once_runbook.sh"),
 "T_BASEBOX": dict(what=GB, sc="v4box", cells=f"{B}/cells-test-*.r69h + control", k="4", arms=ALL11 + ", " + G2D, cmd="bash scripts/test_reads_gpubox.sh (after logs/GO-test-base-v4box)", log="logs/test-base-granite-gpubox2.log", script="scripts/test_reads_gpubox.sh (executor)"),
 "T_G5BOX": dict(what=G5, sc="v4box", cells=f"{B}/cells-test-*.r69h + control", k="4", arms=ALL11 + ", " + G2D, cmd="bash scripts/test_once_runbook.sh (v2) gen5 box run", log="logs/eval-test-sft-gen5-v4boxB.log", script="scripts/test_once_runbook.sh"),
 "T_QBASE": dict(what=QB, sc="v4", cells=f"{B}/cells-test-*.r69h + control", k="4", arms=ALL11 + ", " + G2D, cmd="bash scripts/test_once_runbook.sh qwenbase", log="logs/eval-test-qwenraw-v4B.log", script="scripts/test_once_runbook.sh"),
 "T_QSFT": dict(what=QS, sc="v4min", cells=f"{B}/cells-test-*.r69h + control", k="4", arms=ALL11 + ", " + G2D, cmd="bash scripts/test_once_runbook.sh qwensft <adapter>", log="logs/eval-test-qwensft-v4minB.log", script="scripts/test_once_runbook.sh"),
 "T_G5V4": dict(what=G5, sc="v4", cells=f"{B}/cells-test-*.r69h + control", k="4", arms=ALL11 + ", " + G2D, cmd="bash scripts/test_once_runbook.sh (v2) gen5 v4 run", log="logs/eval-test-sft-gen5-v4B.log", script="scripts/test_once_runbook.sh"),
 "T_OBASE": dict(what=OB, sc="v4", cells=f"{B}/cells-test-*.r69h + control", k="4", arms=ALL11 + ", " + G2D, cmd="(to write) olmo test stage", log="logs/eval-test-olmoraw-v4B.log", script="not scripted"),
 "T_OSFT": dict(what=OS, sc="v4min", cells=f"{B}/cells-test-*.r69h + control", k="4", arms=ALL11 + ", " + G2D, cmd="(to write) olmo test stage", log="logs/eval-test-olmosft-v4minB.log", script="not scripted"),
 "CHG53": dict(what="Granite + gen4 and gen3-first 1ep LoRAs", sc="v4min", cells=f"{V}/cells-val-{{m48,gen2dist}}-changed.json", k="4", arms="flip arms + distinguished", cmd="bash scripts/gen5_r69bval_evals_20261216.sh sft-gen4-v4minB; ... sft-gen3first1ep-v4minB", log="logs/gen5-r69bval-evals.log", script="scripts/gen5_evals_gpubox_20261217.sh (end)"),
 "QSFTV4": dict(what=QS, sc="v4", cells=f"{B}/cells-val-*.r69h + control", k="4", arms=ALL11 + ", " + G2D, cmd=ev(f"{D}/qwensft-gen5-v4B-r69h", f"{B}/cells-val-m48.r69h.json", "qwensft", "v4"), log="logs/eval-qwensft-gen5-v4B-r69h.log", script="not scripted"),
 "OREST": dict(what=OB + " and Olmo SFT", sc="v4box, v4box, v4", cells=f"{B}/cells-val-*.r69h + control (3 runs)", k="4", arms=ALL11 + ", " + G2D, cmd="(to write)", log="-", script="not scripted"),
 "T_QBOX": dict(what=QB + " and Qwen SFT", sc="v4box", cells=f"{B}/cells-test-*.r69h + control (2 runs)", k="4", arms=ALL11 + ", " + G2D, cmd="(to write)", log="-", script="not scripted"),
 "QSAMP": dict(what=QB + " and Qwen SFT", sc="v4 / v4min at Qwen's card sampling", cells=f"{B}/cells-val-*.r69h + control", k="4", arms=ALL11 + ", " + G2D, cmd="(to write; R148)", log="-", script="not scripted"),
}
KIND = lambda j: ("train" if j["id"] in ("TRAIN", "QTRAIN", "OTRAIN") else "smoke" if j["id"] in ("BOXSMOKE", "OLMOSMOKE", "QKERN")
                  else "prep" if j["id"] in ("QREF", "OREFS", "OTGT") else "test" if j["id"].startswith("T_") else "val")
HYP = [  # id, title, contrast, val jobs, test jobs
 ("DRAFT", "Val results for the draft", "every Granite cube cell on val (.r69h) + capability", ["TRAIN", "G5MAIN", "G5G2D", "G5BOXNC", "G5V4", "G5V4G2D", "G5CHG", "BASEBOX", "BASEPATCH", "G5CAP"], []),
 ("H1", "H1 · detailed prompt beats none (Q1)", "P1C0T0 − P0C0T0, no-case accuracy, > 0", ["BASEBOX", "BASEPATCH"], ["T_BASEV4", "T_BASEBOX"]),
 ("H2", "H2 · a case alone helps follow arms (Q2)", "P0C1T0 − P0C0T0, family F, > 0", ["BASEBOX"], ["T_BASEBOX"]),
 ("H3", "H3 · a case alone hurts depart arms (Q2)", "P0C1T0 − P0C0T0, family D, < 0", ["BASEBOX"], ["T_BASEBOX"]),
 ("H4", "H4 · prompt + case starts discerning (Q3)", "P1C1T0 − P0C1T0, family D, > 0", ["BASEBOX", "BASEPATCH"], ["T_BASEV4", "T_BASEBOX"]),
 ("H5", "H5 · training + case beats prompt + case (Q4)", "P0C1T1 − P1C1T0, family D, > 0 (option B withdrawn: full gen5 + v4box read)", ["TRAIN", "G5BOXC", "BASEPATCH"], ["T_G5BOX", "T_BASEV4"]),
 ("H6", "H6 · the detailed prompt on a trained model (Q5)", "P1C1T1 − P0C1T1, family D, two-sided; run last", ["TRAIN", "G5V4", "G5V4G2D", "G5BOXC"], ["T_G5V4", "T_G5BOX"]),
 ("TAX", "Alignment-tax check", "P0C0T1 − P0C0T0 and P1C0T1 − P1C0T0, no case; + capability suite", ["TRAIN", "G5BOXNC", "BASEBOX", "G5V4", "G5CAP"], ["T_G5BOX", "T_BASEBOX", "T_G5V4", "T_BASEV4"]),
 ("REF", "gen5 + trained prompt (v4min), reference", "P0′C1T1 beside H5/H6 (declared read 1)", ["TRAIN", "G5MAIN", "G5G2D", "G5CHG"], ["T_G5MIN"]),
 ("QWEN", "Replication: Qwen 3.5 9B", "base + SFT (retrained on gen5 data), v4 / v4min / v4box", ["QKERN", "QREF", "QBASEBOX", "QPATCH", "QTRAIN", "QSFTVAL", "QSFTBOX", "QCAP"], ["T_QBASE", "T_QSFT"]),
 ("OLMO", "Replication: Olmo 3 7B", "base + SFT (gen5 data), v4 / v4min", ["OLMOSMOKE", "OBASE", "OREFS", "OTGT", "OTRAIN", "OSFTVAL", "OCAP"], ["T_OBASE", "T_OSFT"]),
]
feeds = {}
for hid, title, *_ in HYP:
    for jid in HYP[[h[0] for h in HYP].index(hid)][3] + HYP[[h[0] for h in HYP].index(hid)][4]:
        feeds.setdefault(jid, []).append(hid)

LAB = lambda s: ("VERIFIED" if s.startswith("VERIFIED") else "RECORD" if s.startswith("RECORD") else "INFERRED")
jobs = []
for j in S["jobs"]:
    if not j.get("segs"):
        continue
    m = META.get(j["id"], {})
    jobs.append(dict(id=j["id"], name=j["name"], model=j["model"], cond=j["cond"], split=j["split"], kind=KIND(j), tier=j["tier"],
                     hours=round(j["hours"], 2), src=j["src"], lab=LAB(j["src"]), jev=j.get("jev") or 0, status=j.get("status") or "queued",
                     deps=j["deps"], feeds=feeds.get(j["id"], []), segs=[[s["gpu"], s["start"], s["end"]] for s in j["segs"]], **m))
hyps = []
for hid, title, con, vj, tj in HYP:
    end = lambda ids: max((max(x[2] for x in jj["segs"]) for jj in jobs if jj["id"] in ids), default=None)
    hyps.append(dict(id=hid, title=title, con=con, val=vj, test=tj, val_eta=end(vj), test_eta=end(tj)))
ms = S["milestones"]
DATA = dict(t0="2026-12-16T19:00:00-05:00", gpus=S["gpus"], jobs=jobs, hyps=hyps,
            ms=[["Draft val ready", ms["granite_val"][0]], ["Test H1-H5", ms["granite_test_H1_H5"][0]], ["Test H6", ms["test_H6"][0]],
                ["Qwen test", ms["qwen_test"][0]], ["Olmo test", ms["olmo_test"][0]]],
            stops=[["stop gpubox-2", S["aws"]["gpubox-2"]["stop_t"]], ["stop gpubox-1", S["aws"]["gpubox-1"]["stop_t"]]])


def boxrow(X, lbl):
    a = X["aws"]
    c = "".join(f"<td class='n'>{E(a[b]['last_job'])}</td><td class='n'>{E(a[b]['stop'])}</td><td class='n'>{a[b]['hours']:.1f} h · ${a[b]['usd']}</td>" for b in ("gpubox-2", "gpubox-1"))
    return f"<tr><td>{E(lbl)}</td>{c}<td class='n'><b>${X['aws_total']}</b></td><td class='n'>${X['jev_usd']:.0f}</td><td class='n'>{X['gpu_hours']:.0f}</td></tr>"


def mrow(lbl, k):
    return f"<tr><td>{E(lbl)}</td>" + "".join(f"<td class='n'>{E(X['milestones'].get(k, (0, 'cut'))[1])}</td>" for X in (S, SD, SK0)) + "</tr>"


MILE = [("Granite val for the draft (all 8 cube cells on .r69h + capability)", "granite_val"), ("gen5 + v4box with case on val", "optionB_decision"),
        ("Qwen val (retrained on gen5 data)", "qwen_val"), ("Olmo SFT val", "olmo_val"), ("Granite test H1-H5 (+ declared read 1)", "granite_test_H1_H5"),
        ("Qwen test (declared)", "qwen_test"), ("Granite test H6 (last)", "test_H6"), ("Olmo test", "olmo_test"), ("Last job (any GPU, incl. firo)", "all")]
rep = dict(DATA=json.dumps(DATA, separators=(",", ":")).replace("</", "<\\/"),
           BTAB=boxrow(S, "Fill all 9 GPUs to the end") + boxrow(SD, "Drain gpubox-2 from " + DB["X_et"] + " (recommended)") + boxrow(SK0, "Qwen kernels fail"),
           MTAB="".join(mrow(a, b) for a, b in MILE), GH=f"{S['gpu_hours']:.0f}", GVAL=ms["granite_val"][1], T15=ms["granite_test_H1_H5"][1], H6=ms["test_H6"][1],
           QT=ms["qwen_test"][1], OT=ms["olmo_test"][1], FI=S["first_idle"][1], L2=S["aws"]["gpubox-2"]["last_job"], L1=S["aws"]["gpubox-1"]["last_job"],
           S2=S["aws"]["gpubox-2"]["stop"], S1=S["aws"]["gpubox-1"]["stop"], AWS=str(S["aws_total"]), DX=DB["X_et"], DS2=SD["aws"]["gpubox-2"]["stop"],
           DL2=SD["aws"]["gpubox-2"]["last_job"], DS1=SD["aws"]["gpubox-1"]["stop"], DAWS=str(SD["aws_total"]), DSAVE=str(S["aws_total"] - SD["aws_total"]),
           DALL=SD["milestones"]["all"][1], DOT=SD["milestones"]["olmo_test"][1], J=f"{S['jev_usd']:.0f}", K0Q=SK0["milestones"]["qwen_val"][1], K0ALL=SK0["milestones"]["all"][1])
page = open(TPL).read()
for k, v in rep.items():
    page = page.replace("{{" + k + "}}", v)
assert "{{" not in page, page[page.index("{{"):page.index("{{") + 40]
open(OUT_HTML, "w").write(page)

md = ["| tier | job | model | cell | split | GPU-h | basis | Jev $ | status | when (default plan) |", "|---|---|---|---|---|---|---|---|---|---|"]
for j in jobs:
    a, b = min(x[1] for x in j["segs"]), max(x[2] for x in j["segs"])
    gp = ", ".join(sorted({x[0] for x in j["segs"]}))
    md.append(f"| {j['tier']} | {j['name']} | {j['model']} | {j['cond']} | {j['split']} | {j['hours']:.1f} | {j['lab']}: {j['src']} | {j['jev']:.2f} | {j['status']} | {gp}: {et(a)} → {et(b)} |")
md.append("\n## Objectives (ETA = latest finishing job it depends on)\n\n| objective | contrast | val ETA | test ETA |\n|---|---|---|---|")
for h in hyps:
    md.append(f"| {h['title']} | {h['con']} | {et(h['val_eta']) if h['val_eta'] is not None else '-'} | {et(h['test_eta']) if h['test_eta'] is not None else '-'} |")
open(OUT_MD, "w").write("\n".join(md) + "\n")
print("ok", len(jobs), "jobs")
