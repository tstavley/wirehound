"""Switch discovery via lldpd (LLDP + CDP/EDP/FDP)."""
import time

from .. import mock
from ..sysrun import MOCK, have, result, run, run_json


def _first(x):
    return x[0] if isinstance(x, list) and x else x


def _val(x):
    """lldpcli wraps many values as {"value": ...}."""
    x = _first(x)
    if isinstance(x, dict):
        return x.get("value")
    return x


def _list(x):
    return x if isinstance(x, list) else ([x] if x else [])


# Cisco long interface names -> the short form used on the CLI and switch labels
_SHORT = [("HundredGigE", "Hu"), ("FortyGigabitEthernet", "Fo"), ("TwentyFiveGigE", "Twe"),
          ("TenGigabitEthernet", "Te"), ("FiveGigabitEthernet", "Fi"), ("TwoGigabitEthernet", "Tw"),
          ("GigabitEthernet", "Gi"), ("FastEthernet", "Fa"), ("Ethernet", "Eth")]


def short_ifname(name):
    if not name:
        return name
    for long, short in _SHORT:
        if name.startswith(long) and name[len(long):len(long) + 1].isdigit():
            return short + name[len(long):]
    return name


def _one(name, n):
    """One lldpcli neighbour entry -> flat dict."""
    chassis = _first(n.get("chassis") or {})
    if "id" in chassis:      # no system name
        sysname, ch = None, chassis
    else:
        sysname, ch = next(iter(chassis.items()), (None, {}))
    port = _first(n.get("port") or {})
    vlans = _list(n.get("vlan"))
    pvid = next((v for v in vlans if v.get("pvid") in (True, "yes")), vlans[0] if vlans else None)
    vname = pvid.get("value") if pvid else None
    if vname and vname.startswith("VLAN #"):   # CDP carries no VLAN names; lldpd fills in a placeholder
        vname = None
    med = n.get("lldp-med") if isinstance(n.get("lldp-med"), dict) else {}
    voice = next((p for p in _list(med.get("policy")) if p.get("apptype") == "Voice" and p.get("defined") != "no"), None)
    voice_vid = _val((voice or {}).get("vlan") or {}) if voice else None
    if isinstance((voice or {}).get("vlan"), dict):
        voice_vid = voice["vlan"].get("vid")
    return {
        "protocol": n.get("via"),
        "switch": sysname,
        "switch_descr": _val(ch.get("descr")),
        "mgmt_ip": _first(ch.get("mgmt-ip")),
        "port": _val(port.get("id")),
        "port_descr": _val(port.get("descr")),
        "vlan": int(pvid["vlan-id"]) if pvid and str(pvid.get("vlan-id", "")).isdigit() else None,
        "vlan_name": vname,
        "vlans": [v.get("vlan-id") for v in vlans],
        "voice_vlan": int(voice_vid) if str(voice_vid or "").isdigit() else None,
        "poe": port.get("power") or None,
        "med_poe": med.get("poe") or None,
        "age": n.get("age"),
    }


def parse(data, iface):
    """lldpcli -f json show neighbors details -> list of neighbour dicts (raw, one per protocol)."""
    if not data:
        return []
    ifs = (data.get("lldp") or {}).get("interface")
    if not ifs:
        return []
    entries = []
    if isinstance(ifs, dict):
        entries = [(k, v) for k, v in ifs.items()]
    else:  # list of {"eth0": {...}}
        for item in ifs:
            entries += list(item.items())
    return [_one(name, n) for name, n in entries if name == iface]


def merge(nbrs):
    """A Cisco port usually shows up twice (CDP and LLDP). Combine them: CDP brings the
    native VLAN, LLDP brings PoE and (with LLDP-MED) the voice VLAN."""
    if not nbrs:
        return None
    pref = sorted(nbrs, key=lambda n: 0 if (n["protocol"] or "").upper().startswith("LLDP") else 1)
    out = {k: None for n in pref for k in n}     # every field present, even if empty everywhere
    for n in pref:                      # LLDP values first, CDP fills the gaps
        for k, v in n.items():
            if out.get(k) in (None, [], "") and v not in (None, [], ""):
                out[k] = v
    out["vlans"] = out.get("vlans") or []       # list field: empty list, never None
    out["protocol"] = " + ".join(n["protocol"] for n in pref if n["protocol"])
    # LLDP's port id is often the short name already; make CDP's long one short too
    out["port"] = short_ifname(out.get("port"))
    return out


def neighbours(iface):
    if MOCK:
        return mock.neighbours()
    return parse(run_json(["lldpcli", "-f", "json", "show", "neighbors", "details", "ports", iface]), iface)


def check(cfg, deadline=None, cancel=None):
    """Wait (until deadline) for a neighbour to show up."""
    iface = cfg["interface"]
    if not MOCK and not have("lldpcli"):
        return result("warn", "lldpd not installed - run the installer")
    if not MOCK:
        run(["lldpcli", "update"], timeout=5)  # send our own LLDP now
    deadline = deadline or time.time() + cfg.get("lldp_wait_s", 35)
    nbrs = []
    while True:
        nbrs = neighbours(iface)
        if nbrs or time.time() >= deadline or (cancel and cancel.is_set()):
            break
        time.sleep(1)

    if not nbrs:
        return result("warn", "No LLDP/CDP heard (unmanaged switch, or disabled on the port)")

    n = merge(nbrs)
    details = {
        "Protocol": n["protocol"], "Switch": n["switch"], "Switch IP": n["mgmt_ip"],
        "Port": n["port"], "Port description": n["port_descr"],
        "VLAN": (f'{n["vlan"]} ({n["vlan_name"]})' if n["vlan_name"] else str(n["vlan"])) if n["vlan"] else None,
        "Voice VLAN": str(n["voice_vlan"]) if n["voice_vlan"] else None,
        "All VLANs": ", ".join(str(v) for v in (n.get("vlans") or []) if v) or None,
        "PoE (advertised)": _poe_text(n["poe"], n["med_poe"]),
        "Model": n["switch_descr"],
    }
    details = {k: v for k, v in details.items() if v}
    summary = f'{n["switch"] or "switch"} {n["port"] or ""}'.strip()
    if n["vlan"]:
        summary += f' · VLAN {n["vlan"]}'
    if n["voice_vlan"]:
        summary += f' · voice {n["voice_vlan"]}'

    expect = cfg.get("expect_vlan")
    if expect and n["vlan"] and int(expect) != n["vlan"]:
        return result("warn", f'{summary} - expected VLAN {expect}', neighbour=n, **details)
    return result("pass", summary, neighbour=n, **details)


def _watts(v):
    try:                      # lldpd reports milliwatts
        w = float(_val(v)) / 1000
        return f"{w:g} W" if w > 0 else None
    except (TypeError, ValueError):
        return None


def _poe_text(p, med=None):
    """802.3 MDI power TLV (+ optional LLDP-MED extended power) -> short text.
    On a port where NetProbe isn't drawing power this mostly says 'the port can supply PoE'."""
    p = p if isinstance(p, dict) else {}
    med = med if isinstance(med, dict) else {}
    if not p and not med:
        return None
    if str(_val(p.get("device-type")) or "").upper() == "PD":
        return None                          # the neighbour is a powered device, not a PoE switch port
    parts = []
    if p:
        parts.append("PoE port" if p.get("supported") in ("yes", True) else "PoE not supported")
        if p.get("supported") in ("yes", True) and p.get("enabled") in ("no", False):
            parts[-1] = "PoE port (disabled)"
        cls = str(_val(p.get("class") or p.get("power-class")) or "")
        if cls:
            parts.append(cls.replace("class", "Class").strip())
        w = _watts(p.get("allocated"))
        if w:
            parts.append(f"{w} allocated")
    elif med:
        parts.append("PoE port")
    w = _watts(med.get("power"))
    if w and not any("allocated" in x for x in parts):
        parts.append(f"{w} available")
    return " · ".join(parts)
