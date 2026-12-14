"""Explicit Docker resource registry and closed action contracts.

This module does not execute Docker commands and is not wired to HTTP routes.
A future authenticated helper may consume the immutable plans after authorization.
"""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

_CONTAINER_ID_RE = re.compile(r"^[0-9a-f]{12,64}$")
_CONTAINER_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,254}$")
_RESTART_POLICY_RE = re.compile(r"^(?:no|always|unless-stopped|on-failure(?::[1-9][0-9]?)?)$")
_MAX_LOG_LINES = 500

DockerAction = Literal[
    "start", "stop", "restart", "detail", "logs", "restart_policy", "set_restart_policy"
]


def validate_container_id(container_id: str) -> str:
    """Return a normalized full/short Docker ID or reject non-ID input."""
    if not isinstance(container_id, str):
        raise ValueError("Invalid Docker container ID")
    normalized = container_id.lower()
    if not _CONTAINER_ID_RE.fullmatch(normalized):
        raise ValueError("Invalid Docker container ID")
    return normalized


def validate_container_name(name: str) -> str:
    if not isinstance(name, str) or not _CONTAINER_NAME_RE.fullmatch(name):
        raise ValueError("Invalid Docker container name")
    return name


def validate_image_reference(image: str) -> str:
    if not isinstance(image, str) or not image.strip() or len(image) > 512:
        raise ValueError("Invalid Docker image reference")
    if any(char.isspace() for char in image) or image.startswith("-"):
        raise ValueError("Invalid Docker image reference")
    return image


def validate_restart_policy(policy: str) -> str:
    if not isinstance(policy, str) or not _RESTART_POLICY_RE.fullmatch(policy):
        raise ValueError("Unsupported Docker restart policy")
    if policy.startswith("on-failure:") and int(policy.split(":", 1)[1]) > 99:
        raise ValueError("Restart retry count must be between 1 and 99")
    return policy


class DockerRegistry:
    """SQLite registry of resources explicitly selected for NOVA management.

    Unregistering removes only NOVA's record; it never removes a Docker resource.
    The caller supplies the database path so this class does not assume host paths.
    """

    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS docker_registered_containers (
                    container_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    image TEXT NOT NULL,
                    source TEXT NOT NULL CHECK (source IN ('docker', 'compose')),
                    registered_at TEXT NOT NULL
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        return connection

    def register(
        self,
        container_id: str,
        name: str,
        image: str,
        source: str = "docker",
    ) -> dict[str, str]:
        normalized_id = validate_container_id(container_id)
        valid_name = validate_container_name(name)
        valid_image = validate_image_reference(image)
        if source not in {"docker", "compose"}:
            raise ValueError("Unsupported Docker resource source")
        registered_at = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO docker_registered_containers
                    (container_id, name, image, source, registered_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(container_id) DO UPDATE SET
                    name = excluded.name,
                    image = excluded.image,
                    source = excluded.source
                """,
                (normalized_id, valid_name, valid_image, source, registered_at),
            )
            row = connection.execute(
                "SELECT * FROM docker_registered_containers WHERE container_id = ?",
                (normalized_id,),
            ).fetchone()
        return dict(row)

    def get(self, container_id: str) -> dict[str, str] | None:
        normalized_id = validate_container_id(container_id)
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM docker_registered_containers WHERE container_id = ?",
                (normalized_id,),
            ).fetchone()
        return dict(row) if row else None

    def list_registered(self) -> list[dict[str, str]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM docker_registered_containers ORDER BY name COLLATE NOCASE, container_id"
            ).fetchall()
        return [dict(row) for row in rows]

    def unregister(self, container_id: str) -> bool:
        normalized_id = validate_container_id(container_id)
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM docker_registered_containers WHERE container_id = ?",
                (normalized_id,),
            )
        return cursor.rowcount == 1


@dataclass(frozen=True)
class DockerActionPlan:
    """Closed, inspectable command contract; deliberately has no execute method."""

    action: DockerAction
    container_id: str
    argv: tuple[str, ...]
    timeout_seconds: float
    mutating: bool
    requires_confirmation: bool


def build_action_plan(
    registry: DockerRegistry,
    container_id: str,
    action: DockerAction,
    *,
    log_lines: int = 100,
    restart_policy: str | None = None,
) -> DockerActionPlan:
    """Build a fixed-argument plan only for a resource explicitly registered."""
    normalized_id = validate_container_id(container_id)
    if registry.get(normalized_id) is None:
        raise ValueError("Docker container is not registered in NOVA")

    if action == "start":
        argv, timeout, mutating = ("docker", "start", normalized_id), 20.0, True
    elif action == "stop":
        argv, timeout, mutating = ("docker", "stop", "--time", "10", normalized_id), 20.0, True
    elif action == "restart":
        argv, timeout, mutating = ("docker", "restart", "--time", "10", normalized_id), 25.0, True
    elif action == "detail":
        argv, timeout, mutating = ("docker", "inspect", "--type", "container", normalized_id), 8.0, False
    elif action == "logs":
        try:
            count = max(1, min(int(log_lines), _MAX_LOG_LINES))
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid Docker log line count") from exc
        argv, timeout, mutating = (
            "docker", "logs", "--tail", str(count), "--timestamps", normalized_id
        ), 8.0, False
    elif action == "restart_policy":
        argv, timeout, mutating = (
            "docker", "inspect", "--type", "container",
            "--format", "{{json .HostConfig.RestartPolicy}}", normalized_id
        ), 8.0, False
    elif action == "set_restart_policy":
        if restart_policy is None:
            raise ValueError("A restart policy is required")
        policy = validate_restart_policy(restart_policy)
        argv, timeout, mutating = (
            "docker", "update", f"--restart={policy}", normalized_id
        ), 10.0, True
    else:
        raise ValueError("Unsupported Docker action")

    return DockerActionPlan(
        action=action,
        container_id=normalized_id,
        argv=argv,
        timeout_seconds=timeout,
        mutating=mutating,
        requires_confirmation=mutating,
    )
