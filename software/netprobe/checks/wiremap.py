"""Wiremap with the DIY adapter + passive remote (hardware/wiremap/README.md).

Remote (far end): every RJ45 pin n goes through its own resistor R[n] to one shared
star point. Pi side: each line has   GPIO -[Rd]- sense node -[Rs]- RJ45 pin,
with the sense node read by an ADS1115 channel.

For every pair of lines (i, j): drive i high, j low, leave the rest floating, and read
both sense nodes. The current is V_j / Rd, so the resistance between the two sense
nodes is (V_i - V_j) / I - no need to know the 3.3 V rail exactly. Subtracting the two
Rs gives R[far(i)] + R[far(j)] (+ a few ohms of cable). From all 28 pairs each wire's
own resistor follows from  R_i = (R_ij + R_ik - R_jk) / 2,  which says which far-end pin
the wire lands on. Pairs that read ~0 ohm are shorts; a wire with no current to any
other wire is open.

Limits: DC can't see split pairs (needs a crosstalk test) and can't give distance.
"""
import itertools
import math
import statistics
import time

from .. import mock
from ..sysrun import MOCK, result, run

PAIRS = [(1, 2), (3, 6), (4, 5), (7, 8)]      # T568A/B wire pairs, by pin
CROSSOVER = {1: 3, 2: 6, 3: 1, 6: 2, 4: 4, 5: 5, 7: 7, 8: 8}
SHORT_OHM = 300          # two wires closer than this = shorted together
MATCH_TOL = math.log(1.22)   # how far an estimate may be from a remote resistor value
OPEN_A = 2e-6            # less current than this = no connection
LIVE_V = 0.25            # any line above this with everything floating = voltage on the cable


def settings(cfg):
    w = cfg.get("wiremap", {})
    return {
        "gpio": list(w.get("gpio", [17, 27, 22, 23, 24, 25, 16, 19])),
        "ads": [int(a) for a in w.get("ads", [0x48, 0x49])],
        "bus": int(w.get("i2c_bus", 1)),
        "rd": float(w.get("rd_ohm", 2200)),
        "rs": float(w.get("rs_ohm", 4700)),
        "remote": [float(r) for r in w.get("remote_ohm", [1000, 1500, 2200, 3300, 4700, 6800, 10000, 15000])],
    }


# ------------------------------------------------------------------ hardware
class Hardware:
    def __init__(self, s):
        try:
            from smbus2 import SMBus
        except ImportError:
            from smbus import SMBus   # python3-smbus
        self.s = s
        self.bus = SMBus(s["bus"])
        for a in s["ads"]:
            self.bus.read_i2c_block_data(a, 0x01, 2)   # raises OSError if the ADS1115 isn't there

    def pin(self, gpio, mode):
        """mode: 'ip' (float), 'dh' (drive high), 'dl' (drive low)."""
        args = ["ip", "pn"] if mode == "ip" else ["op", mode]
        run(["pinctrl", "set", str(gpio), *args], timeout=3)

    def release(self):
        for g in self.s["gpio"]:
            self.pin(g, "ip")

    def volts(self, line):
        addr, ch = self.s["ads"][line // 4], line % 4
        # single-shot, AINx vs GND, +-4.096 V, 860 SPS, comparator off
        cfg = 0x8000 | ((4 + ch) << 12) | (1 << 9) | (1 << 8) | (7 << 5) | 0x3
        self.bus.write_i2c_block_data(addr, 0x01, [cfg >> 8, cfg & 0xFF])
        for _ in range(20):
            time.sleep(0.0015)
            hi, _lo = self.bus.read_i2c_block_data(addr, 0x01, 2)
            if hi & 0x80:          # conversion done
                break
        hi, lo = self.bus.read_i2c_block_data(addr, 0x00, 2)
        raw = (hi << 8) | lo
        if raw & 0x8000:
            raw -= 1 << 16
        return raw * 4.096 / 32768


def measure(hw, s, cancel=None):
    """Returns (pair_ohms, live_volts). pair_ohms[(i, j)] = ohms between RJ45 pins, or None (open)."""
    n = len(s["gpio"])
    hw.release()
    time.sleep(0.05)
    live = [round(hw.volts(k), 3) for k in range(n)]
    if max(abs(v) for v in live) > LIVE_V:
        return None, live
    out = {}
    try:
        for i, j in itertools.combinations(range(n), 2):
            if cancel and cancel.is_set():
                break
            hw.pin(s["gpio"][i], "dh")
            hw.pin(s["gpio"][j], "dl")
            time.sleep(0.003)
            vi, vj = hw.volts(i), hw.volts(j)
            hw.pin(s["gpio"][i], "ip")
            hw.pin(s["gpio"][j], "ip")
            amps = vj / s["rd"]
            out[(i, j)] = None if amps < OPEN_A else max(0.0, (vi - vj) / amps - 2 * s["rs"])
    finally:
        hw.release()
    return out, live


# ------------------------------------------------------------------ analysis (pure, unit-tested)
def analyse(pair_ohms, remote):
    """pair_ohms: {(i, j): ohms or None}, 0-based lines. Returns a list of 8 dicts:
    {pin, far, state, ohms, partners}. state: ok | crossed | open | short | unknown"""
    n = len(remote)
    get = lambda a, b: pair_ohms.get((min(a, b), max(a, b)))
    shorts = {}
    for (i, j), r in pair_ohms.items():
        if r is not None and r < SHORT_OHM:
            shorts.setdefault(i, set()).add(j)
            shorts.setdefault(j, set()).add(i)
    good = [k for k in range(n) if k not in shorts]

    rows = []
    for i in range(n):
        row = {"pin": i + 1, "far": None, "state": None, "ohms": None, "partners": []}
        if i in shorts:
            row.update(state="short", partners=sorted(p + 1 for p in shorts[i]))
            rows.append(row)
            continue
        ests = []
        others = [k for k in good if k != i]
        for j, k in itertools.combinations(others, 2):
            a, b, c = get(i, j), get(i, k), get(j, k)
            if None not in (a, b, c):
                ests.append((a + b + c, (a + b - c) / 2))
        if not ests:
            row["state"] = "open"
            rows.append(row)
            continue
        # errors scale with the resistances involved, so trust the lowest-ohm triples most
        ests.sort()
        est = statistics.median(e for _, e in ests[:5])
        row["ohms"] = round(est)
        if est <= 0:
            row["state"] = "unknown"
        else:
            p = min(range(n), key=lambda q: abs(math.log(est / remote[q])))
            if abs(math.log(est / remote[p])) > MATCH_TOL:
                row["state"] = "unknown"
            else:
                row.update(far=p + 1, state="ok" if p == i else "crossed")
        rows.append(row)
    return rows


def verdict(rows):
    """(status, summary) for a list of rows from analyse()."""
    states = {r["state"] for r in rows}
    if states == {"open"}:
        return "fail", "No remote detected (or every wire open) - is the remote on the far end?"
    if states == {"ok"}:
        return "pass", "Wiremap OK - all 8 wires straight through"
    mapping = {r["pin"]: r["far"] for r in rows}
    if all(r["state"] in ("ok", "crossed") for r in rows) and mapping == CROSSOVER:
        return "info", "Crossover cable (T568A at one end, T568B at the other)"
    opens = [r["pin"] for r in rows if r["state"] == "open"]
    if sorted(opens) == [4, 5, 7, 8] and all(r["state"] == "ok" for r in rows if r["pin"] not in opens):
        return "warn", "Only pins 1, 2, 3, 6 connected - 2-pair cable (fine for 100 Mb/s, not for 1 Gb/s or PoE on 4 pairs)"

    faults = []
    done = set()
    for a, b in PAIRS:
        ra, rb = rows[a - 1], rows[b - 1]
        if ra["far"] == b and rb["far"] == a:
            faults.append(f"pair {a}-{b} reversed")
            done |= {a, b}
    for r in rows:
        if r["pin"] in done:
            continue
        if r["state"] == "open":
            faults.append(f"pin {r['pin']} open")
        elif r["state"] == "short":
            faults.append(f"pin {r['pin']} shorted to {', '.join(map(str, r['partners']))}")
        elif r["state"] == "crossed":
            faults.append(f"pin {r['pin']} → {r['far']}")
        elif r["state"] == "unknown":
            faults.append(f"pin {r['pin']} unclear ({r['ohms']} Ω)")
    # list each short once
    seen, uniq = set(), []
    for f in faults:
        if f.startswith("pin") and "shorted" in f:
            pins = frozenset([int(f.split()[1])] + [int(x) for x in f.split("to ")[1].split(", ")])
            if pins in seen:
                continue
            seen.add(pins)
            f = "pins " + "+".join(map(str, sorted(pins))) + " shorted"
        uniq.append(f)
    return "fail", "; ".join(uniq)


# ------------------------------------------------------------------ check entry point
def check(cfg, cancel=None):
    if MOCK:
        pair_ohms, live = mock.wiremap_pairs(), [0.0] * 8
        time.sleep(1.5)
    else:
        s = settings(cfg)
        try:
            hw = Hardware(s)
        except (OSError, ImportError) as e:
            return result("info", "Wiremap adapter not found (ADS1115 not answering on I2C). "
                          "Build it from hardware/wiremap/README.md, and enable I2C.", Error=str(e))
        pair_ohms, live = measure(hw, s, cancel)
        if pair_ohms is None:
            return result("fail", "Voltage on the cable - this is a live or PoE port. Unplug it: "
                          "the wiremap port is only for unpowered cable runs.",
                          **{f"Pin {k + 1}": f"{v} V" for k, v in enumerate(live)})
    remote = settings(cfg)["remote"]
    rows = analyse(pair_ohms, remote)
    status, summary = verdict(rows)
    details = {}
    for r in rows:
        if r["state"] in ("ok", "crossed"):
            details[f"Pin {r['pin']}"] = f"→ far pin {r['far']}" + ("" if r["state"] == "ok" else "  ✗")
        elif r["state"] == "short":
            details[f"Pin {r['pin']}"] = f"shorted to {', '.join(map(str, r['partners']))}"
        else:
            details[f"Pin {r['pin']}"] = r["state"] + (f" ({r['ohms']} Ω)" if r["ohms"] else "")
    return result(status, summary, map=rows, **details)
