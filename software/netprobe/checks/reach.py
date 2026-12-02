"""Reachability helpers: ICMP ping, TCP connect, gateway check, target list."""
import re
import socket
import time

from .. import mock
from ..sysrun import MOCK, bind_to, result, run


def ping_once(host, iface=None, timeout_s=1):
    """One ICMP echo. Returns rtt ms or None."""
    if MOCK:
        return mock.rtt(host)
    cmd = ["ping", "-n", "-c", "1", "-W", str(timeout_s)]
    if iface:
        cmd += ["-I", iface]
    p = run(cmd + [host], timeout=timeout_s + 3)
    m = re.search(r"time[=<]([\d.]+)\s*ms", p.stdout)
    return float(m.group(1)) if p.returncode == 0 and m else None


def ping(host, count=4, iface=None, interval=0.2):
    rtts = []
    for i in range(count):
        rtts.append(ping_once(host, iface))
        if i < count - 1:
            time.sleep(interval)
    return stats(rtts)


def stats(rtts):
    ok = [r for r in rtts if r is not None]
    return {
        "sent": len(rtts), "received": len(ok),
        "loss_pct": round(100 * (len(rtts) - len(ok)) / len(rtts), 1) if rtts else 0,
        "min": round(min(ok), 2) if ok else None,
        "avg": round(sum(ok) / len(ok), 2) if ok else None,
        "max": round(max(ok), 2) if ok else None,
    }


def resolve(host):
    """Returns (ip, ms) - ms is None when host is already an IP."""
    try:
        socket.inet_aton(host)
        return host, None
    except OSError:
        pass
    if MOCK:
        return mock.resolve(host)
    t0 = time.perf_counter()
    try:
        info = socket.getaddrinfo(host, None, socket.AF_INET, socket.SOCK_STREAM)
        return info[0][4][0], round((time.perf_counter() - t0) * 1000, 1)
    except socket.gaierror:
        return None, None


def tcp_connect(ip, port, iface=None, timeout_s=3):
    """TCP handshake time in ms, or (None, reason)."""
    if MOCK:
        return mock.tcp(ip, port)
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout_s)
    bind_to(s, iface)
    t0 = time.perf_counter()
    try:
        s.connect((ip, int(port)))
        return round((time.perf_counter() - t0) * 1000, 1), "open"
    except socket.timeout:
        return None, "timeout (filtered?)"
    except ConnectionRefusedError:
        return None, "refused (closed)"
    except OSError as e:
        return None, e.strerror or str(e)
    finally:
        s.close()


def check_gateway(cfg, gateway):
    if not gateway:
        return result("skip", "No gateway to test")
    iface = cfg["interface"]
    st = ping(gateway, count=5, iface=iface)
    mac = None
    if not MOCK:
        p = run(["ip", "neigh", "show", gateway, "dev", iface], timeout=3)
        m = re.search(r"lladdr\s+([0-9a-f:]{17})", p.stdout)
        mac = m.group(1) if m else None
    else:
        mac = "00:1a:2b:3c:4d:5e"
    details = {"Gateway": gateway, "MAC": mac, "Replies": f'{st["received"]}/{st["sent"]}',
               "RTT min/avg/max": f'{st["min"]} / {st["avg"]} / {st["max"]} ms' if st["avg"] is not None else None}
    details = {k: v for k, v in details.items() if v}
    if st["received"] == 0:
        if mac:
            return result("warn", f"{gateway} doesn't answer ping (but ARP works)", **details)
        return result("fail", f"{gateway} unreachable", **details)
    s = f'{gateway} {st["avg"]} ms'
    if st["loss_pct"] > 0:
        return result("warn", f'{s}, {st["loss_pct"]}% loss', **details)
    if st["avg"] > cfg["thresholds"]["gateway_ms"]:
        return result("warn", s + " (slow)", **details)
    return result("pass", s, **details)


def check_target(cfg, t):
    host, port = t["host"], int(t.get("port") or 443)
    ip, dns_ms = resolve(host)
    if not ip:
        return result("fail", f"{host}: name lookup failed", Host=host)
    ms, why = tcp_connect(ip, port, cfg["interface"])
    details = {"Host": host, "Address": ip, "Port": port, "DNS": f"{dns_ms} ms" if dns_ms else None,
               "TCP connect": f"{ms} ms" if ms else why}
    details = {k: v for k, v in details.items() if v}
    if ms is None:
        return result("fail", f"{ip}:{port} {why}", **details)
    if ms > cfg["thresholds"]["target_ms"]:
        return result("warn", f"{ip}:{port} {ms} ms (slow)", **details)
    return result("pass", f"{ip}:{port} {ms} ms", **details)
