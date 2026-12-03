"""NetProbe web API + touch UI.

Run:  python3 -m uvicorn netprobe.main:app --host 127.0.0.1 --port 8080
Dev on a PC (fake data):  set NETPROBE_MOCK=1 first.
"""
import os
import socket
import threading
import time

from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__, autotest, config, export, jobs, mailer, mock, power, thermal, updates
from .checks import ipconf, link, reach, sweep, tools, wiremap
from .sysrun import MOCK, run

app = FastAPI(title="NetProbe", version=__version__)
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

# Jobs that take over the test port - only one at a time.
EXCLUSIVE = ("autotest", "cable", "blink", "iperf", "sweep")


def _guard():
    busy = [j for k in EXCLUSIVE for j in jobs.running(k)]
    if busy:
        raise HTTPException(409, f"{busy[0].kind} is already running")


def _single(job, title, fn):
    """Wrap a one-result tool as a job with one step."""
    job.add_step(job.kind, title)
    job.step(job.kind)["status"] = "running"
    res = fn()
    job.set_step(job.kind, res)
    job.summary["overall"] = res["status"]
    job.summary["text"] = res["summary"]



# ------------------------------------------------------------------ background upkeep
def _keep_maker_list_fresh():
    """Hourly: if the MAC maker list is missing or over 30 days old and the internet is
    reachable, download a fresh one. Offline, it just tries again next hour."""
    time.sleep(60)                               # let the network come up after boot
    while True:
        try:
            if sweep.oui_stale(30) and sweep.online():
                sweep.update_oui()
        except Exception:
            pass                                 # IEEE down, disk full...: try again later
        time.sleep(3600)


@app.on_event("startup")
def _start_upkeep():
    if not MOCK:
        threading.Thread(target=_keep_maker_list_fresh, daemon=True).start()

# ------------------------------------------------------------------ status
@app.get("/api/status")
def status():
    cfg = config.load()
    iface = cfg["interface"]
    st = link.status(iface)
    ip = ipconf.current(iface) if st.get("link") else {}
    return {
        "version": __version__, "mock": MOCK, "hostname": socket.gethostname(), "time": time.time(),
        "interface": iface, "link": st, "ip": ip,
        "busy": [j.kind for j in jobs.running()],
        "battery": mock.battery() if MOCK else power.read_state(),
        "thermal": mock.thermal() if MOCK else thermal.status(cfg),
        "updates": updates.status(),
    }


@app.get("/api/settings")
def get_settings():
    return config.load()


@app.put("/api/settings")
def put_settings(payload: dict = Body(...)):
    return config.save(payload)


# ------------------------------------------------------------------ tests
@app.post("/api/autotest")
def start_autotest():
    _guard()
    cfg = config.load()
    job = jobs.start("autotest", lambda j: autotest.run(j, cfg), save=True)
    return {"job_id": job.id}


@app.post("/api/ping")
def start_ping(payload: dict = Body(...)):
    host = str(payload.get("host", "")).strip()
    if not host:
        raise HTTPException(400, "host is required")
    mode = payload.get("mode", "icmp")
    port = int(payload.get("port") or 443)
    count = max(1, min(int(payload.get("count") or 10), 1000))
    iface = config.load()["interface"]

    def fn(job):
        job.summary.update(host=host, mode=mode, port=port if mode == "tcp" else None)
        ip, dns_ms = reach.resolve(host)
        if not ip:
            job.line(f"Cannot resolve {host}")
            job.summary["overall"] = "fail"
            return
        if dns_ms:
            job.line(f"{host} → {ip} ({dns_ms} ms DNS)")
        rtts = []
        for i in range(count):
            if job.cancel.is_set():
                break
            t0 = time.time()
            if mode == "tcp":
                ms, why = reach.tcp_connect(ip, port, iface)
                job.line(f"#{i + 1}  {ip}:{port}  " + (f"{ms} ms" if ms is not None else why))
            else:
                ms = reach.ping_once(ip, iface)
                job.line(f"#{i + 1}  {ip}  " + (f"{ms} ms" if ms is not None else "timeout"))
            rtts.append(ms)
            job.summary["stats"] = reach.stats(rtts)
            time.sleep(max(0.0, 1.0 - (time.time() - t0)))
        st = reach.stats(rtts)
        job.summary["overall"] = "fail" if st["received"] == 0 else ("warn" if st["loss_pct"] > 0 else "pass")

    job = jobs.start("ping", fn, params={"host": host, "mode": mode, "port": port, "count": count})
    return {"job_id": job.id}


@app.post("/api/iperf")
def start_iperf(payload: dict = Body(default={})):
    _guard()
    cfg = config.load()
    server = str(payload.get("server") or cfg["iperf_server"]).strip()
    if not server:
        raise HTTPException(400, "Set an iPerf server first")
    port = int(payload.get("port") or cfg["iperf_port"])
    duration = max(1, min(int(payload.get("duration") or cfg["iperf_duration_s"]), 60))
    src = (ipconf.current(cfg["interface"]).get("ipv4") or "").split("/")[0] or None
    job = jobs.start("iperf", lambda j: _single(j, "iPerf3", lambda: tools.iperf(j, server, port, duration, src)),
                     params={"server": server, "port": port, "duration": duration}, save=True)
    return {"job_id": job.id}


@app.post("/api/cable")
def start_cable():
    _guard()
    iface = config.load()["interface"]
    job = jobs.start("cable", lambda j: _single(j, "Cable test", lambda: tools.cable_test(iface)), save=True)
    return {"job_id": job.id}


@app.post("/api/wiremap")
def start_wiremap():
    if jobs.running("wiremap"):
        raise HTTPException(409, "wiremap is already running")
    cfg = config.load()
    job = jobs.start("wiremap", lambda j: _single(j, "Wiremap", lambda: wiremap.check(cfg, j.cancel)), save=True)
    return {"job_id": job.id}


@app.post("/api/blink")
def start_blink(payload: dict = Body(default={})):
    _guard()
    iface = config.load()["interface"]
    seconds = max(4, min(int(payload.get("seconds") or 20), 120))
    mode = payload.get("mode") if payload.get("mode") in ("speed", "flap", "traffic") else "speed"
    gw = ipconf.current(iface).get("gateway") if mode == "traffic" else None
    job = jobs.start("blink", lambda j: _single(j, "Blink port", lambda: tools.blink(j, iface, seconds, mode, gw)),
                     params={"seconds": seconds, "mode": mode})
    return {"job_id": job.id}


@app.post("/api/sweep")
def start_sweep(payload: dict = Body(default={})):
    """Ping sweep + MAC collector. subnet: e.g. 192.168.1.0/24; empty = the test port's own subnet."""
    _guard()
    iface = config.load()["interface"]
    cidr = str(payload.get("subnet") or "").strip() or None
    names = bool(payload.get("names", True))
    try:
        net, _ = sweep.target(iface, cidr)          # check it now, so a bad subnet is a clear 400
    except ValueError as e:
        raise HTTPException(400, str(e))
    job = jobs.start("sweep", lambda j: _single(j, "Ping sweep", lambda: sweep.sweep(j, iface, cidr, names)),
                     params={"subnet": str(net), "names": names}, save=True)
    return {"job_id": job.id}


@app.get("/api/sweep/default")
def sweep_default():
    """The subnet a sweep would use right now (shown in the box before you start)."""
    try:
        net, our_ip = sweep.target(config.load()["interface"])
        return {"subnet": str(net), "ip": str(our_ip) if our_ip else None}
    except ValueError as e:
        return {"subnet": None, "error": str(e)}


@app.get("/api/sweep/oui")
def sweep_oui():
    """Which MAC maker list the sweep uses."""
    return sweep.oui_info()


@app.post("/api/sweep/oui")
def sweep_oui_update():
    """Download the current IEEE maker list (needs internet)."""
    try:
        return sweep.update_oui()
    except Exception as e:
        raise HTTPException(502, f"Couldn't download the maker list: {e}")


# ------------------------------------------------------------------ jobs & results
@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(404, "No such job")
    return job.to_dict()


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(404, "No such job")
    job.cancel.set()
    return {"ok": True}


@app.get("/api/results")
def list_results(limit: int = 50):
    return jobs.list_results(limit)


@app.get("/api/results/{name}")
def get_result(name: str):
    try:
        return jobs.load_result(name)
    except (OSError, ValueError):
        raise HTTPException(404, "No such result")


# ------------------------------------------------------------------ export (sweep results)
def _sweep_result(name):
    try:
        job = jobs.load_result(name)
    except (OSError, ValueError):
        raise HTTPException(404, "No such result")
    if job.get("kind") != "sweep":
        raise HTTPException(400, "Only ping sweeps can be exported to CSV")
    return job


@app.get("/api/results/{name}/csv")
def result_csv(name: str):
    job = _sweep_result(name)
    return Response(export.sweep_csv(job).encode("utf-8-sig"), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{export.csv_name(job)}"'})


@app.get("/api/usb")
def usb_list():
    return export.usb_drives()


@app.post("/api/results/{name}/usb")
def result_to_usb(name: str):
    try:
        return export.save_to_usb(_sweep_result(name))
    except (OSError, ValueError) as e:
        raise HTTPException(400, str(e))


@app.post("/api/results/{name}/email")
def result_email(name: str, payload: dict = Body(default={})):
    job = _sweep_result(name)
    s = job.get("summary", {})
    hosts = s.get("hosts", [])
    when = time.strftime("%d %b %Y %H:%M", time.localtime(job.get("started") or time.time()))
    dups = s.get("duplicates") or []
    body = "\n".join([
        f"WireHound ping sweep of {s.get('network', '?')} on {when}",
        "",
        f"Devices found:   {len(hosts)}",
        f"With a MAC:      {sum(1 for r in hosts if r.get('mac'))}",
        f"Duplicate IPs:   {', '.join(dups) if dups else 'none'}",
        f"Sweep took:      {s.get('seconds', '?')} s",
        "",
        "The full list (IP, MAC, maker, ping, hostname) is attached as a CSV file.",
        "",
        f"-- sent by {socket.gethostname()}",
    ])
    try:
        to = mailer.send(f"WireHound sweep: {len(hosts)} devices on {s.get('network', '?')} ({when})", body,
                         [(export.csv_name(job), export.sweep_csv(job), "text/csv")], payload.get("to"))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True, "to": to}


# ------------------------------------------------------------------ email settings
@app.get("/api/email")
def email_get():
    return mailer.public()                      # never includes the password


@app.put("/api/email")
def email_put(payload: dict = Body(...)):
    try:
        return mailer.save(payload)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/email/test")
def email_test():
    try:
        to = mailer.send("WireHound test email", f"Email from {socket.gethostname()} works.\n"
                         "Sweep results will arrive like this, with the CSV attached.")
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True, "to": to}


# ------------------------------------------------------------------ power
@app.post("/api/power")
def power_action(payload: dict = Body(...)):      # not "power": that name is the battery module imported above
    action = payload.get("action")
    if action not in ("shutdown", "reboot", "exit"):
        raise HTTPException(400, "action must be shutdown, reboot or exit")
    if MOCK:
        return {"ok": True, "mock": True}
    if action == "exit":
        # close only the full-screen kiosk browser (its own profile dir); the service keeps running
        threading.Timer(0.5, lambda: run(["pkill", "-f", "netprobe-kiosk"], timeout=5)).start()
        return {"ok": True}
    run(["systemctl", "poweroff" if action == "shutdown" else "reboot"], timeout=5)
    return {"ok": True}


# ------------------------------------------------------------------ UI
@app.middleware("http")
async def _no_stale_ui(request, call_next):
    """Make the browser re-check UI files every load, so updates show up without a cache clear."""
    resp = await call_next(request)
    if request.url.path.startswith("/static/"):
        resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"), headers={"Cache-Control": "no-cache"})


app.mount("/static", StaticFiles(directory=STATIC), name="static")
