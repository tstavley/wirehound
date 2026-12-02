"""Link: carrier, speed, duplex, auto-negotiation (sysfs + ethtool)."""
import os
import re

from .. import mock
from ..sysrun import MOCK, result, run


def _sys(iface, name):
    try:
        with open(f"/sys/class/net/{iface}/{name}") as f:
            return f.read().strip()
    except OSError:  # e.g. reading speed on a down link gives EINVAL
        return None


def parse_ethtool(text):
    """ethtool output -> dict. Multi-line values (link modes) are joined."""
    out, key = {}, None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("Settings for"):
            continue
        m = re.match(r"^([A-Za-z][^:]*):\s*(.*)$", line)
        if m and raw.startswith("\t") and not raw.startswith("\t\t"):
            key = m.group(1).strip()
            out[key] = m.group(2).strip()
        elif key:
            out[key] = (out[key] + " " + line).strip()
    return out


def status(iface):
    """Quick status for the top bar (no ethtool)."""
    if MOCK:
        return mock.quick_status()
    if not os.path.exists(f"/sys/class/net/{iface}"):
        return {"present": False, "link": False}
    link = _sys(iface, "carrier") == "1"
    speed = _sys(iface, "speed") if link else None
    return {
        "present": True,
        "link": link,
        "speed": int(speed) if speed and speed.lstrip("-").isdigit() and int(speed) > 0 else None,
        "duplex": _sys(iface, "duplex") if link else None,
        "mac": _sys(iface, "address"),
    }


def check(cfg):
    iface = cfg["interface"]
    if MOCK:
        return mock.link()
    if not os.path.exists(f"/sys/class/net/{iface}"):
        return result("fail", f"Interface {iface} not found")

    run(["ip", "link", "set", "dev", iface, "up"], timeout=5)
    q = status(iface)
    eth = parse_ethtool(run(["ethtool", iface], timeout=5).stdout)
    details = {
        "Interface": iface,
        "MAC": q.get("mac"),
        "Auto-negotiation": eth.get("Auto-negotiation"),
        "MDI-X": eth.get("MDI-X"),
        "We advertise": eth.get("Advertised link modes"),
        "Partner advertises": eth.get("Link partner advertised link modes"),
    }
    details = {k: v for k, v in details.items() if v}

    if not q["link"]:
        return result("fail", "No link - check cable / switch port", **details)

    speed, duplex = q.get("speed"), (q.get("duplex") or "").lower()
    details.update({"Speed": f"{speed} Mb/s" if speed else "unknown", "Duplex": duplex or "unknown"})
    summary = f"{speed or '?'} Mb/s {duplex.title() or ''}".strip()

    if duplex == "half":
        return result("warn", summary + " - half duplex (duplex mismatch?)", **details)
    expect = cfg.get("expect_speed_mbps") or 0
    if speed and expect and speed < expect:
        return result("warn", f"{summary} - expected {expect} Mb/s (bad pair? 100M-only port?)", **details)
    return result("pass", summary, **details)
