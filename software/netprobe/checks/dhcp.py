"""DHCP: send a DISCOVER with our own MAC, collect every OFFER for a few
seconds. Measures offer time and spots extra (rogue) DHCP servers.
Does NOT take a lease - the OS keeps managing the interface's address."""
import random
import time

from .. import mock
from ..sysrun import MOCK, result


def _opts(pkt, DHCP):
    out = {}
    for o in pkt[DHCP].options:
        if isinstance(o, tuple) and len(o) >= 2:
            out[o[0]] = list(o[1:]) if len(o) > 2 else o[1]
    return out


def check(cfg, listen_s=3.0):
    iface = cfg["interface"]
    if MOCK:
        return mock.dhcp()
    try:
        from scapy.all import BOOTP, DHCP, IP, UDP, AsyncSniffer, Ether, conf, get_if_hwaddr, sendp
    except ImportError:
        return result("warn", "scapy not installed - run the installer")

    conf.checkIPaddr = False
    mac = get_if_hwaddr(iface)
    xid = random.randint(1, 0xFFFFFFFF)
    discover = (
        Ether(dst="ff:ff:ff:ff:ff:ff", src=mac)
        / IP(src="0.0.0.0", dst="255.255.255.255")
        / UDP(sport=68, dport=67)
        / BOOTP(chaddr=bytes.fromhex(mac.replace(":", "")) + b"\x00" * 10, xid=xid, flags=0x8000)
        / DHCP(options=[("message-type", "discover"), ("param_req_list", [1, 3, 6, 15, 42, 51, 54]), "end"])
    )

    sniffer = AsyncSniffer(iface=iface, filter="udp and (port 67 or port 68)", store=True)
    sniffer.start()
    time.sleep(0.3)
    t_send = time.time()
    sendp(discover, iface=iface, verbose=False)
    time.sleep(listen_s)
    sniffer.stop()

    offers = []
    for p in sniffer.results or []:
        if BOOTP in p and DHCP in p and p[BOOTP].op == 2 and p[BOOTP].xid == xid:
            o = _opts(p, DHCP)
            if o.get("message-type") == 2:  # OFFER
                offers.append({
                    "ms": round((float(p.time) - t_send) * 1000, 1),
                    "server": o.get("server_id") or p[IP].src,
                    "server_mac": p[Ether].src,
                    "offered_ip": p[BOOTP].yiaddr,
                    "mask": o.get("subnet_mask"),
                    "router": o.get("router"),
                    "dns": o.get("name_server"),
                    "domain": (o.get("domain") or b"").decode(errors="ignore") if isinstance(o.get("domain"), bytes) else o.get("domain"),
                    "lease_s": o.get("lease_time"),
                })

    if not offers:
        return result("fail", f"No DHCP offer within {listen_s:.0f} s")

    offers.sort(key=lambda x: x["ms"])
    first = offers[0]
    servers = sorted({str(o["server"]) for o in offers})
    details = {
        "Offer time": f'{first["ms"]} ms',
        "DHCP server": f'{first["server"]} ({first["server_mac"]})',
        "Offered IP": first["offered_ip"],
        "Subnet mask": first["mask"],
        "Router": first["router"],
        "DNS": ", ".join(map(str, first["dns"])) if isinstance(first["dns"], list) else first["dns"],
        "Domain": first["domain"],
        "Lease": f'{int(first["lease_s"]) // 3600} h' if first["lease_s"] else None,
        "offers": offers,
    }
    details = {k: v for k, v in details.items() if v not in (None, "")}
    summary = f'Offer in {first["ms"]:.0f} ms from {first["server"]}'
    if len(servers) > 1:
        return result("warn", f"{len(servers)} DHCP servers answered: {', '.join(servers)} (rogue?)", **details)
    if first["ms"] > cfg["thresholds"]["dhcp_offer_ms"]:
        return result("warn", summary + " (slow)", **details)
    return result("pass", summary, **details)
