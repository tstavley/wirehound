"""Stand-alone tools: cable test, iPerf, blink port."""
import json
import re
import time

from .. import mock
from ..sysrun import MOCK, have, result, run


# ---------------------------------------------------------------- cable test
def cable_test(iface):
    """Uses the PHY's built-in diagnostics via `ethtool --cable-test`.
    Only works if the NIC driver supports it; the link drops while it runs."""
    if MOCK:
        return mock.cable()
    p = run(["ethtool", "--cable-test", iface], timeout=30)
    if p.returncode != 0:
        err = (p.stderr or p.stdout).strip()
        if "not supported" in err.lower() or "Operation not supported" in err:
            return result("info", "This network chip can't run cable diagnostics in Linux. "
                          "Try a USB NIC whose PHY supports it (see README).", Error=err)
        return result("fail", f"Cable test failed: {err[:120]}", Error=err)

    pairs = {}
    for m in re.finditer(r"Pair (\w) code (.+)", p.stdout):
        pairs.setdefault(m.group(1), {})["code"] = m.group(2).strip()
    for m in re.finditer(r"Pair (\w), fault length:\s*([\d.]+)\s*m", p.stdout):
        pairs.setdefault(m.group(1), {})["fault_m"] = float(m.group(2))
    if not pairs:
        return result("info", "No pair results reported", Raw=p.stdout.strip())

    bad = {k: v for k, v in pairs.items() if v.get("code", "").upper() != "OK"}
    details = {f"Pair {k}": v["code"] + (f' at {v["fault_m"]} m' if "fault_m" in v else "")
               for k, v in sorted(pairs.items())}
    details["pairs"] = pairs
    if bad:
        return result("fail", "; ".join(f"Pair {k}: {v['code']}" for k, v in sorted(bad.items())), **details)
    return result("pass", "All pairs OK", **details)


# ---------------------------------------------------------------- iPerf3
def iperf(job, server, port, duration, bind_ip=None):
    if MOCK:
        return mock.iperf(job, duration)
    if not have("iperf3"):
        return result("warn", "iperf3 not installed - run the installer")
    out = {}
    for direction, extra in (("Upload", []), ("Download", ["-R"])):
        if job.cancel.is_set():
            break
        job.line(f"{direction}: running {duration} s against {server}:{port} ...")
        cmd = ["iperf3", "-c", server, "-p", str(port), "-t", str(duration), "-J"] + extra
        if bind_ip:
            cmd += ["-B", bind_ip]
        p = run(cmd, timeout=duration + 20)
        try:
            d = json.loads(p.stdout)
        except json.JSONDecodeError:
            d = {"error": (p.stderr or p.stdout).strip() or "no output"}
        if "error" in d:
            job.line(f"{direction}: ERROR {d['error']}")
            out[direction] = {"error": d["error"]}
            continue
        end = d.get("end", {})
        mbps = end.get("sum_received", {}).get("bits_per_second", 0) / 1e6
        retr = end.get("sum_sent", {}).get("retransmits")
        out[direction] = {"mbps": round(mbps, 1), "retransmits": retr}
        job.line(f"{direction}: {mbps:.1f} Mb/s" + (f", {retr} retransmits" if retr is not None else ""))

    good = [v["mbps"] for v in out.values() if "mbps" in v]
    details = {k: (f'{v["mbps"]} Mb/s' if "mbps" in v else v["error"]) for k, v in out.items()}
    details["results"] = out
    if not good:
        return result("fail", "iPerf failed - is `iperf3 -s` running on the server?", **details)
    return result("pass" if len(good) == len(out) else "warn",
                  " · ".join(f'{k[0]} {v["mbps"]:.0f} Mb/s' for k, v in out.items() if "mbps" in v), **details)


# ---------------------------------------------------------------- blink port
# Find the port in a rack by making its LED change. Three ways, because switches differ:
#   speed   - renegotiate between 10 Mb/s and 1 Gb/s. The PHY really drops the link and
#             the LED usually changes colour (e.g. green 1G / amber 10/100). Default.
#   flap    - admin down/up. Some drivers (incl. the Pi 4's) keep the PHY link up when
#             the interface is down, so the switch may never notice.
#   traffic - bursts of pings to the gateway: the activity LED flickers, then stops.
ADV_10M = "0x003"   # 10baseT half + full
ADV_ALL = "0x02f"   # 10/100 half + full, 1000 full  (all the Pi 4 supports)


def _carrier(iface):
    try:
        with open(f"/sys/class/net/{iface}/carrier") as f:
            return f.read().strip() == "1"
    except OSError:
        return False


def _speed(iface):
    try:
        with open(f"/sys/class/net/{iface}/speed") as f:
            v = int(f.read().strip())
            return v if v > 0 else None
    except (OSError, ValueError):
        return None


def _wait_carrier(iface, want, timeout):
    """Wait until carrier == want. Returns seconds taken, or None on timeout."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        if _carrier(iface) == want:
            return round(time.time() - t0, 1)
        time.sleep(0.1)
    return None


def blink(job, iface, seconds, mode="speed", gateway=None):
    end = time.time() + seconds
    n, drops, speeds = 0, 0, set()
    if mode == "traffic" and not gateway:
        return result("fail", "Traffic mode needs a gateway - no IP on the test port")
    try:
        while time.time() < end and not job.cancel.is_set():
            n += 1
            job.summary["remaining"] = max(0, int(end - time.time()))
            if MOCK:
                time.sleep(2)
                job.line(f"#{n} (demo) {mode}")
                drops += 1
                speeds.update({10, 1000})
                continue

            if mode == "speed":
                for adv, label in ((ADV_10M, "10 Mb/s"), (ADV_ALL, "1 Gb/s")):
                    run(["ethtool", "-s", iface, "advertise", adv], timeout=5)
                    went_down = _wait_carrier(iface, False, 2)
                    came_up = _wait_carrier(iface, True, 8)
                    sp = _speed(iface)
                    speeds.add(sp)
                    drops += went_down is not None
                    job.line(f"#{n} → {label}: link {'dropped' if went_down is not None else 'did NOT drop'}, "
                             f"{'up at ' + str(sp) + ' Mb/s' if came_up is not None else 'no link after 8 s'}")
                    time.sleep(1.5)
                    if job.cancel.is_set():
                        break

            elif mode == "flap":
                run(["ip", "link", "set", "dev", iface, "down"], timeout=5)
                went_down = _wait_carrier(iface, False, 3)
                drops += went_down is not None
                time.sleep(2)
                run(["ip", "link", "set", "dev", iface, "up"], timeout=5)
                came_up = _wait_carrier(iface, True, 8)
                job.line(f"#{n} link {'dropped' if went_down is not None else 'did NOT drop'}, "
                         f"{'back up' if came_up is not None else 'no link after 8 s'}")
                time.sleep(1)

            else:  # traffic
                p = run(["ping", "-f", "-q", "-w", "2", "-I", iface, gateway], timeout=6)
                sent = re.search(r"(\d+) packets transmitted", p.stdout)
                job.line(f"#{n} burst: {sent.group(1) if sent else '?'} packets, then quiet")
                time.sleep(2)
    finally:
        if not MOCK:
            if mode == "speed":
                run(["ethtool", "-s", iface, "advertise", ADV_ALL], timeout=5)
            run(["ip", "link", "set", "dev", iface, "up"], timeout=5)
            _wait_carrier(iface, True, 8)
        job.summary["remaining"] = 0

    if mode == "traffic":
        return result("pass", f"{n} traffic bursts sent - look for the port whose activity LED flickered")
    if drops == 0:
        hint = " Try 'Speed change' mode." if mode == "flap" else " Try 'Traffic' mode."
        return result("warn", f"The link never actually dropped, so the switch LED won't change.{hint}")
    s = sorted(x for x in speeds if x)
    extra = f" (speeds seen: {', '.join(map(str, s))} Mb/s)" if mode == "speed" and s else ""
    return result("pass", f"Link dropped {drops} times{extra} - look for the port LED that blinked or changed colour")
