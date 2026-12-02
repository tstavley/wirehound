# Run NetProbe on this PC with fake data (mock mode) for UI work.
# Needs Python 3.10+.  Then open http://127.0.0.1:8080
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path .venv)) {
    python -m venv .venv
    .\.venv\Scripts\python -m pip install --quiet fastapi uvicorn dnspython
}
$env:NETPROBE_MOCK = "1"
.\.venv\Scripts\python -m uvicorn netprobe.main:app --host 127.0.0.1 --port 8080 --reload
