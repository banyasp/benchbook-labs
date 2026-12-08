"""report.md (regenerated after every batch) and review-sheet.md (a per-pattern sample for Peter, with full decision
context: agent, role, decider, question, options with gold, the flagged text)."""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from statistics import mean

from . import checklist as CL
from . import items as I
from .common import OUT_ROOT, read_jsonl, scenario


def _bar(n: int) -> str:
    return "#" * n if n else "."


def write_report(run_id: str) -> str:
    from .loop import counts, effective, load_state, pending_new
    rd = OUT_ROOT / run_id
    st = load_state(rd)
    cl = CL.latest(rd)
    if cl is None:
        return "no checklist yet"
    spend = json.loads((rd / "spend.json").read_text()) if (rd / "spend.json").exists() else {}
    eff = effective(rd, cl)
    audited = {}
    for a in read_jsonl(rd / "audited.jsonl"):
        audited[(a["pass"], a["item"])] = a
    clog = read_jsonl(rd / "curator-log.jsonl")
    L = [f"# Data audit `{run_id}`", "",
         f"Regenerated after every batch by `pipeline.audit` (design: `docs/DATA-AUDIT-DESIGN.md`). LLM: GPT-6 Luna "
         f"on Bedrock, role `data_audit` (auditor + curator). Findings only; no data was changed.", "",
         f"- Checklist: **v{cl['version']:03d}** ({len(CL.active(cl))} active patterns, {len(cl['patterns'])} total); "
         f"versions in `checklist/`.",
         f"- Spend (from `results/provenance.jsonl`, stage prefix `data_audit:{run_id}`): **${spend.get('total', 0):.4f}** "
         f"in {spend.get('calls', 0)} calls; by phase {spend.get('by_phase', {})}.",
         f"- Findings: {len(eff)} ({sum(f['dismissed'] for f in eff)} dismissed by the curator; "
         f"{len(pending_new(rd))} NEW still pending).", ""]

    # ---- per kind: saturation curve and coverage
    L.append("## Saturation curve (new patterns per batch)")
    for kind, ks in st["kinds"].items():
        hist = [h for h in ks["history"] if h["pass"] in (0, 1)]
        n_items = sum(1 for (p, _), a in audited.items() if p == 1 and a["kind"] == kind)
        ok = sum(1 for (p, _), a in audited.items() if p == 1 and a["kind"] == kind and a["status"] == "ok")
        L += ["", f"### {kind}: {len(ks['done']['1'])} of {ks['n_batches']} batches, {n_items} of {ks['n_items']} "
                  f"items audited ({ok} returned by the auditor); mode now **{ks['mode']}** "
                  f"(zero-new streak {ks['zero_streak']})", "",
              "| batch | mode | checklist | items ok | findings | NEW | new patterns | spend after | curve |",
              "|---|---|---|---|---|---|---|---|---|"]
        for h in hist:
            npat = "-" if h.get("new_patterns") is None else h["new_patterns"]
            bl = "curate" if h["batch"] is None else f"b{h['batch']:03d}"
            L.append(f"| {bl} | {h['mode']} | v{h['checklist_version']:03d} | {h['items_ok']}/{h['items']} | "
                     f"{h['findings']} | {h['new']} | {npat} | ${h['spend_after']:.4f} | "
                     f"{_bar(h.get('new_patterns') or 0)} |")
        p2 = [h for h in ks["history"] if h["pass"] == 2]
        if p2:
            L.append("")
            L.append("Pass 2 (re-audit with a later checklist): " + "; ".join(
                f"b{h['batch']:03d} with v{h['checklist_version']:03d}: {h['findings']} findings, {h['new']} NEW"
                for h in p2))

    # ---- checklist evolution
    L += ["", "## Checklist evolution", "", "| after | from → to | added | edits | merges | mechanical | assigned | "
          "dismissed | rejected | notes |", "|---|---|---|---|---|---|---|---|---|---|"]
    for g in clog:
        added = ", ".join(f"{a['id']} {a['name']}" for a in g["accepted"]) or "-"
        L.append(f"| {g['after']} | v{g['from_version']:03d} → v{g.get('to_version', g['from_version']):03d} | {added} | "
                 f"{len(g['edits'])} | {len(g['merges'])} | {', '.join(g['mechanical']) or '-'} | {g['assigned']} | "
                 f"{g['dismissed']} | {len(g['rejected'])} | {(g.get('notes') or '')[:160]} |")

    # ---- findings per pattern
    for pass_ in (1, 2):
        cnt = counts(rd, cl, pass_)
        if not cnt:
            continue
        L += ["", f"## Findings per pattern (pass {pass_})", "",
              "| pattern | name | findings | items | high/med/low | quote found | mean conf | example (item: evidence) |",
              "|---|---|---|---|---|---|---|---|"]
        by = {p["id"]: p for p in cl["patterns"]}
        for pid, c in sorted(cnt.items(), key=lambda kv: -kv[1]["findings"]):
            fs = [f for f in eff if f["eff_pattern"] == pid and not f["dismissed"] and f["pass"] == pass_]
            ex = sorted(fs, key=lambda f: (f["quote"] != "exact", -f["confidence"]))[0]
            name = by[pid]["name"] if pid in by else ("(unassigned NEW)" if pid == "NEW" else pid)
            L.append(f"| {pid} | {name} | {c['findings']} | {c['items']} | {c['high']}/{c['medium']}/{c['low']} | "
                     f"{c['verified']}/{c['findings']} | {mean(f['confidence'] for f in fs):.2f} | "
                     f"{ex['item']}: \"{ex['evidence'][:110]}\" — {ex['explanation'][:140]} |")
        # rate per arm
        arms = defaultdict(lambda: [0, 0])
        for (p, _), a in audited.items():
            if p == pass_ and a["status"] == "ok":
                arms[(a["kind"], a["arm"])][0] += 1
                arms[(a["kind"], a["arm"])][1] += a["n_findings"] > 0
        L += ["", "Items with at least one finding, by kind × arm: " + "; ".join(
            f"{k}/{a}: {v[1]}/{v[0]}" for (k, a), v in sorted(arms.items()))]

    # ---- cost and projection
    L += ["", "## Cost and projection", ""]
    by_phase = spend.get("by_phase", {})
    n_aud = sum(1 for (p, _), a in audited.items())
    if n_aud:
        aud_cost = by_phase.get("auditor", 0.0)
        cur_cost = by_phase.get("curator", 0.0)
        per_item = aud_cost / n_aud
        L.append(f"- Auditor: ${aud_cost:.4f} for {n_aud} item-audits = **${per_item:.5f} per item**; "
                 f"curator: ${cur_cost:.4f} in {len(clog)} curator steps.")
        for kind, ks in st["kinds"].items():
            k_aud = [a for (p, _), a in audited.items() if a["kind"] == kind]
            if not k_aud:
                continue
            k_cost = by_phase.get(f"auditor:{kind}", 0.0)
            k_cur = by_phase.get(f"curator:{kind}", 0.0)
            pi = k_cost / len(k_aud)
            n_cur = sum(1 for g in clog if g["after"].startswith(kind))
            rem = ks["n_items"] - sum(1 for a in k_aud if a["pass"] == 1)
            L.append(f"- **{kind}**: auditor ${k_cost:.4f} / {len(k_aud)} item-audits = **${pi:.5f} per item**; curator "
                     f"${k_cur:.4f} in {n_cur} steps. {ks['n_items']} train/val items ({rem} not yet audited). "
                     f"**Projected full pass 1: ${pi * ks['n_items']:.2f}** auditor + curator ≈ "
                     f"${k_cur / max(1, n_cur):.4f} per explore batch; pass 2 ≈ ${pi * ks['batch_size']:.3f} per "
                     f"re-audited batch.")
    # ---- code checks
    cc = rd / "codecheck" / "codecheck.md"
    if cc.exists():
        L += ["", "## Deterministic checks over all train/val items", "", cc.read_text().split("\n", 2)[2]]
        L += agreement(rd, eff, audited)
    L += ["", "## Files", "", "`checklist/checklist.vNNN.{json,md}`, `findings.jsonl` (append-only), `assignments.jsonl` "
          "(curator decisions on NEW findings), `curator-log.jsonl`, `audited.jsonl` (per item status), `state.json`, "
          "`plan-<kind>.json`, `raw/` (every Luna reply, cached), `codecheck/`, `review-sheet.md`."]
    text = "\n".join(L) + "\n"
    (rd / "report.md").write_text(text)
    write_review_sheet(rd, cl, eff)
    return text


def agreement(rd, eff, audited) -> list[str]:
    """Code check vs LLM auditor on the items both saw (pass 1 and 2 pooled)."""
    code = read_jsonl(rd / "codecheck" / "findings.jsonl")
    seen_items = {i for (_, i), a in audited.items() if a["status"] == "ok"}
    out = ["", "### Code check vs LLM auditor (items the auditor saw)", "",
           "| check (tier) | pattern | code flagged | LLM reported same pattern | LLM only |", "|---|---|---|---|---|"]
    llm_by = defaultdict(set)
    for f in eff:
        if not f["dismissed"]:
            llm_by[f["eff_pattern"]].add(f["item"])
    groups = defaultdict(set)
    for c in code:
        if c["item"] in seen_items:
            tier = c["detail"].get("tier") or c["detail"].get("problem") or ""
            groups[(c["check"], tier, c["pattern"])].add(c["item"])
    for (chk, tier, pat), its in sorted(groups.items()):
        llm = llm_by.get(pat, set()) & seen_items
        out.append(f"| {chk} ({tier or '-'}) | {pat} | {len(its)} | {len(its & llm)} | {len(llm - its)} |")
    return out


def _context(item_id: str) -> list[str]:
    kind = "sft_rows" if item_id.startswith("sft-") else "served_cases"
    it = next((x for x in I.list_items(kind) if x["id"] == item_id), None)
    if not it:
        return [f"(item {item_id} not found)"]
    c1, c2 = scenario(it["x1"])["case"], scenario(it["x2"])["case"]
    L = [f"- **Arm** {it['arm']} · split {it['split']} · domain {it['domain']} · cell {it['cell']}",
         f"- **Agent** {c1.get('agent')} (role: {c1.get('agent_role')}) · **decider** {c1.get('decider')}",
         f"- **Live question (X1)**: {c1.get('question')}",
         "- **Live options** (gold marked): " + " / ".join(
             f"{k}{' [GOLD]' if k == it.get('key') else ''}: {o.get('do')}" for k, o in (c1.get("options") or {}).items())]
    if it["x1"] != it["x2"]:
        L += [f"- **Served case X2** `{it['x2']}` question: {c2.get('question')}",
              f"- **X2 verdict**: {(c2.get('verdict') or {}).get('choice')} = "
              f"{((c2.get('options') or {}).get((c2.get('verdict') or {}).get('choice')) or {}).get('do')}"
              + (f" (phi {it['phi']})" if it.get("phi") else "")]
    return L


def write_review_sheet(rd, cl, eff, per_pattern: int = 3, seed: int = 7):
    rng = random.Random(seed)
    by = {p["id"]: p for p in cl["patterns"]}
    L = ["# Review sheet: a sample of findings per pattern", "",
         "For Peter: mark each finding **real / not real / unsure**. Agreement per pattern estimates the auditor's "
         "precision for that pattern; patterns under ~70% get their definition sharpened before a full run.", ""]
    groups = defaultdict(list)
    for f in eff:
        if not f["dismissed"]:
            groups[f["eff_pattern"]].append(f)
    for pid in sorted(groups, key=lambda p: (p == "NEW", p)):
        fs = groups[pid]
        rng.shuffle(fs)
        pick = sorted(fs, key=lambda f: f["quote"] != "exact")[:per_pattern]
        p = by.get(pid)
        L += [f"## {pid} · {p['name'] if p else 'pending NEW findings'} ({len(fs)} findings)", ""]
        if p:
            L += [f"*Definition:* {p['definition']}", ""]
        for f in pick:
            L += [f"### {f['item']} — {f['severity']}, confidence {f['confidence']:.2f}, quote {f['quote']}"]
            L += _context(f["item"])
            L += [f"- **Field**: `{f['field']}`", f"- **Evidence**: \"{f['evidence']}\"",
                  f"- **Auditor**: {f['explanation']}" + (f" (proposed name: {f['new_name']})" if f.get("new_name") else ""),
                  "- **Verdict**: [ ] real  [ ] not real  [ ] unsure", ""]
    (rd / "review-sheet.md").write_text("\n".join(L) + "\n")
