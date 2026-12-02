"""Background jobs: each test runs in a thread; the UI polls /api/jobs/{id}."""
import json
import os
import threading
import time
import traceback
import uuid

from . import config

_jobs = {}
_lock = threading.Lock()
_MAX_JOBS = 50


class Job:
    def __init__(self, kind, params=None):
        self.id = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
        self.kind = kind
        self.params = params or {}
        self.status = "running"      # running | done | error | cancelled
        self.steps = []              # ordered check results
        self.lines = []              # streaming output (ping etc.)
        self.summary = {}            # headline values for the UI
        self.error = None
        self.started = time.time()
        self.finished = None
        self.cancel = threading.Event()

    # --- step helpers -------------------------------------------------
    def add_step(self, key, title):
        step = {"key": key, "title": title, "status": "pending", "summary": "", "details": {}}
        self.steps.append(step)
        return step

    def step(self, key):
        return next(s for s in self.steps if s["key"] == key)

    def set_step(self, key, res):
        s = self.step(key)
        s.update(res)
        return s

    def line(self, text):
        self.lines.append(text)
        if len(self.lines) > 500:
            del self.lines[:100]

    def to_dict(self):
        return {
            "id": self.id, "kind": self.kind, "params": self.params, "status": self.status,
            "steps": self.steps, "lines": self.lines, "summary": self.summary,
            "error": self.error, "started": self.started, "finished": self.finished,
        }


def start(kind, fn, params=None, save=False):
    job = Job(kind, params)
    with _lock:
        _jobs[job.id] = job
        if len(_jobs) > _MAX_JOBS:
            for old in sorted(_jobs.values(), key=lambda j: j.started)[: len(_jobs) - _MAX_JOBS]:
                if old.status != "running":
                    _jobs.pop(old.id, None)

    def runner():
        try:
            fn(job)
            if job.status == "running":
                job.status = "cancelled" if job.cancel.is_set() else "done"
        except Exception as e:  # report, don't crash the server
            job.status = "error"
            job.error = f"{type(e).__name__}: {e}"
            job.line(traceback.format_exc())
        finally:
            job.finished = time.time()
            if save:
                save_result(job)

    threading.Thread(target=runner, daemon=True).start()
    return job


def get(job_id):
    return _jobs.get(job_id)


def running(kind=None):
    return [j for j in _jobs.values() if j.status == "running" and (kind is None or j.kind == kind)]


# --- saved results ("history") -------------------------------------------
def save_result(job):
    os.makedirs(config.RESULTS_DIR, exist_ok=True)
    path = os.path.join(config.RESULTS_DIR, f"{job.kind}-{job.id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(job.to_dict(), f, indent=1)


def list_results(limit=50):
    if not os.path.isdir(config.RESULTS_DIR):
        return []
    files = sorted((f for f in os.listdir(config.RESULTS_DIR) if f.endswith(".json")), reverse=True)
    out = []
    for name in files[:limit]:
        try:
            with open(os.path.join(config.RESULTS_DIR, name), encoding="utf-8") as f:
                d = json.load(f)
            out.append({"file": name, "id": d["id"], "kind": d["kind"], "status": d["status"],
                        "started": d["started"], "summary": d.get("summary", {})})
        except (OSError, ValueError, KeyError):
            continue
    return out


def load_result(name):
    name = os.path.basename(name)  # no path tricks
    with open(os.path.join(config.RESULTS_DIR, name), encoding="utf-8") as f:
        return json.load(f)
