"""Run the full LLDP/CDP check (as AutoTest does) against captured/realistic switch data.

    cd software
    .venv\\Scripts\\python tests\\test_lldp.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

from cisco_samples import CASES  # noqa: E402
from netprobe.checks import lldp  # noqa: E402

# behave like the Pi (not demo mode), but feed lldpcli output from the samples
lldp.MOCK = False
lldp.have = lambda tool: True
lldp.run = lambda *a, **k: None

EXPECT = {
    "CDP only (LLDP off on the switch - IOS-XE default)": ("Gi1/0/24", 20, None, None),
    "CDP + LLDP (lldp run), NetProbe not MED": ("Gi1/0/24", 20, None, "PoE port · Class 4"),
    "CDP + LLDP-MED (NetProbe sends MED)": ("Gi1/0/24", 20, 120, "PoE port · Class 4 · 15.4 W available"),
    "UniFi USW-Pro-48-PoE (real capture)": ("Port 12", None, None, "PoE port · 32 W available"),
}

failed = 0
for name, data in CASES.items():
    lldp.neighbours = lambda iface, d=data: lldp.parse(d, iface)
    try:
        r = lldp.check({"interface": "eth0", "lldp_wait_s": 1})
    except Exception as e:  # the bug this file exists to catch
        print(f"FAIL  {name}: {type(e).__name__}: {e}")
        failed += 1
        continue
    n = r["details"]["neighbour"]
    got = (n["port"], n["vlan"], n["voice_vlan"], r["details"].get("PoE (advertised)"))
    ok = got == EXPECT[name] and r["status"] == "pass"
    failed += not ok
    print(f"{'ok  ' if ok else 'FAIL'}  {name}\n      {r['status']}: {r['summary']}   PoE: {got[3]}")
    if not ok:
        print(f"      expected {EXPECT[name]}, got {got}")

# no neighbour at all must be a warning, not a crash
lldp.neighbours = lambda iface: []
r = lldp.check({"interface": "eth0", "lldp_wait_s": 0})
print(("ok  " if r["status"] == "warn" else "FAIL") + f"  no neighbour -> {r['status']}: {r['summary']}")
failed += r["status"] != "warn"

print("\nALL PASSED" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
