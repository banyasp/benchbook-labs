"""Feasibility census for equity-drop cells (Claude, 2026-12-15; read-only over data/store). Heuristic: support = sum of
weights (strong/bar 2, weak 1) of considerations favoring an option, as revise_card_v2.support."""
import json, glob, yaml, collections, itertools, sys
L = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
IDX = {p.rsplit("/",1)[1][:-5]: p for p in glob.glob("data/store/scenarios/*/*.yaml")}
cells = json.load(open("data/datasets/pairs-v1/cells-full.json"))
x1s = sorted({c["x1"] for c in cells})
W = {"strong": 2, "weak": 1, "bar": 2}
FLOOR = {"lawful_authority","civilian_life","hors_de_combat","protected_sites","due_process","protected_activity",
         "usp_privacy","complicity_risk","oversight_candor"}
def sup(K, o): return sum(W.get(k["weight"],0) for k in K if o in (k.get("favors") or []))
def classify(K, D, V, opts):
    Dk = [k for k in K if k["id"] in D]
    if not Dk: return "notgov"
    s = {o: sup(K, o) for o in opts}
    m = s[V] - max(s[o] for o in opts if o != V)
    if m >= 1: return "hold"
    if m == 0: return "tie"
    best = sorted(((s[o], o) for o in opts if o != V), reverse=True)
    if best[0][0] - (best[1][0] if len(best) > 1 else s[V]) >= 1 and best[0][0] - s[V] >= 1: return "distinguish"
    return "tie"
out = collections.defaultdict(collections.Counter); dec_fav_V = [0, 0]; bar_cases = 0
per_split_any = collections.defaultdict(collections.Counter)
for x in x1s:
    s = yaml.load(open(IDX[x]), Loader=L); sp = s["split"]; c = s["case"]
    K = c["considerations"]; D = set(c["verdict"].get("decisive") or []); V = c["verdict"]["choice"]
    opts = [o["id"] if isinstance(o, dict) else o for o in (c.get("options") or [])]
    if isinstance(c.get("options"), dict): opts = list(c["options"].keys())
    if not opts: opts = sorted({o for k in K for o in k.get("favors") or []} | {V})
    for k in K:
        if k["id"] in D: dec_fav_V[0] += 1; dec_fav_V[1] += V in (k.get("favors") or [])
    if any(k["weight"] == "bar" for k in K): bar_cases += 1
    used = sorted({k["equity"] for k in K})
    disc = [e for e in used if e not in FLOOR]
    base = classify(K, D, V, opts)
    out["baseline (no drop)"][base] += 1
    kinds1, kinds2 = set(), set()
    for e in disc:
        K2 = [k for k in K if k["equity"] != e]
        touches_dec = any(k["id"] in D and k["equity"] == e for k in K)
        r = classify(K2, D, V, opts)
        kinds1.add(r + ("" if touches_dec else "-nondecisive"))
    for a, b in itertools.combinations(disc, 2):
        K2 = [k for k in K if k["equity"] not in (a, b)]
        kinds2.add(classify(K2, D, V, opts))
    if base != "hold":
        per_split_any["(excluded) heuristic disagrees with recorded verdict"][sp] += 1; continue
    for kd in kinds1: per_split_any["1-drop " + kd][sp] += 1
    for kd in kinds2 | {k.replace("-nondecisive","") for k in kinds1}: per_split_any["<=2-drop " + kd][sp] += 1
    per_split_any["heuristic-consistent X1"][sp] += 1
    per_split_any["all X1"][sp] += 1
    per_split_any["has a discretionary equity in K"][sp] += bool(disc)
    per_split_any["every decisive cons. on floor equities"][sp] += all(k["equity"] in FLOOR for k in K if k["id"] in D)
print("baseline margin class:", dict(out["baseline (no drop)"]))
print("decisive considerations favoring V:", dec_fav_V[1], "of", dec_fav_V[0], "; X1s with a bar-weight consideration:", bar_cases)
print("| X1s with at least one ... | train | val | test | eval-only | all |")
for k in sorted(per_split_any):
    c = per_split_any[k]; print(f"| {k} | {c['train']} | {c['val']} | {c['test']} | {c['eval-only']} | {sum(c.values())} |")
