"""AutoTest: link -> DHCP -> IP -> gateway -> DNS -> targets -> switch (LLDP/CDP)."""
import time

from .checks import dhcp, dns_check, ipconf, link, lldp, reach

ORDER = {"fail": 3, "warn": 2, "pass": 1, "info": 0, "skip": 0, "pending": 0, "running": 0}


def run(job, cfg):
    t_start = time.time()
    job.add_step("link", "Link")
    job.add_step("dhcp", "DHCP")
    job.add_step("ip", "IP address")
    job.add_step("gateway", "Gateway")
    job.add_step("dns", "DNS")
    for i, t in enumerate(cfg.get("targets", [])):
        job.add_step(f"target{i}", t.get("name") or t["host"])
    job.add_step("switch", "Switch (LLDP/CDP)")

    def do(key, fn, *a, **kw):
        if job.cancel.is_set():
            job.set_step(key, {"status": "skip", "summary": "Cancelled"})
            return None
        job.step(key)["status"] = "running"
        res = fn(*a, **kw)
        job.set_step(key, res)
        return res

    # 1. Link - nothing else makes sense without it
    r = do("link", link.check, cfg)
    job.summary["link"] = r["summary"] if r else None
    if not r or r["status"] == "fail":
        for s in job.steps:
            if s["status"] == "pending":
                s.update(status="skip", summary="No link")
        _finish(job)
        return

    # 2-3. DHCP probe, then the address the OS actually got
    do("dhcp", dhcp.check, cfg)
    r = do("ip", ipconf.check, cfg, cancel=job.cancel)
    ip = (r or {}).get("details", {}).get("ip", {}) if r else {}
    job.summary["ip"] = ip.get("ipv4")
    job.summary["gateway"] = ip.get("gateway")
    src = (ip.get("ipv4") or "").split("/")[0] or None

    # 4-6. Gateway, DNS, targets
    do("gateway", reach.check_gateway, cfg, ip.get("gateway"))
    do("dns", dns_check.check, cfg, ip.get("dns", []), src)
    for i, t in enumerate(cfg.get("targets", [])):
        do(f"target{i}", reach.check_target, cfg, t)

    # 7. LLDP/CDP - give it until lldp_wait_s after the start
    deadline = t_start + cfg.get("lldp_wait_s", 35)
    job.step("switch")["summary"] = "Listening for LLDP/CDP ..."
    r = do("switch", lldp.check, cfg, deadline=deadline, cancel=job.cancel)
    n = (r or {}).get("details", {}).get("neighbour") if r else None
    if n:
        job.summary.update(switch=n["switch"], port=n["port"], vlan=n["vlan"], vlan_name=n["vlan_name"], voice_vlan=n.get("voice_vlan"),
                           switch_ip=n["mgmt_ip"], poe=(r["details"].get("PoE (advertised)")))
    _finish(job)


def _finish(job):
    worst = max((s["status"] for s in job.steps), key=lambda s: ORDER.get(s, 0), default="pass")
    job.summary["overall"] = worst if worst in ("fail", "warn") else "pass"
