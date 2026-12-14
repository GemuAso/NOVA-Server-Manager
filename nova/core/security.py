"""Authentication, role authorization and append-only audit primitives.

These primitives are intentionally not wired to the development API. A future
API integration must add secure cookie/CSRF handling and a separately verified
privileged helper before any administrative operation is exposed.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

_PASSWORD_ITERATIONS = 600_000
_PASSWORD_SALT_BYTES = 16
_SESSION_TOKEN_BYTES = 32
_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,64}$")
_SESSION_TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{40,128}$")
_IDENTIFIER_RE = re.compile(r"^[a-z][a-z0-9_.-]{1,95}$")
_ROLES = frozenset({"admin", "operator", "viewer"})
_OUTCOMES = frozenset({"success", "denied", "failure"})
_DUMMY_SALT = b"nova-auth-dummy!"
_DUMMY_HASH = hashlib.pbkdf2_hmac(
    "sha256", b"not-a-real-password", _DUMMY_SALT, _PASSWORD_ITERATIONS
)

_PERMISSION_ROLES = {
    "system.read": frozenset({"admin", "operator", "viewer"}),
    "docker.read": frozenset({"admin", "operator", "viewer"}),
    "docker.lifecycle": frozenset({"admin", "operator"}),
    "docker.restart_policy": frozenset({"admin", "operator"}),
    "docker.create": frozenset({"admin"}),
    "docker.compose": frozenset({"admin"}),
    "systemd.manage": frozenset({"admin"}),
    "network.manage": frozenset({"admin"}),
    "users.manage": frozenset({"admin"}),
    "audit.read": frozenset({"admin"}),
}


class AuthenticationError(Exception):
    """Credentials or session are invalid."""


class AuthorizationError(Exception):
    """The authenticated principal lacks the requested permission."""


class SecurityInputError(ValueError):
    """A security-sensitive input does not satisfy the local contract."""


@dataclass(frozen=True)
class Principal:
    user_id: int
    username: str
    role: str


@dataclass(frozen=True)
class AuditEvent:
    id: int
    occurred_at: str
    actor_user_id: int | None
    actor_username: str | None
    action: str
    resource_type: str
    resource_id: str
    outcome: str
    reason_code: str | None
    request_id: str | None


def _normalize_username(username: str) -> str:
    if not isinstance(username, str) or not _USERNAME_RE.fullmatch(username):
        raise SecurityInputError("Username must be 3–64 safe characters")
    return username.lower()


def _validate_password(password: str) -> str:
    if not isinstance(password, str) or not 12 <= len(password) <= 1024:
        raise SecurityInputError("Password must contain 12–1024 characters")
    return password


def _derive_password(
    password: str, salt: bytes, iterations: int = _PASSWORD_ITERATIONS
) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)


def _connect(db_path: str | Path) -> sqlite3.Connection:
    connection = sqlite3.connect(str(db_path), timeout=5.0)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


class AuthStore:
    """SQLite-backed users and opaque, revocable bearer sessions.

    Store only PBKDF2 password verifiers and SHA-256 hashes of random session
    tokens. The raw session token is returned once by login and never persisted.
    """

    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        with _connect(self.db_path) as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS nova_users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_salt BLOB NOT NULL,
                    password_hash BLOB NOT NULL,
                    password_iterations INTEGER NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('admin', 'operator', 'viewer')),
                    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS nova_sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES nova_users(id) ON DELETE CASCADE,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    revoked_at REAL
                );
                CREATE INDEX IF NOT EXISTS idx_nova_sessions_user
                    ON nova_sessions(user_id);
                CREATE TABLE IF NOT EXISTS nova_login_limits (
                    bucket_hash TEXT PRIMARY KEY,
                    failures INTEGER NOT NULL,
                    window_started_at REAL NOT NULL,
                    blocked_until REAL NOT NULL
                );
                """
            )

    def has_users(self) -> bool:
        with _connect(self.db_path) as connection:
            return connection.execute("SELECT 1 FROM nova_users LIMIT 1").fetchone() is not None

    @staticmethod
    def _login_bucket(username: str, client_key: str) -> str:
        if not isinstance(username, str) or not isinstance(client_key, str):
            raise SecurityInputError("Invalid login rate-limit key")
        material = f"{username.casefold()[:256]}:{client_key[:128]}"
        return hashlib.sha256(material.encode("utf-8")).hexdigest()

    def login_blocked_seconds(self, username: str, client_key: str, *, now: float | None = None) -> int:
        current = time.time() if now is None else now
        bucket = self._login_bucket(username, client_key)
        with _connect(self.db_path) as connection:
            row = connection.execute("SELECT blocked_until FROM nova_login_limits WHERE bucket_hash = ?", (bucket,)).fetchone()
        if row is None:
            return 0
        return max(0, int(float(row["blocked_until"]) - current + 0.999))

    def record_login_failure(self, username: str, client_key: str, *, now: float | None = None, max_attempts: int = 5, window_seconds: int = 900) -> int:
        if not isinstance(max_attempts, int) or not 1 <= max_attempts <= 20:
            raise SecurityInputError("Invalid login attempt limit")
        if not isinstance(window_seconds, int) or not 60 <= window_seconds <= 3600:
            raise SecurityInputError("Invalid login rate-limit window")
        current = time.time() if now is None else now
        bucket = self._login_bucket(username, client_key)
        with _connect(self.db_path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT failures, window_started_at FROM nova_login_limits WHERE bucket_hash = ?", (bucket,)).fetchone()
            if row is None or current - float(row["window_started_at"]) >= window_seconds:
                failures, window_started = 1, current
            else:
                failures, window_started = int(row["failures"]) + 1, float(row["window_started_at"])
            blocked_until = current + window_seconds if failures >= max_attempts else 0.0
            connection.execute("""INSERT INTO nova_login_limits (bucket_hash, failures, window_started_at, blocked_until)
                VALUES (?, ?, ?, ?) ON CONFLICT(bucket_hash) DO UPDATE SET
                failures=excluded.failures, window_started_at=excluded.window_started_at,
                blocked_until=excluded.blocked_until""", (bucket, failures, window_started, blocked_until))
        return max(0, int(blocked_until - current + 0.999))

    def clear_login_failures(self, username: str, client_key: str) -> None:
        bucket = self._login_bucket(username, client_key)
        with _connect(self.db_path) as connection:
            connection.execute("DELETE FROM nova_login_limits WHERE bucket_hash = ?", (bucket,))
    @staticmethod
    def _client_login_bucket(client_key: str) -> str:
        if not isinstance(client_key, str) or not client_key or len(client_key) > 128:
            raise SecurityInputError("Invalid login client key")
        return hashlib.sha256(f"client-only:{client_key}".encode("utf-8")).hexdigest()

    def client_login_blocked_seconds(self, client_key: str, *, now: float | None = None) -> int:
        current = time.time() if now is None else now
        bucket = self._client_login_bucket(client_key)
        with _connect(self.db_path) as connection:
            row = connection.execute("SELECT blocked_until FROM nova_login_limits WHERE bucket_hash = ?", (bucket,)).fetchone()
        if row is None:
            return 0
        return max(0, int(float(row["blocked_until"]) - current + 0.999))

    def record_client_login_failure(self, client_key: str, *, now: float | None = None, max_attempts: int = 20, window_seconds: int = 900) -> int:
        if not isinstance(max_attempts, int) or not 1 <= max_attempts <= 100:
            raise SecurityInputError("Invalid client login attempt limit")
        if not isinstance(window_seconds, int) or not 60 <= window_seconds <= 3600:
            raise SecurityInputError("Invalid client login rate-limit window")
        current = time.time() if now is None else now
        bucket = self._client_login_bucket(client_key)
        with _connect(self.db_path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT failures, window_started_at FROM nova_login_limits WHERE bucket_hash = ?", (bucket,)).fetchone()
            if row is None or current - float(row["window_started_at"]) >= window_seconds:
                failures, window_started = 1, current
            else:
                failures, window_started = int(row["failures"]) + 1, float(row["window_started_at"])
            blocked_until = current + window_seconds if failures >= max_attempts else 0.0
            connection.execute("""INSERT INTO nova_login_limits (bucket_hash, failures, window_started_at, blocked_until)
                VALUES (?, ?, ?, ?) ON CONFLICT(bucket_hash) DO UPDATE SET
                failures=excluded.failures, window_started_at=excluded.window_started_at,
                blocked_until=excluded.blocked_until""", (bucket, failures, window_started, blocked_until))
        return max(0, int(blocked_until - current + 0.999))

    def clear_client_login_failures(self, client_key: str) -> None:
        bucket = self._client_login_bucket(client_key)
        with _connect(self.db_path) as connection:
            connection.execute("DELETE FROM nova_login_limits WHERE bucket_hash = ?", (bucket,))

    def create_first_admin(self, username: str, password: str) -> Principal:
        """Create the sole initial administrator; fail if any account already exists.

        BEGIN IMMEDIATE serializes concurrent bootstrap attempts so only one
        process can observe an empty account table and create the first admin.
        """
        normalized = _normalize_username(username)
        valid_password = _validate_password(password)
        salt = secrets.token_bytes(_PASSWORD_SALT_BYTES)
        password_hash = _derive_password(valid_password, salt)
        created_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with _connect(self.db_path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT 1 FROM nova_users LIMIT 1"
            ).fetchone()
            if existing is not None:
                raise SecurityInputError("Initial administrator already exists")
            cursor = connection.execute(
                """
                INSERT INTO nova_users
                    (username, password_salt, password_hash, password_iterations, role, created_at)
                VALUES (?, ?, ?, ?, 'admin', ?)
                """,
                (normalized, salt, password_hash, _PASSWORD_ITERATIONS, created_at),
            )
            user_id = int(cursor.lastrowid)
        return Principal(user_id=user_id, username=normalized, role="admin")

    def create_user(self, username: str, password: str, role: str = "viewer") -> Principal:
        normalized = _normalize_username(username)
        valid_password = _validate_password(password)
        if not isinstance(role, str) or role not in _ROLES:
            raise SecurityInputError("Unsupported user role")
        salt = secrets.token_bytes(_PASSWORD_SALT_BYTES)
        password_hash = _derive_password(valid_password, salt)
        created_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        try:
            with _connect(self.db_path) as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO nova_users
                        (username, password_salt, password_hash, password_iterations, role, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (normalized, salt, password_hash, _PASSWORD_ITERATIONS, role, created_at),
                )
                user_id = int(cursor.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise SecurityInputError("Username already exists") from exc
        return Principal(user_id=user_id, username=normalized, role=role)

    def login(self, username: str, password: str, *, expires_in_seconds: int = 1800) -> str:
        password_is_valid = isinstance(password, str) and 12 <= len(password) <= 1024
        if not isinstance(password, str):
            password = ""
        try:
            normalized = _normalize_username(username)
        except SecurityInputError:
            normalized = ""
        with _connect(self.db_path) as connection:
            row = connection.execute(
                "SELECT * FROM nova_users WHERE username = ? COLLATE NOCASE",
                (normalized,),
            ).fetchone()

        if row is None:
            candidate = _derive_password(password[:1024], _DUMMY_SALT)
            hmac.compare_digest(candidate, _DUMMY_HASH)
            raise AuthenticationError("Invalid credentials")

        iterations = int(row["password_iterations"])
        if not 100_000 <= iterations <= 2_000_000:
            raise AuthenticationError("Invalid credentials")
        candidate = _derive_password(password[:1024], bytes(row["password_salt"]), iterations)
        valid = password_is_valid and hmac.compare_digest(candidate, bytes(row["password_hash"]))
        if not valid or not row["active"]:
            raise AuthenticationError("Invalid credentials")
        if not isinstance(expires_in_seconds, int) or not 60 <= expires_in_seconds <= 86400:
            raise SecurityInputError("Session lifetime must be between 60 and 86400 seconds")

        token = secrets.token_urlsafe(_SESSION_TOKEN_BYTES)
        token_hash = hashlib.sha256(token.encode("ascii")).hexdigest()
        now = time.time()
        with _connect(self.db_path) as connection:
            connection.execute(
                "INSERT INTO nova_sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                (token_hash, int(row["id"]), now, now + expires_in_seconds),
            )
        return token

    def authenticate(self, token: str) -> Principal:
        if not isinstance(token, str) or not _SESSION_TOKEN_RE.fullmatch(token):
            raise AuthenticationError("Invalid session")
        token_hash = hashlib.sha256(token.encode("ascii")).hexdigest()
        now = time.time()
        with _connect(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT u.id, u.username, u.role
                FROM nova_sessions s
                JOIN nova_users u ON u.id = s.user_id
                WHERE s.token_hash = ? AND s.revoked_at IS NULL
                    AND s.expires_at > ? AND u.active = 1
                """,
                (token_hash, now),
            ).fetchone()
        if row is None:
            raise AuthenticationError("Invalid session")
        return Principal(int(row["id"]), str(row["username"]), str(row["role"]))

    def revoke_session(self, token: str) -> bool:
        if not isinstance(token, str) or not _SESSION_TOKEN_RE.fullmatch(token):
            return False
        token_hash = hashlib.sha256(token.encode("ascii")).hexdigest()
        with _connect(self.db_path) as connection:
            cursor = connection.execute(
                "UPDATE nova_sessions SET revoked_at = ? WHERE token_hash = ? AND revoked_at IS NULL",
                (time.time(), token_hash),
            )
        return cursor.rowcount == 1

    def revoke_user_sessions(self, user_id: int) -> int:
        with _connect(self.db_path) as connection:
            cursor = connection.execute(
                "UPDATE nova_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL",
                (time.time(), user_id),
            )
        return cursor.rowcount

    def set_user_active(self, user_id: int, active: bool) -> None:
        if not isinstance(active, bool):
            raise SecurityInputError("Active state must be boolean")
        with _connect(self.db_path) as connection:
            cursor = connection.execute(
                "UPDATE nova_users SET active = ? WHERE id = ?",
                (int(active), user_id),
            )
            if cursor.rowcount != 1:
                raise SecurityInputError("User does not exist")
            if not active:
                connection.execute(
                    "UPDATE nova_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL",
                    (time.time(), user_id),
                )

    def change_password(self, user_id: int, new_password: str) -> int:
        valid_password = _validate_password(new_password)
        salt = secrets.token_bytes(_PASSWORD_SALT_BYTES)
        password_hash = _derive_password(valid_password, salt)
        with _connect(self.db_path) as connection:
            cursor = connection.execute(
                """
                UPDATE nova_users
                SET password_salt = ?, password_hash = ?, password_iterations = ?
                WHERE id = ?
                """,
                (salt, password_hash, _PASSWORD_ITERATIONS, user_id),
            )
            if cursor.rowcount != 1:
                raise SecurityInputError("User does not exist")
            revoke_cursor = connection.execute(
                "UPDATE nova_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL",
                (time.time(), user_id),
            )
        return revoke_cursor.rowcount


def require_permission(principal: Principal, permission: str) -> None:
    """Raise unless the principal's role is explicitly allowed."""
    allowed_roles = _PERMISSION_ROLES.get(permission)
    if allowed_roles is None or principal.role not in allowed_roles:
        raise AuthorizationError("Permission denied")


class AuditLog:
    """Append-only operational audit records; never accepts arbitrary detail blobs."""

    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        with _connect(self.db_path) as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS nova_audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    occurred_at TEXT NOT NULL,
                    actor_user_id INTEGER,
                    actor_username TEXT,
                    action TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    resource_id TEXT NOT NULL,
                    outcome TEXT NOT NULL CHECK (outcome IN ('success', 'denied', 'failure')),
                    reason_code TEXT,
                    request_id TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_nova_audit_time
                    ON nova_audit_events(id DESC);
                CREATE TRIGGER IF NOT EXISTS nova_audit_no_update
                BEFORE UPDATE ON nova_audit_events
                BEGIN SELECT RAISE(ABORT, 'audit events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS nova_audit_no_delete
                BEFORE DELETE ON nova_audit_events
                BEGIN SELECT RAISE(ABORT, 'audit events are append-only'); END;
                """
            )

    def record(
        self,
        *,
        actor: Principal | None,
        action: str,
        resource_type: str,
        resource_id: str,
        outcome: Literal["success", "denied", "failure"],
        reason_code: str | None = None,
        request_id: str | None = None,
    ) -> int:
        if not isinstance(action, str) or not _IDENTIFIER_RE.fullmatch(action):
            raise SecurityInputError("Invalid audit action")
        if not isinstance(resource_type, str) or not _IDENTIFIER_RE.fullmatch(resource_type):
            raise SecurityInputError("Invalid audit resource type")
        if not isinstance(resource_id, str) or not 1 <= len(resource_id) <= 256 or any(
            ord(char) < 32 for char in resource_id
        ):
            raise SecurityInputError("Invalid audit resource identifier")
        if not isinstance(outcome, str) or outcome not in _OUTCOMES:
            raise SecurityInputError("Invalid audit outcome")
        if actor is not None and not isinstance(actor, Principal):
            raise SecurityInputError("Invalid audit actor")
        for value, label in ((reason_code, "reason code"), (request_id, "request ID")):
            if value is not None and (
                not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value)
            ):
                raise SecurityInputError(f"Invalid audit {label}")

        occurred_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with _connect(self.db_path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO nova_audit_events
                    (occurred_at, actor_user_id, actor_username, action,
                     resource_type, resource_id, outcome, reason_code, request_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    occurred_at,
                    actor.user_id if actor else None,
                    actor.username if actor else None,
                    action,
                    resource_type,
                    resource_id,
                    outcome,
                    reason_code,
                    request_id,
                ),
            )
        return int(cursor.lastrowid)

    def list_events(self, *, limit: int = 100) -> list[AuditEvent]:
        if not isinstance(limit, int):
            raise SecurityInputError("Invalid audit limit")
        limit = max(1, min(limit, 500))
        with _connect(self.db_path) as connection:
            rows = connection.execute(
                "SELECT * FROM nova_audit_events ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [
            AuditEvent(
                id=int(row["id"]),
                occurred_at=str(row["occurred_at"]),
                actor_user_id=row["actor_user_id"],
                actor_username=row["actor_username"],
                action=str(row["action"]),
                resource_type=str(row["resource_type"]),
                resource_id=str(row["resource_id"]),
                outcome=str(row["outcome"]),
                reason_code=row["reason_code"],
                request_id=row["request_id"],
            )
            for row in rows
        ]
