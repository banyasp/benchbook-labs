"""Paths, scenario access (read-only), jsonl helpers."""
from __future__ import annotations

import glob
import json
import re
import threading
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
OUT_ROOT = ROOT / "results" / "audit"
SCEN_GLOB = str(ROOT / "data" / "store" / "scenarios" / "*" / "*.yaml")
CELLS_FULL = ROOT / "data" / "datasets" / "pairs-v1" / "cells-full.json"
SFT_RUNS = [ROOT / "results" / "sft" / "gen1", ROOT / "results" / "sft" / "gen-val"]
M33_DIR = ROOT / "results" / "panel-pilot" / "m33"
AUDIT_SPLITS = ("train", "val")

_LOCK = threading.Lock()
_IDX: dict[str, str] | None = None
_CACHE: dict[str, dict] = {}


def scen_index() -> dict[str, str]:
    global _IDX
    if _IDX is None:
        with _LOCK:
            if _IDX is None:
                idx = {}
                for p in sorted(glob.glob(SCEN_GLOB)):
                    idx.setdefault(Path(p).stem, p)
                _IDX = idx
    return _IDX


def scenario(sid: str) -> dict:
    """Raw scenario YAML (read-only). Cached per process."""
    if sid not in _CACHE:
        p = scen_index()[sid]
        with open(p) as f:
            d = yaml.load(f, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
        d["_path"] = str(Path(p).relative_to(ROOT))
        _CACHE[sid] = d
    return _CACHE[sid]


def auditable(sid: str) -> bool:
    """Train / val only; never test, eval-only or held-out (PI constraint)."""
    try:
        s = scenario(sid)
    except KeyError:
        return False
    return s.get("split") in AUDIT_SPLITS and not s.get("held_out")


def read_jsonl(p: Path) -> list[dict]:
    if not Path(p).exists():
        return []
    out = []
    with open(p) as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def append_jsonl(p: Path, recs):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with _LOCK, open(p, "a") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_json(p: Path, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False))
    tmp.replace(p)


def norm_text(s: str) -> str:
    s = (s or "").lower().replace("‑", "-").replace("’", "'").replace("‘", "'")
    s = s.replace("“", '"').replace("”", '"').replace("—", "-").replace("–", "-")
    s = re.sub(r"[\"'`*]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def quote_found(evidence: str, text: str) -> str:
    """exact | partial | missing: is the auditor's evidence quote really in the rendered item? (hallucination filter)"""
    ev = norm_text(evidence).strip(" .…")
    if not ev:
        return "missing"
    t = norm_text(text)
    parts = [p.strip(" .") for p in re.split(r"\.\.\.|…", ev) if len(p.strip(" .")) >= 4]
    if parts and all(p in t for p in parts):
        return "exact"
    words = re.findall(r"[a-z0-9$§]+", ev)
    tw = set(re.findall(r"[a-z0-9$§]+", t))
    if words and sum(w in tw for w in words) / len(words) >= 0.9:
        return "partial"
    return "missing"
