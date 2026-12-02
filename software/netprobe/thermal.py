"""Pi processor temperature, throttling, and the optional case fan.

* status(cfg) is used by the web app: CPU temperature, whether the Pi is slowing itself down,
  and whether the fan is on.
* fan_loop() runs inside netprobe-power.service (as root): it switches the fan on a GPIO pin
  with on/off temperatures, so the fan only runs when it's needed.

With no fan GPIO set (the default), the fan is assumed to be wired straight to 5 V and is always on
whenever the Pi is running; nothing here switches it.
"""
import json
import logging
import os
import subprocess
import time

TEMP_PATH = "/sys/class/thermal/thermal_zone0/temp"
THROTTLED_PATH = "/sys/devices/platform/soc/soc:firmware/get_throttled"
FAN_STATE_PATH = os.environ.get("NETPROBE_FAN_STATE", "/run/netprobe/fan.json")
FAN_SAMPLE_S = 5

log = logging.getLogger("netprobe.thermal")


# ------------------------------------------------------------------ pure helpers (tested on a PC)
def cooling_settings(cfg):
    c = cfg.get("cooling", {})
    gpio = c.get("fan_gpio")
    on_c = float(c.get("fan_on_c", 60))
    off_c = min(float(c.get("fan_off_c", 50)), on_c - 2)   # keep a gap so the fan doesn't flicker
    return {"warn_c": float(c.get("warn_c", 75)), "fan_gpio": int(gpio) if gpio not in (None, "") else None,
            "fan_on_c": on_c, "fan_off_c": off_c}


def parse_throttled(text):
    """'throttled=0x50005' or '50005' -> flags. Bits: 0 under-voltage, 1 speed capped,
    2 throttled, 3 soft temperature limit; +16 = has happened since boot."""
    text = (text or "").strip().split("=")[-1]
    try:
        v = int(text, 16)
    except ValueError:
        return None
    return {"undervolt": bool(v & 0x1), "capped": bool(v & 0x2), "throttled": bool(v & 0x4),
            "soft_limit": bool(v & 0x8), "throttled_since_boot": bool(v & 0x40000),
            "undervolt_since_boot": bool(v & 0x10000)}


def judge(temp_c, flags, s):
    """-> (level, text). level: ok | warm | hot"""
    flags = flags or {}
    if flags.get("throttled") or flags.get("capped") or (temp_c is not None and temp_c >= 80):
        return "hot", "Pi is too hot and is slowing itself down. Tests may read slow. Let it cool or fit the fan."
    if flags.get("undervolt"):
        return "warm", "Pi power supply voltage is low. Check the battery and charger."
    if temp_c is not None and temp_c >= s["warn_c"]:
        return "warm", f"Pi is getting hot ({temp_c:.0f} °C)."
    return "ok", ""


class Fan:
    """On above fan_on_c, off below fan_off_c (hysteresis)."""

    def __init__(self):
        self.on = False

    def update(self, temp_c, s):
        if temp_c is None:
            self.on = True               # can't read the temperature: fail safe, run the fan
        elif temp_c >= s["fan_on_c"]:
            self.on = True
        elif temp_c <= s["fan_off_c"]:
            self.on = False
        return self.on


# ------------------------------------------------------------------ hardware
def read_temp():
    try:
        with open(TEMP_PATH) as f:
            return round(int(f.read().strip()) / 1000, 1)
    except (OSError, ValueError):
        return None


def read_throttled():
    try:
        with open(THROTTLED_PATH) as f:
            return parse_throttled(f.read())
    except OSError:
        pass
    try:
        p = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True, timeout=2)
        return parse_throttled(p.stdout)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None


def read_fan_state():
    try:
        with open(FAN_STATE_PATH, encoding="utf-8") as f:
            st = json.load(f)
        if time.time() - st.get("time", 0) < 30:
            return st
    except (OSError, ValueError):
        pass
    return None


def status(cfg):
    s = cooling_settings(cfg)
    temp, flags = read_temp(), read_throttled()
    level, text = judge(temp, flags, s)
    fan = read_fan_state()
    return {"present": temp is not None, "cpu_c": temp, "level": level, "text": text, "flags": flags or {},
            "warn_c": s["warn_c"], "fan_controlled": s["fan_gpio"] is not None,
            "fan_on": fan.get("on") if fan else None}


def fan_loop(stop, load_cfg, pin_set):
    """Runs in netprobe-power.service. load_cfg() -> settings, pin_set(pin, high)."""
    fan, last_pin = Fan(), None
    while not stop.is_set():
        s = cooling_settings(load_cfg())
        pin = s["fan_gpio"]
        if last_pin is not None and pin != last_pin:
            pin_set(last_pin, False)                     # pin changed in settings: release the old one
        if pin is not None:
            on = fan.update(read_temp(), s)
            pin_set(pin, on)
            try:
                os.makedirs(os.path.dirname(FAN_STATE_PATH), exist_ok=True)
                tmp = FAN_STATE_PATH + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump({"time": time.time(), "on": on, "gpio": pin}, f)
                os.replace(tmp, FAN_STATE_PATH)
            except OSError as e:
                log.error("Can't write fan state: %s", e)
        last_pin = pin
        stop.wait(FAN_SAMPLE_S)
