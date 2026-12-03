"""Automatic Raspberry Pi OS updates (unattended-upgrades): what happened, and whether a reboot
is needed to finish. The updates themselves are run by the system, set up by install.sh:
daily via apt's own timers, and also as soon as a network connection comes up (a
NetworkManager hook). They never reboot the Pi by themselves."""
import os
import time

from .sysrun import MOCK

REBOOT_FLAG = "/var/run/reboot-required"
REBOOT_PKGS = "/var/run/reboot-required.pkgs"
UU_LOG = "/var/log/unattended-upgrades/unattended-upgrades.log"


def status():
    if MOCK:
        need = os.environ.get("NETPROBE_MOCK_REBOOT") == "1"
        return {"enabled": True, "reboot_required": need, "packages": ["linux-image-rpi-v8"] if need else [],
                "last_run": time.time() - 3 * 3600}
    pkgs = []
    try:
        with open(REBOOT_PKGS) as f:
            pkgs = sorted({line.strip() for line in f if line.strip()})
    except OSError:
        pass
    try:
        last = os.path.getmtime(UU_LOG)
    except OSError:
        last = None
    need = os.path.exists(REBOOT_FLAG)
    newer = newer_kernel()
    if newer:                                  # Raspberry Pi kernel packages don't always set the flag
        need = True
        pkgs = sorted(set(pkgs) | {f"kernel {newer}"})
    return {"enabled": os.path.exists("/etc/apt/apt.conf.d/52wirehound-updates"),
            "reboot_required": need, "packages": pkgs, "last_run": last}


def _ver(v):
    """'6.18.65+rpt-rpi-v8' -> (6, 18, 65) for comparing."""
    nums = []
    for part in v.split("+")[0].split("-")[0].split("."):
        nums.append(int(part) if part.isdigit() else 0)
    return tuple(nums)


def newer_kernel():
    """A kernel of the same flavour (e.g. rpi-v8) installed but not yet running, or None."""
    running = os.uname().release                 # e.g. 6.18.60+rpt-rpi-v8
    flavour = running.split("+", 1)[1] if "+" in running else None
    try:
        installed = [d for d in os.listdir("/lib/modules") if flavour is None or d.endswith("+" + flavour)]
    except OSError:
        return None
    newest = max(installed, key=_ver, default=None)
    return newest if newest and _ver(newest) > _ver(running) else None
