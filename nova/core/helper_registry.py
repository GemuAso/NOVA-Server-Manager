"""Helper-owned registry for explicitly approved Docker containers.

This store is intended to be opened only by the privileged helper process.
It is separate from the application-facing DockerRegistry and validates the
filesystem boundary before opening SQLite. It does not execute Docker.
"""
from __future__ import annotations

import os
import re
import sqlite3
import stat
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

_CONTAINER_ID_RE = re.compile(r"^[0-9a-f]{64}$")
_NAME_RE = re.compile(r"^/[A-Za-z0-9][A-Za-z0-9_.-]{0,254}$")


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
                )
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
