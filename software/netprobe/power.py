"""Geekworm X728 battery monitor and safe shutdown (runs as its own service).

    sudo python3 -m netprobe.power          (installed as netprobe-power.service)

What it does:
  * Reads the X728 fuel gauge over I2C (address 0x36): battery voltage and percentage.
  * Reads the power-loss pin (GPIO6) to tell charger connected / on battery.
  * Writes the state to /run/netprobe/power.json every few seconds; the web app shows it.
  * Tells the X728 the Pi has booted (GPIO12 high).
  * Watches the X728's shutdown line (GPIO5): a short pulse from the button = reboot,
    a long one = shut down.
  * Low battery: when on battery and the charge stays at or below the shutdown level,
    it warns on screen for a grace period, then asks the X728 for a power-off
    (GPIO26 held high for 4 s, as Geekworm's own script does). The X728 then signals
    GPIO5, the Pi shuts down cleanly, and the X728 cuts the power so the cells don't
    run flat. If the X728 doesn't respond, it shuts the Pi down directly.

It also switches the optional case fan by temperature, if a fan GPIO is set (see thermal.py).

Pins (BCM numbers) are from Geekworm's X728 V2.x wiki. Don't run Geekworm's own
x728 scripts as well, or both will fight over the same pins.
"""
import json
import logging
import os
import struct
import subprocess
import threading
import time

from . import config, thermal

STATE_PATH = os.environ.get("NETPROBE_POWER_STATE", "/run/netprobe/power.json")
STALE_S = 30            # the app ignores a state file older than this

I2C_BUS = 1
GAUGE_ADDR = 0x36       # MAX1704x fuel gauge on the X728
REG_VCELL = 0x02
REG_SOC = 0x04

PIN_SHUTDOWN = 5        # X728 -> Pi: shut down / reboot request (pulse)
PIN_PLD = 6             # X728 -> Pi: high = charger / mains power lost
PIN_BOOT = 12           # Pi -> X728: high = Pi is up
PIN_SOFT_OFF = 26       # Pi -> X728: hold high ~4 s = power off (V2.x)

REBOOT_PULSE_MS = (200, 600)   # shorter is noise, longer is shut down
SOFT_OFF_HOLD_S = 4
SAMPLE_S = 5

log = logging.getLogger("netprobe.power")


# ------------------------------------------------------------------ pure helpers (tested on a PC)
def decode_word(raw):
    """SMBus returns the register little-endian; the gauge sends it big-endian."""
    return struct.unpack("<H", struct.pack(">H", raw & 0xFFFF))[0]


def gauge_voltage(raw):
    return round(decode_word(raw) * 1.25 / 1000 / 16, 3)


def gauge_percent(raw):
    return round(max(0.0, min(100.0, decode_word(raw) / 256)), 1)


def parse_pinctrl(text):
    """`pinctrl get 5` -> ' 5: ip    pd | lo // GPIO5 = input'. Returns 1, 0 or None."""
    if "|" not in text:
        return None
    level = text.split("|", 1)[1].split()[0].strip().lower()
    return {"hi": 1, "lo": 0}.get(level)


def battery_settings(cfg):
    b = cfg.get("battery", {})
    return {
        "warn_pct": float(b.get("warn_pct", 20)),
        "shutdown_pct": float(b.get("shutdown_pct", 5)),
        "shutdown_v": float(b.get("shutdown_v", 3.2)),
        "grace_s": max(10, int(b.get("grace_s", 30))),
        "auto_shutdown": bool(b.get("auto_shutdown", True)),
    }


class Policy:
    """Decides when to warn and when to shut down. Feed it one reading at a time."""

    CONFIRM = 3        # readings in a row below the limit before acting (ignores dips under load)

    def __init__(self):
        self.low_count = 0
        self.deadline = None

    def update(self, reading, s, now):
        """reading: {'percent','voltage','on_battery'}. Returns (level, seconds_left or None, reason).
        level: ok | low | critical | shutdown"""
        pct, volts, on_batt = reading["percent"], reading["voltage"], reading["on_battery"]
        empty = pct <= s["shutdown_pct"] or volts <= s["shutdown_v"]
        if not on_batt or not empty or not s["auto_shutdown"]:
            self.low_count, self.deadline = 0, None
            if empty and on_batt:
                return "critical", None, "Battery empty (auto shutdown is off)"
            return ("low" if on_batt and pct <= s["warn_pct"] else "ok"), None, ""
        self.low_count += 1
        if self.low_count < self.CONFIRM:
            return "critical", None, "Battery nearly empty"
        if self.deadline is None:
            self.deadline = now + s["grace_s"]
        left = max(0, int(round(self.deadline - now)))
        reason = f"Battery {pct:.0f}% / {volts:.2f} V"
        return ("shutdown" if left == 0 else "critical"), left, reason


# ------------------------------------------------------------------ hardware
def _pinctrl(*args):
    try:
        p = subprocess.run(["pinctrl", *map(str, args)], capture_output=True, text=True, timeout=2)
        return p.stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""


def pin_get(pin):
    return parse_pinctrl(_pinctrl("get", pin))


def pin_set(pin, high):
    _pinctrl("set", pin, "op", "dh" if high else "dl")


class Gauge:
    def __init__(self):
        try:
            from smbus2 import SMBus
        except ImportError:
            from smbus import SMBus  # python3-smbus from Raspberry Pi OS
        self.bus = SMBus(I2C_BUS)

    def read(self):
        return {"voltage": gauge_voltage(self.bus.read_word_data(GAUGE_ADDR, REG_VCELL)),
                "percent": gauge_percent(self.bus.read_word_data(GAUGE_ADDR, REG_SOC))}


def write_state(state):
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, STATE_PATH)


def read_state():
    """For the web app. Returns {'present': False} when there's no fresh state."""
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        return {"present": False}
    if time.time() - st.get("time", 0) > STALE_S:
        return {"present": False, "stale": True}
    return st


def _systemctl(action):
    log.warning("systemctl %s", action)
    subprocess.run(["systemctl", action], timeout=30)


# ------------------------------------------------------------------ daemon
def watch_button(stop):
    """Geekworm's xPWR logic: time the high pulse on GPIO5."""
    while not stop.is_set():
        if pin_get(PIN_SHUTDOWN) != 1:
            time.sleep(0.05)
            continue
        start = time.monotonic()
        while pin_get(PIN_SHUTDOWN) == 1:
            if (time.monotonic() - start) * 1000 > REBOOT_PULSE_MS[1]:
                log.warning("X728 asked for shut down")
                _systemctl("poweroff")
                return
            time.sleep(0.02)
        if (time.monotonic() - start) * 1000 >= REBOOT_PULSE_MS[0]:
            log.warning("X728 asked for reboot")
            _systemctl("reboot")
            return


def soft_power_off():
    """Ask the X728 to shut everything down, like holding its button."""
    log.warning("Low battery: asking the X728 to power off")
    pin_set(PIN_SOFT_OFF, True)
    time.sleep(SOFT_OFF_HOLD_S)
    pin_set(PIN_SOFT_OFF, False)
    time.sleep(15)              # watch_button should have started the shutdown by now
    _systemctl("poweroff")      # fallback if the X728 didn't answer


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    # case fan control runs whether or not the X728 is found
    threading.Thread(target=thermal.fan_loop, args=(threading.Event(), config.load, pin_set), daemon=True).start()
    while True:
        try:
            gauge = Gauge()
            gauge.read()
            break
        except Exception as e:  # no I2C yet, no X728, or the gauge not answering: keep trying
            log.error("X728 fuel gauge not found on I2C bus %d at 0x%02x: %s", I2C_BUS, GAUGE_ADDR, e)
            write_state({"present": False, "time": time.time(), "error": str(e)})
            time.sleep(SAMPLE_S * 6)

    pin_set(PIN_BOOT, True)
    pin_set(PIN_SOFT_OFF, False)
    stop = threading.Event()
    threading.Thread(target=watch_button, args=(stop,), daemon=True).start()
    policy = Policy()
    log.info("X728 found, monitoring battery")

    while True:
        s = battery_settings(config.load())
        try:
            reading = gauge.read()
        except OSError as e:
            log.error("Gauge read failed: %s", e)
            time.sleep(SAMPLE_S)
            continue
        reading["on_battery"] = pin_get(PIN_PLD) == 1
        level, left, reason = policy.update(reading, s, time.monotonic())
        write_state({"present": True, "time": time.time(), **reading, "charging": not reading["on_battery"],
                     "level": level, "shutdown_in": left, "reason": reason, "warn_pct": s["warn_pct"],
                     "shutdown_pct": s["shutdown_pct"]})
        if level == "shutdown":
            soft_power_off()
            return
        time.sleep(SAMPLE_S if left is None else min(SAMPLE_S, max(1, left)))


if __name__ == "__main__":
    main()
