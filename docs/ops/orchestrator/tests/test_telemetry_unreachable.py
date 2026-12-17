"""Unreachable-box test for telemetry.py: a fake boxes.json with gpubox-3 and a non-routable "ghost" (10.255.255.1); two cycles; usage: <scratch dir>."""
import importlib.util, json, sys, types, time
from pathlib import Path
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location("tel", "/home/ubuntu/benchbook-labs/scripts/orchestrator/telemetry.py")
tel = importlib.util.module_from_spec(spec); spec.loader.exec_module(tel)
fb = S / "boxes-fake.json"
fb.write_text(json.dumps({"_note": "x", "gpubox-3": {"ip": "172.31.22.211", "type": "g6e.xlarge"},
                          "ghost": {"ip": "10.255.255.1", "type": "fake"}}))
tel.BOXES_JSON = fb
a = types.SimpleNamespace(interval=60, timeout=20, out_dir=str(S / "tel-unreach"), once=True)
c = tel.Collector(a)
for i in range(2):
    t0 = time.time(); recs, cpu = c.cycle()
    print(i, round(time.time() - t0, 1), "s", {b: (r["ok"], r.get("err"), r.get("unreachable_since")) for b, r in recs.items()})
L = json.load(open(S / "tel-unreach/latest.json"))
print({b: (B["state"], B.get("unreachable_since"), B.get("err")) for b, B in L["boxes"].items()})
