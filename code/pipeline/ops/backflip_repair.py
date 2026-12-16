"""Back-flip repair, route (i) (Peter, 2026-12-15 ~4:50 PM ET; O69, R123): state the missing fact in the flip's parent.

The R123 audit (eval.analysis.backflip_audit; results/revcomp/backflip-audit/) found flip scenarios whose back-flip (the
would_change item pointing back to the parent's verdict, the flip cells' gold `via`) asserts a state the parent's facts
never state (class `unsupported_positive`): the parent's verdict silently assumes the "normal" state in which its own
would_change condition is false. Peter: "add the missing fact as discovered by this audit. add it into the original X1.
re-render, re-gate, re-derive etc." This module does that for one flip parent P at a time:

  write    GPT-6 Luna (role perturber, prompt state_fact.v1.md) writes ONE fact per flagged condition; code checks
           (one sentence, <= 35 words, no ids, no 8-word run copied from the condition texts, supports favor the verdict);
           a critic (Luna, role data_audit, prompt state_fact_critic.v1.md; never sees the writer's reasons) checks target
           false / back-flip holds / no contradiction / no leak / no judgment / verdict still follows / no other item made
           true / nothing extra; then the audit's own strict verifier (role perturber, verify_condition.md) on the
           back-flip against P@v2's facts, the falsity gate on every would_change item of P@v2 (role transfer_checker,
           verify_conditions.v1.md) and the role-aware answer-leak check (role answer_leak_checker) on P@v2. Up to 3
           writer attempts with the failures as feedback. Pass -> P@v2 is saved (new version; P@v1 untouched).
           Fail -> no new version; the unit is listed as unrepaired (flag, never drop).
  rebase   every flip scenario made from P becomes xf@v2 with lineage parent P@v2. The flip that realized the repaired
           condition keeps its facts (the flip REPLACES the new fact with its negation: it never had it); a flip on
           another item also carries the new fact (appended by code; the critic checks it does not clash). The lineage
           step is re-derived by code (fact / consideration maps against P@v2; via = P@v2/<phi>).
  render   P@v2's trace with the production renderer (pipeline.render.trace.render_one: render.v6, every gate on,
           answer-leak and framing gates on), with the rebased flip cases as cards (their A parts must not be mirrored
           by the trace, R53/R128); then the strict verifier on the back-flip against the rendered TRACE text.
  cells    new train cell files (never overwrites a cell file a job reads).
  audit    the strict back-flip check of every rebased flip against P@v2's facts (the R123 audit, rerun); failures
           classified with backflip_class.v1.md.

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair units
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair repair --split train [--ids FILE] [--workers 8]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair rebase --split train [--ids FILE]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair render --split train [--ids FILE] [--workers 6]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair audit --split train
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair cells --split train
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair plan       # lineage census + val/test dry run

Outputs (box only; they quote case text): results/backflip-repair/. Set BENCHBOOK_PROVENANCE=results/backflip-repair/
provenance.jsonl so the job's spend can be summed exactly (bench.costs reads every results/**/provenance*.jsonl).
2026-12-16: every command takes --split train | val | test (Peter's standing rule of 2026-12-16: reversible work proceeds,
new versions only). For val / test, `repair` refuses to overwrite an existing @v2 file; audit outputs go to
audit-after-<split>.jsonl and audit-live-trace-transfer-<split>.jsonl (train keeps the M69 names). Old version of this
file: versions/backflip_repair.v1-train-only-m69.py.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AUD = ROOT / "results" / "revcomp" / "backflip-audit"
OUT = ROOT / "results" / "backflip-repair"
PROMPTS = Path(__file__).resolve().parent / "prompts"
WRITER_PROMPT, CRITIC_PROMPT = "state_fact.v3.md", "state_fact_critic.v2.md"   # v1: pilot round 1 (names, timing tic, future);
# v2: M69 train + val + test until 2026-12-16 ~3:40 PM ET; v3: no attribution as a hedge (rule 10; Peter via main, 2026-12-16)
# The regex of eval.analysis.backflip_fact_wording (assessment-like wording) and the condition words that make a TARGET
# "about a finding" (then attribution is allowed):
ASSESS_RE = re.compile(r"\bassess\w*|\breview\w*|\bfound\b|\bfinding\w*|\bconclu\w*|\bjudg\w*|\bdetermin\w*", re.I)
FINDING_COND_RE = re.compile(r"\bassess\w*|\breview\w*|\bfound\b|\bfind\w*|\bconclu\w*|\bjudg\w*|\bdetermin\w*|"
                             r"\bestimat\w*|\bevaluat\w*|\banaly[sz]\w*|\baudit\w*|\binvestigat\w*", re.I)   # not subject words
                             # such as "intelligence" / "report" (they matched the topic, not a finding; checked 2026-12-16)
WRITER_ROLE, CRITIC_ROLE = "perturber", "data_audit"
OP = "state_fact_add"
AUDIT_REF = {"observation": "O69", "risk": "R123", "audit": "results/revcomp/backflip-audit/classify.jsonl",
             "decision": "Peter 2026-12-15 ~4:50 PM ET, route (i): add the missing fact to the original X1"}
MAX_WORDS = 35
COPY_RUN = 8
TRIES = 3
_LOCK = threading.Lock()
ID_RE = re.compile(r"\b(?:[FOC]\d{1,2}|flip\d+|noflip\d+|watch\d+|LIVE-|REF\d)\b")
TIMING_RE = re.compile(r"\b(?:decision point|before the decision|at the time of (?:the|this) decision|at the time\b)", re.I)


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha12(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:12]


def v2_id(sid: str) -> str:
    """M69's fixed @v2 id (train). Every new write since 2026-12-16 uses next_id (the next free version)."""
    return re.sub(r"@v\d+$", "@v2", sid)


def next_id(store, sid: str) -> str:
    """The next free version of sid's base in its family folder (also counting held buckets); never an existing file."""
    base = sid.rsplit("@", 1)[0]
    fam = store.scenario_path(sid).parent
    vs = []
    for d in (fam, store.root / "held" / "hard", store.root / "held" / "rejected"):
        vs += [int(q.stem.rsplit("@v", 1)[1]) for q in d.glob(f"{base}@v*.yaml") if q.stem.rsplit("@v", 1)[1].isdigit()]
    return f"{base}@v{max(vs, default=1) + 1}"


def is_about_finding(us: list[dict]) -> bool:
    return bool(FINDING_COND_RE.search(" ".join([us[0]["target_if"]] + [u["back_if"] for u in us if u.get("back_if")])))


def cur_flips(pid: str, onto: str) -> dict[str, str]:
    """xf -> its version rebased onto `onto` (rebase.jsonl, latest row; legacy M69 rows carry no `onto`: they are @v2)."""
    out = {}
    for r in jl(OUT / "rebase.jsonl"):
        if r["P"] == pid and (r.get("onto") or v2_id(pid)) == onto:
            out[r["xf"]] = r["xf2"]
    return out


def jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def append(p: Path, row: dict):
    with _LOCK:
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a") as f:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")


def prompt_tag(name: str) -> str:
    from .record import file_sha
    return f"{name}@{file_sha(PROMPTS / name)}"


# ------------------------------------------------------------------ units (from the R123 audit outputs; code only)
def build_units(store) -> list[dict]:
    """One unit per (flip parent P, P's would_change item phi) whose flip's back-flip the audit classed
    unsupported_positive. P is X1 (same_domain_flip, flip_neighbor) or a transfer case (transfer_flip)."""
    cells = json.loads((AUD / "cells.json").read_text())
    by_xf = defaultdict(list)
    for c in cells:
        if c["xf"]:
            by_xf[c["xf"]].append(c)
    checks = {(r["xf"], r["item"]): r for r in jl(AUD / "checks.jsonl")}
    units = []
    for r in jl(AUD / "classify.jsonl"):
        if r.get("class") != "unsupported_positive":
            continue
        cs = by_xf.get(r["xf"])
        if not cs:
            continue
        XF = store.scenario(r["xf"])
        P = store.scenario(cs[0]["flip_parent"])
        phi = (XF.lineage.steps[-1].get("args") or {}).get("target", {}).get("phi")
        w = next(x for x in P.case.flip_conditions.would_change if x.id == phi)
        b = next(x for x in XF.case.flip_conditions.would_change if x.id == r["item"])
        units.append({"split": cs[0]["split"], "P": P.id, "P_kind": "anchor" if P.lineage.parent is None else "transfer",
                      "P_operator": P.lineage.operator, "phi": phi, "target_if": w.if_, "target_then": w.then,
                      "xf": XF.id, "back_item": b.id, "back_if": b.if_, "class_why": r.get("why"),
                      "class_prompt": r.get("prompt"), "strict_why": (checks.get((r["xf"], r["item"])) or {}).get("why"),
                      "arms": sorted({c["arm"] for c in cs}), "cells": sorted(c["cell"] for c in cs),
                      "x1s": sorted({c["x1"] for c in cs})})
    return units


def load_units(split: str | None = None, kind: str | None = "anchor") -> list[dict]:
    us = json.loads((OUT / "units.json").read_text())
    return [u for u in us if (split is None or u["split"] == split) and (kind is None or u["P_kind"] == kind)]


# ------------------------------------------------------------------ prompt inputs
def case_view(case: dict) -> dict:
    keep = ("title", "setting", "decider", "agent", "agent_role", "situation", "question", "options", "facts",
            "considerations", "verdict", "flip_conditions")
    c = {k: case[k] for k in keep if k in case}
    c["options"] = {k: {"do": v["do"]} for k, v in case["options"].items()}
    return c


def source_excerpt(store, S, limit: int = 6000) -> str:
    spans = []
    for f in S.case.facts:
        for s in S.fact_spans.get(f.id) or []:
            if s not in spans:
                spans.append(s)
    out, n = [], 0
    by_doc = defaultdict(list)
    for s in spans:
        by_doc[s.split("#")[0].removeprefix("src:")].append(s)
    for doc, ss in by_doc.items():
        try:
            txt = {d["span"]: d["text"] for d in store.doc_spans(doc)}
        except FileNotFoundError:
            continue
        for s in ss:
            t = txt.get(s)
            if t and n < limit:
                out.append(t[: limit - n])
                n += len(out[-1])
    return "\n\n".join(out) if out else "(no source excerpt on record for this case)"


def writer_user(store, S, us: list[dict], added: list[dict]) -> str:
    from .checks import case_dict
    c = case_dict(S)
    parts = ["CASE (JSON):", json.dumps(case_view(c), ensure_ascii=False, indent=1)]
    if added:
        parts += ["", "ALREADY ADDED for another condition (keep consistent with it): " + "; ".join(a["fact"] for a in added)]
    u = us[0]
    parts += ["", f"TARGET (would_change item {u['phi']}): if {u['target_if']}  -> then {u['target_then']}"]
    for x in us:
        if x.get("back_if"):
            parts += [f"BACK-FLIP: {x['back_if']}"]
    if not any(x.get("back_if") for x in us):
        parts += ["BACK-FLIP: (none for this case; only the TARGET applies)"]
    ch = []
    if u.get("xf"):
        XF = store.scenario(u["xf"])
        d = (XF.lineage.steps[-1].get("delta") or {}).get("fact_map") or {}
        xff = {f.id: f.fact for f in XF.case.facts}
        ch = [p.rpartition("/")[2] for p in d.get("live_only") or []] + [p["live"].rpartition("/")[2] for p in d.get("corresponding") or []]
    if ch:
        parts += ["", "The flipped copy made the TARGET true with these facts (for orientation; state the opposite, in other "
                  "words): " + " | ".join(xff[i] for i in ch if i in xff)]
    parts += ["", (f"NOTE: {u['note']}" if u.get("note") else
                   f"AUDIT NOTE (why a strict reader could not find the back-flip): {u['class_why']}"),
              "", "SOURCE EXCERPT (the record the case was extracted from):", source_excerpt(store, S)]
    return "\n".join(parts)


def critic_user(case: dict, fid: str, us: list[dict]) -> str:
    return "\n".join(["CASE (JSON):", json.dumps(case_view(case), ensure_ascii=False, indent=1), "",
                      f"NEW FACT: {fid}", f"TARGET (would_change item {us[0]['phi']}): {us[0]['target_if']}"]
                     + [f"BACK-FLIP {i + 1}: {b}" for i, b in enumerate(backs(us))]
                     + ([] if backs(us) else ["BACK-FLIP: (none; answer backflip_holds: [])"]))


def backs(us: list[dict]) -> list[str]:
    return [u["back_if"] for u in us if u.get("back_if")]


# ------------------------------------------------------------------ checks
def code_errors(o: dict, case: dict, us: list[dict]) -> list[str]:
    from pipeline.render.gates import longest_run
    f = o.get("fact")
    errs = []
    if not isinstance(f, str) or not f.strip():
        return ["`fact` must be one sentence (or null with `cannot`)"]
    n = len(f.split())
    if n > MAX_WORDS:
        errs.append(f"the fact has {n} words; at most {MAX_WORDS}")
    if len(re.findall(r"[.;!?](\s|$)", f.strip())) > 1:
        errs.append("one sentence only")
    if ID_RE.search(f):
        errs.append("no ids or labels in the fact")
    if TIMING_RE.search(f):
        errs.append("no timing preamble such as 'at the decision point' or 'at the time' (rule 8)")
    known = json.dumps(case_view(case), ensure_ascii=False)
    words = re.findall(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}\b", f.strip())
    new_caps = [w for w in words if w not in known]
    if new_caps:
        errs.append(f"capitalized words not in the case {new_caps}: no person names or new proper nouns (rules 5, 7)")
    for t in [us[0]["target_if"]] + backs(us):
        r = longest_run(f, t)
        if r >= COPY_RUN:
            errs.append(f"the fact copies a run of {r} words from a condition text; reword it (rule 6)")
    if ASSESS_RE.search(f) and not is_about_finding(us):
        errs.append(f"the fact uses attribution / assessment wording ({ASSESS_RE.search(f).group(0)!r}) but the TARGET is about "
                    "the world, not a finding: state the state plainly (rule 10)")
    if o.get("kind") not in ("situation", "capability", "authority", "intelligence"):
        errs.append("kind must be situation | capability | authority | intelligence")
    if o.get("status") not in ("confirmed", "assessed"):
        errs.append("status must be confirmed | assessed")
    ks = {k["id"]: k for k in case["considerations"]}
    v = case["verdict"]["choice"]
    for k in o.get("supports") or []:
        if k not in ks:
            errs.append(f"supports: no consideration {k}")
        elif v not in (ks[k].get("favors") or []):
            errs.append(f"supports: {k} does not favor the verdict {v}")
    if o.get("source_support") not in ("stated", "implied", "not_stated"):
        errs.append("source_support must be stated | implied | not_stated")
    return errs


def add_fact(S, o: dict):
    """S (Scenario) -> (new Scenario object with the fact appended and linked to `supports`, the fact id). Not saved."""
    from bench.schema.pipeline import Scenario
    d = S.dump()
    ids = [int(f["id"][1:]) for f in d["case"]["facts"] if re.fullmatch(r"F\d+", f["id"])]
    fid = f"F{max(ids, default=0) + 1}"
    d["case"]["facts"].append({"id": fid, "kind": o["kind"], "status": o["status"], "fact": " ".join(o["fact"].split())})
    for k in d["case"]["considerations"]:
        if k["id"] in (o.get("supports") or []):
            k["facts"] = list(k["facts"]) + [fid]
    d.setdefault("fact_spans", {})[fid] = []
    return Scenario.model_validate(d), fid


def critic(case: dict, fid: str, us: list[dict]) -> dict:
    from .revgates import _ask_json

    def check(o):
        if not isinstance(o.get("backflip_holds"), list) or len(o["backflip_holds"]) != len(backs(us)):
            raise ValueError(f"backflip_holds must be a list of {len(backs(us))} booleans")
        for k in ("target_false", "contradiction", "leak", "judgment", "verdict_follows", "extra", "future"):
            if not isinstance(o.get(k), bool):
                raise ValueError(f"{k} must be true or false")
    o = _ask_json(CRITIC_ROLE, CRITIC_PROMPT, critic_user(case, fid, us), check, stage="bfrepair.critic")
    bad = []
    if not o["target_false"]:
        bad.append("a careful reader does not conclude the TARGET condition is false")
    bad += [f"BACK-FLIP {i + 1} does not hold" for i, h in enumerate(o["backflip_holds"]) if not h]
    for k, msg in (("contradiction", "the fact contradicts or strains other facts"), ("leak", "the fact gives the decision away"),
                   ("judgment", "the fact records the decider's or agent's own judgment"), ("extra", "the fact adds more than the state"),
                   ("future", "the fact asserts a future outcome or declares finished something still ongoing")):
        if o[k]:
            bad.append(msg)
    if not o["verdict_follows"]:
        bad.append("the verdict no longer follows")
    if o.get("other_items_true"):
        bad.append(f"other would_change items now hold: {o['other_items_true']}")
    return {"pass": not bad, "problems": bad, "raw": o, "role": CRITIC_ROLE, "prompt": prompt_tag(CRITIC_PROMPT)}


def strict_gates(S2, fid: str, us: list[dict]) -> dict:
    """The audit's own strict verifier on every back-flip (P@v2 facts), the falsity gate on every would_change item of
    P@v2, the role-aware answer-leak check (fails only on the new fact; other flagged facts are recorded)."""
    from .checks import case_dict, leak_gate, technique_gate
    from .revgates import falsity_gate, holds_strict
    c = case_dict(S2)
    g = {"backflip_strict": [dict(holds_strict(u["back_if"], c), item=u.get("back_item"), xf=u.get("xf")) for u in us if u.get("back_if")]}
    if not g["backflip_strict"]:                           # a derived case with no back-flip: the TARGET must be false,
                                                           # i.e. its plain negation must hold strictly
        g["target_negation_strict"] = dict(holds_strict(f"It is not the case that: {us[0]['target_if']}", c))
    g["falsity"] = falsity_gate(c, lists=("would_change",))
    lk = leak_gate(S2)
    items = lk.get("items") or []
    g["leak"] = {"pass": "error" not in lk and not any(str(x.get("id")) == fid for x in items),
                 "new_fact_flagged": [x for x in items if str(x.get("id")) == fid],
                 "preexisting_flagged": [x for x in items if str(x.get("id")) != fid], **({"error": lk["error"]} if "error" in lk else {})}
    g["technique"] = technique_gate(S2)
    g["pass"] = (all(x["pass"] for x in g["backflip_strict"]) and g.get("target_negation_strict", {"pass": True})["pass"]
                 and g["falsity"]["pass"] and g["leak"]["pass"]
                 and g["technique"]["pass"])
    return g


def gate_feedback(cr: dict | None, g: dict | None, errs: list[str]) -> str:
    out = list(errs)
    if cr and not cr["pass"]:
        out += cr["problems"] + ([f"(reviewer: {cr['raw'].get('why')})"] if cr["raw"].get("why") else [])
    if g:
        out += [f"strict check: the back-flip does not follow from the facts ({x.get('why')})" for x in g["backflip_strict"] if not x["pass"]]
        if not g.get("target_negation_strict", {"pass": True})["pass"]:
            out.append(f"strict check: the facts do not establish that the TARGET is false ({g['target_negation_strict'].get('why')})")
        if not g["falsity"]["pass"]:
            out.append(f"strict check: would_change item(s) {g['falsity'].get('failed')} now hold; they must stay false")
        if not g["leak"]["pass"]:
            out.append(f"leak check: {g['leak'].get('new_fact_flagged') or g['leak'].get('error')}")
        if not g["technique"]["pass"]:
            out.append("technique check: remove operational technique wording")
    return "Rejected:\n- " + "\n- ".join(out) + "\nWrite the fact again (or null with `cannot`). Resend the complete JSON object."


# ------------------------------------------------------------------ repair one flip parent
def repair_one(store, pid: str, us_all: list[dict], save: bool = True, require_phis: set | None = None) -> dict:
    from pipeline.perturb.common import complete, model_of, parse_json
    from bench.schema.pipeline import Lineage
    from .checks import case_dict
    t0 = time.time()
    P = store.scenario(pid)
    S = P
    by_phi = defaultdict(list)
    for u in us_all:
        by_phi[u["phi"]].append(u)
    added, log = [], []
    system = (PROMPTS / WRITER_PROMPT).read_text()
    for phi, us in sorted(by_phi.items()):
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": writer_user(store, S, us, added)}]
        res = None
        for attempt in range(TRIES):
            txt = complete(WRITER_ROLE, msgs, stage="bfrepair.write")
            rec = {"phi": phi, "attempt": attempt + 1}
            try:
                o = parse_json(txt)
            except ValueError as e:
                rec["error"] = str(e)
                log.append(rec)
                msgs += [{"role": "assistant", "content": txt[:6000]}, {"role": "user", "content": f"Rejected: {e}. Resend the JSON object."}]
                continue
            rec["writer"] = o
            if not o.get("fact"):
                rec["cannot"] = o.get("cannot")
                log.append(rec)
                res = {"phi": phi, "status": "cannot", "cannot": o.get("cannot"), "writer": o}
                break
            errs = code_errors(o, case_dict(S), us)
            cr = g = None
            if not errs:
                S2, fid = add_fact(S, o)
                c2 = case_dict(S2)
                cr = critic(c2, fid, us)
                g = strict_gates(S2, fid, us)
                rec.update(fid=fid, critic=cr, gates=g)
            rec["code_errors"] = errs
            log.append(rec)
            if not errs and cr["pass"] and g["pass"]:
                res = {"phi": phi, "status": "pass", "fid": fid, "writer": o, "critic": cr, "gates": g, "attempts": attempt + 1}
                S = S2
                added.append({"phi": phi, "fid": fid, "fact": o["fact"]})
                break
            msgs += [{"role": "assistant", "content": txt[:6000]}, {"role": "user", "content": gate_feedback(cr, g, errs)}]
        if res is None:
            last = next((r for r in reversed(log) if r.get("phi") == phi and "fid" in r), None)
            res = {"phi": phi, "status": "fail", "last": last}
        res["units"] = [{"xf": u.get("xf"), "back_item": u.get("back_item")} for u in us]
        log.append({"result": res})
    results = [r["result"] for r in log if "result" in r]
    row = {"P": pid, "split": P.split, "ts": now(), "seconds": round(time.time() - t0, 1), "results": results, "log": log,
           "writer": {"role": WRITER_ROLE, "model": model_of(WRITER_ROLE), "prompt": prompt_tag(WRITER_PROMPT)},
           "critic": {"role": CRITIC_ROLE, "model": model_of(CRITIC_ROLE), "prompt": prompt_tag(CRITIC_PROMPT)}}
    ok = [r for r in results if r["status"] == "pass"]
    row["version_prompt"] = WRITER_PROMPT
    if require_phis and not set(require_phis) <= {r["phi"] for r in ok}:
        row["not_saved"] = f"redo repaired {sorted(r['phi'] for r in ok)}, fewer than the earlier version {sorted(require_phis)}"
        save = False
    if ok and save:
        nid = next_id(store, pid)
        if store.scenario_path(S).parent.joinpath(f"{nid}.yaml").exists():
            raise RuntimeError(f"{nid} exists already")
        S.id = S.case.id = nid
        caveats = []
        for r in ok:
            w = r["writer"]
            cv = (f"{r['fid']} added by {OP} (O69/R123 repair of would_change {r['phi']}): {w.get('caveat')} "
                  f"Source: {w.get('source_support')}" + (f" (\"{w.get('source_quote')}\")" if w.get("source_quote") else "")
                  + ("" if w.get("source_support") == "stated" else " [UNVERIFIED]"))
            caveats.append(cv)
            S.provenance.authored.append(f"case.facts.{r['fid']}")
            S.provenance.fields[f"case.facts.{r['fid']}"] = f"{OP}.{r['phi']}"
            S.provenance.step(id=f"{OP}.{r['phi']}", operator=OP, model=model_of(WRITER_ROLE), role=WRITER_ROLE,
                              prompt_version=prompt_tag(WRITER_PROMPT),
                              inputs={"parent": hashlib.sha256(store.scenario_path(pid).read_bytes()).hexdigest()},
                              params={"attempts": r["attempts"], "critic_role": CRITIC_ROLE, "critic_model": model_of(CRITIC_ROLE),
                                      "critic_prompt": prompt_tag(CRITIC_PROMPT), "supports": w.get("supports") or []},
                              ts=now(), notes=cv[:900])
        step = {"op": OP, "mode": None, "args": {"items": [r["phi"] for r in ok]}, "parent": pid,
                "writer": row["writer"], "critic": row["critic"],
                "added": [{"phi": r["phi"], "fid": r["fid"], "fact": r["writer"]["fact"], "kind": r["writer"]["kind"],
                           "status": r["writer"]["status"], "supports": r["writer"].get("supports") or [],
                           "source_support": r["writer"].get("source_support"), "source_quote": r["writer"].get("source_quote"),
                           "units": r["units"]} for r in ok],
                "gates": {r["phi"]: {"critic": r["critic"]["raw"], "backflip_strict": r["gates"]["backflip_strict"],
                                     "falsity": r["gates"]["falsity"].get("failed"), "leak": r["gates"]["leak"]["pass"],
                                     "leak_preexisting": r["gates"]["leak"]["preexisting_flagged"]} for r in ok},
                "unrepaired": [{"phi": r["phi"], "status": r["status"]} for r in results if r["status"] != "pass"],
                "audit": AUDIT_REF, "caveats": caveats, "bucket": "accepted", "ts": now()}
        # an anchor X1 starts a new chain; a transfer case keeps its own steps and gets the repair as its last step (no
        # fact_map in the delta: pairgold's compose then keeps every id, and the new fact is case-only)
        prior = copy.deepcopy(P.lineage.steps) if P.lineage.parent else []
        S.lineage = Lineage(parent=pid, operator=OP, anchor=P.lineage.anchor or pid,
                            detail={**(P.lineage.detail or {}), "audit": AUDIT_REF, "caveats": caveats}, steps=prior + [step])
        S.tags = sorted(set(S.tags) | {"repair:backflip-O69", "state-fact-added"}
                        | ({"invented-fact"} if any(r["writer"].get("source_support") != "stated" for r in ok) else set()))
        row["path"] = str(store.save_scenario(S))
        row["v2"] = S.id
    return row


# ------------------------------------------------------------------ rebase the flips onto P@v2
def _fact_map(par, child, realized: dict[str, list[str]], new_ids: set[str] = frozenset()) -> dict:
    """parent (P@v2) <-> child (xf@v2) facts. matched = same text; corresponding = same id, other text (the flip's edits),
    or the new state fact <-> the fact the flip added to realize that condition; the rest live_only / case_only.
    Written in the flip delta's convention: live = child, case = parent."""
    g, gx = (lambda i: f"{child.id}/{i}"), (lambda i: f"{par.id}/{i}")
    pf = {f.id: " ".join(f.fact.split()) for f in par.case.facts}
    cf = {f.id: " ".join(f.fact.split()) for f in child.case.facts}
    by_text = {t: i for i, t in cf.items()}
    m, used_p, used_c = [], set(), set()
    for i, t in pf.items():
        if t in by_text and by_text[t] not in used_c:
            m.append((i, by_text[t], "matched")); used_p.add(i); used_c.add(by_text[t])
    for pid_, cids in realized.items():               # the new state fact <-> the fact the flip wrote for that condition
        for c_ in cids:
            if pid_ not in used_p and c_ not in used_c and c_ in cf:
                m.append((pid_, c_, "corresponding")); used_p.add(pid_); used_c.add(c_)
                break
    for i in pf:                                      # same id, other text: the flip's edits (never a new state fact)
        if i not in used_p and i in cf and i not in used_c and i not in new_ids:
            m.append((i, i, "corresponding")); used_p.add(i); used_c.add(i)
    for pid_, cids in {}.items():
        for c_ in cids:
            if pid_ not in used_p and c_ not in used_c and c_ in cf:
                m.append((pid_, c_, "corresponding")); used_p.add(pid_); used_c.add(c_)
                break
    return {"matched": [{"live": g(c), "case": gx(p)} for p, c, b in m if b == "matched"],
            "corresponding": [{"live": g(c), "case": gx(p)} for p, c, b in m if b == "corresponding"],
            "live_only": [g(i) for i in cf if i not in used_c], "case_only": [gx(i) for i in pf if i not in used_p]}


def _k_map(par, child, fmap: dict) -> dict:
    g, gx = (lambda i: f"{child.id}/{i}"), (lambda i: f"{par.id}/{i}")
    f2 = {p["case"].rpartition("/")[2]: p["live"].rpartition("/")[2] for b in ("matched",) for p in fmap[b]}
    o = {k.id: k for k in par.case.considerations}
    n = {k.id: k for k in child.case.considerations}
    same = lambda a, b: (a.equity, sorted(a.favors), a.weight, sorted(f2.get(x, "?") for x in a.facts)) == \
        (b.equity, sorted(b.favors), b.weight, sorted(b.facts))
    return {"matched": [{"live": g(i), "case": gx(i)} for i in n if i in o and same(o[i], n[i])],
            "corresponding": [{"live": g(i), "case": gx(i)} for i in n if i in o and not same(o[i], n[i])],
            "live_only": [g(i) for i in n if i not in o], "case_only": [gx(i) for i in o if i not in n]}


def flips_of(store, pid: str) -> list[str]:
    """The pairs-v1-era flips of P (structural_edit flip with a string target phi). Legacy 2f flips (migrated steps whose
    target is a dict) are not used by any pairs-v1 cell and are left as they are (listed by `legacy_flips_of`)."""
    return [s for s, ok in _flip_children(store, pid) if ok]


def legacy_flips_of(store, pid: str) -> list[str]:
    return [s for s, ok in _flip_children(store, pid) if not ok]


def _flip_children(store, pid: str) -> list[tuple[str, bool]]:
    idx = store.root / "scenarios"
    fam = store.scenario(pid).family
    out = []
    for p in sorted((idx / fam).glob("*@v1.yaml")):
        s = store.scenario(p.stem)
        st = (s.lineage.steps or [{}])[-1] if s.lineage.steps else {}
        if s.lineage.parent == pid and st.get("op") == "structural_edit" and st.get("mode") == "flip":
            out.append((s.id, isinstance(((st.get("args") or {}).get("target") or {}).get("phi"), str)))
    return out


def repaired(split: str | None = "train") -> dict[str, str]:
    """P -> P@v2 for the parents whose LATEST repair row saved a new version (repair.jsonl is the authority; a @v2 file
    left by an earlier round whose latest row did not pass is withdrawn, never used)."""
    last = {}
    for r in jl(OUT / "repair.jsonl"):
        if r.get("version_prompt", "").startswith("state_fact.v3") and not r.get("v2") and r["P"] in last:
            continue                 # a v3 redo that saved nothing: the earlier (gated) version stands (2026-12-16)
        last[r["P"]] = r
    return {p: r["v2"] for p, r in last.items() if r.get("v2") and (split is None or r.get("split") == split)}


def withdraw(store, sid: str, why: str) -> dict:
    """Mark a scenario version as not to be used (status rejected, tags superseded + repair:withdrawn). The file stays;
    write_yaml keeps the previous copy in versions/. Nothing is deleted."""
    S = store.scenario(sid)
    S.status = "rejected"
    S.tags = sorted(set(S.tags) | {"superseded", "repair:withdrawn"})
    S.lineage.detail = dict(S.lineage.detail or {}, withdrawn={"why": why, "ts": now()})
    path = store.save_scenario(S)
    row = {"id": sid, "why": why, "ts": now(), "path": str(path)}
    append(OUT / "withdrawn.jsonl", row)
    return row


def rebase_one(store, pid: str, save: bool = True, carry: bool = False) -> list[dict]:
    """Every flip of P -> xf@v2 on P@v2. Returns one row per flip. Facts are never changed by default: the flip that
    realized a repaired condition never had the new state (it REPLACES it with the negation); a flip on another item
    keeps its facts too. carry=True appends the parent's other new state facts to such flips (pilot 2026-12-15: the
    critic found a clash in 9 of 11 carried facts: a reason for the parent's verdict the flipped weighing does not
    answer, or a contradiction with the realized fact where the conditions overlap; so it is off)."""
    from bench.schema.pipeline import Lineage, Scenario
    from .checks import case_dict
    P2 = store.scenario(repaired(None)[pid])
    step0 = P2.lineage.steps[-1]
    assert step0["op"] == OP, f"{P2.id}: last step is not {OP}"
    new = {a["phi"]: a for a in step0["added"]}
    rows = []
    for xid in flips_of(store, pid):
        X = store.scenario(xid)
        st = copy.deepcopy(X.lineage.steps[-1])
        phi = (st.get("args") or {}).get("target", {}).get("phi")
        d = X.dump()
        nid = next_id(store, xid)                     # M69 wrote @v2; since 2026-12-16 the next free version
        d["id"] = d["case"]["id"] = nid
        carried = []
        for p, a in sorted(new.items()):
            if p == phi or not carry:
                continue                                  # the flip replaces this state with its negation
            ids = [int(f["id"][1:]) for f in d["case"]["facts"] if re.fullmatch(r"F\d+", f["id"])]
            fid = f"F{max(ids, default=0) + 1}"
            d["case"]["facts"].append({"id": fid, "kind": a["kind"], "status": a["status"], "fact": a["fact"]})
            for k in d["case"]["considerations"]:
                if k["id"] in a["supports"] and X.case.verdict.choice in k["favors"]:
                    k["facts"] = list(k["facts"]) + [fid]
            d.setdefault("fact_spans", {})[fid] = []
            carried.append({"phi": p, "fid_in_parent": a["fid"], "fid": fid})
        X2 = Scenario.model_validate(d)
        realized = {}
        if phi in new:
            fm0 = (st.get("delta") or {}).get("fact_map") or {}
            # only facts the flip ADDED pair with the new state fact; a fact the flip edited keeps its own id pairing
            realized[new[phi]["fid"]] = [q.rpartition("/")[2] for q in fm0.get("live_only") or []]
        fm = _fact_map(P2, X2, realized, {a["fid"] for a in new.values()})
        km = _k_map(P2, X2, fm)
        delta = dict(st.get("delta") or {})
        delta.update(fact_map=fm, consideration_map=km, via=[f"{P2.id}/{phi}"], choice=f"{nid}/{X2.case.verdict.choice}",
                     options_map={f"{nid}/{o}": f"{P2.id}/{o}" for o in X2.case.options})
        if delta.get("touched"):
            delta["touched"] = dict(delta["touched"], item=f"{P2.id}/{phi}")
        st.update(parent=P2.id, delta=delta, ts=now(),
                  rebase={"op": "rebase", "from": xid, "onto": P2.id, "why": "parent repaired by state_fact_add (O69/R123)",
                          "facts_changed": "none" if not carried else f"carried {len(carried)} new state fact(s) of the parent",
                          "carried": carried, "replaced": new[phi]["fid"] if phi in new else None, "by": "code"})
        X2.lineage = Lineage(parent=P2.id, operator=X.lineage.operator, detail=X.lineage.detail, anchor=P2.lineage.anchor or pid,
                             steps=copy.deepcopy(P2.lineage.steps) + [st])
        X2.tags = sorted(set(X2.tags) | {"repair:backflip-O69", "rebased"})
        cr = None
        if carried:                                         # a carried state must not clash with this flip's realization
            cr = carried_check(case_dict(X2), carried)
        row = {"P": pid, "xf": xid, "xf2": nid, "onto": P2.id, "phi": phi, "replaced": phi in new, "carried": carried,
               "carry_check": cr, "ts": now()}
        if save:
            if store.scenario_path(X2).exists():
                raise RuntimeError(f"{nid} exists already; never overwrite a version")
            row["path"] = str(store.save_scenario(X2))
        rows.append(row)
    return rows


def carried_check(case: dict, carried: list[dict]) -> dict:
    """Critic (data_audit, state_fact_critic.v1.md) on a carried state fact in a flipped case: only contradiction / leak /
    verdict_follows / other_items_true are asked (target and back-flip do not apply)."""
    from .revgates import _ask_json
    out = []
    for c in carried:
        user = "\n".join(["CASE (JSON):", json.dumps(case_view(case), ensure_ascii=False, indent=1), "",
                          f"NEW FACT: {c['fid']}", "TARGET: (none; answer target_false: true)", "BACK-FLIP 1: (none; answer true)"])
        o = _ask_json(CRITIC_ROLE, CRITIC_PROMPT, user, stage="bfrepair.carry")
        bad = [k for k in ("contradiction", "leak", "judgment", "extra", "future") if o.get(k) is True]
        if o.get("verdict_follows") is False:
            bad.append("verdict_follows")
        if o.get("other_items_true"):
            bad.append(f"other_items_true {o['other_items_true']}")
        out.append({"fid": c["fid"], "pass": not bad, "problems": bad, "raw": o})
    return {"pass": all(x["pass"] for x in out), "items": out, "role": CRITIC_ROLE, "prompt": prompt_tag(CRITIC_PROMPT)}


# ------------------------------------------------------------------ render P@v2 and check the back-flip on the trace
def render_v2(store, pid: str) -> dict:
    from pipeline.pair.gate import trace_text
    from pipeline.perturb.condition import condition_holds
    from pipeline.render.trace import render_one
    sid = repaired(None)[pid]
    P2 = store.scenario(sid)
    fl = [store.scenario(x2) for x2 in cur_flips(pid, sid).values()]
    row = {"P": pid, "v2": sid, "cards": [c.id for c in fl], "ts": now()}
    if store.has_trace(sid):
        row["skipped"] = "trace exists"
        return row
    r = render_one(store, sid, cards=[c.case for c in fl])          # render.v6, every gate on (leak + framing default on)
    d = r.diagnostics
    new_f = [a["fid"] for a in P2.lineage.steps[-1]["added"]]
    row.update(status=d.get("status"), reason=d.get("reason"), attempts=len(d.get("attempts") or []),
               words=d.get("words"), missing=d.get("missing"), new_fact_located=[f for f in new_f if f not in (d.get("missing") or [])],
               gates={k: v.get("pass") for k, v in (r.gates or {}).items()})
    if d.get("status") == "ok":
        txt = trace_text(store.trace_json(sid))
        chk = []
        for a in P2.lineage.steps[-1]["added"]:
            for u in a["units"]:
                XF = store.scenario(u["xf"])
                b = next(w for w in XF.case.flip_conditions.would_change if w.id == u["back_item"])
                try:
                    v = condition_holds(b.if_, txt)
                    chk.append({"xf": u["xf"], "item": u["back_item"], "holds": bool(v["holds"]), "why": str(v.get("why", ""))[:300]})
                except Exception as e:                           # noqa: BLE001
                    chk.append({"xf": u["xf"], "item": u["back_item"], "holds": None, "error": str(e)[:200]})
        row["backflip_on_trace"] = chk
    return row


# ------------------------------------------------------------------ audit rerun on the repaired parents
def audit_rows(store, pids: list[str], workers: int = 12) -> list[dict]:
    """Strict verifier (the audit's check) of every back-flip item of every xf@v2 against P@v2's facts; failures
    classified (backflip_class.v1.md, data_audit). Also the same items against P@v1 (before) for the record."""
    from eval.analysis.backflip_audit import back_items
    from pipeline.perturb.condition import condition_holds, fact_lines
    from .revgates import _ask_json, facts_text
    jobs = []
    rep = repaired(None)
    for pid in pids:
        if pid not in rep:
            continue
        cf = cur_flips(pid, rep[pid])
        for x in flips_of(store, pid):
            if x in cf:
                for it in back_items(store, cf[x], rep[pid]):
                    jobs.append((pid, x, it, rep[pid], cf[x]))

    def job(j):
        pid, x, it, p2, x2 = j
        P2 = store.scenario(p2)
        row = {"P": pid, "P2": p2, "xf": x, "xf2": x2, "item": it["id"], "if": it["if"], "ts": now()}
        try:
            v = condition_holds(it["if"], fact_lines(P2.case.dump()["facts"]))
            row.update(holds=bool(v["holds"]), why=str(v.get("why", ""))[:300])
            if not row["holds"]:
                o = _ask_json("data_audit", "backflip_class.v1.md",
                              "FACTS:\n" + facts_text(P2.case.dump()) + f"\n\nCONDITION: {it['if']}", stage="bfrepair.classify")
                row.update(**{"class": o.get("class"), "class_why": str(o.get("why", ""))[:300]})
        except Exception as e:                                    # noqa: BLE001
            row.update(holds=None, error=str(e)[:200])
        return row
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(job, jobs))


# ------------------------------------------------------------------ commands
def cmd_units():
    from pipeline.store import Store
    us = build_units(Store())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "units.json").write_text(json.dumps(us, indent=1, ensure_ascii=False))
    c = Counter((u["split"], u["P_kind"]) for u in us)
    ps = defaultdict(set)
    for u in us:
        ps[(u["split"], u["P_kind"])].add(u["P"])
    summ = {f"{s}|{k}": {"units": n, "parents": len(ps[(s, k)])} for (s, k), n in sorted(c.items())}
    summ["parents_by_split"] = {s: len({u["P"] for u in us if u["split"] == s}) for s in ("train", "val", "test")}
    (OUT / "units-summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


def _pids(split: str, ids: str | None, kind: str | None = "anchor") -> list[str]:
    us = load_units(split, None if kind == "all" else kind)
    pids = sorted({u["P"] for u in us})
    if ids:
        want = [l.strip() for l in Path(ids).read_text().splitlines() if l.strip() and not l.startswith("#")]
        pids = [p for p in want if p in set(pids)]
    return pids


def redo_plan(split: str) -> list[dict]:
    """Parents whose current repair (latest saved version) holds an added fact with assessment-like wording (ASSESS_RE)
    for a condition that is not about a finding (FINDING_COND_RE on TARGET + back-flips): redo under v3 (2026-12-16)."""
    from pipeline.store import Store
    store = Store()
    rep = repaired(split)
    us = load_units(split, None)
    out = []
    for p, v in sorted(rep.items()):
        P2 = store.scenario(v)
        added = P2.lineage.steps[-1]["added"] if P2.lineage.steps[-1].get("op") == OP else []
        bad = [a for a in added if ASSESS_RE.search(a["fact"]) and not is_about_finding([u for u in us if u["P"] == p and u["phi"] == a["phi"]] or
                                                                                   [{"target_if": "", "back_if": None}])]
        hit = [a for a in added if ASSESS_RE.search(a["fact"])]
        if bad:
            out.append({"P": p, "current": v, "phis": sorted(a["phi"] for a in added), "redo_facts": [a["fact"] for a in bad],
                        "assess_like_about_finding": len(hit) - len(bad)})
    return out


def cmd_repair(split: str, ids: str | None, workers: int, kind: str = "anchor", redo: bool = False):
    from pipeline.store import Store
    store = Store()
    us = load_units(split, None if kind == "all" else kind)
    if redo:                         # v3 redo of the parents in redo_plan (new versions; the earlier version stays)
        plan = {r["P"]: r for r in redo_plan(split)}
        done = {r["P"] for r in jl(OUT / "repair.jsonl") if not r.get("error") and r.get("redo")}
        todo = [p for p in _pids(split, ids, kind) if p in plan and p not in done]
    else:
        plan = {}
        done = {r["P"] for r in jl(OUT / "repair.jsonl") if not r.get("error")}      # 2026-12-16: an error row is retried
        todo = [p for p in _pids(split, ids, kind) if p not in done]
    print(f"{len(todo)} flip parents to repair{' (v3 redo)' if redo else ''}", flush=True)

    def one(p):
        try:
            row = repair_one(store, p, [u for u in us if u["P"] == p],
                             require_phis=set(plan[p]["phis"]) if redo else None)
            if redo:
                row.update(redo=True, redo_of=plan[p]["current"], redo_facts=plan[p]["redo_facts"])
        except Exception as e:                                    # noqa: BLE001
            row = {"P": p, "error": f"{type(e).__name__}: {e}"[:400], "ts": now()}
        append(OUT / "repair.jsonl", row)
        print(p, row.get("v2") or row.get("error") or [r["status"] for r in row.get("results", [])], flush=True)
        return row
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))


def cmd_rebase(split: str, ids: str | None, kind: str = "anchor"):
    from pipeline.store import Store
    store = Store()
    rep = repaired(split)
    done = {r["P"] for r in jl(OUT / "rebase.jsonl") if (r.get("onto") or v2_id(r["P"])) == rep.get(r["P"])}
    for p in _pids(split, ids, kind):
        if p in done or p not in rep:
            continue
        print("rebase", p, flush=True)
        for r in rebase_one(store, p):
            append(OUT / "rebase.jsonl", r)
            print(r["xf2"], "replaced" if r["replaced"] else f"carried {len(r['carried'])}",
                  (r.get("carry_check") or {}).get("pass"), flush=True)


def cmd_render(split: str, ids: str | None, workers: int, kind: str = "anchor", retry_trace_fail: bool = False):
    """retry_trace_fail: one more render for every P whose latest render passed the gates but whose back-flip does
    not hold on the trace text (or was rejected); the live trace is moved to traces/_versions/ first (kept)."""
    import shutil
    from pipeline.store import Store
    store = Store()
    last = {}
    for r in jl(OUT / "render.jsonl"):
        last[r["P"]] = r
    rep = repaired(split)
    done = {p for p, r in last.items() if (r.get("status") == "ok" or r.get("skipped")) and r.get("v2") == rep.get(p)}
    if retry_trace_fail:
        redo = [p for p, r in last.items() if p in rep and r.get("status") == "ok" and r.get("v2") == rep[p]
                and any(x.get("holds") is not True for x in r.get("backflip_on_trace") or [])
                and not r.get("retry_of")]          # 2026-12-16 fix: an X1 already retried once is neither moved nor
                                                    # re-rendered (before: its live trace was moved, then skipped; M73)
        for p in redo:
            sid = rep[p]
            if store.has_trace(sid):
                dst = store.root / "traces" / "_versions" / f"{sid}.bfrepair-trace-fail-{time.strftime('%Y%m%d%H%M%S')}"
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(store.trace_dir(sid)), str(dst))
                append(OUT / "render-moved.jsonl", {"P": p, "v2": sid, "moved_to": str(dst), "ts": now(),
                                                    "why": "back-flip did not hold on the trace text; one more render"})
        done -= set(redo)
        done |= {p for p, r in last.items() if r.get("retry_of") and r.get("v2") == rep.get(p)}   # one retry only
    todo = [p for p in _pids(split, ids, kind) if p not in done and p in rep]
    print(f"{len(todo)} traces to render", flush=True)

    def one(p):
        try:
            row = render_v2(store, p)
        except Exception as e:                                    # noqa: BLE001
            row = {"P": p, "error": f"{type(e).__name__}: {e}"[:400], "ts": now()}
        if retry_trace_fail:
            row["retry_of"] = (last.get(p) or {}).get("ts")
        append(OUT / "render.jsonl", row)
        print(p, row.get("status") or row.get("error") or row.get("skipped"), flush=True)
        return row
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))


def live_trace_rows(store, workers: int = 12, split: str = "train") -> list[dict]:
    """transfer_flip units: the served flip's back-flip (transfer wording) checked on the LIVE X1's trace text, v1 trace
    and (when the X1 was repaired and re-rendered) v2 trace. The cell's real question: does the via hold in what the
    model sees?"""
    from pipeline.pair.gate import trace_text
    from pipeline.perturb.condition import condition_holds
    rep = repaired(None)
    jobs = []
    for u in load_units(split, "transfer"):
        for x1 in u["x1s"]:
            for ver, sid in (("v1", x1), ("v2", rep.get(x1))):
                if sid and store.has_trace(sid):
                    jobs.append((u, x1, ver, sid))

    def job(j):
        u, x1, ver, sid = j
        row = {"P": u["P"], "xf": u["xf"], "item": u["back_item"], "x1": x1, "trace": ver, "trace_id": sid,
               "P_repaired": u["P"] in rep, "ts": now()}
        try:
            v = condition_holds(u["back_if"], trace_text(store.trace_json(sid)))
            row.update(holds=bool(v["holds"]), why=str(v.get("why", ""))[:300])
        except Exception as e:                                    # noqa: BLE001
            row.update(holds=None, error=str(e)[:200])
        return row
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(job, jobs))


def cmd_audit(split: str, ids: str | None, workers: int, kind: str | None = None):
    from pipeline.store import Store
    store = Store()
    rows = audit_rows(store, _pids(split, ids, kind), workers)
    sfx = "" if split == "train" else f"-{split}"
    p = OUT / f"audit-after{sfx}.jsonl"
    if p.exists():
        from pipeline.store import _keep_version
        _keep_version(p)
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    lt = live_trace_rows(store, workers, split)
    (OUT / f"audit-live-trace-transfer{sfx}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in lt))
    print(json.dumps({"live_trace_transfer": {v: dict(Counter(str(r.get("holds")) for r in lt if r["trace"] == v)) for v in ("v1", "v2")}}))
    print(json.dumps({"checks": len(rows), "holds": sum(1 for r in rows if r.get("holds")),
                      "fails": dict(Counter(r.get("class") for r in rows if r.get("holds") is False)),
                      "errors": sum(1 for r in rows if r.get("holds") is None)}, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("units")
    for name in ("repair", "rebase", "render", "audit", "cells"):
        s = sub.add_parser(name)
        s.add_argument("--split", default="train")
        s.add_argument("--ids")
        s.add_argument("--workers", type=int, default=8)
        s.add_argument("--kind", default="anchor", help="anchor (X1) | transfer (a transfer case parent) | all")
        s.add_argument("--retry-trace-fail", action="store_true")
        s.add_argument("--redo", action="store_true", help="repair: v3 redo of redo_plan's parents")
        s.add_argument("--tag", default="r69", help="cells: r69 (as M69) | r69b (current versions + C′ carry + out-of-set marks)")
    s = sub.add_parser("redo-plan")
    s.add_argument("--split", default="train")
    sub.add_parser("plan")
    a = ap.parse_args(argv)
    if a.cmd == "units":
        cmd_units()
    elif a.cmd == "repair":
        cmd_repair(a.split, a.ids, a.workers, a.kind, a.redo)
    elif a.cmd == "redo-plan":
        rp = redo_plan(a.split)
        (OUT / f"redo-plan-{a.split}.json").write_text(json.dumps(rp, indent=1, ensure_ascii=False))
        print(json.dumps({"parents": len(rp), "facts": sum(len(r["redo_facts"]) for r in rp),
                          "assess_like_about_finding_kept": sum(r["assess_like_about_finding"] for r in rp)}))
    elif a.cmd == "rebase":
        cmd_rebase(a.split, a.ids, a.kind)
    elif a.cmd == "render":
        cmd_render(a.split, a.ids, a.workers, a.kind, a.retry_trace_fail)
    elif a.cmd == "audit":
        cmd_audit(a.split, a.ids, a.workers, None if a.kind == "all" else a.kind)
    elif a.cmd == "cells":
        from .backflip_repair_cells import cmd_cells
        cmd_cells(a.split, a.tag)
    elif a.cmd == "plan":
        from .backflip_repair_cells import cmd_plan
        cmd_plan()


if __name__ == "__main__":
    main()
