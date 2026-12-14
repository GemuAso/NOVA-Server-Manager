import asyncio
import json
import os
import tempfile
import unittest
from http.cookies import SimpleCookie
from pathlib import Path
from unittest.mock import patch

from nova.api import main
from nova.core.security import AuthStore, AuditLog, AuthenticationError


def asgi_request(method, path, *, body=None, headers=None, cookies=None):
    payload = json.dumps(body).encode() if body is not None else b""
    request_headers = [(b"host", b"testserver"), (b"content-length", str(len(payload)).encode())]
    if body is not None:
        request_headers.append((b"content-type", b"application/json"))
    for key, value in (headers or {}).items():
        request_headers.append((key.lower().encode(), value.encode()))
    if cookies:
        request_headers.append((b"cookie", "; ".join(f"{key}={value}" for key, value in cookies.items()).encode()))
    sent = []
    received = False

    async def receive():
        nonlocal received
        if not received:
            received = True
            return {"type": "http.request", "body": payload, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http", "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1", "method": method, "scheme": "http",
        "path": path, "raw_path": path.encode(), "query_string": b"",
        "root_path": "", "headers": request_headers,
        "client": ("127.0.0.1", 43210), "server": ("testserver", 80),
    }
    asyncio.run(main.app(scope, receive, send))
    start = next(item for item in sent if item["type"] == "http.response.start")
    response_body = b"".join(item.get("body", b"") for item in sent if item["type"] == "http.response.body")
    response_headers = [(key.decode().lower(), value.decode()) for key, value in start["headers"]]
    parsed = json.loads(response_body) if response_body and "application/json" in dict(response_headers).get("content-type", "") else response_body
    return start["status"], response_headers, parsed


def response_cookies(headers):
    values = {}
    for name, value in headers:
        if name == "set-cookie":
            parsed = SimpleCookie()
            parsed.load(value)
            for key, morsel in parsed.items():
                values[key] = {"value": morsel.value, "httponly": bool(morsel["httponly"]),
                               "secure": bool(morsel["secure"]), "samesite": morsel["samesite"],
                               "max-age": morsel["max-age"]}
    return values


class ApiAuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = Path(self.temp_dir.name) / "security.sqlite3"
        self.store = AuthStore(self.db_path)
        self.admin = self.store.create_first_admin("admin.user", "correct horse battery 42")
        self.env = patch.dict(os.environ, {"NOVA_AUTH_DB": str(self.db_path), "NOVA_COOKIE_SECURE": "0"})
        self.env.start()
        self.addCleanup(self.env.stop)
        main._auth_store_for.cache_clear()
        main._audit_log_for.cache_clear()
        self.addCleanup(main._auth_store_for.cache_clear)
        self.addCleanup(main._audit_log_for.cache_clear)

    def csrf(self):
        status, headers, payload = asgi_request("GET", "/api/auth/csrf")
        self.assertEqual(status, 200)
        cookie = response_cookies(headers)[main.CSRF_COOKIE]["value"]
        return cookie, payload["csrf_token"]

    def test_auth_status_and_read_api_require_valid_session_when_configured(self):
        status, _, payload = asgi_request("GET", "/api/auth/status")
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"enabled": True, "bootstrap_required": False})
        status, _, _ = asgi_request("GET", "/api/system")
        self.assertEqual(status, 401)
        token = self.store.login("admin.user", "correct horse battery 42")
        with patch.object(main, "get_system_info", return_value={"hostname": "test"}):
            status, _, payload = asgi_request("GET", "/api/system", cookies={main.SESSION_COOKIE: token})
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"hostname": "test"})

    def test_viewer_session_uses_explicit_read_permissions(self):
        viewer = self.store.create_user("read.viewer", "viewer secure password 42", "viewer")
        token = self.store.login("read.viewer", "viewer secure password 42")
        with patch.object(main, "get_system_info", return_value={"hostname": "viewer-test"}), \
             patch.object(main, "list_containers", return_value={"containers": []}), \
             patch.object(main, "require_permission", wraps=main.require_permission) as permission_check:
            status, _, payload = asgi_request("GET", "/api/system", cookies={main.SESSION_COOKIE: token})
            self.assertEqual(status, 200)
            self.assertEqual(payload, {"hostname": "viewer-test"})
            status, _, payload = asgi_request("GET", "/api/docker", cookies={main.SESSION_COOKIE: token})
            self.assertEqual(status, 200)
            self.assertEqual(payload, {"containers": []})
        self.assertTrue(any(call.args == (viewer, "system.read") for call in permission_check.call_args_list))
        self.assertTrue(any(call.args == (viewer, "docker.read") for call in permission_check.call_args_list))
    def test_login_requires_csrf_and_sets_httponly_session_cookie(self):
        status, _, _ = asgi_request("POST", "/api/auth/login", body={"username": "admin.user", "password": "correct horse battery 42"})
        self.assertEqual(status, 403)
        csrf_cookie, csrf_header = self.csrf()
        status, headers, payload = asgi_request(
            "POST", "/api/auth/login", body={"username": "admin.user", "password": "correct horse battery 42"},
            headers={main.CSRF_HEADER: csrf_header, "origin": "http://testserver"},
            cookies={main.CSRF_COOKIE: csrf_cookie},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["role"], "admin")
        session = response_cookies(headers)[main.SESSION_COOKIE]
        self.assertTrue(session["httponly"])
        self.assertEqual(session["samesite"].lower(), "strict")
        self.assertFalse(session["secure"])
        self.assertNotIn("token", payload)

    def test_login_rejects_cross_origin_csrf_request(self):
        csrf_cookie, csrf_header = self.csrf()
        status, _, _ = asgi_request(
            "POST", "/api/auth/login", body={"username": "admin.user", "password": "correct horse battery 42"},
            headers={main.CSRF_HEADER: csrf_header, "origin": "https://attacker.invalid"},
            cookies={main.CSRF_COOKIE: csrf_cookie},
        )
        self.assertEqual(status, 403)

    def test_login_rate_limit_returns_429_after_five_invalid_attempts(self):
        csrf_cookie, csrf_header = self.csrf()
        request_headers = {main.CSRF_HEADER: csrf_header, "origin": "http://testserver"}
        request_cookies = {main.CSRF_COOKIE: csrf_cookie}
        for _ in range(5):
            status, _, _ = asgi_request(
                "POST", "/api/auth/login", body={"username": "admin.user", "password": "wrong password value"},
                headers=request_headers, cookies=request_cookies,
            )
            self.assertEqual(status, 401)
        status, headers, _ = asgi_request(
            "POST", "/api/auth/login", body={"username": "admin.user", "password": "correct horse battery 42"},
            headers=request_headers, cookies=request_cookies,
        )
        self.assertEqual(status, 429)
        self.assertIn("retry-after", dict(headers))

    def test_login_rate_limit_aggregates_many_usernames_from_one_client(self):
        csrf_cookie, csrf_header = self.csrf()
        request_headers = {main.CSRF_HEADER: csrf_header, "origin": "http://testserver"}
        request_cookies = {main.CSRF_COOKIE: csrf_cookie}
        with patch.object(AuthStore, "login", side_effect=AuthenticationError("invalid credentials")):
            for attempt in range(20):
                status, headers, _ = asgi_request(
                    "POST", "/api/auth/login",
                    body={"username": f"random.user.{attempt}", "password": "wrong password value"},
                    headers=request_headers, cookies=request_cookies,
                )
                self.assertEqual(status, 401)
            self.assertIn("retry-after", dict(headers))
            status, headers, _ = asgi_request(
                "POST", "/api/auth/login",
                body={"username": "admin.user", "password": "correct horse battery 42"},
                headers=request_headers, cookies=request_cookies,
            )
            self.assertEqual(status, 429)
            self.assertIn("retry-after", dict(headers))
    def test_logout_revokes_session_and_clears_both_cookies(self):
        csrf_cookie, csrf_header = self.csrf()
        status, headers, _ = asgi_request(
            "POST", "/api/auth/login", body={"username": "admin.user", "password": "correct horse battery 42"},
            headers={main.CSRF_HEADER: csrf_header, "origin": "http://testserver"},
            cookies={main.CSRF_COOKIE: csrf_cookie},
        )
        self.assertEqual(status, 200)
        session = response_cookies(headers)[main.SESSION_COOKIE]["value"]
        status, headers, payload = asgi_request(
            "POST", "/api/auth/logout",
            headers={main.CSRF_HEADER: csrf_header, "origin": "http://testserver"},
            cookies={main.CSRF_COOKIE: csrf_cookie, main.SESSION_COOKIE: session},
        )
        self.assertEqual(status, 200)
        self.assertFalse(payload["authenticated"])
        cleared = response_cookies(headers)
        self.assertEqual(cleared[main.SESSION_COOKIE]["max-age"], "0")
        self.assertEqual(cleared[main.CSRF_COOKIE]["max-age"], "0")
        with self.assertRaises(Exception):
            self.store.authenticate(session)


if __name__ == "__main__":
    unittest.main()