"""Unprivileged Unix-socket server skeleton for the NOVA helper protocol.

No Docker executor is provided. Without an explicitly injected dispatcher,
valid requests receive operation_unavailable. This module does not daemonize.
"""
from __future__ import annotations

import json
import os
import socket
import stat
from collections.abc import Callable, Mapping
from pathlib import Path

from nova.core.helper_protocol import (
    MAX_REQUEST_BYTES,
    HelperProtocolError,
    HelperRequest,
    PeerAuthorizationError,
    decode_request,
    verify_peer_uid,
)

MAX_RESPONSE_BYTES = 65536
_SOCKET_BACKLOG = 8
_SOCKET_MODES = {0o600, 0o660}
_ERROR_CODES = {"invalid_request", "operation_unavailable", "operation_failed"}

Dispatcher = Callable[[HelperRequest], Mapping[str, object]]


class HelperServerError(RuntimeError):
    """The helper socket server cannot safely start or operate."""


class HelperServer:
    """Serve one bounded request per Unix connection for isolated testing.

    A production service unit, root-owned registry, privileged dispatcher and
    API client are intentionally out of scope for this protocol-stage server.
    """

    def __init__(
        self,
        socket_path: str | Path,
        *,
        allowed_uids: set[int] | frozenset[int],
        dispatcher: Dispatcher | None = None,
        timeout_seconds: float = 2.0,
        socket_mode: int = 0o600,
    ):
        self.path = Path(socket_path)
        if not self.path.is_absolute() or len(os.fsencode(str(self.path))) > 107:
            raise ValueError("Helper socket path must be absolute and fit the Unix socket path limit")
        if not isinstance(allowed_uids, (set, frozenset)) or not allowed_uids:
            raise ValueError("An explicit non-empty peer UID allowlist is required")
        if any(type(uid) is not int or uid < 0 for uid in allowed_uids):
            raise ValueError("Invalid peer UID allowlist")
        if type(timeout_seconds) not in (int, float) or not 0.1 <= timeout_seconds <= 10:
            raise ValueError("Invalid helper socket timeout")
        if socket_mode not in _SOCKET_MODES:
            raise ValueError("Socket mode must be 0600 or 0660")
        self.allowed_uids = frozenset(allowed_uids)
        self.dispatcher = dispatcher
        self.timeout_seconds = float(timeout_seconds)
        self.socket_mode = socket_mode
        self._listener: socket.socket | None = None
        self._socket_identity: tuple[int, int] | None = None

    def start(self) -> None:
        if self._listener is not None:
            raise HelperServerError("Helper socket server is already started")
        parent = self.path.parent
        try:
            parent_info = parent.lstat()
        except OSError as exc:
            raise HelperServerError("Helper socket parent directory is unavailable") from exc
        if not stat.S_ISDIR(parent_info.st_mode) or stat.S_ISLNK(parent_info.st_mode):
            raise HelperServerError("Helper socket parent must be a real directory")
        if parent.resolve(strict=True) != parent.absolute():
            raise HelperServerError("Helper socket parent path must not traverse symlinks")
        if parent_info.st_mode & 0o022:
            raise HelperServerError("Helper socket parent must not be group/world writable")
        if os.path.lexists(self.path):
            raise HelperServerError("Refusing to replace an existing helper socket path")
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            listener.settimeout(self.timeout_seconds)
            listener.bind(str(self.path))
            bound_info = self.path.lstat()
            if not stat.S_ISSOCK(bound_info.st_mode):
                raise HelperServerError("Bound helper path is not a socket")
            self._socket_identity = (bound_info.st_dev, bound_info.st_ino)
            os.chmod(self.path, self.socket_mode)
            listener.listen(_SOCKET_BACKLOG)
            info = self.path.lstat()
            if not stat.S_ISSOCK(info.st_mode):
                raise HelperServerError("Bound helper path is not a socket")
            if (info.st_dev, info.st_ino) != self._socket_identity:
                raise HelperServerError("Helper socket path changed during startup")
            self._listener = listener
        except Exception:
            listener.close()
            self._unlink_owned_socket()
            raise

    @staticmethod
    def _response(request_id: str | None, *, result: Mapping[str, object] | None = None, error_code: str | None = None) -> bytes:
        if error_code is not None and error_code not in _ERROR_CODES:
            error_code = "operation_failed"
        response: dict[str, object] = {"protocol_version": 1, "request_id": request_id, "ok": error_code is None}
        if error_code is None:
            response["result"] = dict(result or {})
        else:
            response["error_code"] = error_code
        try:
            payload = json.dumps(response, separators=(",", ":"), allow_nan=False).encode("utf-8")
        except (TypeError, ValueError):
            payload = b'{"protocol_version":1,"request_id":null,"ok":false,"error_code":"operation_failed"}'
        if len(payload) > MAX_RESPONSE_BYTES:
            payload = b'{"protocol_version":1,"request_id":null,"ok":false,"error_code":"operation_failed"}'
        return payload

    def _read_payload(self, connection: socket.socket) -> bytes:
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = connection.recv(min(1024, MAX_REQUEST_BYTES + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > MAX_REQUEST_BYTES:
                raise HelperProtocolError("Request payload exceeds size limit")
        return b"".join(chunks)

    def handle_connection(self, connection: socket.socket) -> bytes | None:
        try:
            verify_peer_uid(connection, self.allowed_uids)
        except PeerAuthorizationError:
            return None
        request_id: str | None = None
        try:
            request = decode_request(self._read_payload(connection))
            request_id = request.request_id
        except (HelperProtocolError, OSError, TimeoutError):
            return self._response(None, error_code="invalid_request")
        if self.dispatcher is None:
            return self._response(request_id, error_code="operation_unavailable")
        try:
            result = self.dispatcher(request)
            if not isinstance(result, Mapping):
                raise TypeError("Dispatcher result must be a mapping")
            return self._response(request_id, result=result)
        except Exception:
            return self._response(request_id, error_code="operation_failed")

    def serve_once(self) -> bool:
        """Accept and handle one client; return False on accept timeout."""
        if self._listener is None:
            raise HelperServerError("Helper socket server is not started")
        try:
            connection, _ = self._listener.accept()
        except TimeoutError:
            return False
        with connection:
            connection.settimeout(self.timeout_seconds)
            response = self.handle_connection(connection)
            if response is not None:
                try:
                    connection.sendall(response)
                except OSError:
                    return True
        return True

    def _unlink_owned_socket(self) -> None:
        if self._socket_identity is None:
            return
        try:
            info = self.path.lstat()
            if stat.S_ISSOCK(info.st_mode) and (info.st_dev, info.st_ino) == self._socket_identity:
                self.path.unlink()
        except FileNotFoundError:
            pass
        finally:
            self._socket_identity = None

    def close(self) -> None:
        listener, self._listener = self._listener, None
        if listener is not None:
            listener.close()
        self._unlink_owned_socket()

    def __enter__(self) -> "HelperServer":
        self.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
