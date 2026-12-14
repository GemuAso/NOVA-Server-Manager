"""NOVA development API: read-only host visibility with optional session auth."""
from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
import os
from pathlib import Path
import secrets

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from nova.core.collectors import get_network_info, get_system_info, get_systemd_services
from nova.core.docker import list_containers
from nova.core.network import get_network_diagnostics
from nova.core.security import AuditLog, AuthenticationError, AuthStore, AuthorizationError, Principal, SecurityInputError, require_permission
from nova.core.systemd import get_service_logs, get_service_unit, list_service_units

app = FastAPI(title="NOVA Server Manager — Development", docs_url=None, redoc_url=None, openapi_url=None)
DASHBOARD_PATH = Path(__file__).with_name("dashboard.html")
SESSION_COOKIE = "nova_session"
CSRF_COOKIE = "nova_csrf"
CSRF_HEADER = "x-nova-csrf-token"
SESSION_SECONDS = 1800

class LoginPayload(BaseModel):
    username: str = Field(max_length=256)
    password: str = Field(max_length=1024)

@lru_cache(maxsize=4)
def _auth_store_for(db_path: str) -> AuthStore:
    return AuthStore(db_path)

@lru_cache(maxsize=4)
def _audit_log_for(db_path: str) -> AuditLog:
    return AuditLog(db_path)

def _auth_db_path() -> str | None:
    configured = os.environ.get("NOVA_AUTH_DB")
    return str(Path(configured).expanduser()) if configured else None

def _auth_store() -> AuthStore | None:
    path = _auth_db_path()
    return _auth_store_for(path) if path else None

def _audit_log() -> AuditLog | None:
    path = _auth_db_path()
    return _audit_log_for(path) if path else None

def _cookie_secure() -> bool:
    return os.environ.get("NOVA_COOKIE_SECURE", "true").strip().lower() not in {"0", "false", "no"}

def _client_key(request: Request) -> str:
    return request.client.host if request.client and request.client.host else "unknown"

def _audit_auth_event(actor: Principal | None, outcome: str, reason: str | None = None) -> None:
    audit = _audit_log()
    if audit is not None:
        audit.record(actor=actor, action="auth.logout" if reason == "logout" else "auth.login",
                     resource_type="session", resource_id="auth-session", outcome=outcome, reason_code=reason)

def _require_csrf(request: Request) -> None:
    cookie_token = request.cookies.get(CSRF_COOKIE)
    header_token = request.headers.get(CSRF_HEADER)
    if not cookie_token or not header_token or not secrets.compare_digest(cookie_token, header_token):
        raise HTTPException(status_code=403, detail="CSRF validation failed")
    origin = request.headers.get("origin")
    if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
        raise HTTPException(status_code=403, detail="Request origin is not allowed")

def require_api_permission(permission: str):
    def dependency(principal: Principal | None = Depends(get_current_principal)) -> Principal | None:
        if principal is None:
            return None  # Unconfigured loopback development mode remains read-only.
        try:
            require_permission(principal, permission)
        except AuthorizationError as exc:
            raise HTTPException(status_code=403, detail="Insufficient permissions") from exc
        return principal
    return dependency
def get_current_principal(request: Request) -> Principal | None:
    store = _auth_store()
    if store is None:
        return None  # Unconfigured development mode remains loopback-only and read-only.
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required")
    try:
        return store.authenticate(token)
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail="Authentication required") from exc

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
    return {"status": "ok", "mode": "development-read-only", "timestamp": datetime.now(timezone.utc).isoformat()}

@app.get("/api/auth/status")
def auth_status():
    store = _auth_store()
    if store is None:
        return {"enabled": False, "bootstrap_required": False}
    return {"enabled": True, "bootstrap_required": not store.has_users()}

@app.get("/api/auth/csrf")
def csrf_token(response: Response):
    if _auth_store() is None:
        raise HTTPException(status_code=503, detail="HTTP authentication is not configured")
    token = secrets.token_urlsafe(32)
    response.set_cookie(CSRF_COOKIE, token, max_age=SESSION_SECONDS, path="/api/auth",
                        secure=_cookie_secure(), httponly=False, samesite="strict")
    return {"csrf_token": token}

@app.post("/api/auth/login")
def login(payload: LoginPayload, request: Request, response: Response):
    store = _auth_store()
    if store is None:
        raise HTTPException(status_code=503, detail="HTTP authentication is not configured")
    _require_csrf(request)
    client_key = _client_key(request)
    blocked = max(
        store.login_blocked_seconds(payload.username, client_key),
        store.client_login_blocked_seconds(client_key),
    )
    if blocked:
        _audit_auth_event(None, "denied", "rate_limited")
        raise HTTPException(status_code=429, detail="Too many login attempts", headers={"Retry-After": str(blocked)})
    try:
        token = store.login(payload.username, payload.password, expires_in_seconds=SESSION_SECONDS)
    except (AuthenticationError, SecurityInputError):
        user_retry = store.record_login_failure(payload.username, client_key)
        client_retry = store.record_client_login_failure(client_key)
        retry_after = max(user_retry, client_retry)
        _audit_auth_event(None, "denied", "invalid_credentials")
        headers = {"Retry-After": str(retry_after)} if retry_after else None
        raise HTTPException(status_code=401, detail="Invalid credentials", headers=headers)
    store.clear_login_failures(payload.username, client_key)
    store.clear_client_login_failures(client_key)
    principal = store.authenticate(token)
    _audit_auth_event(principal, "success")
    response.set_cookie(SESSION_COOKIE, token, max_age=SESSION_SECONDS, path="/api",
                        secure=_cookie_secure(), httponly=True, samesite="strict")
    return {"authenticated": True, "username": principal.username, "role": principal.role}

@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    store = _auth_store()
    if store is None:
        raise HTTPException(status_code=503, detail="HTTP authentication is not configured")
    _require_csrf(request)
    token = request.cookies.get(SESSION_COOKIE)
    actor = None
    if token:
        try:
            actor = store.authenticate(token)
        except AuthenticationError:
            actor = None
        store.revoke_session(token)
    _audit_auth_event(actor, "success", "logout")
    response.delete_cookie(SESSION_COOKIE, path="/api", secure=_cookie_secure(), httponly=True, samesite="strict")
    response.delete_cookie(CSRF_COOKIE, path="/api/auth", secure=_cookie_secure(), httponly=False, samesite="strict")
    return {"authenticated": False}

@app.get("/api/auth/me")
def auth_me(principal: Principal | None = Depends(get_current_principal)):
    if principal is None:
        return {"authenticated": False}
    return {"authenticated": True, "username": principal.username, "role": principal.role}

@app.get("/api/system", dependencies=[Depends(require_api_permission("system.read"))])
def system(): return get_system_info()

@app.get("/api/network", dependencies=[Depends(require_api_permission("system.read"))])
def network(): return get_network_info()

@app.get("/api/network/diagnostics", dependencies=[Depends(require_api_permission("system.read"))])
def network_diagnostics(): return get_network_diagnostics()

@app.get("/api/services", dependencies=[Depends(require_api_permission("system.read"))])
def services(): return get_systemd_services()

@app.get("/api/systemd/units", dependencies=[Depends(require_api_permission("system.read"))])
def systemd_units(limit: int = 200, offset: int = 0): return list_service_units(limit=limit, offset=offset)

@app.get("/api/systemd/units/{unit}/logs", dependencies=[Depends(require_api_permission("system.read"))])
def systemd_unit_logs(unit: str, lines: int = 100):
    try: return get_service_logs(unit, lines)
    except ValueError as exc: raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.get("/api/systemd/units/{unit}", dependencies=[Depends(require_api_permission("system.read"))])
def systemd_unit(unit: str):
    try: return get_service_unit(unit)
    except ValueError as exc: raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.get("/api/docker", dependencies=[Depends(require_api_permission("docker.read"))])
def docker(): return list_containers()

@app.get("/api/overview", dependencies=[Depends(require_api_permission("system.read")), Depends(require_api_permission("docker.read"))])
def overview():
    return {"mode": "development-read-only", "system": get_system_info(), "network": get_network_info(),
            "systemd": get_systemd_services(), "docker": list_containers()}

@app.get("/", response_class=HTMLResponse)
def dashboard(): return HTMLResponse(DASHBOARD_PATH.read_text(encoding="utf-8"))
