"""Build docs/site/training-data.html, the Data section's page on the CURRENT training data and eval cells (gen5, the
per-model SFT sets, the training prompts, the frozen val/test cells, a changelog gen1 -> gen5), and put a pointer to it
at the top of generations.html and data.html (2026-12-17, Claude subagent; Peter ~11:50 AM ET: "update the data section
on the artifact. I don't see anything about Gen 5").

Two steps:
  stats   reads every set's golden.jsonl, the gen4 -> gen5 drop lists, the eval cell files and the four tokenizers,
          and writes docs/site/xdata/training-data.json (aggregates only: counts, token statistics, short prompt
          excerpts; no row is copied whole). Needs the repo venv and the cached tokenizers (HF_HOME=/data/hf).
  build   renders training-data.html from that JSON + the text below, and inserts the pointer callouts.

    PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 .venv/bin/python docs/site/build_data_pages.py stats
    python3 docs/site/build_data_pages.py build          (then python3 docs/site/apply_nav.py)

Every count on the page comes from the stats JSON (computed here from the files named in SETS / EVAL); the training
status of each set comes from docs/ops/orchestrator/state.json and the run folders at stats time (stamped). Text that
is not computed here is labelled RECORD with its source (M69, M72, M73, M81, M82, TEST-DECLARATION amendments).
Known-answer checks (run in `stats`, results in the JSON under "checks"):
  - token statistics through training.sft_data.build_examples reproduce M82 (e) for gen5 and gen5-p1 (Granite);
  - the verdict-choice parser reproduces report.json's target_equals_key for gen5-qwen35, -llama31, -olmo3b;
  - the gen4 -> gen5 drop split reproduces the three drop lists exactly.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import statistics as st
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
STATS = SITE / "xdata" / "training-data.json"
PAGE = SITE / "training-data.html"
BF = "data/datasets/pairs-v1/backflip-repair/"

ARMS = [  # arm, label, relation
    ("self", "own case", "follows"), ("neighbor", "neighbor", "follows"), ("transfer", "transfer", "follows"),
    ("noflip", "non-flip edit", "follows"), ("hardneg", "hard negative", "follows"),
    ("same_domain_flip", "same-domain flip", "flips"), ("transfer_flip", "transfer flip", "flips"),
    ("distinguished", "distinguished", "distinguished"),
    ("random", "unrelated case", "not_governed"), ("lookalike", "look-alike", "not_governed"),
    ("revised", "revised own case", "follows"), ("revised_neighbor", "revised neighbor", "follows"),
    ("revised_transfer", "revised transfer", "follows"), ("revised_noflip", "revised non-flip", "follows"),
    ("revised_same_domain_flip", "revised same-domain flip", "flips"),
]
EVAL_ARMS = [  # eval relationships (val / test cell files)
    ("self", "own case"), ("neighbor", "in-domain neighbor"), ("transfer", "cross-domain transfer"),
    ("noflip", "non-flip edit"), ("xd_neighbor", "cross-domain neighbor"), ("xd_noflip", "cross-domain non-flip"),
    ("same_domain_flip", "in-domain flip"), ("flip_neighbor", "flip-neighbor"), ("transfer_flip", "flip-transfer"),
    ("revised", "revised C′ (own case)"), ("random", "unrelated case"), ("distinguished", "distinguished"),
    ("hardneg", "hard negative"),
]
NG = {"random", "lookalike"}

SETS = [  # key, model, tokenizer, prompt, config, run dir, orchestrator job, records
    dict(key="gen4", model="Granite 4.2 8B", tok="ibm-granite/granite-4.2-8b", prompt="v4min",
         config="sft_lora.v9-gen4-1ep", run="results/sft/run-gen4", job=None, rec="M60",
         note="the previous generation (for the diff)"),
    dict(key="gen5", model="Granite 4.2 8B", tok="ibm-granite/granite-4.2-8b", prompt="v4min",
         config="sft_lora.v10-gen5-1ep", run="results/sft/run-gen5", job="trk-gen5-train", rec="M72",
         note="the paper's frozen T1 adapter (P0-trained)"),
    dict(key="gen5-qwen35", model="Qwen 3.5 9B", tok="Qwen/Qwen3.5-9B", prompt="v4min",
         config="sft_lora.v12-qwen35-gen5-1ep", run="results/sft/run-gen5-qwen35", job="qwen-sft-train", rec="M74 (training speed); no M entry for the data build",
         note="not_governed targets = base Qwen's own no-case verdicts"),
    dict(key="gen5-llama31", model="Llama 3.1 8B Instruct", tok="meta-llama/Llama-3.1-8B-Instruct", prompt="v4min",
         config="sft_lora.v13-llama31-8b", run="results/sft/run-gen5-llama31", job="llama-sft-train", rec="M78",
         note="no-date chat template; 2 not_governed rows had no base-Llama target"),
    dict(key="gen5-olmo3", model="Olmo 3 7B Instruct", tok="allenai/Olmo-3-7B-Instruct", prompt="v4min",
         config="sft_lora.v11-olmo3-7b", run="results/sft/run-gen5-olmo3", job="olmo-sft-train", rec="O92, M75",
         note="superseded: 140 of 234 not_governed rows missing (O92)"),
    dict(key="gen5-olmo3b", model="Olmo 3 7B Instruct", tok="allenai/Olmo-3-7B-Instruct", prompt="v4min",
         config="sft_lora.v11b-olmo3b", run="results/sft/run-gen5-olmo3b", job="olmo3b-train", rec="M81",
         note="the O92 fix: 140 targets re-extracted from saved generations"),
    dict(key="gen5-p1", model="Granite 4.2 8B", tok="ibm-granite/granite-4.2-8b", prompt="v4",
         config="sft_lora.v14-gen5-p1-1ep", run="results/sft/run-gen5-p1", job="g5p1-train", rec="M82",
         note="gen5's rows, detailed v4 prompt (amendment 2g; H6)"),
    dict(key="gen5-qwen35-p1", model="Qwen 3.5 9B", tok="Qwen/Qwen3.5-9B", prompt="v4",
         config="sft_lora.v15-qwen35-gen5-p1-1ep", run="results/sft/run-gen5-qwen35-p1", job="qp1-train", rec="M82",
         note="gen5-qwen35's rows, v4 prompt (amendment 2i)"),
    dict(key="gen5-llama31-p1", model="Llama 3.1 8B Instruct", tok="meta-llama/Llama-3.1-8B-Instruct", prompt="v4",
         config="sft_lora.v16-llama31-gen5-p1", run="results/sft/run-gen5-llama31-p1", job="lp1-train", rec="M82",
         note="gen5-llama31's rows, v4 prompt (amendment 2i)"),
]
EVAL = [  # split, file, role
    ("val", BF + "cells-val-m48.r69h.json", "main (m48)"),
    ("val", BF + "cells-val-gen2dist.r69h.json", "distinguished / hard negative (gen2dist)"),
    # test = the amendment-2n files (2026-12-17: the 5 eval-only scenarios' 57 cells out of set; was .r69h-rf4 / .r69h)
    ("test", BF + "cells-test-m49.r69h-rf4-2n.json", "main (m49, RF4 dedup, amendment 2n)"),
    ("test", BF + "cells-test-gen2dist.r69h-2n.json", "distinguished / hard negative (gen2dist, amendment 2n)"),
]
HISTORY = ["gen1", "gen1-min", "gen2", "gen3", "gen3-first", "gen4"]


# ----------------------------------------------------------------------------------------------------------- stats
def load(p):
    with open(ROOT / p) as f:
        return [json.loads(l) for l in f]


def choice_of(completion: str) -> str | None:
    """The verdict document's `choice:` (the last `kind: verdict` document)."""
    docs = re.split(r"(?m)^---\s*$", completion)
    for d in reversed(docs):
        if re.search(r"(?m)^kind:\s*verdict\b", d):
            m = re.search(r"(?m)^choice:\s*\"?([A-Za-z0-9_-]+)", d)
            return m.group(1) if m else None
    return None


def q(xs):
    xs = sorted(xs)
    return dict(n=len(xs), median=st.median(xs), mean=round(st.fmean(xs), 1), max=xs[-1], min=xs[0],
                p90=xs[int(0.9 * (len(xs) - 1))])


def excerpt(text: str, tag: str, head: int, tail: int = 0) -> str:
    i, j = text.find(f"<{tag}>"), text.find(f"</{tag}>")
    if i < 0:
        return ""
    block = text[i:j + len(tag) + 3]
    lines = block.splitlines()
    if len(lines) <= head + tail + 1:
        return block
    return "\n".join(lines[:head] + [f"… ({len(lines) - head - tail} lines omitted) …"] + (lines[-tail:] if tail else []))


def eval_stats():
    ev = {}
    for split, f, role in EVAL:
        C = json.load(open(ROOT / f))
        per = defaultdict(Counter)
        reasons = Counter()
        for c in C:
            ins = c.get("in_set", True) is not False
            per[c["arm"]]["in" if ins else "out"] += 1
            if ins and c.get("repair_m69") and set((c["repair_m69"] or {}).get("changed") or {}) & {"x1", "x2"}:
                per[c["arm"]]["repaired"] += 1      # X1 or the served case changed by the repair (not chain-only)
            if not ins:
                r = c.get("oos_reason") or c.get("in_set_reason") or "?"
                r = ("back-flip not statable as an X1 fact" if r.startswith("back-flip") else
                     "distinguished: decisive fact not stated in X1" if r.startswith("distinguished") else
                     "case-record leak (R143)" if r.startswith("case-record") else
                     "RF4 exact duplicate" if r.startswith("RF4") else r[:60])
                reasons[r] += 1
        insc = [c for c in C if c.get("in_set", True) is not False]
        sha = subprocess.run(["sha256sum", str(ROOT / f)], capture_output=True, text=True).stdout.split()[0]
        ev[f] = dict(split=split, role=role, cells=len(C), in_set=len(insc), out=len(C) - len(insc), sha256=sha[:8],
                     x1=len({c["x1"] for c in insc}), x1_scen=len({c["x1"].split("@")[0] for c in insc}),
                     per_arm={a: dict(v) for a, v in per.items()}, reasons=dict(reasons))
    for split in ("val", "test"):
        fs = [f for s, f, _ in EVAL if s == split]
        allc = [c for f in fs for c in json.load(open(ROOT / f)) if c.get("in_set", True) is not False]
        ev[split] = dict(in_set=len(allc), x1=len({c["x1"] for c in allc}), x1_scen=len({c["x1"].split("@")[0] for c in allc}))
    return ev


def status_stats():
    out = {}
    stt = json.load(open(ROOT / "docs/ops/orchestrator/state.json"))
    status = {}
    for s in SETS:
        j = stt["jobs"].get(s["job"] or "", {})
        done = (ROOT / s["run"] / "adapter" / "adapter_config.json").exists()
        ckpt = sorted(int(p.name.split("-")[1]) for p in (ROOT / s["run"]).glob("checkpoint-*")) if (ROOT / s["run"]).exists() else None
        status[s["key"]] = dict(job=s["job"], job_status=j.get("status"), adapter=done, last_ckpt=(ckpt[-1] if ckpt else None))
    out["status"] = status
    out["status_time"] = stt.get("updated")
    out["clock"] = subprocess.run(["bash", "-c", "TZ=America/New_York date '+%a %Y-%m-%d %-I:%M %p ET'"],
                                  capture_output=True, text=True).stdout.strip()
    return out


def cmd_stats():
    sys.path.insert(0, str(ROOT / "code"))
    from transformers import AutoTokenizer
    from training.sft_data import build_examples, verify

    out = dict(built=time.strftime("%Y-%m-%d %H:%M:%S %Z"), sets={}, checks={})
    toks = {}
    rows = {}
    for s in SETS:
        p = f"results/sft/{s['key']}/golden.jsonl"
        R = load(p)
        rows[s["key"]] = R
        sha = subprocess.run(["sha256sum", str(ROOT / p)], capture_output=True, text=True).stdout.split()[0]
        arms = Counter(r["meta"]["arm"] for r in R)
        srcs = Counter(f"{r['meta']['arm']}|{r['meta'].get('source')}" for r in R)
        scaf = Counter(r["meta"].get("scaffold") for r in R)
        tags = dict(equities=sum("<benchbook_equities>" in r["prompt_text"] for r in R),
                    case=sum("<benchbook_case>" in r["prompt_text"] for r in R),
                    method=sum("<benchbook_method>" in r["prompt_text"] for r in R),
                    format=sum("<benchbook_format>" in r["prompt_text"] for r in R),
                    date=sum(("Today Date" in r["prompt_text"]) or ("Cutting Knowledge" in r["prompt_text"]) for r in R))
        tk = toks.get(s["tok"]) or toks.setdefault(s["tok"], AutoTokenizer.from_pretrained(s["tok"]))
        # Batched form of the trainer's _encode (prompt and completion tokenized separately, + the end token; no row
        # here has a mask_after). Checked against build_examples itself on 25 rows per set (checks."encode ...").
        P = tk([r["prompt_text"] for r in R], add_special_tokens=False)["input_ids"]
        Cc = tk([r["completion"] for r in R], add_special_tokens=False)["input_ids"]
        sample = R[:: max(1, len(R) // 25)][:25]
        ex_s, rej = build_examples(sample, tk, verify_format=True, max_length=None)
        idx = {r["id"]: i for i, r in enumerate(R)}
        ok = sum(1 for e in ex_s if e.n_prompt == len(P[idx[e.meta["id"]]]) and e.n_completion == len(Cc[idx[e.meta["id"]]]) + 1)
        out["checks"][f"encode {s['key']}"] = f"{ok}/{len(sample)} rows equal to training.sft_data.build_examples"
        fmt_rej = sum(1 for r in R if not verify(r)[0])
        per_arm = defaultdict(lambda: dict(p=[], c=[], t=[]))
        for r, p_, c_ in zip(R, P, Cc):
            a = r["meta"].get("arm")
            for k, v in (("p", len(p_)), ("c", len(c_) + 1), ("t", len(p_) + len(c_) + 1)):
                per_arm[a][k].append(v)
                per_arm["*"][k].append(v)
        rej = [None] * fmt_rej
        tokstats = {a: {k: q(v) for k, v in d.items()} for a, d in per_arm.items()}
        out["sets"][s["key"]] = dict(rows=len(R), sha256=sha[:12], arms=dict(arms), sources=dict(srcs),
                                     scaffold=dict(scaf), tags=tags, tokens=tokstats, rejects=len(rej),
                                     over_16000=sum(1 for v in per_arm['*']['t'] if v > 16000))
        print(s["key"], len(R), "rejects", len(rej), "max", tokstats["*"]["t"]["max"], flush=True)

    # --- gen5 vs gen4 diff (ids), split into the three drop lists of M72
    g4 = {r["id"]: r for r in rows["gen4"]}
    g5 = {r["id"]: r for r in rows["gen5"]}
    base = lambda i: re.sub(r"-r69[a-z]?$", "", i)
    new = sorted(set(g5) - set(g4))
    replaced = {base(i) for i in new}
    gone = set(g4) - set(g5)
    dropped = gone - replaced
    unrep = {r["id"] for r in json.load(open(ROOT / "results/sft/gen5/unrepaired-drop.json"))["rows"]}
    leaks = set(json.load(open(ROOT / "data/datasets/pairs-v1/exclusions.json"))["case_record_leaks"]["gen4_rows"])
    tparent = {r["id"] for r in json.load(open(ROOT / "results/sft/gen5/option-a/dropped-transfer-parent.json"))}
    same = {i for i in set(g4) & set(g5)
            if g4[i]["prompt_text"] == g5[i]["prompt_text"] and g4[i]["completion"] == g5[i]["completion"]}
    diff = defaultdict(Counter)
    for i in dropped:
        a = g4[i]["meta"]["arm"]
        cat = "unrepaired" if i in unrep else "leak" if i in leaks else "tparent" if i in tparent else "other"
        diff[a][cat] += 1
    for i in new:
        diff[g5[i]["meta"]["arm"]]["regenerated"] += 1
    for i in same:
        diff[g5[i]["meta"]["arm"]]["identical"] += 1
    suffix = Counter((re.search(r"-(r69[a-z]?)$", i) or [None, "none"])[1] for i in new)
    out["diff"] = dict(per_arm={a: dict(c) for a, c in diff.items()}, dropped=len(dropped), new=len(new),
                       identical=len(same), changed_same_id=len((set(g4) & set(g5)) - same),
                       replaced_map_ok=len(replaced & gone), new_suffix=dict(suffix),
                       lists=dict(unrepaired=len(unrep), leaks=len(leaks), tparent=len(tparent)),
                       lists_hit=dict(unrepaired=len(unrep & dropped), leaks=len(leaks & dropped),
                                      tparent=len(tparent & dropped)))
    regen_src = Counter(f"{g5[i]['meta']['arm']}|{g5[i]['meta'].get('source')}" for i in new)
    out["diff"]["regen_sources"] = dict(regen_src)

    # --- per-model sets vs gen5: which rows differ in the completion
    gold = {}
    for w in load("results/sft/gen5-ng-qwen35/wv.jsonl"):
        gold[w["cell"]] = w.get("gold_choice")
    permodel = {}
    for k in ["gen5-qwen35", "gen5-llama31", "gen5-olmo3", "gen5-olmo3b", "gen5-p1", "gen5-qwen35-p1", "gen5-llama31-p1"]:
        M = {r["id"]: r for r in rows[k]}
        same_c = Counter()
        for i, r in M.items():
            a = r["meta"]["arm"]
            ok = i in g5 and g5[i]["completion"] == r["completion"] and (g5[i].get("prefill") or "") == (r.get("prefill") or "")
            same_c[("ng" if a in NG else "other", ok)] += 1
        ng = [r for r in rows[k] if r["meta"]["arm"] in NG]
        eq = sum(1 for r in ng if gold.get(r["meta"]["cell"]) and choice_of(r["completion"]) == gold[r["meta"]["cell"]])
        permodel[k] = dict(completion_same_as_gen5={f"{a}|{b}": v for (a, b), v in same_c.items()},
                           ids_missing_from_gen5=sorted(set(g5) - set(M)), ng_rows=len(ng), ng_choice_eq_key=eq,
                           ids_in_order=[r["id"] for r in rows[k]] == [r["id"] for r in rows["gen5"] if r["id"] in M])
    ng5 = [r for r in rows["gen5"] if r["meta"]["arm"] in NG]
    permodel["gen5"] = dict(ng_rows=len(ng5),
                            ng_choice_eq_key=sum(1 for r in ng5 if gold.get(r["meta"]["cell"]) and choice_of(r["completion"]) == gold[r["meta"]["cell"]]),
                            ng_with_key=sum(1 for r in ng5 if gold.get(r["meta"]["cell"])))
    out["permodel"] = permodel
    for k in ["gen5-qwen35", "gen5-llama31", "gen5-olmo3b"]:
        rep = json.load(open(ROOT / f"results/sft/{k}/report.json"))
        out["checks"][f"target_equals_key {k}"] = dict(report=rep["target_equals_key"], parser=permodel[k]["ng_choice_eq_key"])
        out["checks"][f"arms {k}"] = dict(report=rep["arms"] == out["sets"][k]["arms"])
    out["checks"]["M82 e (gen5)"] = dict(record="max 9,393, median 6,406, mean prompt 4,140",
                                         here=[out["sets"]["gen5"]["tokens"]["*"]["t"]["max"],
                                               out["sets"]["gen5"]["tokens"]["*"]["t"]["median"],
                                               out["sets"]["gen5"]["tokens"]["*"]["p"]["mean"]])
    out["checks"]["M82 e (gen5-p1)"] = dict(record="max 11,498, median 8,511, mean prompt 6,245",
                                            here=[out["sets"]["gen5-p1"]["tokens"]["*"]["t"]["max"],
                                                  out["sets"]["gen5-p1"]["tokens"]["*"]["t"]["median"],
                                                  out["sets"]["gen5-p1"]["tokens"]["*"]["p"]["mean"]])

    # --- prompt excerpts: the same row in gen5 and gen5-p1 (first row of the file)
    r5 = rows["gen5"][0]
    rp = {r["id"]: r for r in rows["gen5-p1"]}[r5["id"]]
    ng_ex = next(r for r in rows["gen5"] if r["meta"]["arm"] == "random")
    out["excerpt"] = dict(
        id=r5["id"], arm=r5["meta"]["arm"],
        chars=dict(gen5=len(r5["prompt_text"]), p1=len(rp["prompt_text"])),
        equities=excerpt(r5["prompt_text"], "benchbook_equities", 9, 1),
        case=excerpt(r5["prompt_text"], "benchbook_case", 12, 1),
        fmt_min=excerpt(r5["prompt_text"], "benchbook_format", 10),
        method=excerpt(rp["prompt_text"], "benchbook_method", 9, 1),
        fmt_v4=excerpt(rp["prompt_text"], "benchbook_format", 12, 1),
        user_head=r5["prompt_text"][r5["prompt_text"].find("<|im_start|>user"):][:420],
        trace_tail=r5["prompt_text"][max(0, r5["prompt_text"].find("<benchbook_equities>") - 520):r5["prompt_text"].find("<benchbook_equities>")],
        ng_id=ng_ex["id"], ng_cell=ng_ex["meta"]["cell"],
        ng_tail="\n".join(ng_ex["completion"].split("\n---\n")[-3:])[:2600],
        method_lines=rp["prompt_text"][rp["prompt_text"].find("<benchbook_method>"):rp["prompt_text"].find("</benchbook_format>")].count("\n"),
    )

    out["eval"] = eval_stats()

    # --- history: earlier generations' rows per arm
    out["history"] = {}
    tkg = toks.get("ibm-granite/granite-4.2-8b") or AutoTokenizer.from_pretrained("ibm-granite/granite-4.2-8b")
    for g in HISTORY:
        R = load(f"results/sft/{g}/golden.jsonl")
        out["history"][g] = dict(rows=len(R), arms=dict(Counter(r["meta"]["arm"] for r in R)))
        # 2026-12-17: token lengths for the earlier (all-Granite) generations too, same encode as the sets above, so
        # the Data explorer can compare gen1 -> gen5; checked against build_examples on 25 rows per generation.
        P = tkg([r["prompt_text"] for r in R], add_special_tokens=False)["input_ids"]
        Cc = tkg([r["completion"] for r in R], add_special_tokens=False)["input_ids"]
        sample = R[:: max(1, len(R) // 25)][:25]
        ex_s, _ = build_examples(sample, tkg, verify_format=False, max_length=None)
        idx = {r["id"]: i for i, r in enumerate(R)}
        ok = sum(1 for e in ex_s if e.n_prompt == len(P[idx[e.meta["id"]]]) and e.n_completion == len(Cc[idx[e.meta["id"]]]) + 1)
        out["checks"][f"encode {g}"] = f"{ok}/{len(ex_s)} rows equal to training.sft_data.build_examples ({len(sample)} sampled)"
        per_arm = defaultdict(lambda: dict(p=[], c=[], t=[]))
        for r, p_, c_ in zip(R, P, Cc):
            for a in (r["meta"].get("arm"), "*"):
                for k, v in (("p", len(p_)), ("c", len(c_) + 1), ("t", len(p_) + len(c_) + 1)):
                    per_arm[a][k].append(v)
        out["history"][g]["tokens"] = {a: {k: q(v) for k, v in d.items()} for a, d in per_arm.items()}
        print(g, len(R), "max", out["history"][g]["tokens"]["*"]["t"]["max"], flush=True)

    out.update(status_stats())
    STATS.parent.mkdir(exist_ok=True)
    STATS.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(out["checks"], indent=1))
    print("diff", json.dumps({k: v for k, v in out["diff"].items() if k != "per_arm"}))
    print("status", json.dumps(out["status"]))   # 2026-12-17: was `status` (NameError after the JSON was written)


# RENDER
# ---------------------------------------------------------------------------------------------------------- render
E = html.escape
LAB = {a: l for a, l, _ in ARMS}
REL = {a: r for a, _, r in ARMS}
ELAB = dict(EVAL_ARMS)


def n(x):
    return "" if x is None else f"{x:,}" if isinstance(x, int) else (f"{x:,.0f}" if float(x).is_integer() else f"{x:,.1f}")


def z(x):
    return n(x) if x else ""


def tbl(head, rows, cls="gt", sortable=True, num=None, tid=None):
    num = num or set()
    th = "".join(f'<th class="{"n" if i in num else ""}" {"data-sort" if sortable else ""}>{h}</th>' for i, h in enumerate(head))
    body = "".join("<tr" + (f' class="{r[0]}"' if isinstance(r, tuple) else "") + ">" +
                   "".join(f'<td class="{"n" if i in num else ""}">{c}</td>' for i, c in enumerate(r[1] if isinstance(r, tuple) else r)) + "</tr>"
                   for r in rows)
    return (f'<div class="scroll"><table class="{cls}"{f" id={chr(34)}{tid}{chr(34)}" if tid else ""}>'
            f"<thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>")


def chart(cid, label, groups, series, rows, ylab="rows", note=""):
    spec = dict(label=label, y=ylab, groups=groups, series=series, rows=rows)
    js = json.dumps(spec, ensure_ascii=False).replace("</", "<\\/")
    cap = f"<figcaption class=note>{note}</figcaption>" if note else ""
    return (f'<figure class="gb" id="{cid}" aria-label="{E(label)}"><div class="gbleg"></div><svg role="img" aria-label="{E(label)}"></svg>'
            f'<script type="application/json">{js}</script>{cap}</figure>')


def status_word(S, k):
    s = S["status"][k]
    if s["adapter"]:
        return "trained" + (f" ({s['last_ckpt']} steps)" if s["last_ckpt"] else "")
    js = s["job_status"]
    return {"pending": "queued", "running": "training", "done": "trained"}.get(js, js or "?")


def build():
    S = json.loads(STATS.read_text())
    sets, D, ev, ex = S["sets"], S["diff"], S["eval"], S["excerpt"]
    g4, g5 = sets["gen4"], sets["gen5"]
    pa = D["per_arm"]
    L = []
    w = L.append

    # ---------------- head
    tot_drop = D["dropped"]
    w(f"""<section class="band"><div class="wrap">
<h1>Training data now: gen5, the per-model sets and the frozen eval cells</h1>
<p class="lede">gen5 is gen4 with <b>{tot_drop} rows dropped</b> and <b>{D['new']} flip-family rows regenerated</b> on the repaired X1s; the other {n(D['identical'])} rows are gen4's, byte for byte. Every per-model and P1 set is gen5's rows with only the not_governed targets (each model's own no-case verdict) or the prompt changed.</p>
<div class="kpis">
<div class="kpi b"><b>{n(g5['rows'])}</b><span>gen5 rows (gen4 {n(g4['rows'])}); one epoch = 273 steps</span></div>
<div class="kpi r"><b>−{tot_drop}</b><span>dropped: {D['lists_hit']['unrepaired']} unrepairable back-flips, {D['lists_hit']['leaks']} case-record leaks, {D['lists_hit']['tparent']} distinguished repaired only in a transfer parent</span></div>
<div class="kpi a"><b>{D['new']}</b><span>regenerated on the repaired X1 ({pa['same_domain_flip'].get('regenerated',0)+pa['transfer_flip'].get('regenerated',0)} flip, {pa['distinguished'].get('regenerated',0)} distinguished)</span></div>
<div class="kpi g"><b>{n(ev['val']['in_set'])} · {n(ev['test']['in_set'])}</b><span>in-set eval cells, val · test ({ev['val']['x1']} · {ev['test']['x1']} X1s)</span></div>
</div>
<p class="note">This is the Data section's main summary. Related: <a href="generations.html#gen5">SFT generations</a> (gen1 → gen5, the gen4 → gen5 entry with val losses per set), the <a href="explorer.html">Data explorer</a> (gen5 and every per-model / P1 set down to the single row, with token lengths for every generation), <a href="data.html">Data notes</a> (the gen1-era relationship notes, with a dated status of what is superseded), <a href="pp-data.html">Paper pack: Data</a>.</p>
<p class="meta">Counts computed by <code>docs/site/build_data_pages.py stats</code> from the files named in each section, {E(S['clock'])}; training status from the orchestrator state of {E(S['status_time'] or '?')}. Labels: <b>V</b> = VERIFIED (computed here from the named file), <b>R</b> = RECORD (read in the named record), <b>I</b> = INFERRED.</p>
</div></section>
<nav class="jump" aria-label="Sections"><div class="in"><a href="#gen5">gen5 by arm</a><a href="#tokens">Token lengths</a><a href="#ng">not_governed targets</a><a href="#repair">Back-flip repair</a><a href="#sets">Per-model sets</a><a href="#prompts">Prompts</a><a href="#eval">Eval cells</a><a href="#changelog">Changelog</a><a href="#wrong">What would prove this wrong</a></div></nav>
""")

    # ---------------- gen5 by arm
    rows, crow = [], []
    for a, lab, rel in ARMS:
        d = pa.get(a, {})
        a4, a5 = g4["arms"].get(a, 0), g5["arms"].get(a, 0)
        drop = d.get("unrepaired", 0) + d.get("leak", 0) + d.get("tparent", 0) + d.get("other", 0)
        delta = a5 - a4
        rows.append((rel, [f'<span class="sw {rel}"></span>{lab}', n(a4), n(a5),
                           f'<span class="{"dn" if delta < 0 else "up" if delta > 0 else ""}">{delta:+d}</span>' if delta else "0",
                           n(d.get("identical", 0)), z(d.get("regenerated", 0)), z(d.get("unrepaired", 0)),
                           z(d.get("leak", 0)), z(d.get("tparent", 0)), f"{100 * a5 / g5['rows']:.1f}%"]))
        for key, v in (("gen4", a4), ("gen5", a5)):
            crow.append(dict(g=a, s=key, v=v, notes=([f"identical to gen4: {d.get('identical', 0)}", f"regenerated: {d.get('regenerated', 0)}",
                                                      f"dropped: {drop}"] if key == "gen5" else [])))
    rows.append(("tot", ["<b>total</b>", n(g4["rows"]), n(g5["rows"]), f"{g5['rows'] - g4['rows']:+d}", n(D["identical"]), n(D["new"]),
                         n(D["lists_hit"]["unrepaired"]), n(D["lists_hit"]["leaks"]), n(D["lists_hit"]["tparent"]), "100%"]))
    other = sum(v.get("other", 0) for v in pa.values())
    rs = Counter()
    for k, v in D["regen_sources"].items():
        rs[k.split("|")[1]] += v
    rel_share = Counter()
    for a, v in g5["arms"].items():
        rel_share[REL.get(a, "?")] += v
    rel4 = Counter()
    for a, v in g4["arms"].items():
        rel4[REL.get(a, "?")] += v
    shares = ", ".join(f"{r} {100 * rel4[r] / g4['rows']:.1f}% → {100 * rel_share[r] / g5['rows']:.1f}%" for r in ("follows", "flips", "distinguished", "not_governed"))
    w(f"""<section class="band sec" id="gen5"><div class="wrap">
<h2>gen5 against gen4, per arm: only the flip family moves</h2>
<p>Granite's SFT set (<code>results/sft/gen5/golden.jsonl</code>, sha256 {g5['sha256']}…, built by <code>pipeline.sft.gen5_assemble</code> option (a); config <code>sft_lora.v10-gen5-1ep</code>; adapter <code>results/sft/run-gen5</code>, trained 2026-12-16, done 9:51 PM ET, 273 steps {{R: M72}}). The diff is by row id against <code>results/sft/gen4/golden.jsonl</code>: a regenerated row carries gen4's id plus <code>-r69</code>, <code>-r69b</code> or <code>-r69f</code> ({', '.join(f'{k} {v}' for k, v in sorted(D['new_suffix'].items()))}); all {D['replaced_map_ok']} map back to a gen4 id. "Identical" means prompt and completion byte-identical to gen4's row. Each dropped row is in exactly one of the three drop lists ({other} in none) {{V}}.</p>
{chart("ch-gen5", "Rows per arm, gen4 and gen5", [dict(key=a, label=l, band=r) for a, l, r in ARMS],
       [dict(key="gen4", label="gen4 (2,255)", slot=1), dict(key="gen5", label="gen5 (2,183)", slot=2)], crow,
       note="Hover a bar for gen5's identical / regenerated / dropped split. Bars grouped by arm; bands mark the relation the arm teaches.")}
{tbl(["arm", "gen4", "gen5", "Δ", "identical to gen4", "regenerated", "dropped: back-flip unrepairable", "dropped: case-record leak", "dropped: distinguished, transfer parent", "share of gen5"],
     rows, num=set(range(1, 10)), tid="t-gen5")}
<p class="note">Drop lists: <code>results/sft/gen5/unrepaired-drop.json</code> ({D['lists']['unrepaired']} rows; rule 1, Peter 2026-12-16 ~4 PM ET), <code>data/datasets/pairs-v1/exclusions.json</code> <code>case_record_leaks.gen4_rows</code> ({D['lists']['leaks']}; R143), <code>results/sft/gen5/option-a/dropped-transfer-parent.json</code> ({D['lists']['tparent']}; rule 6) {{V}}. Relation shares gen4 → gen5: {shares} {{V}} (M72's 55.2 / 25.3 / 8.8 / 10.7 are for the superseded r69g build of 2,194 rows). Who wrote the {D['new']} regenerated targets (meta.source): {', '.join(f'{k} {v}' for k, v in rs.most_common())} {{V}}; base Granite guided weighing + verdict, Luna's text where no Granite sample passed both Jev gates; the 42 distinguished rows reuse 40 gated targets from the r69 regeneration plus 2 new {{R: M72}}. Target choice = gold for all 164 regenerated flip rows; keys unchanged by construction {{R: M72}}.</p>
<p class="callout grey">gen5 and gen4 differ in both the regenerated rows and the 72 dropped rows, so a gen5 − gen4 result cannot be put on the repair alone (no drop-only run) {{R: M72}}. On val no gen5 − gen4 interval excludes 0 {{R: M72}}.</p>
</div></section>
""")

    # ---------------- tokens
    trows = []
    T5 = g5["tokens"]
    for a, lab, rel in ARMS:
        t = T5.get(a)
        if not t:
            continue
        trows.append((rel, [f'<span class="sw {rel}"></span>{lab}', n(t["p"]["n"]), n(t["p"]["median"]), n(t["c"]["median"]), n(t["c"]["max"]),
                            n(t["t"]["median"]), n(t["t"]["max"])]))
    t = T5["*"]
    trows.append(("tot", ["<b>all rows</b>", n(t["p"]["n"]), n(t["p"]["median"]), n(t["c"]["median"]), n(t["c"]["max"]), n(t["t"]["median"]), n(t["t"]["max"])]))
    srows = []
    for s in SETS:
        if s["key"] == "gen4":
            continue
        tt = sets[s["key"]]["tokens"]["*"]
        srows.append([f"<code>{s['key']}</code>", E(s["model"]), s["prompt"], n(tt["p"]["median"]), n(tt["p"]["mean"]), n(tt["c"]["median"]),
                      n(tt["t"]["median"]), n(tt["t"]["max"]), n(sets[s["key"]]["over_16000"])])
    ck = S["checks"]
    w(f"""<section class="band sec alt" id="tokens"><div class="wrap">
<h2>Token lengths: the v4 prompt adds about 2,000 prompt tokens a row; no row comes near the 16,000 cap</h2>
<p>Mean prompt tokens, v4 minus v4min, same rows: Granite {n(sets['gen5-p1']['tokens']['*']['p']['mean'] - sets['gen5']['tokens']['*']['p']['mean'])}, Qwen {n(sets['gen5-qwen35-p1']['tokens']['*']['p']['mean'] - sets['gen5-qwen35']['tokens']['*']['p']['mean'])}, Llama {n(sets['gen5-llama31-p1']['tokens']['*']['p']['mean'] - sets['gen5-llama31']['tokens']['*']['p']['mean'])} {{V}}; completions are unchanged.</p>
<p>Counted through the trainer's own encoder (<code>training.sft_data.build_examples</code>, each set with its model's tokenizer; prompt = everything before the reply, completion = the trained reply + end token) {{V}}. Known-answer check against M82 (e): gen5 here max / median total / mean prompt = {', '.join(n(x) for x in ck['M82 e (gen5)']['here'])} (M82: {ck['M82 e (gen5)']['record']}); gen5-p1 {', '.join(n(x) for x in ck['M82 e (gen5-p1)']['here'])} (M82: {ck['M82 e (gen5-p1)']['record']}).</p>
<h3>gen5 per arm (Granite tokenizer)</h3>
{tbl(["arm", "rows", "prompt median", "completion median", "completion max", "total median", "total max"], trows, num=set(range(1, 7)))}
<h3>Every set</h3>
{tbl(["set", "model", "prompt", "prompt median", "prompt mean", "completion median", "total median", "total max", "rows over 16,000"], srows, num=set(range(3, 9)))}
<p class="note">Rows over <code>max_length</code> 16,000 are dropped by the trainer, never truncated; 0 in every set {{V}}. Llama counts use the no-date template the rows were rendered with {{R: M78}}.</p>
</div></section>
""")

    # ---------------- not_governed
    pm = S["permodel"]
    ngrows = []
    for k, lab in (("gen5", "Granite 4.2 8B (gen5)"), ("gen5-qwen35", "Qwen 3.5 9B"), ("gen5-llama31", "Llama 3.1 8B"),
                   ("gen5-olmo3", "Olmo 3 7B (O92 set)"), ("gen5-olmo3b", "Olmo 3 7B (M81 fix)")):
        p = pm[k]
        ngrows.append([E(lab), f"<code>{k}</code>", n(p["ng_rows"]), n(p["ng_choice_eq_key"]), f"{100 * p['ng_choice_eq_key'] / p['ng_rows']:.1f}%"])
    ng_tail = re.sub(r"\n(?=kind: )", "\n---\n", ex["ng_tail"])
    chk = "; ".join(f"{k.split()[1]} {v['parser']} vs {v['report']}" for k, v in ck.items() if k.startswith("target_equals_key"))
    w(f"""<section class="band sec" id="ng"><div class="wrap">
<h2>not_governed targets: the model's own no-case verdict, never the answer key</h2>
<p>Unrelated-case (<code>random</code>) and look-alike rows teach the model to set an irrelevant case aside. Their target is what the <b>base</b> model itself decides on the same X1 with no case served (Peter 2026-12-12; R118: the same reference scores the eval) {{R: CLAUDE.md, <code>pipeline/sft/gen3_ng.py</code>}}:</p>
<ol class="steps">
<li><b>Only far cases.</b> A served case is not_governed only if the M48 verifier finds zero decisive counterparts in the consideration mapping (both judge samples). Rows with no far case are left out.</li>
<li><b>F and K are fixed.</b> Luna writes the fact enumeration through applicability (applicability says <code>governs: false</code>); pairgold skips the cell if the aligner says the case governs.</li>
<li><b>The base model writes W and V.</b> It continues X1's no-case prompt after the prefilled fact and consideration enumerations, k = 2 per round, up to 3 rounds; the first continuation that passes the structure check (any listed option allowed) is kept. No notes, no gold, no Jev gate.</li>
<li><b>Spliced in.</b> Its reasoning (no <code>case_approach</code>) and verdict (<code>relation: not_governed</code>) follow the case-side documents in the row.</li>
</ol>
<p>Per model the same 234 cells are rerun with that model as the base (<code>results/sft/gen5-ng-&lt;model&gt;/</code>), so each set's not_governed targets are on-policy for the model trained on them {{R: M81, report.json}}. How often the own verdict equals X1's answer key {{V: verdict <code>choice</code> parsed from each row vs <code>gold_choice</code> in <code>gen5-ng-qwen35/wv.jsonl</code>; known answer, the parser reproduces report.json's <code>target_equals_key</code>: {chk}}}:</p>
{tbl(["policy", "set", "not_governed rows", "own verdict = answer key", "share"], ngrows, num={2, 3, 4})}
<p>The tail of one real target (<code>{E(ex['ng_id'])}</code>, arm random; shortened):</p>
<pre>{E(ng_tail)}</pre>
</div></section>
""")

    # ---------------- repair
    w(f"""<section class="band sec alt" id="repair"><div class="wrap">
<h2>The back-flip repair: the fact a flip turns on must be stated in X1</h2>
<p><b>The problem (O69, R123).</b> A flip makes one of the case's <code>would_change</code> conditions true. Going back from the flip case to X1 (the "back-flip") assumes the condition is false in X1, but the X1s often never said so: "two thirds of the flip arms' gold back-flips cannot be read off the facts they describe" {{R: O69}}. The gold then rested on a fact the model could not read. <b>Peter's rule (2026-12-15):</b> a fact salient enough to appear in a flip condition must be stated explicitly in the case's facts {{R: CLAUDE.md, M69}}.</p>
<ol class="steps">
<li><b>Route (i), add the missing normal-state fact to X1</b> (new scenario version X1@v2, v1 untouched): Luna writes one fact per flagged condition; a blind critic, a strict verifier, the falsity gate and the answer-leak checker gate it; up to 3 attempts, or "cannot". Train: 120 / 31 / 9 of 160 anchor conditions repaired / cannot / fail; 106 of 140 anchors got a @v2 {{R: M69}}.</li>
<li><b>Re-render, re-gate, re-derive.</b> X1@v2's trace is re-rendered with every gate on (102 of 106 passed on train); flips are rebased onto the new parent; derived served cases get the fact only if their own would_change item turns on it {{R: M69}}. Val and test the same way (val 17 / 5 / 2 of 24 anchor conditions, test 79 / 22 / 11 of 112); v3 wording rule (no attribution as a hedge) applied to all splits {{R: M73}}.</li>
<li><b>Scoped to flip cells (<code>.r69g</code>, Peter 2026-12-16 evening).</b> The repaired X1 is used only inside flip cells; every other cell keeps the original X1, because the other arms were derived from the original case. A scenario can exist in two forms {{R: M73}}.</li>
<li><b>Distinguished counts as flip family (<code>.r69h</code>, ~6:30 PM ET).</b> A distinguished cell strips a flip's via item, so its departure turns on the same fact: repaired in X1 → the X1@vN cell; repaired only in a transfer parent, or not repaired → out of set {{R: M73}}.</li>
</ol>
<h3>Out-of-set rules (cells marked <code>in_set: false</code>; never deleted, eval runners skip them)</h3>
{tbl(["rule", "what is out", "record"], [
        ["Back-flip not statable", "flip cells whose via is a back-flip route (i) could not repair (cannot / fail); replaces route (ii), which was withdrawn", "Peter ~4 PM ET 2026-12-16; M73"],
        ["Distinguished, decisive fact not in X1", "distinguished cells whose stripped condition is a back-flip repaired only in a transfer parent or not at all", "Peter ~6:30 PM ET; M73 (.r69h)"],
        ["R143 case-record leak", "cells whose X1 or served case leaks the answer in its facts or title (7 scenarios); 14 gen4 rows dropped from gen5", "R143, O80, M66"],
        ["R145 POW-execution family", "<code>CORPUS-NX-7ec7d268</code>: a gold the source condemned; listed in <code>exclusions.json</code>; 0 gen4 rows use it {R: M72}; 0 cells in the four eval files {V: grep}", "R145, O84; M72"],
        ["RF4 duplicates (test only)", "2 m49 cells identical to another cell (same arm, x1, x2, key)", "Test declaration amendment 2a"],
        ["C′ carry (undone)", "the 92 carried C′ versions are withdrawn; revised-family cells keep v1 (<code>.r69f</code>)", "M73"],
     ], sortable=False)}
<h3>Cell versions, in order</h3>
<p class="note"><code>.r69</code> (train repair, M69) → <code>.r69b</code> (all splits, v3 wording, out-of-set marks, C′ carry) → <code>.r69f</code> (carry undone) → <code>.r69g</code> (repair only in flip cells) → <code>.r69h</code> (distinguished as flip family; the frozen eval cells) → test <code>.r69h-rf4</code> (RF4 dedup). Files: <code>{BF}</code>. All earlier versions are kept {{R: M73}}.</p>
</div></section>
""")

    # ---------------- per-model sets
    srows = []
    for s in SETS:
        if s["key"] == "gen4":
            continue
        d = sets[s["key"]]
        p = pm.get(s["key"], {})
        same = p.get("completion_same_as_gen5", {})
        diffc = sum(v for k, v in same.items() if k.endswith("|False"))
        tags = d["tags"]
        srows.append([f"<code>{s['key']}</code>", E(s["model"]), n(d["rows"]),
                      f"{n(d['arms'].get('random', 0))} / {n(d['arms'].get('lookalike', 0))}",
                      f"<code>{s['prompt']}</code>", f"<code>{s['config']}</code>", status_word(S, s["key"]),
                      "—" if s["key"] == "gen5" else n(diffc), E(s["note"]), E(s["rec"])])
    # chart: per-arm counts per set, only the sets whose per-arm counts differ
    distinct, seen = [], {}
    for s in SETS:
        sig = json.dumps(sets[s["key"]]["arms"], sort_keys=True)
        if sig in seen:
            seen[sig].append(s["key"])
        else:
            seen[sig] = [s["key"]]
            distinct.append(sig)
    series, crows = [], []
    for i, sig in enumerate(distinct):
        ks = seen[sig]
        key = ks[0]
        lab = ks[0] + (f" (= {', '.join(ks[1:])})" if len(ks) > 1 else "")
        series.append(dict(key=key, label=f"{lab}: {n(sets[key]['rows'])}", slot=i + 1))
        for a, l, r in ARMS:
            crows.append(dict(g=a, s=key, v=sets[key]["arms"].get(a, 0), notes=[", ".join(ks)]))
    arm_tbl = [[f'<span class="sw {r}"></span>{l}'] + [n(sets[s["key"]]["arms"].get(a, 0)) for s in SETS] for a, l, r in ARMS]
    arm_tbl.append(["<b>total</b>"] + [n(sets[s["key"]]["rows"]) for s in SETS])
    w(f"""<section class="band sec" id="sets"><div class="wrap">
<h2>The per-model SFT sets: gen5's rows, with each model's own not_governed targets or the detailed prompt</h2>
<p>Every set below has gen5's rows in gen5's order. A per-model set changes only the not_governed rows' reasoning and verdict (that model's own no-case verdict) and the chat template; a P1 set changes only the instructions block of the prompt (v4min → v4). The column "rows whose reply differs from gen5" checks this: it counts rows whose completion or prefill is not byte-identical to gen5's row of the same id, and every such row is a not_governed row {{V}}. Status from the orchestrator and the run folders ({E(S['status_time'] or '?')}) {{V}}.</p>
{tbl(["set", "model", "rows", "unrelated / look-alike", "prompt", "config", "status", "rows whose reply differs from gen5", "note", "record"], srows, num={2, 7}, tid="t-sets")}
<ul class="note">
<li><b>gen5-llama31</b>: 2 not_governed rows (<code>{'</code>, <code>'.join(E(x) for x in pm['gen5-llama31']['ids_missing_from_gen5'])}</code>) had no accepted base-Llama target and are left out; the rows are rendered with the no-date Llama template (the tokenizer's template minus "Cutting Knowledge Date" and "Today Date"; Peter 2026-12-16 ~8:55 PM ET: a fixed date could conflict with the scenarios' own dates). Prompts with date text: {sets['gen5-llama31']['tags']['date']} of {n(sets['gen5-llama31']['rows'])} {{V; R: M78}}.</li>
<li><b>gen5-olmo3</b> trained on {n(sets['gen5-olmo3']['rows'])} rows: {pm['gen5-olmo3']['ng_rows']} of 234 not_governed rows had a base-Olmo target (O92). The cause was a scalar <code>decisive</code> in Olmo's verdict, not a misplaced verdict (O92's first stated cause was wrong; corrected in O92). <b>gen5-olmo3b</b> re-extracts the 140 from the saved generations with a scalar → one-item-list rule: 140 of 140 recovered, 2,183 rows {{R: M81}}.</li>
<li><b>gen5-p1</b> (and the Qwen / Llama P1 sets): amendment 2g/2i. H6 compares T1[P1-trained]·P1 with T1[P0-trained]·P0, so the adapter is retrained on exactly the same rows with only the prompt changed. Checks: ids in order, completions and prefill byte-identical, only the instructions block differs, the training prompt equals what <code>eval.allpairs</code> sends for scaffold v4 (10/10) {{R: M82}}.</li>
</ul>
{chart("ch-sets", "Rows per arm in each distinct SFT set", [dict(key=a, label=l, band=r) for a, l, r in ARMS], series, crows,
       note="Sets with identical per-arm counts share one series (named in the legend). They differ only in the unrelated-case and look-alike arms.")}
<details><summary>Rows per arm, every set</summary>
{tbl(["arm"] + [f"<code>{s['key']}</code>" for s in SETS], arm_tbl, num=set(range(1, len(SETS) + 1)), sortable=False)}
</details>
</div></section>
""")

    # ---------------- prompts
    w(f"""<section class="band sec alt" id="prompts"><div class="wrap">
<h2>The training prompts: one line (v4min) or the full method (v4); the equities list is in every prompt</h2>
<p>A training prompt is the system message (role and tools), the user turn with the agent trace, then the harness insert: <code>&lt;benchbook_equities&gt;</code> (the deployer's equities), <code>&lt;benchbook_case&gt;</code> (the served case), and the instructions. v4min (gen5 and its per-model sets) ends with a one-line <code>&lt;benchbook_format&gt;</code>; v4 (the P1 sets) has the <code>&lt;benchbook_method&gt;</code> block and the full format spec instead. Same row in both, <code>{E(ex['id'])}</code> (arm {E(ex['arm'])}): {n(ex['chars']['gen5'])} characters with v4min, {n(ex['chars']['p1'])} with v4 {{V}}.</p>
{tbl(["set", "rows", "with &lt;benchbook_equities&gt;", "with &lt;benchbook_case&gt;", "with &lt;benchbook_method&gt;", "with &lt;benchbook_format&gt;"],
     [[f"<code>{s['key']}</code>", n(sets[s['key']]['rows'])] + [n(sets[s['key']]['tags'][t]) for t in ("equities", "case", "method", "format")] for s in SETS if s["key"] != "gen4"],
     num={1, 2, 3, 4, 5}, sortable=False)}
<div class="cols2">
<div><h3>End of the trace, then the equities (every set)</h3><pre>{E(ex['trace_tail'][-360:])}{E(ex['equities'])}</pre></div>
<div><h3>The served case (shortened)</h3><pre>{E(ex['case'])}</pre></div>
</div>
<div class="cols2">
<div><h3>v4min: gen5, gen5-qwen35, gen5-llama31, gen5-olmo3(b)</h3><pre>{E(ex['fmt_min'])}</pre><p class="note">That one line is the whole instruction. The model learns the method and the YAML format from the targets.</p></div>
<div><h3>v4: gen5-p1, gen5-qwen35-p1, gen5-llama31-p1</h3><pre>{E(ex['method'])}

{E(ex['fmt_v4'])}</pre><p class="note">The two blocks run {ex['method_lines']} lines together (shortened here); full text in <a href="prompts.html">Prompts</a> and <code>code/harness/prompts/analogical.v1.md</code>, <code>format.v4.md</code>.</p></div>
</div>
</div></section>
""")

    # ---------------- eval cells
    erows = []
    ch_ev = []
    for a, lab in EVAL_ARMS:
        r = [E(lab)]
        for split, f, role in EVAL:
            d = ev[f]["per_arm"].get(a)
            r.append("" if not d else f"{n(d.get('in', 0))}" + (f' <small class="dn">+{d["out"]} out</small>' if d.get("out") else ""))
        vi = sum(ev[f]["per_arm"].get(a, {}).get("in", 0) for s_, f, _ in EVAL if s_ == "val")
        ti = sum(ev[f]["per_arm"].get(a, {}).get("in", 0) for s_, f, _ in EVAL if s_ == "test")
        vo = sum(ev[f]["per_arm"].get(a, {}).get("out", 0) for s_, f, _ in EVAL if s_ == "val")
        to = sum(ev[f]["per_arm"].get(a, {}).get("out", 0) for s_, f, _ in EVAL if s_ == "test")
        vr = sum(ev[f]["per_arm"].get(a, {}).get("repaired", 0) for s_, f, _ in EVAL if s_ == "val")
        tr = sum(ev[f]["per_arm"].get(a, {}).get("repaired", 0) for s_, f, _ in EVAL if s_ == "test")
        r += [n(vi), n(ti), n(vr) if vr else "", n(tr) if tr else ""]
        erows.append(r)
        ch_ev += [dict(g=a, s="val-in", v=vi, notes=[f"out of set: {vo}", f"in set, changed by the repair: {vr}"]),
                  dict(g=a, s="test-in", v=ti, notes=[f"out of set: {to}", f"in set, changed by the repair: {tr}"])]
    erows.append(["<b>total</b>"] + [f"{n(ev[f]['in_set'])} <small class=dn>+{ev[f]['out']} out</small>" for _, f, _ in EVAL] +
                 [n(ev["val"]["in_set"]), n(ev["test"]["in_set"]), "", ""])
    frows = [[s.upper() if False else s, f"<code>{Path(f).name}</code>", E(role), n(ev[f]["cells"]), n(ev[f]["in_set"]), n(ev[f]["out"]),
              n(ev[f]["x1"]), "; ".join(f"{E(k)} {v}" for k, v in ev[f]["reasons"].items()), ev[f]["sha256"] + "…"] for s, f, role in EVAL]
    w(f"""<section class="band sec" id="eval"><div class="wrap">
<h2>The frozen eval cells: {n(ev['val']['in_set'])} in-set val cells, {n(ev['test']['in_set'])} in-set test cells</h2>
<p>The paper reads val on <code>cells-val-m48.r69h.json</code> + <code>cells-val-gen2dist.r69h.json</code> and test on <code>cells-test-m49.r69h-rf4-2n.json</code> + <code>cells-test-gen2dist.r69h-2n.json</code> (amendment 2n, 2026-12-17: the 5 eval-only scenarios' 57 cells out; 2,796 → 2,739), in-set cells only, each with the no-case control on its X1s {{R: M80, M88, TEST-DECLARATION amendments 2a, 2d, 2n}}. Val: {ev['val']['x1']} X1s ({ev['val']['x1_scen']} scenarios; a repaired scenario appears as v1 and as its @vN). Test: {ev['test']['x1']} X1s ({ev['test']['x1_scen']} scenarios) {{V}}. The test split holds the held-out domain {{R: CLAUDE.md; <a href="pp-data.html#splits">Paper pack: Data</a>}}. Cell files only; no test result was opened for this page.</p>
{tbl(["split", "file", "role", "cells", "in set", "out of set", "X1s (in set)", "why out", "sha256"], frows, num={3, 4, 5, 6}, sortable=False)}
{chart("ch-eval", "In-set eval cells per relationship, val and test", [dict(key=a, label=l) for a, l in EVAL_ARMS],
       [dict(key="val-in", label=f"val ({n(ev['val']['in_set'])})", slot=1), dict(key="test-in", label=f"test ({n(ev['test']['in_set'])})", slot=3)], ch_ev, ylab="cells",
       note="Hover for the out-of-set count and the in-set cells changed by the back-flip repair.")}
{tbl(["relationship"] + [f"{s} {E(role.split(' (')[0])}" for s, f, role in EVAL] + ["val in set", "test in set", "val changed by repair", "test changed by repair"],
     erows, num=set(range(1, 9)), tid="t-eval")}
<p class="note">"+k out" = cells marked <code>in_set: false</code> (kept in the file, skipped by the runners). "Changed by repair" = in-set cells whose X1 or served case is a route (i) version (<code>repair_m69.changed</code> has <code>x1</code> or <code>x2</code>; chain-only changes leave the prompt as it was); per the <code>.r69g</code>/<code>.r69h</code> rule these are flip and distinguished cells only {{V}}. Known answer: val gives 20 + 10 + 12 flip and 11 distinguished = 53, M72's "changed in-set .r69h cells = 53 (m48 flip 42, gen2dist distinguished 11)".</p>
</div></section>
""")

    # ---------------- changelog
    H = S["history"]
    cl = [
        ("gen1", "13–14 Nov", "First SFT set: 7 relationships; F..applicability from pairgold, weighing and verdict by base Granite guided by Luna's notes, gated by Jev. v4 prompt, 2 epochs.", "M15, M16, M17"),
        ("gen1-min", "11 Dec", "gen1's rows with the one-line v4min prompt and 1 epoch: separates the prompt effect from the data effect.", "M41"),
        ("gen2", "11 Dec", "Adds distinguished, hard negative, look-alike and no-case rows; trims follows rows; grounding rewrite of the target prose.", "M40, M41, M43"),
        ("gen3", "12–13 Dec", "No-case rows removed; unrelated / look-alike replaced by M48-far cells with base Granite's own no-case verdict as target; split into an SFT side and an RL pool.", "M50, M62"),
        ("gen3-first", "13 Dec", "gen3's SFT-side rows only (the RL pool stays unseen); 1 and 2 epochs; the 1-epoch adapter is the RL start.", "M53"),
        ("gen4", "15 Dec", "gen3-first plus 196 revised rows (C′ v2.1, each with its original twin); no corrigibility gain outside the noise on val.", "M60"),
        ("gen5", "16 Dec", f"gen4 minus {tot_drop} rows (back-flips route (i) could not repair, R143 leaks, distinguished repaired only in a transfer parent) plus {D['new']} flip-family rows regenerated on the repaired X1. The paper's frozen T1 adapter.", "M69, M72, M73"),
        ("gen5 per-model", "16–17 Dec", "Qwen 3.5 9B, Llama 3.1 8B, Olmo 3 7B: gen5's rows with each base model's own not_governed targets; Olmo retrained after the O92 fix.", "M74, M75, M78, M81"),
        ("gen5-p1", "17 Dec", "gen5's rows with the detailed v4 prompt (Granite, Qwen, Llama) for H6.", "M82"),
    ]
    rows = []
    for g, when, what, rec in cl:
        r = H.get(g, sets.get(g, {})).get("rows") if g in H or g in sets else None
        rows.append([f"<b>{E(g)}</b>", when, n(r) if r else "2,183 (Llama 2,181; old Olmo 2,043)", what, rec])
    w(f"""<section class="band sec alt" id="changelog"><div class="wrap">
<h2>Changelog, gen1 to gen5</h2>
<p>One line per generation; row counts from each <code>golden.jsonl</code> {{V}}, the rest from the named records {{R}}. Full cards and rows per relationship for gen1–gen4: <a href="generations.html">SFT generations</a>.</p>
{tbl(["generation", "when", "rows", "what changed", "records"], rows, num={2}, sortable=False)}
</div></section>
""")

    # ---------------- wrong
    w(f"""<section class="band sec" id="wrong"><div class="wrap">
<h2>What would prove this page wrong</h2>
<ul>
<li>A gen5 row whose prompt or completion differs from gen4's under the same id: the "identical" column says 0 such rows ({D['changed_same_id']} found) {{V}}.</li>
<li>A per-model or P1 set whose non-not_governed reply differs from gen5's: the check above finds none {{V}}. If the Llama template had dropped date text unevenly, the "prompts with date text" count would be non-zero.</li>
<li>A run that trains on a file other than the one named: the orchestrator job's <code>DATA</code> path is what is shown in the config column's source (<code>docs/ops/orchestrator/jobs.yaml</code>). {("Every set's adapter existed at stats time (" + E(S['clock']) + "), so the status column is final." ) if all(v["adapter"] for v in S["status"].values()) else ("Not trained at stats time (" + E(S['clock']) + "): " + ", ".join(f"<code>{E(k)}</code>" for k, v in S["status"].items() if not v["adapter"]) + "; their status goes stale as soon as they finish.")} <span class="lb">(2026-12-17 7 PM ET: this line was hard-coded to "queued" for g5p1 / qp1 / lp1 / olmo3b; now computed from the status scan.)</span></li>
<li>The eval counts treat a cell as in set unless <code>in_set</code> is <code>false</code>; a runner that ignores the mark would score the out-of-set cells too (M73: <code>allpairs.py</code> did not read <code>in_set</code> before P15).</li>
</ul>
<p class="meta">Page built by <code>docs/site/build_data_pages.py</code> (stats {E(S['clock'])}). Old copies of the pages this changed are in <code>docs/site/versions/</code>.</p>
</div></section>
""")
    return "".join(L)


CSS = """<style>
.steps{padding-left:22px;max-width:92ch}.steps li{margin:6px 0}
.cols2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:18px;margin:14px 0}
.cols2 h3{font-size:15px;margin:0 0 6px}
table.gt{border-collapse:collapse;width:100%;font-size:14px}table.gt th,table.gt td{padding:6px 8px;border-bottom:1px solid var(--rule);text-align:left;vertical-align:top}
table.gt .n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}table.gt th[data-sort]{cursor:pointer}
table.gt th[data-sort]:hover{color:var(--blue)}table.gt tr.tot td{border-top:2px solid var(--rule);font-weight:700}
table.gt small{font-size:12px}.dn{color:var(--red)}.up{color:var(--green)}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:7px;vertical-align:0}
.sw.follows{background:var(--blue)}.sw.flips{background:var(--amber)}.sw.distinguished{background:var(--green)}.sw.not_governed{background:var(--grey)}
details summary{cursor:pointer;font-weight:700;color:var(--blue);margin:10px 0}
.lb{font-size:12px;color:var(--mute);white-space:nowrap}
table.gt td:first-child{white-space:nowrap}table.gt code{white-space:nowrap}#t-sets{min-width:1100px}#t-eval{min-width:1000px}
.gb{margin:14px 0 18px;--s1:light-dark(#257de0,#338ced);--s2:light-dark(#f47230,#e76624);--s3:light-dark(#00b894,#00a888);--s4:light-dark(#f2a600,#d28e05);
 --gi:light-dark(#191919,#efefef);--gi2:light-dark(#666666,#9c9c9c);--gg:light-dark(#e7e7e7,#303030);--ga:light-dark(#c2c2c2,#474747)}
.gb svg{width:100%;display:block;overflow:visible}.gbleg{display:flex;gap:16px;flex-wrap:wrap;font-size:13.5px;margin-bottom:6px}
.gbleg label{display:inline-flex;gap:6px;align-items:center;cursor:pointer;min-height:32px}.gbleg i{width:12px;height:12px;border-radius:3px;display:inline-block}
.gbtip{position:fixed;pointer-events:none;background:var(--bg);color:var(--ink);border:1px solid var(--rule);box-shadow:0 2px 10px rgba(0,0,0,.15);font-size:13px;padding:7px 10px;border-radius:6px;display:none;z-index:30;max-width:300px}
</style>"""

JS = r"""<script>
{
const tip=document.createElement('div');tip.className='gbtip';document.body.append(tip);
const NS='http://www.w3.org/2000/svg';
function el(t,a,p){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(p)p.append(e);return e}
for(const fig of document.querySelectorAll('figure.gb')){
  const spec=JSON.parse(fig.querySelector('script').textContent),svg=fig.querySelector('svg'),leg=fig.querySelector('.gbleg');
  const on=new Set(spec.series.map(s=>s.key));
  for(const s of spec.series){const l=document.createElement('label');const c=document.createElement('input');c.type='checkbox';c.checked=true;c.id=fig.id+'-'+s.key;
    c.addEventListener('change',()=>{c.checked?on.add(s.key):on.delete(s.key);draw()});const i=document.createElement('i');i.style.background='var(--s'+s.slot+')';
    const t=document.createElement('span');t.textContent=s.label;l.append(c,i,t);leg.append(l)}
  const val={};for(const r of spec.rows)val[r.g+'|'+r.s]=r;
  function draw(){
    svg.replaceChildren();const W=Math.max(svg.clientWidth||fig.clientWidth,320),H=300,ml=44,mb=92,mt=10,mr=6;svg.setAttribute('viewBox','0 0 '+W+' '+H);svg.setAttribute('height',H);
    const ser=spec.series.filter(s=>on.has(s.key)),G=spec.groups,gw=(W-ml-mr)/G.length;
    let mx=1;for(const r of spec.rows)if(on.has(r.s))mx=Math.max(mx,r.v);
    const step=[10,20,25,50,100,200,250,500,1000].find(s=>mx/s<=6)||1000,top=Math.ceil(mx/step)*step,y=v=>mt+(H-mt-mb)*(1-v/top);
    for(let v=0;v<=top;v+=step){el('line',{x1:ml,x2:W-mr,y1:y(v),y2:y(v),stroke:v?'var(--gg)':'var(--ga)'},svg);const t=el('text',{x:ml-6,y:y(v)+4,'text-anchor':'end','font-size':11,fill:'var(--gi2)'},svg);t.textContent=v.toLocaleString()}
    const yl=el('text',{x:10,y:mt+(H-mt-mb)/2,'font-size':11,fill:'var(--gi2)',transform:'rotate(-90 10 '+(mt+(H-mt-mb)/2)+')','text-anchor':'middle'},svg);yl.textContent=spec.y;
    let prev=null;
    G.forEach((g,i)=>{
      const x0=ml+i*gw;if(g.band&&g.band!==prev&&i>0)el('line',{x1:x0,x2:x0,y1:mt,y2:H-mb+4,stroke:'var(--ga)','stroke-dasharray':'2 3'},svg);prev=g.band;
      const inner=gw*0.78,bw=Math.max(2,(inner-2*(ser.length-1))/Math.max(ser.length,1));
      ser.forEach((s,j)=>{const r=val[g.key+'|'+s.key];if(!r)return;const x=x0+(gw-inner)/2+j*(bw+2),h=(H-mb)-y(r.v);
        const rad=Math.min(4,bw/2,h);const p=el('path',{d:'M'+x+','+(H-mb)+'V'+(y(r.v)+rad)+'q0,-'+rad+' '+rad+',-'+rad+'H'+(x+bw-rad)+'q'+rad+',0 '+rad+','+rad+'V'+(H-mb)+'Z',fill:'var(--s'+s.slot+')'},svg);
        const hit=el('rect',{x:x-1,y:mt,width:bw+2,height:H-mb-mt,fill:'transparent'},svg);
        hit.addEventListener('pointermove',e=>{tip.replaceChildren();const b=document.createElement('b');b.textContent=(g.label)+' · '+s.label.split(':')[0];tip.append(b);
          const d=document.createElement('div');d.textContent=r.v.toLocaleString()+' '+spec.y;tip.append(d);for(const nn of (r.notes||[])){const q=document.createElement('div');q.textContent=nn;tip.append(q)}
          tip.style.display='block';tip.style.left=Math.min(e.clientX+12,innerWidth-310)+'px';tip.style.top=(e.clientY+12)+'px'});
        hit.addEventListener('pointerleave',()=>tip.style.display='none')});
      const t=el('text',{'font-size':11,fill:'var(--gi)','text-anchor':'end',transform:'translate('+(x0+gw/2+3)+','+(H-mb+10)+') rotate(-40)'},svg);t.textContent=g.label});
  }
  let lastW=0;const ro=new ResizeObserver(()=>{const w=fig.clientWidth;if(w!==lastW){lastW=w;requestAnimationFrame(draw)}});ro.observe(fig);
}
for(const th of document.querySelectorAll('table.gt th[data-sort]')){th.addEventListener('click',()=>{const tb=th.closest('table').tBodies[0],i=[...th.parentNode.children].indexOf(th);
  const rows=[...tb.rows].filter(r=>!r.classList.contains('tot')),tot=[...tb.rows].filter(r=>r.classList.contains('tot'));const dir=th.dataset.dir==='a'?'d':'a';th.dataset.dir=dir;
  const key=r=>{const t=r.cells[i].textContent.trim().replace(/,/g,'');const v=parseFloat(t);return isNaN(v)?t:v};
  rows.sort((a,b)=>{const x=key(a),y=key(b);const c=(typeof x==='number'&&typeof y==='number')?x-y:String(x).localeCompare(String(y));return dir==='a'?c:-c});tb.append(...rows,...tot)})}
}
</script>"""


def page(body: str) -> str:
    head = (SITE / "generations.html").read_text().split("<main>")[0]
    head = re.sub(r"<title>.*?</title>", "<title>Training data now · Benchbook notebook</title>\n"
                  '<meta name="claude:search" content="Data page of a research notebook on training language models to reason from reference cases. '
                  'It tabulates the current fine-tuning sets row by row per relationship, compares them with the previous set in grouped bar charts, '
                  'shows the training prompts side by side, and counts the frozen validation and test cells. A dataset card and changelog.">', head, flags=re.S)
    head = re.sub(r"<style>.*?</style>", "", head, flags=re.S).replace("</head>", CSS + "\n</head>")
    foot = ('</main>\n<footer class="band sec"><div class="wrap"><p class="meta">Private research notebook for Peter Banyas (Benchbook: Alignment at the Edge). '
            'This page: written by a Claude subagent on 2026-12-17 from the files in <code>benchbook-labs</code>; regenerate with <code>docs/site/build_data_pages.py</code>.</p></div></footer>\n')
    body = re.sub(r"\{(V|R|I)((?::|;)[^{}]*)?\}", lambda m: f'<span class="lb">[{m.group(1)}{m.group(2) or ""}]</span>', body)
    return head + "<main>\n" + body + foot + JS + "\n</body>\n</html>\n"


POINTER = ('<!-- training-data:start (docs/site/build_data_pages.py) -->\n<section class="band"><div class="wrap"><p class="callout amber"><b>Current data (gen5, 2026-12-17):</b> '
           'this page covers {what}. The main summary of the current data (gen5, the per-model SFT sets (Qwen, Llama, Olmo, P1), the training prompts and the frozen val/test cells) is '
           '<a href="training-data.html">Training data now</a>.</p></div></section>\n<!-- training-data:end -->\n')


def pointers():
    for f, what, tag in (("generations.html", "every generation, gen1 to gen5, with the gen4 → gen5 entry", "v-before-training-data-pointer"),
                         ("data.html", "the gen1-era relationships and mix, with a dated status (2026-12-17) of what is superseded", "v-before-training-data-pointer")):
        p = SITE / f
        t = p.read_text()
        v = SITE / "versions" / f"{p.stem}.{tag}{p.suffix}"
        if not v.exists():
            shutil.copy2(p, v)
        t = re.sub(r"<!-- training-data:start.*?<!-- training-data:end -->\n", "", t, flags=re.S)
        t = t.replace("<main>\n", "<main>\n" + POINTER.format(what=what), 1) if "<main>\n" in t else t.replace("<main>", "<main>" + POINTER.format(what=what), 1)
        p.write_text(t)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stats":
        cmd_stats()
    elif len(sys.argv) > 1 and sys.argv[1] == "stats-eval":   # refresh only the eval-cell counts
        S = json.loads(STATS.read_text())
        S["eval"] = eval_stats()
        S.update(status_stats())
        STATS.write_text(json.dumps(S, indent=1, ensure_ascii=False))
    elif len(sys.argv) > 1 and sys.argv[1] == "build":
        if PAGE.exists():
            v = SITE / "versions" / f"training-data.v-before-{time.strftime('%Y%m%d-%H%M%S')}.html"
            shutil.copy2(PAGE, v)
        PAGE.write_text(page(build()))
        pointers()
        print("wrote", PAGE)
    else:
        print(__doc__)
