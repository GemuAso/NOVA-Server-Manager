"""Helper-owned registry for explicitly approved Docker containers.

This store is intended to be opened only by the privileged helper process.
It is separate from the application-facing DockerRegistry and validates the
filesystem boundary before opening SQLite. It does not execute Docker.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import stat
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

_CONTAINER_ID_RE = re.compile(r"^[0-9a-f]{64}$")
_NAME_RE = re.compile(r"^/[A-Za-z0-9][A-Za-z0-9_.-]{0,254}$")
_REQUEST_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_REASON_CODE_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_HELPER_OPERATIONS = frozenset({
    "docker.start", "docker.stop", "docker.restart", "docker.detail",
    "docker.logs", "docker.restart_policy", "docker.set_restart_policy",
})


class HelperRegistryError(RuntimeError):
    """The helper registry cannot safely be accessed or updated."""


class RegistryConflictError(HelperRegistryError):
    """The daemon resource no longer matches the registered identity."""


class ResourceNotRegisteredError(HelperRegistryError):
    """The requested Docker resource is not explicitly registered."""


def _full_container_id(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("A full Docker container ID is required")
    normalized = value.lower()
    if not _CONTAINER_ID_RE.fullmatch(normalized):
        raise ValueError("A full 64-character Docker container ID is required")
    return normalized


def _metadata(snapshot: Mapping[str, Any], expected_id: str) -> dict[str, str]:
    if not isinstance(snapshot, Mapping):
        raise HelperRegistryError("Docker inspect returned an invalid snapshot")
    container_id = _full_container_id(snapshot.get("Id"))
    if container_id != expected_id:
        raise RegistryConflictError("Docker inspect returned a different container ID")
    created_at = snapshot.get("Created")
    name = snapshot.get("Name")
    config = snapshot.get("Config")
    image = config.get("Image") if isinstance(config, Mapping) else None
    if not isinstance(created_at, str) or not 20 <= len(created_at) <= 64:
        raise HelperRegistryError("Docker inspect returned an invalid creation timestamp")
    if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
        raise HelperRegistryError("Docker inspect returned an invalid container name")
    if not isinstance(image, str) or not image or len(image) > 512 or any(c.isspace() for c in image):
        raise HelperRegistryError("Docker inspect returned an invalid image reference")
    return {
        "container_id": container_id,
        "created_at": created_at,
        "name": name[1:],
        "image": image,
    }


class HelperRegistry:
    """Root-owned resource registry; callers must supply a daemon inspector.

    expected_owner_uid defaults to the effective UID. A production helper
    running as root therefore requires a root-owned 0700 directory and 0600
    database. Tests may use a private temporary directory owned by the runner.
    """

    def __init__(self, db_path: str | Path, *, expected_owner_uid: int | None = None):
        self.path = Path(db_path)
        self.expected_owner_uid = os.geteuid() if expected_owner_uid is None else expected_owner_uid
        if not self.path.is_absolute():
            raise HelperRegistryError("Helper registry path must be absolute")
        if type(self.expected_owner_uid) is not int or self.expected_owner_uid < 0:
            raise HelperRegistryError("Invalid helper registry owner UID")
        self._validate_parent()
        self._create_or_validate_database()
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS helper_registered_containers (
                    container_id TEXT PRIMARY KEY CHECK(length(container_id) = 64),
                    created_at TEXT NOT NULL,
                    name TEXT NOT NULL,
                    image TEXT NOT NULL,
                    registered_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
                );
                CREATE TABLE IF NOT EXISTS helper_request_ledger (
                    request_id TEXT PRIMARY KEY CHECK(length(request_id) = 32),
                    fingerprint TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    container_id TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('pending', 'completed')),
                    outcome TEXT CHECK(outcome IN ('success', 'denied', 'failure')),
                    reason_code TEXT,
                    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                    completed_at TEXT
                );
                CREATE TABLE IF NOT EXISTS helper_audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    occurred_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                    peer_uid INTEGER NOT NULL CHECK(peer_uid >= 0),
                    peer_pid INTEGER NOT NULL CHECK(peer_pid > 0),
                    request_id TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    container_id TEXT NOT NULL,
                    phase TEXT NOT NULL CHECK(phase IN ('started', 'completed')),
                    outcome TEXT NOT NULL CHECK(outcome IN ('pending', 'success', 'denied', 'failure')),
                    reason_code TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_helper_audit_request
                    ON helper_audit_events(request_id);
                CREATE TRIGGER IF NOT EXISTS helper_audit_no_update
                    BEFORE UPDATE ON helper_audit_events
                    BEGIN SELECT RAISE(ABORT, 'helper audit events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS helper_audit_no_delete
                    BEFORE DELETE ON helper_audit_events
                    BEGIN SELECT RAISE(ABORT, 'helper audit events are append-only'); END;
                """
            )

    def _validate_parent(self) -> None:
        try:
            info = self.path.parent.lstat()
            resolved = self.path.parent.resolve(strict=True)
        except OSError as exc:
            raise HelperRegistryError("Helper registry parent directory is unavailable") from exc
        if not stat.S_ISDIR(info.st_mode) or resolved != self.path.parent.absolute():
            raise HelperRegistryError("Helper registry parent must be a real directory without symlink traversal")
        if info.st_uid != self.expected_owner_uid or stat.S_IMODE(info.st_mode) & 0o077:
            raise HelperRegistryError("Helper registry directory must be owner-controlled with mode 0700")

    def _create_or_validate_database(self) -> None:
        try:
            info = self.path.lstat()
        except FileNotFoundError:
            flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
            flags |= getattr(os, "O_NOFOLLOW", 0)
            flags |= getattr(os, "O_CLOEXEC", 0)
            try:
                fd = os.open(self.path, flags, 0o600)
            except FileExistsError:
                info = self.path.lstat()
            except OSError as exc:
                raise HelperRegistryError("Unable to create helper registry database safely") from exc
            else:
                os.close(fd)
                info = self.path.lstat()
        except OSError as exc:
            raise HelperRegistryError("Unable to inspect helper registry database") from exc
        if not stat.S_ISREG(info.st_mode) or info.st_uid != self.expected_owner_uid:
            raise HelperRegistryError("Helper registry database must be a regular file owned by the helper")
        if stat.S_IMODE(info.st_mode) & 0o077:
            raise HelperRegistryError("Helper registry database permissions must not grant group/world access")

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(str(self.path), timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA synchronous = FULL")
        return connection

    def register_discovered(
        self,
        container_id: str,
        *,
        inspector: Callable[[str], Mapping[str, Any]],
    ) -> dict[str, str]:
        """Register only metadata obtained by the helper's own Docker inspector."""
        normalized_id = _full_container_id(container_id)
        try:
            snapshot = inspector(normalized_id)
        except Exception as exc:
            raise HelperRegistryError("Docker inspect failed during registration") from exc
        verified = _metadata(snapshot, normalized_id)
        with self._connect() as connection:
            existing = connection.execute(
                "SELECT created_at FROM helper_registered_containers WHERE container_id = ?",
                (normalized_id,),
            ).fetchone()
            if existing is not None and str(existing["created_at"]) != verified["created_at"]:
                raise RegistryConflictError("Container creation identity changed")
            connection.execute(
                """
                INSERT INTO helper_registered_containers
                    (container_id, created_at, name, image)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(container_id) DO UPDATE SET
                    name=excluded.name, image=excluded.image
                """,
                (verified["container_id"], verified["created_at"], verified["name"], verified["image"]),
            )
        return self.get(normalized_id) or {}

    def get(self, container_id: str) -> dict[str, str] | None:
        normalized_id = _full_container_id(container_id)
        with self._connect() as connection:
            row = connection.execute(
                "SELECT container_id, created_at, name, image, registered_at "
                "FROM helper_registered_containers WHERE container_id = ?",
                (normalized_id,),
            ).fetchone()
        return dict(row) if row else None

    def verify_registered(
        self,
        container_id: str,
        *,
        inspector: Callable[[str], Mapping[str, Any]],
    ) -> dict[str, str]:
        """Re-inspect on every operation and reject missing/replaced resources."""
        normalized_id = _full_container_id(container_id)
        registered = self.get(normalized_id)
        if registered is None:
            raise ResourceNotRegisteredError("Docker container is not registered in the helper")
        try:
            snapshot = inspector(normalized_id)
        except Exception as exc:
            raise RegistryConflictError("Registered Docker container is no longer available") from exc
        current = _metadata(snapshot, normalized_id)
        if current["created_at"] != registered["created_at"]:
            raise RegistryConflictError("Docker container identity no longer matches registration")
        return current

    def unregister(self, container_id: str) -> bool:
        """Remove NOVA's registration only; never remove the Docker resource."""
        normalized_id = _full_container_id(container_id)
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM helper_registered_containers WHERE container_id = ?",
                (normalized_id,),
            )
        return cursor.rowcount == 1

    def list_registered(self) -> list[dict[str, str]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT container_id, created_at, name, image, registered_at "
                "FROM helper_registered_containers ORDER BY name COLLATE NOCASE, container_id"
            ).fetchall()
        return [dict(row) for row in rows]


    @staticmethod
    def _validate_peer(peer_uid: int, peer_pid: int) -> None:
        if type(peer_uid) is not int or peer_uid < 0 or type(peer_pid) is not int or peer_pid <= 0:
            raise ValueError("Invalid helper peer credentials")

    @staticmethod
    def _validate_request(
        request_id: str, operation: str, container_id: str, parameters: Mapping[str, Any]
    ) -> tuple[str, str, dict[str, int | str], str]:
        if not isinstance(request_id, str) or not _REQUEST_ID_RE.fullmatch(request_id):
            raise ValueError("Invalid helper request ID")
        if not isinstance(operation, str) or operation not in _HELPER_OPERATIONS:
            raise ValueError("Unsupported helper operation")
        normalized_id = _full_container_id(container_id)
        if not isinstance(parameters, Mapping):
            raise ValueError("Helper request parameters must be a mapping")
        normalized_parameters: dict[str, int | str] = {}
        if operation == "docker.logs":
            if set(parameters) != {"lines"} or type(parameters.get("lines")) is not int:
                raise ValueError("Log request requires an integer line count")
            if not 1 <= parameters["lines"] <= 500:
                raise ValueError("Log line count is outside the allowed range")
            normalized_parameters["lines"] = parameters["lines"]
        elif operation == "docker.set_restart_policy":
            if set(parameters) != {"policy"} or not isinstance(parameters.get("policy"), str):
                raise ValueError("Restart-policy request requires a policy")
            from nova.core.docker_admin import validate_restart_policy
            normalized_parameters["policy"] = validate_restart_policy(parameters["policy"])
        elif parameters:
            raise ValueError("Operation does not accept parameters")
        canonical = json.dumps(
            {"operation": operation, "container_id": normalized_id, "parameters": normalized_parameters},
            sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False,
        )
        fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return operation, normalized_id, normalized_parameters, fingerprint

    def _append_audit(
        self, connection: sqlite3.Connection, *, peer_uid: int, peer_pid: int,
        request_id: str, operation: str, container_id: str, phase: str,
        outcome: str, reason_code: str | None,
    ) -> None:
        connection.execute(
            """
            INSERT INTO helper_audit_events
                (peer_uid, peer_pid, request_id, operation, container_id, phase, outcome, reason_code)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (peer_uid, peer_pid, request_id, operation, container_id, phase, outcome, reason_code),
        )

    def begin_request(
        self, request_id: str, operation: str, container_id: str,
        parameters: Mapping[str, Any], *, peer_uid: int, peer_pid: int,
    ) -> dict[str, Any]:
        """Persist an at-most-once mutation/read request before execution.

        Only a newly-created row has created=True. A duplicate pending request
        must not be executed again; a completed request returns its stored
        outcome. Reusing an ID with different content is rejected.
        """
        self._validate_peer(peer_uid, peer_pid)
        operation, normalized_id, normalized_parameters, fingerprint = self._validate_request(
            request_id, operation, container_id, parameters
        )
        if self.get(normalized_id) is None:
            raise ResourceNotRegisteredError("Docker container is not registered in the helper")
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM helper_request_ledger WHERE request_id = ?", (request_id,)
            ).fetchone()
            if row is not None:
                if row["fingerprint"] != fingerprint:
                    raise RegistryConflictError("Request ID was already used for a different operation")
                result = dict(row)
                result["created"] = False
                return result
            connection.execute(
                """
                INSERT INTO helper_request_ledger
                    (request_id, fingerprint, operation, container_id, status)
                VALUES (?, ?, ?, ?, 'pending')
                """,
                (request_id, fingerprint, operation, normalized_id),
            )
            self._append_audit(
                connection, peer_uid=peer_uid, peer_pid=peer_pid, request_id=request_id,
                operation=operation, container_id=normalized_id, phase="started",
                outcome="pending", reason_code=None,
            )
            row = connection.execute(
                "SELECT * FROM helper_request_ledger WHERE request_id = ?", (request_id,)
            ).fetchone()
        result = dict(row)
        result["created"] = True
        return result

    def complete_request(
        self, request_id: str, *, outcome: str, peer_uid: int, peer_pid: int,
        reason_code: str | None = None,
    ) -> dict[str, Any]:
        """Commit a terminal result and its helper-side audit event atomically."""
        self._validate_peer(peer_uid, peer_pid)
        if outcome not in {"success", "denied", "failure"}:
            raise ValueError("Invalid helper request outcome")
        if reason_code is not None and (
            not isinstance(reason_code, str) or not _REASON_CODE_RE.fullmatch(reason_code)
        ):
            raise ValueError("Invalid helper reason code")
        if not isinstance(request_id, str) or not _REQUEST_ID_RE.fullmatch(request_id):
            raise ValueError("Invalid helper request ID")
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM helper_request_ledger WHERE request_id = ?", (request_id,)
            ).fetchone()
            if row is None:
                raise HelperRegistryError("Helper request was not started")
            if row["status"] == "completed":
                if row["outcome"] != outcome or row["reason_code"] != reason_code:
                    raise RegistryConflictError("Completed helper request cannot be changed")
                return dict(row)
            connection.execute(
                """
                UPDATE helper_request_ledger
                SET status='completed', outcome=?, reason_code=?,
                    completed_at=strftime('%Y-%m-%dT%H:%M:%fZ','now')
                WHERE request_id=? AND status='pending'
                """,
                (outcome, reason_code, request_id),
            )
            self._append_audit(
                connection, peer_uid=peer_uid, peer_pid=peer_pid, request_id=request_id,
                operation=str(row["operation"]), container_id=str(row["container_id"]),
                phase="completed", outcome=outcome, reason_code=reason_code,
            )
            completed = connection.execute(
                "SELECT * FROM helper_request_ledger WHERE request_id = ?", (request_id,)
            ).fetchone()
        return dict(completed)

    def list_audit_events(self, *, limit: int = 100) -> list[dict[str, Any]]:
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("Audit limit must be between 1 and 500")
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM helper_audit_events ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in rows]
