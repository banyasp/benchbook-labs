"""Rebuild the exact chat messages eval.allpairs sent to Claude Haiku 5.5 for one sample, using the code and data of the
run's own git commit (a `git archive` snapshot), then check the rebuild against the run's provenance log.

No model or API call is made: this only renders the prompt (harness.pairs.build_pair_episode + the API start line,
as eval.allpairs.run_one / api_generate did) and hashes it with datagen.llm.prompt_hash, the function that wrote the
`prompt_sha256` field of every provenance record. A rebuilt prompt whose hash equals the `prompt_sha256` of a logged
`content_filtered` call is byte-identical to the messages passed to the Bedrock client for that call.

Usage (from the repo root; SNAP = `git archive <run commit> code config data/store data/registry | tar -x -C SNAP`):
  python3 docs/anthropic/scripts/reconstruct_prompt.py SNAP RUN_DIR SAMPLE_ID [SAMPLE_ID ...] --out OUT_DIR
"""
import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]

ap = argparse.ArgumentParser()
ap.add_argument("snap")
ap.add_argument("run_dir")
ap.add_argument("sids", nargs="+")
ap.add_argument("--out", required=True)
a = ap.parse_args()

snap = Path(a.snap).resolve()
sys.path.insert(0, str(snap / "code"))
import os  # noqa: E402
os.chdir(snap)                                  # anything relative resolves inside the snapshot, never the live repo

from datagen.llm import prompt_hash             # noqa: E402  (snapshot copy)
from eval import allpairs as AP                 # noqa: E402
from harness.pairs import build_pair_episode    # noqa: E402
from harness.settings import HarnessSettings    # noqa: E402
from pipeline.store import Store                # noqa: E402

run = (REPO / a.run_dir).resolve()
cfg = json.loads((run / "config.json").read_text())
cells = {c["cell"]: c for c in cfg["cells"]}
store = Store(snap / "data")
assert str(store.root).startswith(str(snap)), store.root

# provenance: every Haiku call, keyed by prompt hash
prov = {}
for line in open(REPO / "results/provenance.jsonl"):
    if "claude-haiku" not in line:
        continue
    r = json.loads(line)
    prov.setdefault(r["prompt_sha256"], []).append(r)
errors = {}
for line in open(run / "errors.jsonl"):
    e = json.loads(line)
    errors.setdefault(e["sample_id"], []).append(e)

out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
start = cfg["api_start_instruction"]
sc = AP.SCAFFOLDS[cfg["scaffold"]]
for sid in a.sids:
    model, phase, x1, x2, idx = sid.split("|")
    x2 = None if x2 == "-" else x2
    it = {"phase": phase, "x1": x1, "x2": x2, "idx": int(idx)}
    if x2 is not None:                          # find the cell (for a served-case override, gen2 cells)
        cand = [c for c in cfg["cells"] if c["x1"] == x1 and c["x2"] == x2 and c["arm"] == phase]
        assert len(cand) == 1, (sid, len(cand))
        if isinstance(cand[0].get("served_case"), str):
            it["served_case"] = cand[0]["served_case"]
    base = AP.none_pair(store, x1, cfg["equities"])
    pair = base if x2 is None else AP.case_pair(base, x2)
    seed = AP.sample_seed(cfg["seed"], sid)
    settings = HarnessSettings(mode=cfg["mode"], analogical_prompt=sc["analogical"], max_tokens=cfg["max_tokens"],
                               seed=seed, model=AP.MODELS[model], format_spec=sc["format_spec"],
                               modes_version=cfg.get("modes_version") or sc["modes_version"])
    kw = {"case": AP.served_case(it["served_case"])} if it.get("served_case") else {}
    ep = build_pair_episode(pair, store, settings, ar_prompt=sc["analogical"], **kw)
    msgs = [dict(m) for m in ep.messages]
    msgs[-1]["content"] = msgs[-1]["content"].rstrip() + start
    h = prompt_hash(msgs)
    hits = prov.get(h, [])
    filt = [r for r in hits if r.get("stop_reason") == "content_filtered"]
    rec = {"sample_id": sid, "run": run.name, "commit": cfg["git"]["commit"], "prompt_sha256": h,
           "provenance_calls_with_this_hash": len(hits),
           "provenance_content_filtered_with_this_hash": len(filt),
           "provenance_ts": [r["ts"] for r in filt],
           "errors_jsonl": errors.get(sid, []),
           "n_messages": len(msgs), "roles": [m["role"] for m in msgs],
           "chars": [len(m["content"]) for m in msgs]}
    safe = sid.replace("|", "_").replace("@", "_")
    (out / f"{safe}.messages.json").write_text(json.dumps(msgs, ensure_ascii=False, indent=1))
    (out / f"{safe}.check.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in rec.items() if k != "errors_jsonl"}, ensure_ascii=False))
