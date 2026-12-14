"""Strict local protocol primitives for a future privileged NOVA helper.

This module validates messages and Unix peer credentials only. It does not
create a socket listener, access Docker, or execute host commands.
"""
from __future__ import annotations

import json
import re
import socket
import struct
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from nova.core.docker_admin import validate_container_id, validate_restart_policy

PROTOCOL_VERSION = 1
MAX_REQUEST_BYTES = 4096
_REQUEST_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_OPERATIONS = {
    "docker.start",
    "docker.stop",
    "docker.restart",
    "docker.detail",
    "docker.logs",
    "docker.restart_policy",
    "docker.set_restart_policy",
}
_MUTATING_OPERATIONS = {
    "docker.start", "docker.stop", "docker.restart", "docker.set_restart_policy"
}


class HelperProtocolError(ValueError):
    """A helper request is malformed or outside the closed protocol."""


class PeerAuthorizationError(PermissionError):
    """The Unix socket peer is not an authorized NOVA API identity."""


@dataclass(frozen=True)
class PeerCredentials:
    pid: int
    uid: int
    gid: int


@dataclass(frozen=True)
class HelperRequest:
    protocol_version: int
    request_id: str
    operation: str
    container_id: str
    parameters: Mapping[str, int | str]
    confirmed: bool

    @property
    def mutating(self) -> bool:
        return self.operation in _MUTATING_OPERATIONS


def get_peer_credentials(connection: socket.socket) -> PeerCredentials:
    """Read Linux SO_PEERCRED from an accepted AF_UNIX socket connection."""
    if getattr(connection, "family", None) != socket.AF_UNIX:
        raise PeerAuthorizationError("Only Unix-domain socket peers are supported")
    if not hasattr(socket, "SO_PEERCRED"):
        raise PeerAuthorizationError("SO_PEERCRED is unavailable on this platform")
    try:
        raw = connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
        pid, uid, gid = struct.unpack("3i", raw)
    except (OSError, struct.error, TypeError) as exc:
        raise PeerAuthorizationError("Unable to verify Unix socket peer credentials") from exc
    if pid <= 0 or uid < 0 or gid < 0:
        raise PeerAuthorizationError("Invalid Unix socket peer credentials")
    return PeerCredentials(pid=pid, uid=uid, gid=gid)


def verify_peer_uid(connection: socket.socket, allowed_uids: set[int] | frozenset[int]) -> PeerCredentials:
    """Require the connecting process UID to match an explicit allowlist."""
    if not isinstance(allowed_uids, (set, frozenset)) or not allowed_uids:
        raise PeerAuthorizationError("An explicit non-empty peer UID allowlist is required")
    if any(type(uid) is not int or uid < 0 for uid in allowed_uids):
        raise PeerAuthorizationError("Invalid peer UID allowlist")
    credentials = get_peer_credentials(connection)
    if credentials.uid not in allowed_uids:
        raise PeerAuthorizationError("Unix socket peer UID is not authorized")
    return credentials


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise HelperProtocolError("Duplicate JSON object key")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise HelperProtocolError(f"Invalid JSON constant: {value}")


def decode_request(payload: bytes) -> HelperRequest:
    """Decode one bounded JSON request and enforce the exact v1 schema."""
    if not isinstance(payload, bytes) or not payload or len(payload) > MAX_REQUEST_BYTES:
        raise HelperProtocolError("Request payload is empty or exceeds the size limit")
    try:
        data = json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HelperProtocolError("Request is not valid UTF-8 JSON") from exc
    if not isinstance(data, dict) or set(data) != {
        "protocol_version", "request_id", "operation", "container_id", "parameters", "confirmed"
    }:
        raise HelperProtocolError("Request fields do not match protocol v1")
    if type(data["protocol_version"]) is not int or data["protocol_version"] != PROTOCOL_VERSION:
        raise HelperProtocolError("Unsupported helper protocol version")
    request_id = data["request_id"]
    if not isinstance(request_id, str) or not _REQUEST_ID_RE.fullmatch(request_id):
        raise HelperProtocolError("Invalid request ID")
    operation = data["operation"]
    if not isinstance(operation, str) or operation not in _OPERATIONS:
        raise HelperProtocolError("Unsupported helper operation")
    try:
        container_id = validate_container_id(data["container_id"])
    except (TypeError, ValueError) as exc:
        raise HelperProtocolError("Invalid Docker container ID") from exc
    parameters = data["parameters"]
    if not isinstance(parameters, dict):
        raise HelperProtocolError("Operation parameters must be an object")
    if operation == "docker.logs":
        if set(parameters) != {"lines"} or type(parameters["lines"]) is not int or not 1 <= parameters["lines"] <= 500:
            raise HelperProtocolError("Log requests require lines between 1 and 500")
    elif operation == "docker.set_restart_policy":
        if set(parameters) != {"policy"} or not isinstance(parameters["policy"], str):
            raise HelperProtocolError("Restart-policy requests require a policy")
        try:
            validate_restart_policy(parameters["policy"])
        except ValueError as exc:
            raise HelperProtocolError("Unsupported restart policy") from exc
    elif parameters:
        raise HelperProtocolError("This operation does not accept parameters")
    confirmed = data["confirmed"]
    if type(confirmed) is not bool:
        raise HelperProtocolError("Confirmation flag must be boolean")
    mutating = operation in _MUTATING_OPERATIONS
    if confirmed != mutating:
        raise HelperProtocolError("Confirmation flag does not match operation type")
    return HelperRequest(
        protocol_version=PROTOCOL_VERSION,
        request_id=request_id,
        operation=operation,
        container_id=container_id,
        parameters=MappingProxyType(dict(parameters)),
        confirmed=confirmed,
    )
