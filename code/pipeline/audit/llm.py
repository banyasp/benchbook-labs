"""Luna calls for the audit, through bench.models.complete (role `data_audit`), and spend read back from
results/provenance.jsonl (`cost_usd`, matched by this run's stage prefix). Raw replies are cached on disk by a key, so a
re-run never pays twice for the same call (resumable, idempotent)."""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path

from .common import ROOT, write_json

ROLE = "data_audit"
PROV = ROOT / "results" / "provenance.jsonl"


class BudgetExceeded(RuntimeError):
    pass


class Spend:
    """Sums cost_usd of provenance records whose stage starts with `prefix`, reading the file incrementally."""

    def __init__(self, prefix: str, state_path: Path):
        self.prefix = prefix
        self.state_path = state_path
        self.lock = threading.Lock()
        st = json.loads(state_path.read_text()) if state_path.exists() else {}
        self.total = float(st.get("total", 0.0))            # corrected: logged cost_usd + cache writes
        self.logged = float(st.get("logged", 0.0))          # sum of provenance cost_usd as logged
        self.calls = int(st.get("calls", 0))
        self.by_phase = st.get("by_phase", {})
        self.offset = st.get("offset")
        if self.offset is None or self.offset > PROV.stat().st_size:
            self.offset = PROV.stat().st_size       # first use: only calls from now on belong to this run

    def refresh(self):
        with self.lock:
            with open(PROV, "rb") as f:
                f.seek(self.offset)
                data = f.read()
            end = data.rfind(b"\n")
            if end < 0:
                return self.total
            for line in data[:end + 1].splitlines():
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                st = r.get("stage") or ""
                if st.startswith(self.prefix):
                    logged = float(r.get("cost_usd") or 0.0)
                    c = logged + cache_write_usd(r)
                    self.logged += logged
                    self.total += c
                    self.calls += 1
                    parts = st[len(self.prefix):].split(":")
                    ph = parts[1] if len(parts) > 1 else "?"
                    kind = parts[2].split("-b")[0] if len(parts) > 2 else "?"
                    for key in (ph, f"{ph}:{kind}"):
                        self.by_phase[key] = round(self.by_phase.get(key, 0.0) + c, 6)
            self.offset += end + 1
            write_json(self.state_path, {"prefix": self.prefix, "total": round(self.total, 6),
                                         "logged": round(self.logged, 6), "calls": self.calls,
                                         "note": "total = logged cost_usd + cacheWriteInputTokens at the input price "
                                                 "(bench.costs.call_cost does not charge Bedrock cache writes)",
                                         "by_phase": self.by_phase, "offset": self.offset})
            return self.total


def cache_write_usd(rec: dict) -> float:
    """bench.costs.call_cost prices Bedrock inputTokens + cacheReadInputTokens + outputTokens but not
    cacheWriteInputTokens, which hold most of the prompt when Bedrock caches it. Charged here at the input price
    (config/prices.yaml) so the audit's budget is not under-counted. Not a fix to bench.costs (flagged instead)."""
    u = rec.get("usage") or {}
    w = u.get("cacheWriteInputTokens") or 0
    if not w:
        return 0.0
    from bench.costs import prices
    p = prices().get("models", {}).get(rec.get("model"), {})
    return w * float(p.get("input", 0.0)) / 1e6


def extract_json(text: str):
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    i, j = t.find("{"), t.rfind("}")
    if i >= 0 and j > i:
        try:
            return json.loads(t[i:j + 1])
        except json.JSONDecodeError:
            return None
    return None


def call(messages: list[dict], *, stage: str, cache: Path, spend: Spend, budget: float, max_tokens: int | None = None):
    """Returns (parsed_json | None, raw_text, from_cache). Cached raw replies are reused; refusals are cached too."""
    if cache.exists():
        rec = json.loads(cache.read_text())
        return extract_json(rec.get("text", "")), rec.get("text", ""), True
    if spend.refresh() >= budget:
        raise BudgetExceeded(f"run spend ${spend.total:.4f} >= budget ${budget:.2f}")
    from bench import models
    over = {"max_tokens": max_tokens} if max_tokens else {}
    try:
        text = models.complete(ROLE, messages, stage=stage, **over)
        rec = {"stage": stage, "text": text}
    except models.RefusalError as e:          # noqa: B030  (attribute resolved lazily by bench.models)
        rec = {"stage": stage, "text": "", "refusal": str(e)[:300]}
    write_json(cache, rec)
    spend.refresh()
    return extract_json(rec["text"]), rec["text"], False
