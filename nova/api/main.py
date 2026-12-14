"""NOVA development API: read-only host visibility only."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from nova.core.collectors import get_network_info, get_system_info, get_systemd_services
from nova.core.docker import list_containers
from nova.core.network import get_network_diagnostics
from nova.core.systemd import get_service_logs, get_service_unit, list_service_units

app = FastAPI(
    title="NOVA Server Manager — Development",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
DASHBOARD_PATH = Path(__file__).with_name("dashboard.html")


@app.middleware("http")
async def no_store_headers(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "mode": "development-read-only",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/system")
def system():
    return get_system_info()


@app.get("/api/network")
def network():
    return get_network_info()


@app.get("/api/network/diagnostics")
def network_diagnostics():
    return get_network_diagnostics()


@app.get("/api/services")
def services():
    return get_systemd_services()


@app.get("/api/systemd/units")
def systemd_units(limit: int = 200, offset: int = 0):
    return list_service_units(limit=limit, offset=offset)


@app.get("/api/systemd/units/{unit}/logs")
def systemd_unit_logs(unit: str, lines: int = 100):
    try:
        return get_service_logs(unit, lines)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/systemd/units/{unit}")
def systemd_unit(unit: str):
    try:
        return get_service_unit(unit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/docker")
def docker():
    return list_containers()


@app.get("/api/overview")
def overview():
    return {
        "mode": "development-read-only",
        "system": get_system_info(),
        "network": get_network_info(),
        "systemd": get_systemd_services(),
        "docker": list_containers(),
    }


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return HTMLResponse(DASHBOARD_PATH.read_text(encoding="utf-8"))
