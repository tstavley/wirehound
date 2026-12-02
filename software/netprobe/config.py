"""Settings: defaults merged with a JSON file."""
import copy
import json
import os
import threading

from .sysrun import MOCK

_HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_PATH = os.environ.get(
    "NETPROBE_SETTINGS",
    os.path.join(_HERE, "..", "dev-data", "settings.json") if MOCK else "/etc/netprobe/settings.json",
)
RESULTS_DIR = os.environ.get(
    "NETPROBE_RESULTS",
    os.path.join(_HERE, "..", "dev-data", "results") if MOCK else "/var/lib/netprobe/results",
)

DEFAULTS = {
    "interface": "eth0",
    "expect_speed_mbps": 1000,     # warn if the link comes up slower
    "expect_vlan": None,           # warn if LLDP/CDP reports a different VLAN
    "lldp_wait_s": 35,             # how long AutoTest waits for LLDP/CDP (LLDP = 30 s, CDP = 60 s)
    "dns_names": ["google.com", "cloudflare.com"],
    "targets": [
        {"name": "Google DNS", "host": "8.8.8.8", "port": 53},
        {"name": "Cloudflare", "host": "1.1.1.1", "port": 443},
        {"name": "google.com", "host": "www.google.com", "port": 443},
    ],
    "iperf_server": "",
    "iperf_port": 5201,
    "iperf_duration_s": 5,
    "screensaver_min": 3,          # minutes without a touch before the screen saver; 0 = off
    "thresholds": {
        "dhcp_offer_ms": 1000,
        "dns_ms": 250,
        "gateway_ms": 20,
        "target_ms": 200,
    },
    # Geekworm X728 battery (used by netprobe-power.service)
    "battery": {
        "warn_pct": 20,            # badge turns amber at or below this, on battery
        "shutdown_pct": 5,         # shut down at or below this ...
        "shutdown_v": 3.2,         # ... or at or below this cell voltage
        "grace_s": 30,             # on-screen countdown before shutting down
        "auto_shutdown": True,
    },
    # Pi temperature warning and the optional case fan
    "cooling": {
        "warn_c": 75,              # amber warning at or above this CPU temperature
        "fan_gpio": None,          # None = fan wired straight to 5 V (always on). 14 = switched on GPIO14
        "fan_on_c": 60,            # switched fan: on at or above this ...
        "fan_off_c": 50,           # ... off at or below this
    },
    # DIY wiremap adapter (see hardware/wiremap/README.md). Lines are RJ45 pins 1..8.
    "wiremap": {
        "gpio": [17, 27, 22, 23, 24, 25, 16, 19],   # BCM pin driving each line
        "ads": [0x48, 0x49],                        # ADS1115: lines 1-4, lines 5-8
        "i2c_bus": 1,
        "rd_ohm": 2200,                             # drive resistor, GPIO -> sense node
        "rs_ohm": 4700,                             # protection resistor, sense node -> RJ45
        "remote_ohm": [1000, 1500, 2200, 3300, 4700, 6800, 10000, 15000],  # remote: pin n -> star
    },
}

_lock = threading.Lock()


def _merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load():
    with _lock:
        try:
            with open(SETTINGS_PATH, encoding="utf-8") as f:
                return _merge(DEFAULTS, json.load(f))
        except (FileNotFoundError, json.JSONDecodeError):
            return copy.deepcopy(DEFAULTS)


def save(new):
    merged = _merge(DEFAULTS, new)
    with _lock:
        os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
        tmp = SETTINGS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(merged, f, indent=2)
        os.replace(tmp, SETTINGS_PATH)
    return merged
