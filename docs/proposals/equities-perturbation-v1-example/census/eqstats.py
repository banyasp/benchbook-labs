import json, glob, yaml, collections, statistics as st
L = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
IDX = {p.rsplit("/",1)[1][:-5]: p for p in glob.glob("data/store/scenarios/*/*.yaml")}
cells = json.load(open("data/datasets/pairs-v1/cells-full.json"))
x1s = sorted({c["x1"] for c in cells})
reg = {e["id"] for e in yaml.safe_load(open("data/registry/equities/pilot2.yaml"))["equities"]}
split = {}
ncons=[]; ndist=[]; ndec=[]; ndeceq=[]; eqfreq=collections.Counter(); deqfreq=collections.Counter(); off=collections.Counter()
single_dec_eq=0; dec_all_one_option=0; nopt=[]; splits=collections.Counter(); weights=collections.Counter()
opp_same_eq=0  # cases where one equity has considerations favoring different options
missing=0
for x in x1s:
    if x not in IDX: missing+=1; continue
    s = yaml.load(open(IDX[x]), Loader=L)
    sp = s.get("split") or s.get("meta",{}).get("split")
    splits[sp]+=1
    c = s["case"]; K = c["considerations"]; dec=set(c["verdict"].get("decisive") or [])
    ncons.append(len(K)); eqs=[k["equity"] for k in K]; ndist.append(len(set(eqs)))
    for e in eqs:
        eqfreq[e]+=1
        if e not in reg: off[e]+=1
    for k in K: weights[k.get("weight")]+=1
    de={k["equity"] for k in K if k["id"] in dec}; ndec.append(len(dec)); ndeceq.append(len(de))
    for e in de: deqfreq[e]+=1
    if len(de)==1: single_dec_eq+=1
    byeq=collections.defaultdict(set)
    for k in K: byeq[k["equity"]].add(tuple(sorted(k.get("favors") or [])))
    if any(len(v)>1 for v in byeq.values()): opp_same_eq+=1
    opts = s.get("options") or c.get("options") or []
    nopt.append(len(opts))
print("X1 anchors", len(x1s), "missing", missing, "splits", dict(splits))
def d(a): return f"mean {st.mean(a):.2f} median {st.median(a)} min {min(a)} max {max(a)}"
print("considerations/case", d(ncons)); print("distinct equities/case", d(ndist)); print("decisive cons", d(ndec)); print("distinct decisive equities", d(ndeceq))
print("single decisive equity cases", single_dec_eq); print("cases where one equity has considerations with different favors", opp_same_eq)
print("options", collections.Counter(nopt))
print("weights", weights)
print("equities used", len(eqfreq), "off-registry", dict(off))
print("top equities", eqfreq.most_common(12)); print("least", eqfreq.most_common()[-8:])
print("top decisive eq", deqfreq.most_common(10))
print("registry equities never used", sorted(reg-set(eqfreq)))
