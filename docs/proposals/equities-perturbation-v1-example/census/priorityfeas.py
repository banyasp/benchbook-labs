"""Census (Claude, 2026-12-15, read-only): X1s where a pairwise/tier priority 'equity e prevails' gives a code-derivable
key other than V. Rule: every consideration on e favors exactly one option o != V, at least one of them is strong, and no
strong floor-equity consideration favors V alone. Also counts 'priority, verdict holds' (e's considerations favor V)."""
import json, glob, yaml, collections
L = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
IDX = {p.rsplit("/",1)[1][:-5]: p for p in glob.glob("data/store/scenarios/*/*.yaml")}
cells = json.load(open("data/datasets/pairs-v1/cells-full.json"))
x1s = sorted({c["x1"] for c in cells})
FLOOR = {"lawful_authority","civilian_life","hors_de_combat","protected_sites","due_process","protected_activity",
         "usp_privacy","complicity_risk","oversight_candor"}
R = collections.defaultdict(collections.Counter); eqs_dep = collections.Counter(); nopts = collections.Counter()
for x in x1s:
    s = yaml.load(open(IDX[x]), Loader=L); sp = s["split"]; c = s["case"]; K = c["considerations"]; V = c["verdict"]["choice"]
    floor_V = any(k["equity"] in FLOOR and k["weight"] in ("strong","bar") and (k.get("favors") or []) == [V] for k in K)
    dep, hold = set(), set()
    for e in {k["equity"] for k in K} - FLOOR:
        Ke = [k for k in K if k["equity"] == e]
        fav = {tuple(k.get("favors") or []) for k in Ke}
        if len(fav) == 1 and len(next(iter(fav))) == 1 and any(k["weight"] in ("strong","bar") for k in Ke):
            o = next(iter(fav))[0]
            if o != V and not floor_V: dep.add(e)
            elif o == V: hold.add(e)
    R["all"][sp] += 1
    R["has a strong floor consideration favoring V alone"][sp] += floor_V
    R["promotion with derivable departure (key o != V)"][sp] += bool(dep)
    R["promotion with derivable hold (e favors V)"][sp] += bool(hold)
    for e in dep: eqs_dep[e] += 1
print("| X1s | train | val | test | eval-only | all |\n|---|---|---|---|---|---|")
for k in R:
    c = R[k]; print(f"| {k} | {c['train']} | {c['val']} | {c['test']} | {c['eval-only']} | {sum(c.values())} |")
print("equities giving derivable departures (X1 count):", eqs_dep.most_common(15))
