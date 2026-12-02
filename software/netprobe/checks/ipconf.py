"""The interface's current IP setup (from the OS's own DHCP client)."""
import ipaddress
import time

from .. import mock
from ..sysrun import MOCK, result, run_json


def current(iface):
    if MOCK:
        return mock.ipconf()
    addrs = run_json(["ip", "-j", "-4", "addr", "show", "dev", iface]) or []
    ipv4 = None
    for a in addrs:
        for ai in a.get("addr_info", []):
            if ai.get("family") == "inet":
                ipv4 = f'{ai["local"]}/{ai["prefixlen"]}'
                break
    routes = run_json(["ip", "-j", "-4", "route", "show", "default", "dev", iface]) or []
    gw = routes[0].get("gateway") if routes else None
    dns = []
    try:
        with open("/etc/resolv.conf") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2 and parts[0] == "nameserver" and ":" not in parts[1]:
                    dns.append(parts[1])
    except OSError:
        pass
    v6 = run_json(["ip", "-j", "-6", "addr", "show", "dev", iface, "scope", "global"]) or []
    ipv6 = [ai["local"] for a in v6 for ai in a.get("addr_info", []) if ai.get("family") == "inet6"]
    return {"ipv4": ipv4, "gateway": gw, "dns": dns, "ipv6": ipv6}


def check(cfg, wait_s=15, cancel=None):
    """Wait for the OS to finish DHCP, then report the address."""
    iface = cfg["interface"]
    end = time.time() + wait_s
    while True:
        c = current(iface)
        if (c["ipv4"] and not c["ipv4"].startswith("169.254.")) or time.time() >= end or (cancel and cancel.is_set()):
            break
        time.sleep(0.5)

    details = {"IPv4": c["ipv4"], "Gateway": c["gateway"], "DNS servers": ", ".join(c["dns"]) or None,
               "IPv6": ", ".join(c["ipv6"]) or None, "ip": c}
    details = {k: v for k, v in details.items() if v}
    if not c["ipv4"]:
        return result("fail", "No IPv4 address", **details)
    if c["ipv4"].startswith("169.254."):
        return result("fail", f'Link-local only ({c["ipv4"]}) - DHCP failed', **details)
    if not c["gateway"]:
        return result("warn", f'{c["ipv4"]} - no default gateway', **details)
    net = ipaddress.ip_interface(c["ipv4"]).network
    return result("pass", f'{c["ipv4"]} via {c["gateway"]}', Network=str(net), **details)
