"""Self-improving LLM data audit (2026-12-07, Claude; Peter: "spin up Luna to look through all the data for different
types of bugs. Have it observe over time, and as it notices things have it add that to the prompt for itself").

    PYTHONPATH=code .venv/bin/python -m pipeline.audit run --run pilot1 --kind sft_rows --batches 5 --budget-usd 2
    PYTHONPATH=code .venv/bin/python -m pipeline.audit run --run pilot1 --kind served_cases --batches 3
    PYTHONPATH=code .venv/bin/python -m pipeline.audit run --run pilot1 --kind sft_rows --pass2 --batches 2
    PYTHONPATH=code .venv/bin/python -m pipeline.audit codecheck --run pilot1
    PYTHONPATH=code .venv/bin/python -m pipeline.audit report --run pilot1

Modules: items (adapters: sft_rows, served_cases; train/val only), checklist (the living, versioned checklist),
llm (Luna calls through bench.models + spend from provenance), loop (auditor + curator + saturation / sweep / pass 2),
codecheck (deterministic checks over ALL train/val items), report. Design: docs/DATA-AUDIT-DESIGN.md.
Outputs: results/audit/<run-id>/. Findings only: nothing here writes to data/ or to any other results/ folder.
"""
