import json
import os
import socket
import stat
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from nova.core.helper_server import HelperServer, HelperServerError


def payload():
    return json.dumps({
        "protocol_version": 1,
        "request_id": "0123456789abcdef0123456789abcdef",
        "operation": "docker.detail",
        "container_id": "b" * 64,
        "parameters": {},
        "confirmed": False,
    }).encode()


def exchange_once(server, message):
    result = {}
    thread = threading.Thread(target=lambda: result.setdefault("served", server.serve_once()))
    thread.start()
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        client.connect(str(server.path))
        if message:
            client.sendall(message)
        client.shutdown(socket.SHUT_WR)
        chunks = []
        try:
            while True:
                chunk = client.recv(4096)
                if not chunk:
                    break
                chunks.append(chunk)
        except ConnectionResetError:
            # Linux may reset a Unix stream socket closed with unread inbound
            # data. Preserve any bytes already received so callers can still
            # assert that an unauthorized peer received no response.
            pass
        result["response"] = b"".join(chunks)
    finally:
        client.close()
    thread.join(timeout=3)
    if thread.is_alive():
        raise AssertionError("helper server did not finish serving one connection")
    return result.get("response", b"")


class HelperServerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.socket_path = Path(self.temp_dir.name) / "helper.sock"

    def server(self, **kwargs):
        return HelperServer(self.socket_path, allowed_uids={os.getuid()}, timeout_seconds=1, **kwargs)

    def test_server_rejects_requests_when_no_dispatcher_is_configured(self):
        server = self.server()
        server.start()
        self.addCleanup(server.close)
        response = json.loads(exchange_once(server, payload()))
        self.assertEqual(response["request_id"], "0123456789abcdef0123456789abcdef")
        self.assertFalse(response["ok"])
        self.assertEqual(response["error_code"], "operation_unavailable")

    def test_dispatcher_receives_validated_request_and_returns_bounded_result(self):
        seen = []
        server = self.server(dispatcher=lambda request: seen.append(request) or {"accepted": True})
        server.start()
        self.addCleanup(server.close)
        response = json.loads(exchange_once(server, payload()))
        self.assertTrue(response["ok"])
        self.assertEqual(response["result"], {"accepted": True})
        self.assertEqual(seen[0].container_id, "b" * 64)

    def test_invalid_request_gets_generic_error_without_dispatch(self):
        seen = []
        server = self.server(dispatcher=lambda request: seen.append(request) or {})
        server.start()
        self.addCleanup(server.close)
        response = json.loads(exchange_once(server, b"{invalid"))
        self.assertFalse(response["ok"])
        self.assertEqual(response["error_code"], "invalid_request")
        self.assertEqual(seen, [])

    def test_unauthorized_peer_is_closed_without_response(self):
        server = HelperServer(self.socket_path, allowed_uids={os.getuid() + 1}, timeout_seconds=1)
        server.start()
        self.addCleanup(server.close)
        self.assertEqual(exchange_once(server, payload()), b"")

    def test_socket_mode_and_close_remove_only_owned_socket(self):
        server = self.server()
        server.start()
        self.assertTrue(stat.S_ISSOCK(self.socket_path.lstat().st_mode))
        self.assertEqual(stat.S_IMODE(self.socket_path.stat().st_mode), 0o600)
        server.close()
        self.assertFalse(self.socket_path.exists())

    def test_close_does_not_unlink_replacement_path(self):
        server = self.server()
        server.start()
        server.close()
        self.socket_path.write_text("replacement", encoding="utf-8")
        server.close()
        self.assertEqual(self.socket_path.read_text(encoding="utf-8"), "replacement")

    def test_existing_socket_path_is_never_replaced(self):
        self.socket_path.write_text("keep", encoding="utf-8")
        server = self.server()
        with self.assertRaises(HelperServerError):
            server.start()
        self.assertEqual(self.socket_path.read_text(encoding="utf-8"), "keep")

    def test_socket_parent_must_not_be_group_or_world_writable(self):
        os.chmod(self.temp_dir.name, 0o777)
        server = self.server()
        try:
            with self.assertRaises(HelperServerError):
                server.start()
        finally:
            os.chmod(self.temp_dir.name, 0o700)

    def test_startup_failure_after_bind_removes_its_socket_path(self):
        server = self.server()
        with patch("nova.core.helper_server.os.chmod", side_effect=OSError("simulated chmod failure")):
            with self.assertRaises(OSError):
                server.start()
        self.assertFalse(self.socket_path.exists())

    def test_dispatcher_exception_is_not_returned_to_client(self):
        def fail(_request):
            raise RuntimeError("private exception detail")
        server = self.server(dispatcher=fail)
        server.start()
        self.addCleanup(server.close)
        raw = exchange_once(server, payload())
        response = json.loads(raw)
        self.assertEqual(response["error_code"], "operation_failed")
        self.assertNotIn(b"private exception detail", raw)


if __name__ == "__main__":
    unittest.main()