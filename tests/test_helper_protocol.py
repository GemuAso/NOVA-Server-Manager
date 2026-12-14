import json
import os
import socket
import struct
import unittest
from unittest.mock import Mock

from nova.core.helper_protocol import (
    HelperProtocolError,
    PeerAuthorizationError,
    decode_request,
    get_peer_credentials,
    verify_peer_uid,
)


def request_payload(operation="docker.detail", *, parameters=None, confirmed=None, **overrides):
    mutating = operation in {"docker.start", "docker.stop", "docker.restart", "docker.set_restart_policy"}
    data = {
        "protocol_version": 1,
        "request_id": "0123456789abcdef0123456789abcdef",
        "operation": operation,
        "container_id": "a" * 64,
        "parameters": parameters or {},
        "confirmed": mutating if confirmed is None else confirmed,
    }
    data.update(overrides)
    return json.dumps(data).encode("utf-8")


class HelperProtocolTests(unittest.TestCase):
    def test_decodes_read_only_request_with_exact_fields(self):
        request = decode_request(request_payload())
        self.assertEqual(request.operation, "docker.detail")
        self.assertEqual(request.container_id, "a" * 64)
        self.assertFalse(request.mutating)
        self.assertFalse(request.confirmed)

    def test_decodes_mutation_only_with_explicit_confirmation(self):
        request = decode_request(request_payload("docker.restart", confirmed=True))
        self.assertTrue(request.mutating)
        self.assertTrue(request.confirmed)
        with self.assertRaises(HelperProtocolError):
            decode_request(request_payload("docker.restart", confirmed=False))
        with self.assertRaises(HelperProtocolError):
            decode_request(request_payload("docker.detail", confirmed=True))

    def test_rejects_unknown_fields_operations_and_versions(self):
        with self.assertRaises(HelperProtocolError):
            decode_request(request_payload(extra="not-allowed"))
        with self.assertRaises(HelperProtocolError):
            decode_request(request_payload(operation="docker.exec"))
        with self.assertRaises(HelperProtocolError):
            decode_request(request_payload(protocol_version=2))

    def test_rejects_duplicate_keys_and_malformed_payloads(self):
        duplicate = b'{"protocol_version":1,"protocol_version":1}'
        for payload in (duplicate, b"{broken", b"\xff", b"", b" " * 4097, b'{"x":NaN}'):
            with self.subTest(payload=payload[:32]), self.assertRaises(HelperProtocolError):
                decode_request(payload)

    def test_validates_log_line_bounds_and_rejects_boolean_as_integer(self):
        self.assertEqual(decode_request(request_payload("docker.logs", parameters={"lines": 500})).parameters["lines"], 500)
        for lines in (0, 501, True, "100"):
            with self.subTest(lines=lines), self.assertRaises(HelperProtocolError):
                decode_request(request_payload("docker.logs", parameters={"lines": lines}))

    def test_validates_restart_policy_and_parameter_shape(self):
        self.assertEqual(
            decode_request(request_payload("docker.set_restart_policy", parameters={"policy": "unless-stopped"})).parameters["policy"],
            "unless-stopped",
        )
        for policy in ("on-failure:0", "on-failure:100", "always;docker rm -f x"):
            with self.subTest(policy=policy), self.assertRaises(HelperProtocolError):
                decode_request(request_payload("docker.set_restart_policy", parameters={"policy": policy}))
        with self.assertRaises(HelperProtocolError):
            decode_request(request_payload("docker.start", parameters={"shell": "true"}))

    def test_request_parameters_are_immutable(self):
        request = decode_request(request_payload("docker.logs", parameters={"lines": 20}))
        with self.assertRaises(TypeError):
            request.parameters["lines"] = 30

    @unittest.skipUnless(hasattr(socket, "SO_PEERCRED"), "Linux SO_PEERCRED is required")
    def test_reads_and_verifies_real_unix_socket_peer_credentials(self):
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
        self.addCleanup(left.close)
        self.addCleanup(right.close)
        credentials = get_peer_credentials(left)
        self.assertGreater(credentials.pid, 0)
        self.assertEqual(credentials.uid, os.getuid())
        self.assertEqual(verify_peer_uid(left, {os.getuid()}), credentials)
        with self.assertRaises(PeerAuthorizationError):
            verify_peer_uid(left, {os.getuid() + 1})

    def test_rejects_empty_or_invalid_peer_allowlists(self):
        connection = Mock()
        connection.family = socket.AF_UNIX
        connection.getsockopt.return_value = struct.pack("3i", os.getpid(), os.getuid(), os.getgid())
        for allowlist in (set(), frozenset(), {True}, {-1}):
            with self.subTest(allowlist=allowlist), self.assertRaises(PeerAuthorizationError):
                verify_peer_uid(connection, allowlist)

    def test_rejects_non_unix_socket_peer(self):
        connection = Mock()
        connection.family = socket.AF_INET
        with self.assertRaises(PeerAuthorizationError):
            get_peer_credentials(connection)


if __name__ == "__main__":
    unittest.main()