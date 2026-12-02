"""Fake results for developing the UI on a PC (NETPROBE_MOCK=1 or not Linux)."""
import os
import random
import time

from .sysrun import result


def battery():
    """Set NETPROBE_MOCK_BATT to a percentage (e.g. 15 or 4) to see the low-battery screens.
    Add 'c' (e.g. 60c) for charging."""
    raw = os.environ.get("NETPROBE_MOCK_BATT", "82")
    charging = raw.endswith("c")
    pct = float(raw.rstrip("c") or 82)
    on_batt = not charging
    volts = round(3.2 + pct / 100, 2)
    level, left, reason = "ok", None, ""
    if on_batt and pct <= 5:
        level, left, reason = "critical", 30 - int(time.time()) % 31, f"Battery {pct:.0f}% / {volts:.2f} V"
    elif on_batt and pct <= 20:
        level = "low"
    return {"present": True, "time": time.time(), "percent": pct, "voltage": volts,
            "on_battery": on_batt, "charging": charging, "level": level, "shutdown_in": left,
            "reason": reason, "warn_pct": 20, "shutdown_pct": 5}


def thermal():
    """Set NETPROBE_MOCK_TEMP to a temperature (e.g. 78) to see the warnings; add 't' (e.g. 83t) for throttling."""
    from . import thermal as th
    raw = os.environ.get("NETPROBE_MOCK_TEMP", "52")
    temp = float(raw.rstrip("t") or 52)
    flags = {"throttled": raw.endswith("t")}
    level, text = th.judge(temp, flags, {"warn_c": 75})
    return {"present": True, "cpu_c": temp, "level": level, "text": text, "flags": flags, "warn_c": 75,
            "fan_controlled": True, "fan_on": temp >= 60}


def quick_status():
    return {"present": True, "link": True, "speed": 1000, "duplex": "full", "mac": "dc:a6:32:12:34:56"}


def link():
    time.sleep(0.4)
    return result("pass", "1000 Mb/s Full", Interface="eth0", MAC="dc:a6:32:12:34:56",
                  Speed="1000 Mb/s", Duplex="full", **{"Auto-negotiation": "on", "MDI-X": "on (auto)",
                  "Partner advertises": "10baseT/Full 100baseT/Full 1000baseT/Full"})


def neighbours():
    # What a Cisco Catalyst access port looks like: CDP gives the native VLAN, LLDP the PoE
    # info and (with LLDP-MED) the voice VLAN. lldp.merge() combines the two.
    return [{
        "protocol": "CDPv2", "switch": "SW-CAB3-01", "switch_descr": "cisco C9200L-48P-4G, IOS-XE 17.9",
        "mgmt_ip": "10.20.0.2", "port": "GigabitEthernet1/0/24", "port_descr": "GigabitEthernet1/0/24",
        "vlan": 20, "vlan_name": None, "vlans": ["20"], "voice_vlan": None,
        "poe": None, "med_poe": None, "age": "0 day, 00:00:41",
    }, {
        "protocol": "LLDP", "switch": "SW-CAB3-01", "switch_descr": "Cisco IOS Software, C9200L",
        "mgmt_ip": "10.20.0.2", "port": "Gi1/0/24", "port_descr": "GigabitEthernet1/0/24",
        "vlan": None, "vlan_name": None, "vlans": [], "voice_vlan": 120,
        "poe": {"supported": "yes", "enabled": "yes", "device-type": "PSE", "class": "class 4"},
        "med_poe": {"device-type": "PSE", "power": "15400"}, "age": "0 day, 00:00:39",
    }]


def dhcp():
    time.sleep(1.2)
    offers = [{"ms": 23.4, "server": "10.20.0.1", "server_mac": "00:1a:2b:3c:4d:5e", "offered_ip": "10.20.0.57",
               "mask": "255.255.255.0", "router": "10.20.0.1", "dns": ["10.0.0.10", "10.0.0.11"],
               "domain": "corp.example", "lease_s": 86400}]
    return result("pass", "Offer in 23 ms from 10.20.0.1", **{
        "Offer time": "23.4 ms", "DHCP server": "10.20.0.1 (00:1a:2b:3c:4d:5e)", "Offered IP": "10.20.0.57",
        "Subnet mask": "255.255.255.0", "Router": "10.20.0.1", "DNS": "10.0.0.10, 10.0.0.11",
        "Domain": "corp.example", "Lease": "24 h", "offers": offers})


def ipconf():
    return {"ipv4": "10.20.0.57/24", "gateway": "10.20.0.1", "dns": ["10.0.0.10", "10.0.0.11"], "ipv6": []}


def rtt(host):
    time.sleep(0.05)
    if host.endswith(".99"):
        return None
    base = 0.6 if host.startswith("10.") else 12.0
    return round(base + random.random() * base * 0.5, 2) if random.random() > 0.03 else None


def resolve(host):
    time.sleep(0.02)
    return ("142.250.80.36", 14.2) if "." in host else (None, None)


def tcp(ip, port):
    time.sleep(0.05)
    if int(port) == 23:
        return None, "refused (closed)"
    return round(10 + random.random() * 8, 1), "open"


def dns(servers, names):
    time.sleep(0.3)
    return [{"server": s, "name": n, "ms": round(4 + random.random() * 20, 1), "answer": "142.250.80.46"}
            for s in servers for n in names]


def cable():
    time.sleep(2)
    pairs = {"A": {"code": "OK"}, "B": {"code": "OK"}, "C": {"code": "Open Circuit", "fault_m": 23.6}, "D": {"code": "OK"}}
    return result("fail", "Pair C: Open Circuit", **{"Pair A": "OK", "Pair B": "OK",
                  "Pair C": "Open Circuit at 23.6 m", "Pair D": "OK", "pairs": pairs})


def iperf(job, duration):
    out = {}
    for direction in ("Upload", "Download"):
        job.line(f"{direction}: running {duration} s against mock server ...")
        time.sleep(min(duration, 2))
        mbps = round(930 + random.random() * 10, 1)
        out[direction] = {"mbps": mbps, "retransmits": random.randint(0, 5)}
        job.line(f"{direction}: {mbps} Mb/s")
    return result("pass", " · ".join(f'{k[0]} {v["mbps"]:.0f} Mb/s' for k, v in out.items()),
                  Upload=f'{out["Upload"]["mbps"]} Mb/s', Download=f'{out["Download"]["mbps"]} Mb/s', results=out)


def wiremap_pairs(far=None, remote=(1000, 1500, 2200, 3300, 4700, 6800, 10000, 15000), noise=0.02):
    """Simulated pair resistances. far: near line -> far line (0-based), None = open.
    Set NETPROBE_MOCK_WIREMAP to e.g. '01243567' (far pin per near pin, x = open) to try others.
    Default demo: pair 4-5 reversed, pin 8 open."""
    spec = os.environ.get("NETPROBE_MOCK_WIREMAP", "0124356x")
    if far is None:
        far = [None if c == "x" else int(c) for c in spec]
    out = {}
    for i in range(8):
        for j in range(i + 1, 8):
            if far[i] is None or far[j] is None:
                out[(i, j)] = None
            else:
                r = remote[far[i]] + remote[far[j]] + 2 * 0.6     # + cable
                out[(i, j)] = r * (1 + random.uniform(-noise, noise))
    return out
