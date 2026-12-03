"""Exporting saved results: CSV text, and saving it to a USB stick plugged into the Pi."""
import csv
import io
import os
import time

from .sysrun import MOCK, run, run_json

CSV_COLUMNS = ["ip", "mac", "maker", "ping_ms", "hostname", "tags", "network", "swept_at"]


def sweep_csv(job):
    """One row per IP <-> MAC pair (an IP with two MACs, a conflict, gets two rows)."""
    s = job.get("summary", {})
    when = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(job.get("started") or time.time()))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")          # \r\n so Excel on Windows is happy
    w.writerow(CSV_COLUMNS)
    for r in s.get("hosts", []):
        macs = r.get("macs") or [r.get("mac")]
        makers = r.get("vendors") or [r.get("vendor")] * len(macs)
        for i, mac in enumerate(macs):
            w.writerow([r.get("ip"), mac or "", (makers[i] if i < len(makers) else "") or "",
                        "" if r.get("rtt") is None else r["rtt"], r.get("name") or "",
                        "; ".join(r.get("tags") or []), s.get("network", ""), when])
    return buf.getvalue()


def csv_name(job):
    net = (job.get("summary", {}).get("network") or "subnet").replace("/", "_")
    return f"wirehound-sweep-{net}-{time.strftime('%Y%m%d-%H%M', time.localtime(job.get('started') or time.time()))}.csv"


USB_FS = ("vfat", "exfat", "ntfs", "ntfs3", "ext4", "ext3", "ext2")
USB_MNT = "/run/netprobe/usb"        # where a stick is mounted just long enough to write the file


def usb_drives():
    """Partitions on USB sticks: [{'dev', 'label', 'mountpoint'}]. The desktop on the Pi is set
    not to auto-mount sticks, so most of the time these aren't mounted - save_to_usb does that."""
    if MOCK:
        demo = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dev-data", "usb-demo")
        os.makedirs(demo, exist_ok=True)
        return [{"dev": "demo", "label": "DEMO-USB", "mountpoint": demo}]
    out = []
    for disk in (run_json(["lsblk", "-J", "-p", "-o", "NAME,LABEL,FSTYPE,TRAN,MOUNTPOINT"]) or {}).get("blockdevices", []):
        if disk.get("tran") != "usb":
            continue
        for part in disk.get("children") or [disk]:          # a stick without a partition table is the disk itself
            if part.get("fstype") in USB_FS:
                out.append({"dev": part["name"], "label": part.get("label") or os.path.basename(part["name"]),
                            "mountpoint": part.get("mountpoint")})
    return out


def save_to_usb(job):
    """Write the CSV to the first USB stick. If it isn't mounted, mount it, write, and unmount
    again, so the stick can be pulled out as soon as this returns."""
    drives = usb_drives()
    if not drives:
        raise FileNotFoundError("No USB stick found - plug one into the Pi and try again")
    d = drives[0]
    mounted_here = False
    target = d["mountpoint"]
    if not target:
        os.makedirs(USB_MNT, exist_ok=True)
        p = run(["mount", d["dev"], USB_MNT], timeout=20)
        if p.returncode != 0:
            raise OSError(f"Couldn't open the USB stick: {(p.stderr or p.stdout).strip()[:120]}")
        target, mounted_here = USB_MNT, True
    try:
        path = os.path.join(target, csv_name(job))
        with open(path, "w", encoding="utf-8-sig", newline="") as f:   # BOM: Excel opens it as UTF-8
            f.write(sweep_csv(job))
            f.flush()
            os.fsync(f.fileno())
    finally:
        if mounted_here:
            run(["sync"], timeout=20)
            run(["umount", USB_MNT], timeout=20)
    return {"label": d["label"], "file": os.path.basename(path)}
