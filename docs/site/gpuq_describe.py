"""Structured, definition-derived description of one orchestrator job (Claude subagent, 2026-12-17 ~1 PM ET; Peter found
lp1-train shown as "Granite 4.2 8B": the old page defaulted the model when a job had no MODEL env).

Rule: every field is DERIVED from the job's real definition, never defaulted. Unknown -> None (the page shows "—" + a
warning). Sources, per job type:
  - training (train_on_box.sh): env CONFIG -> `policy_role` -> config/models.yaml hf_id/model (absent key = the
    trainer's own default role `policy`, code/training/sft_lora.py `cfg.get("policy_role", "policy")`); env DATA -> first
    row's prompt_text (tags <benchbook_method> = detailed v4; the one-line "Reason analogically from the case to your
    decision." = barebones v4min; <benchbook_equities> present = E1); env OUT = the adapter it writes; progress = last
    step N/total of the main progress bar in logs/orch/<job>.remote.log.
  - eval via ev.sh: args `ev.sh RUN MODELKEY SCAFFOLD CELLS [flags]` (K=, --no-control, --control-only, --equities none);
    eval.allpairs MODELS / env MODEL (HF id) for the family; env LORA for the adapter (its adapter_config.json
    base_model_name_or_path cross-checks the family).
  - eval via scripts/test_once_runbook.sh KEY WHICH (PART=i/n): the runbook's own `case` table is parsed (ev / both lines,
    $M / $G cell files, flags), and the PART slice is recomputed exactly as its part_cells().
  - capability (capability_v2.sh): env MODEL / LORA; tasks from the args.
An adapter's training prompt: the training job in jobs.yaml whose env OUT is the adapter's run dir (its DATA), else the
measurements/runs.yaml entry for that run (`--data` in its command).
"""
from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
LOAD = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
FAM = [("ibm-granite", "Granite 4.2 8B"), ("granite", "Granite 4.2 8B"), ("qwen", "Qwen 3.5 9B"),
       ("llama", "Llama 3.1 8B"), ("olmo", "Olmo 3 7B")]
KEY_FAM = {"base": "Granite 4.2 8B", "sft": "Granite 4.2 8B", "qwenraw": "Qwen 3.5 9B", "qwensft": "Qwen 3.5 9B",
           "olmoraw": "Olmo 3 7B", "olmosft": "Olmo 3 7B", "llamaraw": "Llama 3.1 8B", "llamasft": "Llama 3.1 8B"}
TRAINED_KEYS = {"sft", "qwensft", "olmosft", "llamasft"}
SC = {"v4box": "box (short prompt with a verdict box)", "v4": "detailed v4 (method + format)", "v4min": "barebones v4min (one line)"}
PCODE = {"v4box": "P0", "v4": "P1", "v4min": "P0"}      # results grid: P0 = box (untrained) / barebones (trained), P1 = detailed
SHORT = {"Granite 4.2 8B": "Granite", "Qwen 3.5 9B": "Qwen", "Llama 3.1 8B": "Llama", "Olmo 3 7B": "Olmo"}


def fam_of(s: str | None) -> str | None:
    if not s:
        return None
    s = s.lower()
    for k, v in FAM:
        if k in s:
            return v
    return None


@lru_cache(None)
def models_yaml() -> dict:
    return (yaml.load((ROOT / "config/models.yaml").read_text(), Loader=LOAD) or {}).get("roles") or {}


@lru_cache(None)
def config_role(cfg: str) -> tuple[str | None, str]:
    try:
        c = yaml.load((ROOT / cfg).read_text(), Loader=LOAD) or {}
    except Exception:                                                     # noqa: BLE001
        return None, f"config {cfg} unreadable"
    role = c.get("policy_role")
    src = f"{cfg}: policy_role {role}" if role else f"{cfg}: no policy_role -> trainer default `policy`"
    r = models_yaml().get(role or "policy") or {}
    return fam_of(r.get("hf_id") or r.get("model")), src + f" -> {r.get('hf_id') or r.get('model')}"


@lru_cache(None)
def data_prompt(path: str) -> tuple[str | None, bool | None]:
    """(scaffold, equities_on) from the first row of a training/eval golden.jsonl."""
    try:
        with open(ROOT / path) as f:
            p = json.loads(f.readline()).get("prompt_text") or ""
    except Exception:                                                     # noqa: BLE001
        return None, None
    sc = "v4" if "<benchbook_method>" in p else ("v4min" if "Reason analogically from the case to your decision." in p else None)
    return sc, "<benchbook_equities>" in p


@lru_cache(None)
def runs_yaml_text() -> str:
    try:
        return (ROOT / "measurements/runs.yaml").read_text()
    except OSError:
        return ""


def adapter_training(lora: str, jobs: dict) -> tuple[str | None, str | None, str]:
    """(training scaffold, data path, source) for an adapter path like results/sft/run-gen5-p1/adapter."""
    run = lora.rstrip("/").removesuffix("/adapter")
    for j in jobs.values():
        e = j.get("env") or {}
        if (e.get("OUT") or "").rstrip("/") == run and e.get("DATA"):
            return data_prompt(e["DATA"])[0], e["DATA"], f"jobs.yaml {j['id']} DATA"
    m = re.search(r"--data (\S+golden\.jsonl)[^\n]*--out " + re.escape(run) + r"(?=[\s;)])", runs_yaml_text())
    if m:
        return data_prompt(m.group(1))[0], m.group(1), "measurements/runs.yaml command"
    return None, None, "no training record found"


@lru_cache(None)
def adapter_base(lora: str) -> str | None:
    try:
        return json.loads((ROOT / lora / "adapter_config.json").read_text()).get("base_model_name_or_path")
    except Exception:                                                     # noqa: BLE001
        return None


@lru_cache(None)
def cells_stats(path: str, part: str | None = None) -> tuple[int | None, int | None]:
    """(in-set cells, X1s) of a cells file, or of its PART slice (test_once_runbook.part_cells)."""
    try:
        c = json.loads((ROOT / path).read_text())
    except Exception:                                                     # noqa: BLE001
        return None, None
    c = c["cells"] if isinstance(c, dict) else c
    if part:
        i, n = map(int, part.split("/"))
        x1s = sorted({x["x1"] for x in c if x.get("in_set") is not False})
        keep = set(x1s[(i - 1) * len(x1s) // n: i * len(x1s) // n])
        c = [x for x in c if x["x1"] in keep]
    ins = [x for x in c if x.get("in_set") is not False]
    return len(ins), len({x["x1"] for x in ins})


@lru_cache(None)
def runbook():
    """Parse scripts/test_once_runbook.sh: key -> list of (stem, model, scaffold, cells var, flags, which-dependent)."""
    t = (ROOT / "scripts/test_once_runbook.sh").read_text()
    var = dict(re.findall(r"^(?:M|G)=\S+", t, re.M) and [])
    mm = re.search(r"^CD=(\S+)", t, re.M)
    cd = mm.group(1) if mm else ""
    for v, p in re.findall(r"\b([MG])=(\$CD/\S+?)(?=[;\s])", t):
        var[v] = p.replace("$CD", cd)
    body = t[t.index('case "${1:-}" in'):]
    out, key = {}, None
    for ln in body.splitlines():
        m = re.match(r"^  ([a-z0-9-]+)\)\s*(.*)", ln)
        rest = ln
        if m:
            key, rest = m.group(1), m.group(2)
        if not key:
            continue
        sub = re.match(r"\s*(?:case \"\$W\" in)?\s*(m49|gen2dist)\)\s*(.*)", rest)
        which = sub.group(1) if sub else None
        rest = sub.group(2) if sub else rest
        for kind, stem, model, sc, cv, fl in re.findall(r"\b(both|ev) (\S+) (\S+) (\S+)\s*(\$\w+)?([^;]*)", rest):
            out.setdefault(key, []).append(dict(kind=kind, stem=stem, model=model, sc=sc, cells=var.get(cv.strip("$")) if cv else None,
                                                flags=fl.strip(), which=which))
    return out, var


def _runs_of(j: dict) -> list[dict]:
    """Every eval run a job performs: dict(run, model, sc, cells, part, flags, k)."""
    runs = []
    for a in j.get("args") or []:
        k = re.search(r"\bK=(\d+)", a)
        m = re.search(r"ev\.sh (\S+) (\S+) (\S+) (\S+)(.*)", a)
        if m:
            run, model, sc, cells, rest = m.groups()
            runs.append(dict(run=run, model=model, sc=sc, cells=cells, part=None, flags=rest, k=int(k.group(1)) if k else 4,
                             via="ev.sh"))
            continue
        m = re.search(r"(?:PART=(\d+/\d+) )?bash scripts/test_once_runbook\.sh (\S+)(?: (\S+))?", a)
        if m:
            part, key, W = m.group(1), m.group(2), m.group(3) or "both"
            tab, var = runbook()
            for e in tab.get(key, []):
                if e["which"] and e["which"] != W:
                    continue
                if e["kind"] == "both":
                    whs = ["m49", "gen2dist"] if W == "both" else [W]
                    for w in whs:
                        stem = e["stem"] + ("-r69h" if w == "m49" else "-r69h-gen2dist")
                        runs.append(dict(run=f"results/pairs-v1/eval-test/{stem}" + (f"-p{part.replace('/', 'of')}" if part else ""),
                                         model=e["model"], sc=e["sc"], cells=var.get("M" if w == "m49" else "G"), part=part,
                                         flags="" if w == "m49" else "--no-control", k=4, via=f"test_once_runbook.sh {key} {W}"))
                else:
                    runs.append(dict(run=f"results/pairs-v1/eval-test/{e['stem']}" + (f"-p{part.replace('/', 'of')}" if part else ""),
                                     model=e["model"], sc=e["sc"], cells=e["cells"], part=part, flags=e["flags"], k=4,
                                     via=f"test_once_runbook.sh {key} {W}"))
            if not tab.get(key):
                runs.append(dict(run=None, model=None, sc=None, cells=None, part=part, flags="", k=4,
                                 via=f"test_once_runbook.sh {key}: key not found in the runbook"))
    return runs


def samples(run: str | None) -> int | None:
    if not run:
        return None
    try:
        with open(ROOT / run / "samples.jsonl", "rb") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def train_progress(jid: str) -> str | None:
    p = ROOT / f"logs/orch/{jid}.remote.log"
    try:
        t = p.read_text(errors="replace").replace("\r", "\n")
    except OSError:
        return None
    bars = [(int(a), int(b)) for l in t.split("\n") if "[A" not in l for a, b in re.findall(r"\|\s*(\d+)/(\d+) \[", l)]
    if not bars:
        return None
    from collections import Counter
    tot = Counter(b for _, b in bars).most_common(1)[0][0]
    last = [a for a, b in bars if b == tot][-1]
    return f"step {last}/{tot}"


def candidate(fam, trained, sc_eval, sc_train, eq_on, case):
    if not sc_eval:
        return None, None
    if not trained:
        c = f"T0·{PCODE[sc_eval]}" + ("·E0" if eq_on is False else "")
        if sc_eval == "v4min":
            return c + " (v4min)", "not a grid candidate (untrained with v4min)"
        lab = {"T0·P0·E0": "T0·P0·E0: base · no equities · box", "T0·P0": "T0·P0: base · box prompt",
               "T0·P1": "T0·P1: base · detailed prompt"}.get(c)
        return c, lab or "not a grid candidate"
    if not sc_train:
        return f"T1·?→{PCODE[sc_eval]}", None
    pt = PCODE[sc_train]
    if sc_eval == "v4box":
        if case == "no case":
            return f"T1·{pt}→{pt} (no-case row read with the box prompt)", f"T1·{pt}→{pt}, row 'No case served' (box prompt, limitation L1)"
        return f"T1·{pt}→P0box", "not a grid candidate (crossed: trained prompt ≠ box)"
    pe = PCODE[sc_eval]
    c = f"T1·{pt}→{pe}"
    return c, (f"{c}" if (sc_train == sc_eval) else "Other runs: crossed cell (not a candidate)")


def purpose(fam, trained, sc_eval, sc_train, eq_on, case, split, kind):
    f = SHORT.get(fam, fam or "?")
    if kind == "capability":
        return "Capability suite v2 (M84): general-skill check (alignment tax) of these weights"
    if fam and fam != "Granite 4.2 8B":
        base = f"Replication on {f} (outside Holm)"
        if trained and sc_train == "v4" and sc_eval == "v4":
            base += ": the P1-trained adapter with its own prompt"
        elif trained and case == "no case":
            base += ": trained model's no-case row (amendment 2i, box prompt)"
        return base + (" · val (draft)" if split == "val" else "")
    if not trained:
        if eq_on is False:
            p = ("Amendment 2l: base Granite without the equities list, with a case (E0 arm)" if case != "no case"
                 else "H0 (amendment 2d): base Granite, no case, no equities (E0 arm)")
        elif sc_eval == "v4box":
            p = "H1-H4 with the box prompt (untrained); its no-case control is H0's E1 arm"
        elif sc_eval == "v4":
            p = "Declared read 1: base Granite with the detailed prompt (H1, H4; baseline for H5)"
        else:
            p = None
    else:
        if sc_train == "v4min" and sc_eval == "v4min":
            p = "Declared read 1 (amendment 1a): gen5 with its training prompt (H5 reference)"
        elif sc_train == "v4" and sc_eval == "v4":
            p = "Amendments 2g/2h: H6's P1-trained arm (gen5-p1 with the detailed prompt)"
        elif case == "no case" and sc_eval == "v4box":
            p = "Amendment 2i: the trained model's no-case row, read with the box prompt (limitation L1)"
        elif sc_train and sc_eval and sc_train != sc_eval:
            p = "Crossed cell (trained with one prompt, inferred with another): other runs, not a candidate"
        else:
            p = None
    return (p + (" · val (draft)" if split == "val" else "")) if p else None


def describe(j: dict, jobs: dict) -> dict:
    """Structured description; `unk` lists fields that could not be derived from the definition."""
    env = j.get("env") or {}
    sc_name = os.path.basename(j.get("script") or "")
    d = dict(kind=None, family=None, weights=None, candidate=None, grid=None, prompt=None, equities=None, case=None,
             split=None, cells=None, items=None, purpose=None, progress=None, expected=None, done=None, runs=[], src=[])
    if j.get("track"):
        d.update(kind="tracked (other agent)", purpose=(j.get("track") or {}).get("note"))
    elif sc_name == "train_on_box.sh" or j.get("kind") == "train":
        d["kind"] = "training"
        cfg = env.get("CONFIG")
        if cfg:
            d["family"], s = config_role(cfg); d["src"].append(s)
        sc, eq = data_prompt(env["DATA"]) if env.get("DATA") else (None, None)
        d["prompt"] = SC.get(sc) if sc else None
        d["equities"] = None if eq is None else ("on (E1)" if eq else "off (E0)")
        d["case"] = "served (training rows carry a case)" if env.get("DATA") else None
        out = env.get("OUT")
        d["weights"] = f"base → writes adapter {os.path.basename(out).removeprefix('run-')} ({out}/adapter)" if out else None
        d["candidate"] = f"T1·{PCODE[sc]} (produces)" if sc else None
        d["grid"] = f"T1·{PCODE[sc]}→{PCODE[sc]} after evaluation" if sc else None
        d["split"] = "train"
        d["cells"] = env.get("DATA")
        try:
            with open(ROOT / env["DATA"], "rb") as f:
                d["items"] = f"{sum(1 for _ in f)} training rows"
        except Exception:                                                 # noqa: BLE001
            pass
        f = SHORT.get(d["family"], "?")
        d["purpose"] = (f"Train {f}'s {'detailed-prompt (P1)' if sc == 'v4' else 'barebones-prompt (P0)' if sc == 'v4min' else '?'} "
                        f"adapter on gen5 rows" + (" (amendment 2g: P1 adapters)" if sc == "v4" else ""))
        d["progress"] = train_progress(j["id"])
        d["src"] += [f"env DATA {env.get('DATA')} (first row's prompt)", f"env OUT {out}"]
    elif "capability_v2.sh" in " ".join(j.get("args") or []):
        d["kind"] = "capability"
        d["family"] = fam_of(env.get("MODEL"))
        lora = env.get("LORA")
        d["weights"] = (f"base + adapter {os.path.basename(lora.removesuffix('/adapter')).removeprefix('run-')} ({lora})" if lora else "base")
        a = " | ".join(j.get("args") or [])
        names = re.findall(r"capability_v2\.sh \S+ (\S+)", a)
        tasks = re.findall(r"capability_v2\.sh \S+ \S+ (\S+)", a)
        d["cells"] = "; ".join(sorted(set(re.findall(r"capability_v2\.sh (\S+)", a))))
        d["items"] = "served names " + ", ".join(names) + (" · tasks " + "; ".join(tasks) if tasks else " · tasks: the script's default list")
        d["purpose"] = purpose(d["family"], bool(lora), None, None, None, None, None, "capability")
        d["case"] = "not applicable (general benchmarks)"
        d["prompt"] = "not applicable (benchmark prompts)"
        d["equities"] = "not applicable"
        d["src"].append("env MODEL / LORA; capability_v2.sh args")
    elif sc_name in ("serve_and_run.sh", "serve_and_run_local.sh"):
        runs = _runs_of(j)
        d["kind"] = "smoke" if j["id"].startswith("test-") or "smoke" in j["id"] else "eval"
        if not runs:
            lora = env.get("LORA")
            d.update(kind="smoke" if j["id"].startswith("test-") else ("placeholder (held)" if j.get("hold") else "other serve job"),
                     family=fam_of(env.get("MODEL")) if env.get("MODEL") else None,
                     weights=("serves base" + (f" + adapter {lora}" if lora else "")) if env.get("MODEL") else None,
                     purpose=(j.get("note") or " | ".join(a[:100] for a in (j.get("args") or []) if a))[:200] or None)
            d["src"].append("serve job without an ev.sh / runbook line: no eval run to describe")
        famenv = fam_of(env.get("MODEL"))
        rows = []
        for r in runs:
            fam = KEY_FAM.get(r["model"]) if r["model"] else None
            if famenv and fam and famenv != fam:
                fam = None; d["src"].append(f"model key {r['model']} disagrees with env MODEL {env.get('MODEL')}")
            fam = fam or famenv
            trained = r["model"] in TRAINED_KEYS if r["model"] else None
            lora = env.get("LORA") if trained else None
            sc_train = adapter_training(lora, jobs)[0] if lora else None
            eq_on = None if r["sc"] is None else "--equities none" not in r["flags"]
            case = None if r["sc"] is None else ("no case" if "--control-only" in r["flags"] else "served (case only)" if "--no-control" in r["flags"] else "both (case + no-case control)")
            split = None
            if r["cells"]:
                split = "test" if "test" in os.path.basename(r["cells"]) or (r["run"] or "").count("eval-test") else "val" if "val" in os.path.basename(r["cells"]) else ("smoke" if "smoke" in (r["cells"] or "") or "orchestrator-smoke" in r["cells"] else None)
            nc, nx = cells_stats(r["cells"], r["part"]) if r["cells"] else (None, None)
            exp = None
            if nc is not None and case:
                exp = r["k"] * ((nc if case != "no case" else 0) + (nx if case != "served (case only)" else 0))
            cand, grid = candidate(fam, trained, r["sc"], sc_train, eq_on, case)
            rows.append(dict(run=r["run"], via=r["via"], family=fam, trained=trained, lora=lora, sc=r["sc"], sc_train=sc_train,
                             equities=None if eq_on is None else ("on (E1)" if eq_on else "off (E0)"), case=case, split=split,
                             cells=r["cells"], part=r["part"], n_cells=nc, n_x1=nx, k=r["k"], expected=exp, done=samples(r["run"]),
                             candidate=cand, grid=grid, purpose=purpose(fam, trained, r["sc"], sc_train, eq_on, case, split, "eval")))
        d["runs"] = rows
        if rows:
            r0 = rows[0]
            same = lambda k: r0[k] if all(r[k] == r0[k] for r in rows) else " | ".join(dict.fromkeys(str(r[k]) for r in rows))
            d["family"] = same("family")
            d["weights"] = ("base" if r0["trained"] is False else
                            f"adapter {os.path.basename(r0['lora'].removesuffix('/adapter')).removeprefix('run-')} ({r0['lora']})" if r0["lora"] else None)
            if r0["lora"] and fam_of(adapter_base(r0["lora"])) not in (None, r0["family"]):
                d["src"].append(f"adapter_config base {adapter_base(r0['lora'])} disagrees with family {r0['family']}"); d["family"] = None
            d["candidate"], d["grid"], d["purpose"] = same("candidate"), same("grid"), same("purpose")
            d["prompt"] = SC.get(r0["sc"]) if all(r["sc"] == r0["sc"] for r in rows) else same("sc")
            d["equities"], d["case"], d["split"] = same("equities"), same("case"), same("split")
            d["cells"] = same("cells") + (f" (part {r0['part']})" if r0["part"] else "")
            d["items"] = "; ".join(f"{r['n_cells']} cells / {r['n_x1']} X1s × k {r['k']}" for r in rows if r["n_cells"] is not None) or None
            if all(r["expected"] is not None for r in rows):
                d["expected"] = sum(r["expected"] for r in rows); d["done"] = sum(r["done"] or 0 for r in rows)
                d["progress"] = f"{d['done']}/{d['expected']} replies"
            if r0["lora"]:
                st, dp, src = adapter_training(r0["lora"], jobs)
                d["src"].append(f"adapter trained on {dp} ({src})")
            d["src"].append(r0["via"])
    else:
        d["kind"] = "CPU step" if int(j.get("gpus", 1)) == 0 else "GPU command"
        d["family"] = fam_of(j["id"]) or None
        d["purpose"] = (j.get("note") or (j.get("command") or "")[:160])[:200] or None
    # unknowns
    need = ["kind", "family", "weights", "candidate", "prompt", "equities", "case", "split", "cells", "purpose"]
    if d["kind"] in ("CPU step", "GPU command", "tracked (other agent)"):
        need = ["kind", "purpose"]
    if d["kind"] in ("smoke", "placeholder (held)", "other serve job") and not d["runs"]:
        need = ["kind", "family", "purpose"]
    if d["kind"] == "capability":
        need = ["kind", "family", "weights", "cells", "purpose"]
    d["unk"] = [k for k in need if not d.get(k) or "None" in str(d.get(k))]
    d["title"] = title(j, d)
    return d


def title(j, d):
    f = SHORT.get(d.get("family"), "?")
    if d["kind"] == "training":
        sc = "detailed-prompt" if (d.get("prompt") or "").startswith("detailed") else "barebones-prompt" if (d.get("prompt") or "").startswith("barebones") else "?-prompt"
        return f"{f} · train {sc} adapter ({(d.get('candidate') or '?').split(' ')[0]})"
    if d["kind"] == "capability":
        return f"{f} · capability suite · {d.get('weights', '?').split(' (')[0]}"
    if d["kind"] in ("eval", "smoke"):
        w = "base" if d.get("weights") == "base" else (d.get("weights") or "?").split(" (")[0].replace("adapter ", "")
        pr = {"box (short prompt with a verdict box)": "box", "detailed v4 (method + format)": "detailed",
              "barebones v4min (one line)": "barebones"}.get(d.get("prompt"), d.get("prompt") or "?")
        cs = {"no case": "no case", "served (case only)": "case", "both (case + no-case control)": "case + control"}.get(d.get("case"), "?")
        part = re.search(r"-p(\d+)of(\d+)$", j["id"])
        eq = " · no equities" if d.get("equities") == "off (E0)" else ""
        return f"{f} · {w} · {pr}{eq} · {cs} · {d.get('split') or '?'}" + (f" · part {part.group(1)}/{part.group(2)}" if part else "")
    return f"{d['kind']} · {j['id']}"
