"""The audit loop: stratified batches -> auditor (Luna + current checklist) -> curator (Luna) -> next checklist.

Per kind, state.json tracks the mode:
  explore  auditor + curator after every batch; new patterns per batch are counted (the saturation curve);
  sweep    after K consecutive batches with 0 new patterns: the final checklist, no curator, the remaining items.
Pass 2 re-audits the batches audited with an older checklist, with the latest one (no curator), for consistent
coverage. Everything is append-only and resumable: raw replies are cached per call, a finished batch is never
re-run, findings / assignments / curator-log are jsonl, checklist versions are never overwritten.
"""
from __future__ import annotations

import json
import random
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import checklist as CL
from . import items as I
from .common import OUT_ROOT, append_jsonl, quote_found, read_jsonl, write_json
from .llm import BudgetExceeded, Spend, call

PROMPTS = Path(__file__).parent / "prompts"
AUDITOR_PROMPT = "auditor.v3.md"   # v1: pilot1 sft_rows b000; v2: rest of pilot1 (2026-12-08); v3 fixes the neighbor and revised arm descriptions (P25, P26 artifacts)
CURATOR_PROMPT = "curator.v2.md"   # v1 (no split) used for pilot1 sft_rows b000-b003
SEVERITIES = ("high", "medium", "low")
PENDING_CAP = 80


# ------------------------------------------------------------------ run state
def run_dir(run_id: str) -> Path:
    return OUT_ROOT / run_id


def load_state(rd: Path) -> dict:
    p = rd / "state.json"
    return json.loads(p.read_text()) if p.exists() else {"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                                         "kinds": {}}


def save_state(rd: Path, st: dict):
    write_json(rd / "state.json", st)


def spend_for(rd: Path, run_id: str) -> Spend:
    return Spend(f"data_audit:{run_id}", rd / "spend.json")


def stratified_plan(items: list[dict], batch_size: int, seed: int) -> list[list[str]]:
    """Proportional stratified order over (arm, domain): within a stratum items are shuffled; an item's sort key is
    (rank in stratum + jitter) / stratum size, so every prefix of the order (and so every batch) samples the strata
    roughly in proportion. Deterministic for a seed."""
    rng = random.Random(seed)
    strata = defaultdict(list)
    for it in sorted(items, key=lambda x: x["id"]):
        strata[(it["arm"], it["domain"])].append(it["id"])
    keyed = []
    for _, ids in sorted(strata.items()):
        rng.shuffle(ids)
        n = len(ids)
        keyed += [((r + rng.random()) / n, i) for r, i in enumerate(ids)]
    order = [i for _, i in sorted(keyed)]
    return [order[k:k + batch_size] for k in range(0, len(order), batch_size)]


def ensure_plan(rd: Path, st: dict, kind: str, batch_size: int, seed: int) -> dict:
    ks = st["kinds"].get(kind)
    if ks is None:
        items = I.list_items(kind)
        plan = stratified_plan(items, batch_size, seed)
        write_json(rd / f"plan-{kind}.json", {"kind": kind, "seed": seed, "batch_size": batch_size,
                                              "n_items": len(items), "batches": plan})
        ks = st["kinds"][kind] = {"seed": seed, "batch_size": batch_size, "n_items": len(items),
                                  "n_batches": len(plan), "mode": "explore", "zero_streak": 0,
                                  "done": {"1": [], "2": []}, "history": []}
    return ks


def plan_batches(rd: Path, kind: str) -> list[list[str]]:
    return json.loads((rd / f"plan-{kind}.json").read_text())["batches"]


# ------------------------------------------------------------------ findings bookkeeping
def all_findings(rd: Path) -> list[dict]:
    seen = {}
    for f in read_jsonl(rd / "findings.jsonl"):
        seen[f["fid"]] = f
    return list(seen.values())


def assignments(rd: Path) -> dict[str, dict]:
    out = {}
    for a in read_jsonl(rd / "assignments.jsonl"):
        out[a["fid"]] = a
    return out


def resolve(pid: str, cl: dict) -> str:
    by = {p["id"]: p for p in cl["patterns"]}
    seen = set()
    while pid in by and by[pid].get("status") == "merged" and by[pid].get("merged_into") and pid not in seen:
        seen.add(pid)
        pid = by[pid]["merged_into"]
    return pid


def effective(rd: Path, cl: dict, findings: list[dict] | None = None) -> list[dict]:
    """Findings with their effective pattern (curator assignment, merges resolved); dismissed ones flagged."""
    asg = assignments(rd)
    out = []
    for f in findings if findings is not None else all_findings(rd):
        g = dict(f)
        a = asg.get(f["fid"])
        p = a["pattern"] if a else f["pattern"]
        g["dismissed"] = p == "DISMISSED"
        g["eff_pattern"] = p if g["dismissed"] else resolve(p, cl)
        out.append(g)
    return out


def counts(rd: Path, cl: dict, pass_: int | None = None) -> dict:
    c = defaultdict(lambda: {"findings": 0, "items": set(), "high": 0, "medium": 0, "low": 0, "verified": 0})
    for f in effective(rd, cl):
        if f["dismissed"] or (pass_ and f["pass"] != pass_):
            continue
        d = c[f["eff_pattern"]]
        d["findings"] += 1
        d["items"].add(f["item"])
        d[f["severity"]] = d.get(f["severity"], 0) + 1
        d["verified"] += f["quote"] in ("exact", "partial")
    return {k: {**v, "items": len(v["items"])} for k, v in c.items()}


def pending_new(rd: Path) -> list[dict]:
    asg = assignments(rd)
    return [f for f in all_findings(rd) if f["pattern"] == "NEW" and f["fid"] not in asg]


# ------------------------------------------------------------------ auditor
def auditor_messages(cl: dict, kind: str, rendered: list[tuple[str, str]]) -> list[dict]:
    sys = (PROMPTS / AUDITOR_PROMPT).read_text().format(
        severity_general=cl["severity_general"], checklist=CL.to_markdown(cl, for_prompt=True, kind=kind))
    parts = [f"You will audit {len(rendered)} items of kind `{kind}`.", ""]
    for n, (iid, txt) in enumerate(rendered, 1):
        parts += [f"=================== ITEM {n} of {len(rendered)}: {iid} ===================", txt, ""]
    parts.append("Audit every item against the checklist. Reply with the JSON object only.")
    return [{"role": "system", "content": sys}, {"role": "user", "content": "\n".join(parts)}]


def normalize(raw: dict, *, item: dict, text: str, cl: dict, meta: dict, k: int) -> dict | None:
    if not isinstance(raw, dict):
        return None
    ids = {p["id"] for p in CL.active(cl, item["kind"])}
    pat = str(raw.get("pattern") or "NEW").strip().split()[0].strip(".,:")
    unknown = None
    if pat != "NEW" and pat not in ids:
        unknown, pat = pat, "NEW"
    sev = str(raw.get("severity") or "medium").lower()
    sev = sev if sev in SEVERITIES else "medium"
    try:
        conf = max(0.0, min(1.0, float(raw.get("confidence", 0.5))))
    except (TypeError, ValueError):
        conf = 0.5
    ev = str(raw.get("evidence") or "")[:400]
    return {"fid": f"{meta['run']}:p{meta['pass']}:{item['kind']}:b{meta['batch']:03d}:{item['id']}:{k}",
            "run": meta["run"], "pass": meta["pass"], "mode": meta["mode"], "kind": item["kind"],
            "batch": meta["batch"], "checklist_version": cl["version"], "item": item["id"], "arm": item["arm"],
            "domain": item["domain"], "split": item["split"], "pattern": pat,
            "new_name": (raw.get("new_name") or None) if pat == "NEW" else None,
            "pattern_as_reported": unknown, "severity": sev, "field": str(raw.get("field") or "")[:120],
            "evidence": ev, "explanation": str(raw.get("explanation") or "")[:600], "confidence": conf,
            "quote": quote_found(ev, text), "auditor_prompt": AUDITOR_PROMPT, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def audit_batch(rd: Path, run_id: str, kind: str, bidx: int, ids: list[str], cl: dict, *, pass_: int, mode: str,
                spend: Spend, budget: float, chunk: int, workers: int) -> dict:
    by_id = {it["id"]: it for it in I.list_items(kind)}
    batch_items = [by_id[i] for i in ids]
    rendered = [(it["id"], I.render(it)) for it in batch_items]
    text_of = dict(rendered)
    chunks = [rendered[k:k + chunk] for k in range(0, len(rendered), chunk)]
    meta = {"run": run_id, "pass": pass_, "batch": bidx, "mode": mode}

    def one(ci):
        stage = f"data_audit:{run_id}:auditor:{kind}:p{pass_}:b{bidx:03d}:c{ci}"
        cache = rd / "raw" / kind / f"p{pass_}-b{bidx:03d}-c{ci}.json"
        msgs = auditor_messages(cl, kind, chunks[ci])
        parsed, text, cached = call(msgs, stage=stage, cache=cache, spend=spend, budget=budget)
        if parsed is None and not cached and text:          # one retry on unparseable JSON
            cache2 = rd / "raw" / kind / f"p{pass_}-b{bidx:03d}-c{ci}-r1.json"
            parsed, text, _ = call(msgs, stage=stage + ":r1", cache=cache2, spend=spend, budget=budget)
        return ci, parsed, text

    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(one, range(len(chunks))))

    findings, audited = [], []
    for ci, parsed, text in results:
        got = {}
        for rec in (parsed or {}).get("items", []) if isinstance(parsed, dict) else []:
            if isinstance(rec, dict) and rec.get("item") in text_of:
                got[rec["item"]] = rec.get("findings") or []
        for iid, _ in chunks[ci]:
            it = by_id[iid]
            status = "ok" if iid in got else ("refused" if parsed is None and not text else
                                              "parse_error" if parsed is None else "not_returned")
            fs = []
            for k, raw in enumerate(got.get(iid, [])):
                f = normalize(raw, item=it, text=text_of[iid], cl=cl, meta=meta, k=k)
                if f:
                    fs.append(f)
            findings += fs
            audited.append({"run": run_id, "pass": pass_, "mode": mode, "kind": kind, "batch": bidx, "item": iid,
                            "arm": it["arm"], "domain": it["domain"], "split": it["split"],
                            "checklist_version": cl["version"], "status": status, "n_findings": len(fs)})
    append_jsonl(rd / "findings.jsonl", findings)
    append_jsonl(rd / "audited.jsonl", audited)
    return {"findings": len(findings), "new": sum(f["pattern"] == "NEW" for f in findings),
            "items_ok": sum(a["status"] == "ok" for a in audited), "items": len(audited)}


# ------------------------------------------------------------------ curator
OVERSIZE_MIN, OVERSIZE_SHARE, OVERSIZE_SAMPLE = 12, 0.25, 30


def _brief(f: dict) -> dict:
    return {"id": f["fid"], "item": f["item"], "kind": f["kind"], "arm": f["arm"], "proposed_name": f.get("new_name"),
            "severity": f["severity"], "confidence": f["confidence"], "field": f["field"], "evidence": f["evidence"],
            "quote_found_in_item": f["quote"], "explanation": f["explanation"]}


def oversized(rd: Path, cl: dict) -> dict[str, list[dict]]:
    """Active patterns holding >= OVERSIZE_SHARE of all live findings (and >= OVERSIZE_MIN): pattern -> sample."""
    eff = [f for f in effective(rd, cl) if not f["dismissed"] and f["eff_pattern"] != "NEW"]
    by = defaultdict(list)
    for f in eff:
        by[f["eff_pattern"]].append(f)
    act = {p["id"] for p in CL.active(cl)}
    out = {}
    for pid, fs in by.items():
        if pid in act and len(fs) >= OVERSIZE_MIN and len(fs) >= OVERSIZE_SHARE * len(eff):
            out[pid] = sorted(fs, key=lambda f: f["ts"])[-OVERSIZE_SAMPLE:]
    return out


def curator_messages(cl: dict, pending: list[dict], cnt: dict, over: dict | None = None) -> list[dict]:
    pend = [_brief(f) for f in pending]
    ov = "\n\n".join(f"### {pid} ({len(fs)} sampled findings)\n" + json.dumps([_brief(f) for f in fs], indent=1,
                                                                                ensure_ascii=False)
                      for pid, fs in (over or {}).items()) or "(none)"
    sys = (PROMPTS / CURATOR_PROMPT).read_text().format(
        checklist=CL.to_markdown(cl, counts=cnt, for_prompt=False), oversized=ov,
        pending=json.dumps(pend, indent=1, ensure_ascii=False))
    return [{"role": "system", "content": sys},
            {"role": "user", "content": f"{len(pend)} pending NEW findings. Curate. JSON only."}]


def apply_curator(rd: Path, cl: dict, dec: dict, pending: list[dict], label: str,
                  over: dict | None = None) -> tuple[dict, dict]:
    """Returns (next checklist or the same one if unchanged, log record). Enforces the support rule in code."""
    pend = {f["fid"]: f for f in pending}
    sampled = {f["fid"]: (pid, f) for pid, fs in (over or {}).items() for f in fs}
    new = json.loads(json.dumps(cl))
    v = cl["version"] + 1
    by = {p["id"]: p for p in new["patterns"]}
    log = {"after": label, "from_version": cl["version"], "accepted": [], "rejected": [], "assigned": 0,
           "dismissed": 0, "edits": [], "merges": [], "mechanical": [], "notes": dec.get("notes")}
    asg = []
    changed = False
    for a in dec.get("assign") or []:
        fid, pid = a.get("finding"), a.get("pattern")
        if fid in pend and pid in by and by[pid].get("status") == "active":
            asg.append({"fid": fid, "pattern": pid, "by": "curator", "after": label})
            log["assigned"] += 1
    for d in dec.get("dismiss") or []:
        if d.get("finding") in pend:
            asg.append({"fid": d["finding"], "pattern": "DISMISSED", "why": d.get("why"), "by": "curator", "after": label})
            log["dismissed"] += 1
    for np in dec.get("new_patterns") or []:
        sup = [s for s in np.get("supporting_findings") or [] if s in pend]
        items = {pend[s]["item"] for s in sup}
        strong = len(sup) >= 1 and any(pend[s]["severity"] == "high" and pend[s]["confidence"] >= 0.8 for s in sup)
        if not (len(items) >= 2 or strong) or not np.get("definition"):
            log["rejected"].append({"name": np.get("name"), "supporting": sup, "why": "support rule not met"})
            continue
        pid = CL.next_id(new)
        kinds = [k for k in (np.get("applies_to") or []) if k in I.KINDS] or sorted({pend[s]["kind"] for s in sup})
        p = {"id": pid, "name": str(np.get("name"))[:80], "applies_to": kinds, "definition": np["definition"],
             "detect": np.get("detect") or "", "severity_rule": np.get("severity_rule") or "",
             "examples": [{"item": pend[s]["item"], "note": pend[s]["explanation"][:160]} for s in sup[:2]],
             "status": "active", "merged_into": None, "mechanical": bool(np.get("mechanical")),
             "mechanical_rule": np.get("mechanical_rule"), "code_check": None, "llm": True,
             "source": f"curator after {label}", "added_in": v,
             "history": [{"version": v, "event": "added", "supporting": sup}]}
        new["patterns"].append(p)
        by[pid] = p
        asg += [{"fid": s, "pattern": pid, "by": "curator", "after": label} for s in sup]
        log["accepted"].append({"id": pid, "name": p["name"], "supporting": sup})
        changed = True
    for sp in dec.get("split") or []:
        parent = by.get(sp.get("pattern"))
        if not parent or parent.get("status") != "active":
            continue
        made = []
        for ch in sp.get("into") or []:
            fids = [x for x in ch.get("findings") or [] if x in sampled and sampled[x][0] == parent["id"]]
            if len({sampled[x][1]["item"] for x in fids}) < 2 or not ch.get("definition"):
                log["rejected"].append({"name": ch.get("name"), "supporting": fids, "why": "split child: support rule"})
                continue
            pid = CL.next_id(new)
            kinds = [k for k in (ch.get("applies_to") or []) if k in I.KINDS] or list(parent["applies_to"])
            p = {"id": pid, "name": str(ch.get("name"))[:80], "applies_to": kinds, "definition": ch["definition"],
                 "detect": ch.get("detect") or "", "severity_rule": ch.get("severity_rule") or parent["severity_rule"],
                 "examples": [{"item": sampled[x][1]["item"], "note": sampled[x][1]["explanation"][:160]} for x in fids[:2]],
                 "status": "active", "merged_into": None, "mechanical": False, "mechanical_rule": None,
                 "code_check": None, "llm": True, "source": f"curator split of {parent['id']} after {label}",
                 "added_in": v, "history": [{"version": v, "event": "split from", "parent": parent["id"],
                                              "supporting": fids}]}
            new["patterns"].append(p)
            by[pid] = p
            asg += [{"fid": x, "pattern": pid, "by": "curator-split", "after": label} for x in fids]
            log["accepted"].append({"id": pid, "name": p["name"], "supporting": fids, "split_from": parent["id"]})
            made.append(pid)
        if made:
            if sp.get("parent_definition"):
                parent["history"].append({"version": v, "event": "split", "children": made, "old": parent["definition"]})
                parent["definition"] = sp["parent_definition"]
            else:
                parent["history"].append({"version": v, "event": "split", "children": made})
            log.setdefault("splits", []).append({"parent": parent["id"], "children": made})
            changed = True
    for e in dec.get("edits") or []:
        p = by.get(e.get("pattern"))
        if p and e.get("field") in ("definition", "detect", "severity_rule") and e.get("new"):
            p["history"].append({"version": v, "event": "edit", "field": e["field"], "old": p[e["field"]],
                                 "why": e.get("why")})
            p[e["field"]] = e["new"]
            log["edits"].append({"pattern": p["id"], "field": e["field"]})
            changed = True
    for m in dec.get("merge") or []:
        a, b = by.get(m.get("from")), by.get(m.get("into"))
        if a and b and a is not b and a["status"] == "active" and b["status"] == "active":
            a["status"], a["merged_into"] = "merged", b["id"]
            a["history"].append({"version": v, "event": "merged", "into": b["id"], "why": m.get("why")})
            log["merges"].append({"from": a["id"], "into": b["id"]})
            changed = True
    for m in dec.get("mechanical") or []:
        p = by.get(m.get("pattern"))
        if p and not p.get("mechanical"):
            p["mechanical"], p["mechanical_rule"] = True, m.get("rule")
            p["history"].append({"version": v, "event": "flagged mechanical", "rule": m.get("rule")})
            log["mechanical"].append(p["id"])
            changed = True
    append_jsonl(rd / "assignments.jsonl", asg)
    if changed:
        new["version"], new["created_after"] = v, label
        return new, log
    return cl, log


def curate(rd: Path, run_id: str, cl: dict, label: str, spend: Spend, budget: float) -> tuple[dict, dict]:
    pending = pending_new(rd)
    pending.sort(key=lambda f: f["ts"])
    shown = pending[-PENDING_CAP:]
    over = oversized(rd, cl) if "v1" not in CURATOR_PROMPT else {}
    if not shown and not over:
        log = {"after": label, "from_version": cl["version"], "accepted": [], "rejected": [], "assigned": 0,
               "dismissed": 0, "edits": [], "merges": [], "mechanical": [], "notes": "no pending NEW findings",
               "skipped_call": True}
    else:
        stage = f"data_audit:{run_id}:curator:{label}"
        parsed, text, _ = call(curator_messages(cl, shown, counts(rd, cl), over), stage=stage,
                               cache=rd / "raw" / "curator" / f"{label}.json", spend=spend, budget=budget)
        if not isinstance(parsed, dict):
            parsed = {"notes": f"curator reply unparseable ({len(text)} chars); everything stays pending"}
        cl2, log = apply_curator(rd, cl, parsed, shown, label, over)
        log["pending_shown"], log["pending_total"] = len(shown), len(pending)
        log["oversized"] = {k: len(v) for k, v in over.items()}
        log["curator_prompt"] = CURATOR_PROMPT
        if cl2 is not cl:
            CL.save(rd, cl2, counts=counts(rd, cl2))
            log["to_version"] = cl2["version"]
        cl = cl2
    log["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    append_jsonl(rd / "curator-log.jsonl", [log])
    return cl, log


def curate_now(run_id: str, kind: str, budget: float) -> dict:
    """One curator step outside a batch (e.g. after a prompt change). If it adds patterns and the kind is in sweep,
    the kind goes back to explore (streak 0): a changed checklist must be explored again before sweeping."""
    rd = run_dir(run_id)
    st = load_state(rd)
    ks = st["kinds"][kind]
    n = len([g for g in read_jsonl(rd / "curator-log.jsonl") if g["after"].startswith(f"{kind}-manual")])
    cl, log = curate(rd, run_id, CL.latest(rd), f"{kind}-manual{n}", spend_for(rd, run_id), budget)
    if log["accepted"]:
        ks["mode"], ks["zero_streak"] = "explore", 0
        ks["history"].append({"batch": None, "pass": 0, "mode": "curate", "checklist_version": log["from_version"],
                              "findings": 0, "new": 0, "items_ok": 0, "items": 0, "new_patterns": len(log["accepted"]),
                              "checklist_after": cl["version"], "spend_after": round(spend_for(rd, run_id).refresh(), 5)})
        save_state(rd, st)
    from .report import write_report
    write_report(run_id)
    return log


def link_check(run_id: str, pattern: str, check: str, llm_off: bool, why: str) -> int:
    """The engineer step: a pattern flagged mechanical gets a code check (codecheck.CHECKS). Writes a new checklist
    version with the link (and, with llm_off, removes the pattern from the auditor's active list)."""
    from .codecheck import CHECKS
    if check not in {c.id for c in CHECKS}:
        raise KeyError(f"no code check `{check}` in codecheck.CHECKS")
    rd = run_dir(run_id)
    cl = json.loads(json.dumps(CL.latest(rd)))
    p = next(x for x in cl["patterns"] if x["id"] == pattern)
    v = cl["version"] + 1
    p["history"].append({"version": v, "event": "code check linked", "check": check, "llm_off": llm_off, "why": why})
    p["code_check"], p["mechanical"] = check, True
    if llm_off:
        p["llm"] = False
    cl["version"], cl["created_after"] = v, f"link {pattern} -> {check}"
    CL.save(rd, cl, counts=counts(rd, cl))
    append_jsonl(rd / "curator-log.jsonl", [{"after": f"link-{pattern}", "from_version": v - 1, "to_version": v,
                                              "accepted": [], "rejected": [], "assigned": 0, "dismissed": 0,
                                              "edits": [], "merges": [], "mechanical": [pattern],
                                              "notes": f"engineer: {pattern} -> codecheck.{check}"
                                                       + (" (auditor no longer looks)" if llm_off else "") + f". {why}",
                                              "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}])
    return v


# ------------------------------------------------------------------ driver
def run(run_id: str, kind: str, n_batches: int, budget: float, *, batch_size: int = 25, chunk: int = 5,
        workers: int = 5, k_stop: int = 3, seed: int = 7, pass2: bool = False, no_curator: bool = False):
    from .report import write_report
    rd = run_dir(run_id)
    rd.mkdir(parents=True, exist_ok=True)
    gi = rd / ".gitignore"
    if not gi.exists():
        gi.write_text("# audit data stays on the box (Peter: no data in git); reports and checklists may be committed\n"
                      "raw/\n*.jsonl\nspend.json\nstate.json\nplan-*.json\ncodecheck/*.jsonl\n")
    st = load_state(rd)
    if CL.latest(rd) is None:
        CL.save(rd, CL.seed())
    ks = ensure_plan(rd, st, kind, batch_size, seed)
    save_state(rd, st)
    spend = spend_for(rd, run_id)
    plan = plan_batches(rd, kind)
    ran = 0
    try:
        if pass2:
            cl = CL.latest(rd)
            todo = [b for b in ks["done"]["1"] if b not in ks["done"]["2"]
                    and any(h["batch"] == b and h["pass"] == 1 and h["checklist_version"] < cl["version"]
                            for h in ks["history"])]
            for b in todo[:n_batches]:
                res = audit_batch(rd, run_id, kind, b, plan[b], cl, pass_=2, mode="pass2", spend=spend,
                                  budget=budget, chunk=chunk, workers=workers)
                ks["done"]["2"].append(b)
                ks["history"].append({"batch": b, "pass": 2, "mode": "pass2", "checklist_version": cl["version"],
                                      **res, "new_patterns": None, "spend_after": round(spend.refresh(), 5)})
                save_state(rd, st)
                ran += 1
                print(f"[audit] {kind} pass2 b{b:03d}: {res}  spend ${spend.total:.4f}", flush=True)
        else:
            for b in range(len(plan)):
                if ran >= n_batches:
                    break
                if b in ks["done"]["1"]:
                    continue
                cl = CL.latest(rd)
                mode = ks["mode"]
                res = audit_batch(rd, run_id, kind, b, plan[b], cl, pass_=1, mode=mode, spend=spend, budget=budget,
                                  chunk=chunk, workers=workers)
                new_pats = None
                if mode == "explore" and not no_curator:
                    cl2, log = curate(rd, run_id, cl, f"{kind}-b{b:03d}", spend, budget)
                    new_pats = len(log["accepted"])
                    ks["zero_streak"] = ks["zero_streak"] + 1 if new_pats == 0 else 0
                    if ks["zero_streak"] >= k_stop:
                        ks["mode"] = "sweep"
                        print(f"[audit] {kind}: {k_stop} batches with no new pattern -> sweep mode", flush=True)
                ks["done"]["1"].append(b)
                ks["history"].append({"batch": b, "pass": 1, "mode": mode, "checklist_version": cl["version"], **res,
                                      "new_patterns": new_pats, "checklist_after": CL.latest(rd)["version"],
                                      "spend_after": round(spend.refresh(), 5)})
                save_state(rd, st)
                ran += 1
                print(f"[audit] {kind} b{b:03d} ({mode}, checklist v{cl['version']}): {res} new_patterns={new_pats} "
                      f"spend ${spend.total:.4f}", flush=True)
                write_report(run_id)
    except BudgetExceeded as e:
        print(f"[audit] stopped: {e}", flush=True)
    save_state(rd, st)
    write_report(run_id)
    return ran
