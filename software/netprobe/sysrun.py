"""Small helpers for running system tools, plus the mock switch."""
import json
import os
import platform
import shutil
import socket
import subprocess

# Mock mode: fake data so the UI can be developed on a PC without a Pi.
MOCK = os.environ.get("NETPROBE_MOCK") == "1" or platform.system() != "Linux"

SO_BINDTODEVICE = 25  # Linux socket option


def run(cmd, timeout=15):
    """Run a command, never raise on non-zero exit. Returns CompletedProcess."""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return subprocess.CompletedProcess(cmd, 127, "", f"{cmd[0]}: not installed")
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, "", f"{cmd[0]}: timed out after {timeout}s")


def run_json(cmd, timeout=15):
    p = run(cmd, timeout)
    if p.returncode != 0 or not p.stdout.strip():
        return None
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return None


def have(tool):
    return shutil.which(tool) is not None


def bind_to(sock, iface):
    """Force a socket out of the test interface (so Wi-Fi can't 'help')."""
    if MOCK or not iface:
        return
    try:
        sock.setsockopt(socket.SOL_SOCKET, SO_BINDTODEVICE, iface.encode())
    except OSError:
        pass  # needs root; fall back to routing table


def result(status, summary, **details):
    """Standard check result. status: pass | warn | fail | info | skip"""
    return {"status": status, "summary": summary, "details": details}
