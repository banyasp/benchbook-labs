"""Build docs/site/gpu-queue.html and docs/ops/gpu-queue-20261216.md from plan.json (gpuq.py). Claude, 2026-12-16."""
import json, html, sys, datetime as dt

P = json.load(open(sys.argv[1]))
OUT_HTML, OUT_MD = sys.argv[2], sys.argv[3]
S5, S9, S9AE = P["scen"]["5gpu|k1|B1"], P["scen"]["9gpu|k1|B0"], P["scen"]["9gpu|k1|B0|AE"]
T0 = dt.datetime(2026, 12, 16, 19, 0)
E = html.escape


def et(t):
    return (T0 + dt.timedelta(hours=t)).strftime("%a %-I:%M %p")


TIER = dict(A="1 · Granite val for the draft", B="2 · replication val (Qwen, Olmo), option-B check, capability",
            C="3 · Granite test H1-H5 + declared read 1", D="4 · test H6 (last)", E="5 · Qwen test (declared, amendment 1)",
            F="6 · Olmo test", G="7 · lower-priority val", H="8 · deferred replication", I="9 · new models (blocked / low)")
CUT5 = dict(F="cut 4", G="cut 3", H="cut 2", I="cut 1")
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


def jobrow(j5, j9):
    st = j5.get("status") or "queued"
    if not j5.get("segs") and j5["tier"] in CUT5:
        s5 = f"deferred ({CUT5[j5['tier']]})"
    else:
        s5 = seg_text(j5) or "-"
    s9 = (seg_text(j9) if j9 else None) or ("not scheduled" if j9 else "-")
    lab = LAB(j5["src"])
    deps = ", ".join(DEPN.get(d, d) for d in j5["deps"]) or "-"
    return (f'<tr data-t="{j5["tier"]}"><td>{E(j5["tier"])}</td><td><b>{E(j5["name"])}</b></td><td>{E(j5["model"])}</td><td>{E(j5["cond"])}</td>'
            f'<td>{E(j5["split"])}</td><td class="n">{j5["hours"]:.1f}</td><td><span class="lab {LCLS[lab]}">{lab}</span> <small>{E(j5["src"])}</small></td>'
            f'<td class="n">{"$%.2f" % j5["jev"] if j5.get("jev") else "-"}</td><td>{E(deps)}</td><td>{E(st)}</td><td>{E(s5)}</td><td>{E(s9)}</td></tr>')


j9 = {j["id"]: j for j in S9["jobs"]}
rows = "".join(jobrow(j, j9.get(j["id"])) for j in S5["jobs"])

# ---------- Gantt
COL = dict(A="var(--green)", B="var(--blue)", C="var(--amber)", D="var(--red)", E="#8a63c9", F="#8a63c9", G="var(--grey)", H="var(--grey)", R="var(--grey)")
CRIT_VAL = {"TRAIN", "G5V4"}


def gantt(S, title, tmax, cap):
    gpus = S["gpus"]
    W, LW, RH, TOP = 1180, 92, 34, 34
    x = lambda t: LW + (t + 1) * (W - LW - 8) / (tmax + 1)
    H = TOP + RH * len(gpus) + 30
    o = [f'<figure><svg class="gantt" viewBox="0 0 {W} {H}" role="img" aria-label="{E(cap)}">']
    # day/6h grid
    for t in range(-1, int(tmax) + 1):
        if (t + 19) % 6 == 0:
            X = x(t); lab = (T0 + dt.timedelta(hours=t)).strftime("%a %-I %p")
            o.append(f'<line x1="{X:.1f}" y1="{TOP-6}" x2="{X:.1f}" y2="{TOP+RH*len(gpus)}" class="gl"/>'
                     f'<text x="{X+3:.1f}" y="{TOP-10}" class="tk">{E(lab)}</text>')
    names = dict(F="firo L40S", G0="gpubox-1 0", G1="gpubox-1 1", G2="gpubox-1 2", G3="gpubox-1 3",
                 H0="gpubox-2 0", H1="gpubox-2 1", H2="gpubox-2 2", H3="gpubox-2 3")
    lastH15 = max(((s["end"], j["id"], s) for j in S["jobs"] if j["id"] in ("T_BASEV4", "T_G5MIN", "T_BASEBOX", "T_G5BOX") for s in j.get("segs") or []), default=None, key=lambda z: z[0])
    lastH6 = max(((s["end"], j["id"], s) for j in S["jobs"] if j["id"] == "T_G5V4" for s in j.get("segs") or []), default=None, key=lambda z: z[0])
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
                cls = "bar"
                if j["id"] in CRIT_VAL: cls += " crit"
                if lastH15 and s is lastH15[2]: cls += " critd"
                if lastH6 and s is lastH6[2]: cls += " critd"
                lab = j["id"].replace("T_", "T:") + (f"#{k+1}" if len(segs) > 1 else "")
                tip = f"{j['name']} · {g} · {et(s['start'])} → {et(s['end'])}"
                o.append(f'<g><title>{E(tip)}</title><rect x="{x1:.1f}" y="{y+5}" width="{max(x2-x1-1,1):.1f}" height="{RH-10}" rx="3" class="{cls}" style="fill:{COL[tier]}"/>')
                if x2 - x1 > 34:
                    o.append(f'<text x="{x1+3:.1f}" y="{y+RH/2+4}" class="bl">{E(lab if x2-x1>len(lab)*6.2 else lab[:max(3,int((x2-x1)/6.5))])}</text>')
                o.append("</g>")
    # markers
    ms = S["milestones"]
    marks = [(0.18, "now 7:11 PM", "mk"), (ms["granite_val"][0], "Granite val done", "mkg"), (ms["granite_test_H1_H5"][0], "test H1-H5 done", "mka"),
             (ms["test_H6"][0], "H6 done", "mkr")]
    for k2, (t, lab, c) in enumerate(marks):
        X = x(t)
        o.append(f'<line x1="{X:.1f}" y1="{TOP-4}" x2="{X:.1f}" y2="{TOP+RH*len(gpus)+6}" class="{c}"/>'
                 f'<text x="{X+3:.1f}" y="{TOP+RH*len(gpus)+20}" class="mt {c}t">{E(lab)}</text>')
    o.append(f"</svg><figcaption>{E(cap)}</figcaption></figure>")
    return "".join(o)


TMAX = 48.5
g5 = gantt(S5, "5 GPUs", TMAX, "Default, 5 GPUs (firo + gpubox-1): Granite val for the draft is done Thu "
           + S5["milestones"]["granite_val"][1].split(" ", 1)[1] + "; the Granite test reads H1-H5 end " + S5["milestones"]["granite_test_H1_H5"][1]
           + " and H6 " + S5["milestones"]["test_H6"][1] + ". Thick red outline: the critical path to the draft's val results (gen5 training, then gen5 + v4 on val). Dashed red: the chunk that ends each test milestone. Grey: running or armed now.")
g9 = gantt(S9, "9 GPUs", TMAX, "If gpubox-2 is ready by 10 PM Wed (it is not launched yet): the same val; test H1-H5 end " + S9["milestones"]["granite_test_H1_H5"][1]
           + ", H6 " + S9["milestones"]["test_H6"][1] + ", Qwen test " + S9["milestones"]["qwen_test"][1] + ", Olmo test " + S9["milestones"]["olmo_test"][1]
           + "; the four extra GPUs also run the work the 5-GPU plan cuts.")


def mrow(lbl, k):
    def cell(S):
        v = S["milestones"].get(k)
        return v[1] if v else "cut"
    return f"<tr><td>{E(lbl)}</td><td class='n'>{E(cell(S5))}</td><td class='n'>{E(cell(P['scen']['5gpu|k0|B1']))}</td><td class='n'>{E(cell(S9AE))}</td><td class='n'>{E(cell(S9))}</td><td class='n'>{E(cell(P['scen']['9gpu|k0|B0']))}</td></tr>"


MILE = [("Granite val for the draft (all 8 cube cells on .r69h + capability)", "granite_val"), ("Option-B check (gen5 v4box with case, val)", "optionB_decision"),
        ("Qwen val (retrained on gen5 data)", "qwen_val"), ("Olmo SFT val", "olmo_val"), ("Granite test H1-H5 (+ declared read 1)", "granite_test_H1_H5"),
        ("Qwen test (declared)", "qwen_test"), ("Granite test H6 (last)", "test_H6"), ("Olmo test", "olmo_test"), ("Last job", "all")]
mtab = "".join(mrow(a, b) for a, b in MILE)


def boxrow(S, lbl):
    a = S["aws"]
    cells = []
    for b in ("gpubox-1", "gpubox-2"):
        if b in a:
            cells.append(f"<td class='n'>{E(a[b]['until'])}</td><td class='n'>{a[b]['hours']:.1f} h · ${a[b]['usd']}</td>")
        else:
            cells.append("<td class='n'>-</td><td class='n'>-</td>")
    tot = sum(a[b]["usd"] for b in ("gpubox-1", "gpubox-2") if b in a)
    return f"<tr><td>{E(lbl)}</td>{''.join(cells)}<td class='n'><b>${tot}</b></td><td class='n'>${S['jev_usd']:.0f}</td><td class='n'>{S['gpu_hours']:.0f}</td></tr>"


btab = (boxrow(S5, "5 GPUs, default (cuts 1-4, option B)") + boxrow(P["scen"]["5gpu|k1|B0"], "5 GPUs, H5 run in full (val rejects option B)")
        + boxrow(P["scen"]["5gpu|k0|B1"], "5 GPUs, Qwen kernels fail") + boxrow(S9AE, "9 GPUs, the same work as the 5-GPU plan")
        + boxrow(S9, "9 GPUs, full queue (nothing cut)") + boxrow(P["scen"]["9gpu|k0|B0"], "9 GPUs, full, Qwen kernels fail"))

TH = {k: round(v, 1) for k, v in S9["tier_hours"].items()}
cut_i = 25.4

page = open(sys.argv[4]).read()  # template with {{...}} slots
rep = dict(ROWS=rows, G5=g5, G9=g9, MTAB=mtab, BTAB=btab,
           GH5=f"{S5['gpu_hours']:.0f}", GH9=f"{S9['gpu_hours']:.0f}", GVAL=S5["milestones"]["granite_val"][1].split(" ", 1)[1],
           T5=S5["milestones"]["granite_test_H1_H5"][1], H65=S5["milestones"]["test_H6"][1], T9=S9["milestones"]["granite_test_H1_H5"][1],
           H69=S9["milestones"]["test_H6"][1], B1S5=S5["aws"]["gpubox-1"]["until"], B1U5=str(S5["aws"]["gpubox-1"]["usd"]),
           B1S9=S9AE["aws"]["gpubox-1"]["until"], B2S9=S9AE["aws"]["gpubox-2"]["until"], U9AE=str(S9AE["aws"]["gpubox-1"]["usd"] + S9AE["aws"]["gpubox-2"]["usd"]),
           J5=f"{S5['jev_usd']:.0f}", J9=f"{S9['jev_usd']:.0f}", TF=str(TH.get("F")), TG=str(TH.get("G")), THH=str(TH.get("H")),
           QV5=S5["milestones"]["qwen_val"][1], OV5=S5["milestones"]["olmo_val"][1], QT5=S5["milestones"]["qwen_test"][1])
for k, v in rep.items():
    page = page.replace("{{" + k + "}}", v)
assert "{{" not in page, page[page.index("{{"):page.index("{{") + 40]
open(OUT_HTML, "w").write(page)

# ---------- markdown job table for the ops file
md = ["| tier | job | model | cell | split | GPU-h | basis | Jev $ | depends on | status | 5 GPUs | 9 GPUs |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for j in S5["jobs"]:
    jj = j9.get(j["id"])
    s5 = seg_text(j) or (f"deferred ({CUT5[j['tier']]})" if j["tier"] in CUT5 else "-")
    s9 = (seg_text(jj) if jj else None) or "-"
    md.append(f"| {j['tier']} | {j['name']} | {j['model']} | {j['cond']} | {j['split']} | {j['hours']:.1f} | {LAB(j['src'])}: {j['src']} | "
              f"{('%.2f' % j['jev']) if j.get('jev') else '-'} | {', '.join(DEPN.get(d, d) for d in j['deps']) or '-'} | {j.get('status') or 'queued'} | {s5} | {s9} |")
gl = []
for S, name in ((S5, "5 GPUs (default)"), (S9, "9 GPUs (full queue)")):
    gl.append(f"\n**{name}**\n")
    for g in S["gpus"]:
        segs = sorted((s["start"], s["end"], j["id"] + (f"#{k+1}" if len(j["segs"]) > 1 else "")) for j in S["jobs"] for k, s in enumerate(j.get("segs") or []) if s["gpu"] == g)
        gl.append(f"- {g}: " + "; ".join(f"{i} {et(a)}-{et(b)}" for a, b, i in segs))
open(OUT_MD, "w").write("\n".join(md) + "\n\n## Per-GPU timelines (from plan.json)\n" + "\n".join(gl) + "\n")
print("ok")
