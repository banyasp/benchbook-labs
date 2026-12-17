"""Build docs/site/gpu-queue.html and the job table for docs/ops/gpu-queue-20261216.md from plan.json (gpuq.py).
v2 (Claude, 2026-12-16 ~7:30 PM ET): 9 GPUs is the default (gpubox-2 launched 7:15:47 PM); scale-down plan; executor.
v1 (5-GPU default) is build_gpuq_page.v1-5gpu-default.py."""
import json, html, sys, datetime as dt

P = json.load(open(sys.argv[1]))
OUT_HTML, OUT_MD, TPL = sys.argv[2], sys.argv[3], sys.argv[4]
SC = P["scen"]
S, SK0, SB1, SD, S5 = SC["9gpu|k1|B0"], SC["9gpu|k0|B0"], SC["9gpu|k1|B1"], SC["9gpu|k1|B0|drain"], SC["5gpu|k1|B1"]
DB = P["drain_best"]
T0 = dt.datetime(2026, 12, 16, 19, 0)
E = html.escape


def et(t):
    return (T0 + dt.timedelta(hours=t)).strftime("%a %-I:%M %p")


LAB = lambda s: ("VERIFIED" if s.startswith("VERIFIED") else "RECORD" if s.startswith("RECORD") else "INFERRED")
LCLS = dict(VERIFIED="v", RECORD="r", INFERRED="i")
DEPN = {"TRAIN": "gen5 training", "BOXSMOKE": "box smoke", "OLMOSMOKE": "Olmo smoke", "QKERN": "kernel test", "QREF": "Qwen refs+targets",
        "QTRAIN": "Qwen SFT", "QSFTVAL": "Qwen SFT val", "OBASE": "Olmo baseval", "OREFS": "Olmo refs", "OTGT": "Olmo targets",
        "OTRAIN": "Olmo SFT", "OSFTVAL": "Olmo SFT val", "G5BOXC": "option-B check", "G5V4": "gen5 v4 val"}


def seg_text(j):
    s = j.get("segs") or []
    if not s:
        return None
    gp = sorted({x["gpu"] for x in s}, key=lambda g: (g[0] != "F", g))
    a, b = min(x["start"] for x in s), max(x["end"] for x in s)
    n = f" ({len(s)} chunks)" if len(s) > 1 else ""
    return f"{', '.join(gp)}: {et(a)} → {et(b)}{n}"


def jobrow(j):
    st = j.get("status") or "queued"
    when = seg_text(j) or ("not scheduled (Llama: no HF access; Ministral: low)" if j["tier"] == "I" else "-")
    lab = LAB(j["src"])
    deps = ", ".join(DEPN.get(d, d) for d in j["deps"]) or "-"
    return (f'<tr data-t="{j["tier"]}"><td>{E(j["tier"])}</td><td><b>{E(j["name"])}</b></td><td>{E(j["model"])}</td><td>{E(j["cond"])}</td>'
            f'<td>{E(j["split"])}</td><td class="n">{j["hours"]:.1f}</td><td><span class="lab {LCLS[lab]}">{lab}</span> <small>{E(j["src"])}</small></td>'
            f'<td class="n">{"$%.2f" % j["jev"] if j.get("jev") else "-"}</td><td>{E(deps)}</td><td>{E(st)}</td><td>{E(when)}</td></tr>')


rows = "".join(jobrow(j) for j in S["jobs"])

COL = dict(A="var(--green)", B="var(--blue)", C="var(--amber)", D="var(--red)", E="#8a63c9", F="#8a63c9", G="var(--grey)", H="var(--grey)", R="var(--grey)")
CRIT_VAL = {"TRAIN", "G5V4"}


def gantt(S, tmax, cap, marks):
    gpus = S["gpus"]
    W, LW, RH, TOP = 1180, 92, 34, 34
    x = lambda t: LW + (t + 1) * (W - LW - 8) / (tmax + 1)
    H = TOP + RH * len(gpus) + 44
    o = [f'<figure><svg class="gantt" viewBox="0 0 {W} {H}" role="img" aria-label="{E(cap)}">']
    for t in range(-1, int(tmax) + 1):
        if (t + 19) % 6 == 0:
            X = x(t); lab = (T0 + dt.timedelta(hours=t)).strftime("%a %-I %p")
            o.append(f'<line x1="{X:.1f}" y1="{TOP-6}" x2="{X:.1f}" y2="{TOP+RH*len(gpus)}" class="gl"/><text x="{X+3:.1f}" y="{TOP-10}" class="tk">{E(lab)}</text>')
    names = dict(F="firo L40S", G0="gpubox-1 0", G1="gpubox-1 1", G2="gpubox-1 2", G3="gpubox-1 3", H0="gpubox-2 0", H1="gpubox-2 1", H2="gpubox-2 2", H3="gpubox-2 3")
    pick = lambda ids: max(((s["end"], s) for j in S["jobs"] if j["id"] in ids for s in j.get("segs") or []), default=None, key=lambda z: z[0])
    lastH15, lastH6 = pick(("T_BASEV4", "T_G5MIN", "T_BASEBOX", "T_G5BOX")), pick(("T_G5V4",))
    for i, g in enumerate(gpus):
        y = TOP + i * RH
        o.append(f'<text x="4" y="{y+RH/2+4}" class="gn">{E(names[g])}</text><line x1="{LW}" y1="{y+RH}" x2="{W-8}" y2="{y+RH}" class="rl"/>')
        for j in S["jobs"]:
            segs = j.get("segs") or []
            for k, s in enumerate(segs):
                if s["gpu"] != g:
                    continue
                tier = "R" if j.get("status") in ("running", "armed") else j["tier"]
                x1, x2 = x(max(s["start"], -1)), x(s["end"])
                cls = "bar" + (" crit" if j["id"] in CRIT_VAL else "") + (" critd" if (lastH15 and s is lastH15[1]) or (lastH6 and s is lastH6[1]) else "")
                lab = j["id"].replace("T_", "T:") + (f"#{k+1}" if len(segs) > 1 else "")
                tip = f"{j['name']} · {g} · {et(s['start'])} → {et(s['end'])}"
                o.append(f'<g><title>{E(tip)}</title><rect x="{x1:.1f}" y="{y+5}" width="{max(x2-x1-1,1):.1f}" height="{RH-10}" rx="3" class="{cls}" style="fill:{COL[tier]}"/>')
                if x2 - x1 > 34:
                    o.append(f'<text x="{x1+3:.1f}" y="{y+RH/2+4}" class="bl">{E(lab if x2-x1>len(lab)*6.2 else lab[:max(3,int((x2-x1)/6.5))])}</text>')
                o.append("</g>")
    for k2, (t, lab, c) in enumerate(marks):
        X = x(t); yy = TOP + RH * len(gpus) + 18 + (k2 % 2) * 14
        o.append(f'<line x1="{X:.1f}" y1="{TOP-4}" x2="{X:.1f}" y2="{yy-10}" class="{c}"/><text x="{X+3:.1f}" y="{yy}" class="mt {c}t">{E(lab)}</text>')
    o.append(f"</svg><figcaption>{E(cap)}</figcaption></figure>")
    return "".join(o)


ms = S["milestones"]
g9 = gantt(S, 45, "9 GPUs (firo + gpubox-1 + gpubox-2): Granite val for the draft done " + ms["granite_val"][1] + "; test H1-H5 "
           + ms["granite_test_H1_H5"][1] + ", H6 " + ms["test_H6"][1] + ". The 9 GPUs stop being full at " + S["first_idle"][1]
           + ". Thick red outline: the critical path to the draft's val results (gen5 training, then gen5 + v4 on val). Dashed red: the chunk that ends each test milestone. Grey: running or armed now.",
           [(0.3, "now 7:18 PM", "mk"), (ms["granite_val"][0], "Granite val done", "mkg"), (ms["granite_test_H1_H5"][0], "test H1-H5", "mka"),
            (ms["test_H6"][0], "H6", "mkr"), (S["first_idle"][0], "9 GPUs no longer full", "mk"), (S["aws"]["gpubox-2"]["stop_t"], "stop gpubox-2", "mkr"),
            (S["aws"]["gpubox-1"]["stop_t"], "stop gpubox-1", "mkr")])


def mrow(lbl, k):
    cells = "".join(f"<td class='n'>{E(X['milestones'].get(k, (0, 'cut'))[1])}</td>" for X in (S, SD, SK0, SB1))
    return f"<tr><td>{E(lbl)}</td>{cells}</tr>"


MILE = [("Granite val for the draft (all 8 cube cells on .r69h + capability)", "granite_val"), ("Option-B check (gen5 v4box with case, val)", "optionB_decision"),
        ("Qwen val (retrained on gen5 data)", "qwen_val"), ("Olmo SFT val", "olmo_val"), ("Granite test H1-H5 (+ declared read 1)", "granite_test_H1_H5"),
        ("Qwen test (declared)", "qwen_test"), ("Granite test H6 (last of the primary family)", "test_H6"), ("Olmo test", "olmo_test"), ("Last job (any GPU, incl. firo)", "all")]
mtab = "".join(mrow(a, b) for a, b in MILE)


def boxrow(X, lbl):
    a = X["aws"]
    c = "".join(f"<td class='n'>{E(a[b]['last_job'])}</td><td class='n'>{E(a[b]['stop'])}</td><td class='n'>{a[b]['hours']:.1f} h · ${a[b]['usd']}</td>" for b in ("gpubox-2", "gpubox-1"))
    return f"<tr><td>{E(lbl)}</td>{c}<td class='n'><b>${X['aws_total']}</b></td><td class='n'>${X['jev_usd']:.0f}</td><td class='n'>{X['gpu_hours']:.0f}</td></tr>"


btab = (boxrow(S, "Default: fill all 9 GPUs to the end") + boxrow(SD, "Drain gpubox-2 from " + DB["X_et"] + " (recommended)")
        + boxrow(SK0, "Default, Qwen kernels fail") + boxrow(SB1, "Default with option B for H5"))

rep = dict(ROWS=rows, G9=g9, MTAB=mtab, BTAB=btab, GH=f"{S['gpu_hours']:.0f}", GVAL=ms["granite_val"][1].split(" ", 1)[1],
           T15=ms["granite_test_H1_H5"][1], H6=ms["test_H6"][1], QT=ms["qwen_test"][1], OT=ms["olmo_test"][1], ALL=ms["all"][1],
           FI=S["first_idle"][1], L2=S["aws"]["gpubox-2"]["last_job"], L1=S["aws"]["gpubox-1"]["last_job"], S2=S["aws"]["gpubox-2"]["stop"], S1=S["aws"]["gpubox-1"]["stop"], AWS=str(S["aws_total"]),
           DX=DB["X_et"], DS2=SD["aws"]["gpubox-2"]["stop"], DL2=SD["aws"]["gpubox-2"]["last_job"], DS1=SD["aws"]["gpubox-1"]["stop"],
           DAWS=str(SD["aws_total"]), DSAVE=str(S["aws_total"] - SD["aws_total"]), DALL=SD["milestones"]["all"][1], DOT=SD["milestones"]["olmo_test"][1],
           J=f"{S['jev_usd']:.0f}", F5H6=S5["milestones"]["test_H6"][1], F5AWS=str(S5["aws_total"]), K0Q=SK0["milestones"]["qwen_val"][1],
           K0ALL=SK0["milestones"]["all"][1], B1AWS=str(SB1["aws_total"]), B1ALL=SB1["milestones"]["all"][1])
page = open(TPL).read()
for k, v in rep.items():
    page = page.replace("{{" + k + "}}", v)
assert "{{" not in page, page[page.index("{{"):page.index("{{") + 40]
open(OUT_HTML, "w").write(page)

md = ["| tier | job | model | cell | split | GPU-h | basis | Jev $ | depends on | status | when (9 GPUs, default) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for j in S["jobs"]:
    md.append(f"| {j['tier']} | {j['name']} | {j['model']} | {j['cond']} | {j['split']} | {j['hours']:.1f} | {LAB(j['src'])}: {j['src']} | "
              f"{('%.2f' % j['jev']) if j.get('jev') else '-'} | {', '.join(DEPN.get(d, d) for d in j['deps']) or '-'} | {j.get('status') or 'queued'} | {seg_text(j) or '-'} |")
gl = []
for X, name in ((S, "9 GPUs, default"), (SD, "9 GPUs, drain gpubox-2 from " + DB["X_et"])):
    gl.append(f"\n**{name}**\n")
    for g in X["gpus"]:
        segs = sorted((s["start"], s["end"], j["id"] + (f"#{k+1}" if len(j["segs"]) > 1 else "")) for j in X["jobs"] for k, s in enumerate(j.get("segs") or []) if s["gpu"] == g)
        gl.append(f"- {g}: " + "; ".join(f"{i} {et(a)}-{et(b)}" for a, b, i in segs))
open(OUT_MD, "w").write("\n".join(md) + "\n\n## Per-GPU timelines (from plan.json)\n" + "\n".join(gl) + "\n")
print("ok")
