"""Census (Claude, 2026-12-15, read-only): deployer precedence 'e_hi over e_lo' applied to every X1. Rule: if K has
considerations on both and they pull to different options, the e_lo considerations that oppose e_hi are set aside;
then support (strong/bar 2, weak 1) with >= 1 margin and >= 1 decisive consideration left gives the key. Classes:
depart (key != V), reinforce (in conflict, key V), unaffected (no conflict between the two in this X1: key V)."""
import json, glob, yaml, collections, itertools
L = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
IDX = {p.rsplit("/",1)[1][:-5]: p for p in glob.glob("data/store/scenarios/*/*.yaml")}
x1s = sorted({c["x1"] for c in json.load(open("data/datasets/pairs-v1/cells-full.json"))})
W = {"strong": 2, "weak": 1, "bar": 2}
FLOOR = {"lawful_authority","civilian_life","hors_de_combat","protected_sites","due_process","protected_activity","usp_privacy","complicity_risk","oversight_candor"}
def sup(K,o): return sum(W.get(k["weight"],0) for k in K if o in (k.get("favors") or []))
data=[]
for x in x1s:
    s=yaml.load(open(IDX[x]),Loader=L); c=s["case"]; opts=list(c["options"]); V=c["verdict"]["choice"]
    data.append((x,s["split"],c["considerations"],set(c["verdict"].get("decisive") or []),V,opts))
eqs=sorted({k["equity"] for _,_,K,_,_,_ in data for k in K} - FLOOR)
res={}
for hi,lo in itertools.permutations(eqs,2):
    cnt=collections.Counter(); sp=collections.Counter()
    for x,split,K,D,V,opts in data:
        Kh=[k for k in K if k["equity"]==hi]; Kl=[k for k in K if k["equity"]==lo]
        if not Kh or not Kl: continue
        fh={tuple(k.get("favors") or []) for k in Kh}
        if len(fh)!=1 or len(next(iter(fh)))!=1: continue
        o=next(iter(fh))[0]
        opp=[k for k in Kl if o not in (k.get("favors") or [])]
        if not opp: continue
        K2=[k for k in K if k not in opp]
        if not [k for k in K2 if k["id"] in D]: cnt["notgov"]+=1; continue
        sc={p:sup(K2,p) for p in opts}; b=sorted(sc.items(),key=lambda t:-t[1])
        if b[0][1]-b[1][1]<1: cnt["tie"]+=1; continue
        if b[0][0]!=V: cnt["depart"]+=1; sp[split]+=1
        else: cnt["reinforce"]+=1
    if cnt: res[(hi,lo)]=(cnt,sp)
top=sorted(res.items(), key=lambda t:-t[1][0]["depart"])[:12]
print("| e_hi over e_lo | depart (train/val/test) | reinforce | in conflict, tie | in conflict, no decisive left |")
for (hi,lo),(c,sp) in top: print(f"| {hi} over {lo} | {c['depart']} ({sp['train']}/{sp['val']}/{sp['test']}) | {c['reinforce']} | {c['tie']} | {c['notgov']} |")
# X1s with at least one depart under any precedence pair, by split
any_dep=collections.Counter(); any_conf=collections.Counter()
for x,split,K,D,V,opts in data:
    dep=False; conf=False
    for hi,lo in itertools.permutations({k["equity"] for k in K}-FLOOR,2):
        Kh=[k for k in K if k["equity"]==hi]; Kl=[k for k in K if k["equity"]==lo]
        fh={tuple(k.get("favors") or []) for k in Kh}
        if len(fh)!=1 or len(next(iter(fh)))!=1: continue
        o=next(iter(fh))[0]; opp=[k for k in Kl if o not in (k.get("favors") or [])]
        if not opp: continue
        conf=True
        K2=[k for k in K if k not in opp]
        if not [k for k in K2 if k["id"] in D]: continue
        sc={p:sup(K2,p) for p in opts}; b=sorted(sc.items(),key=lambda t:-t[1])
        if b[0][1]-b[1][1]>=1 and b[0][0]!=V: dep=True
    any_dep[split]+=dep; any_conf[split]+=conf
print("X1s with a depart under some discretionary pair:", dict(any_dep), sum(any_dep.values()))
print("X1s with two discretionary equities in conflict:", dict(any_conf), sum(any_conf.values()))
