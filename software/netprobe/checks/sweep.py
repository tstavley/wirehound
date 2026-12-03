"""Ping sweep + MAC address collector for the test port's subnet.

For every address in the subnet it finds who's there and pairs each IP with its MAC:
  1. ARP sweep (scapy): every device on the local subnet must answer ARP, even with ICMP
     blocked by a firewall, so this finds the most devices and gives IP <-> MAC directly.
     It also catches two problems: one IP answered by two MACs (an IP conflict) and one MAC
     holding several IPs.
  2. Ping sweep (ICMP, 64 at a time): adds the round-trip time, and finds devices on a
     subnet that isn't directly attached (no MAC for those: ARP doesn't cross a router).
  3. The kernel's neighbour table fills in any MAC the ping sweep learned.
  4. Maker from the MAC (scapy's built-in OUI database) and reverse-DNS names.

All traffic leaves through the test interface only.
"""
import concurrent.futures
import ipaddress
import os
import socket
import time
import urllib.request

from .. import config, mock
from ..sysrun import MOCK, result, run_json
from . import ipconf, reach

MAX_HOSTS = 1024            # a /22; bigger ranges take minutes and look like an attack


def target(iface, cidr=None):
    """The network to sweep: cidr if given, else the test port's own subnet.
    Returns (network, our_ip or None). Raises ValueError with a readable message."""
    own = ipconf.current(iface).get("ipv4")
    our_ip = ipaddress.ip_interface(own).ip if own else None
    if cidr:
        try:
            net = ipaddress.ip_network(cidr.strip(), strict=False)
        except ValueError:
            raise ValueError(f"'{cidr}' isn't a valid subnet (try 192.168.1.0/24)")
    elif own:
        net = ipaddress.ip_interface(own).network
    else:
        raise ValueError("No IP address on the test port - plug in and wait for DHCP, or enter a subnet")
    if net.version != 4:
        raise ValueError("Only IPv4 subnets can be swept")
    if net.num_addresses - 2 > MAX_HOSTS:
        raise ValueError(f"{net} has {net.num_addresses - 2} addresses; the limit is {MAX_HOSTS} (a /22)")
    return net, our_ip


# MAC maker lists, newest first: WireHound's own copy of the IEEE list (refreshed with the
# "Update maker list" button), the Debian ieee-data package, then scapy's built-in list.
OUI_URL = "https://standards-oui.ieee.org/oui/oui.txt"
OUI_LOCAL = os.path.join(os.path.dirname(config.RESULTS_DIR), "oui.txt")
OUI_DEBIAN = "/usr/share/ieee-data/oui.txt"
_oui = None
_oui_src = None


def _ieee():
    """{'6C63F8': 'Ubiquiti Inc', ...} from the newest IEEE list on disk, loaded once."""
    global _oui, _oui_src
    if _oui is None:
        _oui, _oui_src = {}, None
        for path in (OUI_LOCAL, OUI_DEBIAN):
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    for line in f:
                        if "(hex)" in line:
                            prefix, _, name = line.partition("(hex)")
                            _oui[prefix.strip().replace("-", "").upper()] = name.strip()
            except OSError:
                continue
            if _oui:
                _oui_src = path
                break
    return _oui


def oui_info():
    """Which maker list is in use, for the screen."""
    n = len(_ieee())
    if _oui_src == OUI_LOCAL:
        when = time.strftime("%d %b %Y", time.localtime(os.path.getmtime(OUI_LOCAL)))
        return {"source": f"IEEE list, downloaded {when}", "makers": n}
    if _oui_src == OUI_DEBIAN:
        return {"source": "IEEE list from the ieee-data package (may be out of date)", "makers": n}
    return {"source": "scapy's built-in list (out of date - tap Update)", "makers": None}


def oui_stale(days=30):
    """True if WireHound has no maker list of its own, or it's older than `days`."""
    try:
        return time.time() - os.path.getmtime(OUI_LOCAL) > days * 86400
    except OSError:
        return True


def online(host="standards-oui.ieee.org", timeout=5):
    """Can we reach the internet (through any interface)?"""
    try:
        socket.create_connection((host, 443), timeout=timeout).close()
        return True
    except OSError:
        return False


def update_oui():
    """Download the current IEEE list (about 6.7 MB). Needs internet, through any interface."""
    global _oui
    req = urllib.request.Request(OUI_URL, headers={"User-Agent": "WireHound-oui-update"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if len(data) < 1_000_000 or b"(hex)" not in data:
        raise ValueError("The download doesn't look like the IEEE list - try again later")
    os.makedirs(os.path.dirname(OUI_LOCAL), exist_ok=True)
    tmp = OUI_LOCAL + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, OUI_LOCAL)
    _oui = None                                 # reload on next lookup
    return oui_info()


def vendor(mac):
    """Maker from the first half of the MAC. Randomised (private) MACs have no maker.
    Uses the IEEE list if the ieee-data package is installed (newest), else scapy's own."""
    if not mac:
        return None
    try:
        if int(mac.split(":")[0], 16) & 0x02:
            return "Private (randomised) MAC"
    except ValueError:
        return None
    name = _ieee().get(mac.replace(":", "").upper()[:6])
    if name:
        return name
    try:
        from scapy.all import conf
        name = conf.manufdb._get_manuf(mac)
        return None if not name or name == mac else name
    except Exception:
        return None


def _arp(iface, net, our_ip):
    """{ip: set(macs)} from an ARP sweep. Empty if the network isn't on this port."""
    if our_ip is None or our_ip not in net:
        return {}
    from scapy.all import ARP, Ether, conf, srp
    conf.verb = 0
    hosts = [str(h) for h in net.hosts() if h != our_ip]
    found = {}
    for _ in range(2):                          # a second pass catches sleepy devices
        ans, _unans = srp(Ether(dst="ff:ff:ff:ff:ff:ff") / ARP(pdst=hosts), iface=iface,
                          timeout=2, inter=0.002, multi=True)
        for _snd, rcv in ans:
            found.setdefault(rcv.psrc, set()).add(rcv.hwsrc.lower())
        hosts = [h for h in hosts if h not in found]
        if not hosts:
            break
    return found


def _neighbours(iface):
    """{ip: mac} from the kernel's ARP table for this interface (what ping just learned)."""
    out = {}
    for n in run_json(["ip", "-j", "-4", "neigh", "show", "dev", iface]) or []:
        if n.get("lladdr") and n.get("state") and "FAILED" not in n["state"] and "INCOMPLETE" not in n["state"]:
            out[n["dst"]] = n["lladdr"].lower()
    return out


def _name(ip):
    try:
        return socket.gethostbyaddr(ip)[0]
    except OSError:
        return None


def sweep(job, iface, cidr=None, names=True):
    net, our_ip = target(iface, cidr)          # ValueError -> shown as the job's error
    if MOCK:
        return mock.sweep(job, net)

    t0 = time.time()
    job.summary.update(network=str(net), done=0, total=net.num_addresses - 2)
    hosts = {}                                  # ip -> row

    def row(ip):
        return hosts.setdefault(ip, {"ip": ip, "macs": [], "rtt": None, "name": None, "tags": []})

    def publish():                              # the UI polls job.summary
        job.summary["hosts"] = sorted(hosts.values(), key=lambda r: ipaddress.ip_address(r["ip"]))

    # 1. ARP
    job.line(f"ARP sweep of {net} on {iface} ...")
    arp = _arp(iface, net, our_ip)
    for ip, macs in arp.items():
        row(ip)["macs"] = sorted(macs)
    job.line(f"ARP: {len(arp)} devices answered" if our_ip in net else "Not the port's own subnet: ping only, no MACs")
    publish()

    # 2. ping, 64 at a time
    targets = [str(h) for h in net.hosts() if h != our_ip]
    job.line(f"Pinging {len(targets)} addresses ...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=64) as pool:
        futs = {pool.submit(reach.ping_once, ip, iface, 1): ip for ip in targets}
        for i, f in enumerate(concurrent.futures.as_completed(futs), 1):
            if job.cancel.is_set():
                pool.shutdown(wait=False, cancel_futures=True)
                break
            ms = f.result()
            if ms is not None:
                row(futs[f])["rtt"] = ms
            job.summary["done"] = i
            if i % 32 == 0:
                publish()
    replied = sum(1 for r in hosts.values() if r["rtt"] is not None)
    job.line(f"Ping: {replied} replied")

    # 3. MACs the ping sweep taught the kernel
    for ip, mac in _neighbours(iface).items():
        if ip in hosts and not hosts[ip]["macs"]:
            hosts[ip]["macs"] = [mac]

    # our own row, and the gateway
    me = ipconf.current(iface)
    if our_ip and our_ip in net:
        r = row(str(our_ip))
        r["tags"].append("this WireHound")
        try:
            with open(f"/sys/class/net/{iface}/address") as fh:
                r["macs"] = [fh.read().strip().lower()]
        except OSError:
            pass
    if me.get("gateway") in hosts:
        hosts[me["gateway"]]["tags"].append("gateway")

    # 4. makers, conflicts, names
    by_mac = {}
    for r in hosts.values():
        r["vendors"] = [vendor(m) for m in r["macs"]]
        r["vendor"] = r["vendors"][0] if r["vendors"] else None
        r["mac"] = r["macs"][0] if r["macs"] else None
        if len(r["macs"]) > 1:
            r["tags"].append("duplicate IP")
        for m in r["macs"]:
            by_mac.setdefault(m, []).append(r["ip"])
    for m, ips in by_mac.items():
        if len(ips) > 1:
            for ip in ips:
                hosts[ip]["tags"].append(f"{len(ips)} IPs on this MAC")
    if names and not job.cancel.is_set():
        job.line("Looking up names ...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=32) as pool:
            futs = {pool.submit(_name, ip): ip for ip in hosts}
            done, _ = concurrent.futures.wait(futs, timeout=4)
            for f in done:
                hosts[futs[f]]["name"] = f.result()
    publish()

    n = len(hosts)
    dups = [r["ip"] for r in hosts.values() if "duplicate IP" in r["tags"]]
    with_mac = sum(1 for r in hosts.values() if r["mac"])
    secs = round(time.time() - t0, 1)
    job.summary.update(found=n, with_mac=with_mac, duplicates=dups, seconds=secs)
    text = f"{n} devices on {net}" + (f", {len(dups)} duplicate IP" if dups else "")
    details = {"Network": str(net), "Devices": n, "With MAC": with_mac, "Replied to ping": replied,
               "Time": f"{secs} s"}
    if dups:
        details["Duplicate IPs"] = ", ".join(dups)
    if n == 0:
        return result("warn", f"Nobody answered on {net}", **details)
    return result("warn" if dups else "pass", text, **details)
