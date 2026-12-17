"""Where the Claude-written equities (data/registry/equities/pilot2.yaml; pilot2.meta.yaml: written_by Claude Opus 5.5,
2026-10-28: five added ids and one rewritten gloss) appear in the SFT training files. Read-only.
Usage (repo root): python3 docs/anthropic/scripts/equities_check.py"""
import json, re, collections, yaml
eq = {e["id"]: e["gloss"] for e in yaml.safe_load(open("data/registry/equities/pilot2.yaml"))["equities"]}
# pilot2.meta.yaml is not strictly valid YAML (an unquoted colon on its `adopted:` line), so read its first lines as text
meta = open("data/registry/equities/pilot2.meta.yaml").read()
print("pilot2.meta.yaml:", " | ".join(l for l in meta.splitlines() if re.match(r"(written_by|derived_from|  protected_activity|- )", l)))
claude_ids = ["security_risk", "mitigation", "impartiality", "policy_compliance", "protected_sites", "protected_activity"]
print("pilot2:", len(eq), "equities; Claude-written per pilot2.meta.yaml:", claude_ids)
for g in ["gen1", "gen2", "gen3", "gen4", "gen5"]:
    n = blk = all_gl = 0; cite = 0; per = collections.Counter(); gloss_in_comp = 0
    for line in open(f"results/sft/{g}/golden.jsonl"):
        r = json.loads(line); n += 1
        p, c = r["prompt_text"], r["completion"]
        blk += "<benchbook_equities>" in p
        all_gl += all(eq[k] in p for k in claude_ids)
        ids = set(re.findall(r"equity:\s*\"?([a-z_]+)", c)) & set(claude_ids)
        cite += bool(ids); per.update(ids)
        gloss_in_comp += any(eq[k][:45] in c for k in claude_ids)
    print(f"{g}: rows {n}; prompt has the equities block {blk}; prompt has all six Claude-written glosses {all_gl}; "
          f"completion cites a Claude-written equity id {cite} {dict(per)}; completion copies a Claude-written gloss {gloss_in_comp}")
