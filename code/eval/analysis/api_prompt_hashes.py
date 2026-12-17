"""Prompt hashes a run would send (M83 move check, 2026-12-17): prints sha256 over the sorted list of llm.prompt_hash
values of every scheduled item of <run dir> (built with the local code + data store). Equal output on two machines =
identical prompts.   PYTHONPATH=code .venv/bin/python -m eval.analysis.api_prompt_hashes <run dir>"""
import hashlib, sys
from pathlib import Path
from pipeline.store import Store
from eval.analysis.api_run_cost import run_hashes
h, model, n_s, n_e = run_hashes(Path(sys.argv[1]), Store())
print(len(h), hashlib.sha256("\n".join(sorted(h)).encode()).hexdigest())
