"""Run eval.allpairs with OpenRouter usage (tokens and cost) logged per call (M64, Claude 2026-12-15).

eval.allpairs' API path keeps no usage; this wrapper wraps code/datagen/llm.py's OpenRouter backend so each call's
`usage` (prompt / completion / reasoning tokens and OpenRouter's `cost` in USD) is appended to <run>/usage.jsonl.
Nothing else changes. The API key is read from the environment by llm.py and never printed.

    PYTHONPATH=code .venv/bin/python scripts/usage_logging_run.py run --run ... --cells ... --model gemini4h ...
"""
import json
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code" / "datagen"))
import llm  # noqa: E402

args = sys.argv[1:]
run_dir = Path(args[args.index("--run") + 1])
run_dir.mkdir(parents=True, exist_ok=True)
LOG = run_dir / "usage.jsonl"
LOCK = threading.Lock()
_orig = llm._openrouter


def _logged(bare, messages, temperature, max_tokens, ctx):
    text, usage = _orig(bare, messages, temperature, max_tokens, ctx)
    with LOCK, open(LOG, "a") as f:
        f.write(json.dumps({"model": bare, "usage": usage, "stop_reason": ctx.get("stop_reason")}) + "\n")
    return text, usage


llm._openrouter = _logged
llm.BACKENDS["openrouter"] = _logged

from eval.allpairs import main  # noqa: E402

sys.exit(main(args))
