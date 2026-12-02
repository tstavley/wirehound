"""DNS: ask every configured DNS server for every test name, timed."""
import time

from .. import mock
from ..sysrun import MOCK, result


def check(cfg, servers, source_ip=None):
    names = cfg.get("dns_names") or []
    if not servers:
        return result("fail", "No DNS servers configured (DHCP option 6 missing?)")
    if not names:
        return result("skip", "No test names in settings")
    if MOCK:
        rows = mock.dns(servers, names)
    else:
        try:
            import dns.resolver
        except ImportError:
            return result("warn", "dnspython not installed - run the installer")
        rows = []
        for srv in servers:
            r = dns.resolver.Resolver(configure=False)
            r.nameservers = [srv]
            r.lifetime = 2.0
            for name in names:
                t0 = time.perf_counter()
                try:
                    ans = r.resolve(name, "A", source=source_ip) if source_ip else r.resolve(name, "A")
                    rows.append({"server": srv, "name": name, "ms": round((time.perf_counter() - t0) * 1000, 1),
                                 "answer": ", ".join(a.to_text() for a in ans)[:60]})
                except Exception as e:  # NXDOMAIN, timeout, ...
                    rows.append({"server": srv, "name": name, "ms": None, "answer": type(e).__name__})

    ok = [r for r in rows if r["ms"] is not None]
    details = {f'{r["name"]} @ {r["server"]}': (f'{r["ms"]} ms → {r["answer"]}' if r["ms"] is not None else r["answer"])
               for r in rows}
    details["rows"] = rows
    if not ok:
        return result("fail", "No DNS server answered", **details)
    worst = max(r["ms"] for r in ok)
    s = f'{len(ok)}/{len(rows)} lookups OK, slowest {worst:.0f} ms'
    if len(ok) < len(rows):
        return result("warn", s, **details)
    if worst > cfg["thresholds"]["dns_ms"]:
        return result("warn", s + " (slow)", **details)
    return result("pass", s, **details)
