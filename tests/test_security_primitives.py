import sqlite3
import tempfile
import unittest
from pathlib import Path

from nova.core.security import (
    AuditLog,
    AuthenticationError,
    AuthStore,
    AuthorizationError,
    SecurityInputError,
    require_permission,
)


class AuthStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = Path(self.temp_dir.name) / "security.sqlite3"
        self.auth = AuthStore(self.db_path)
        self.admin = self.auth.create_user("Admin.User", "correct horse battery 42", "admin")

    def test_password_verifier_and_opaque_session(self):
        token = self.auth.login("admin.user", "correct horse battery 42")
        self.assertGreaterEqual(len(token), 40)
        self.assertEqual(self.auth.authenticate(token), self.admin)
        with sqlite3.connect(self.db_path) as connection:
            user_hash = connection.execute(
                "SELECT password_hash FROM nova_users WHERE id = ?", (self.admin.user_id,)
            ).fetchone()[0]
            stored_session = connection.execute(
                "SELECT token_hash FROM nova_sessions"
            ).fetchone()[0]
        self.assertNotEqual(user_hash, b"correct horse battery 42")
        self.assertNotEqual(stored_session, token)
        self.assertEqual(len(stored_session), 64)

    def test_invalid_credentials_are_rejected_for_unknown_user_and_bad_password(self):
        for username, password in (
            ("admin.user", "wrong password value"),
            ("unknown.user", "some password value"),
            ("bad username!", "some password value"),
        ):
            with self.subTest(username=username), self.assertRaises(AuthenticationError):
                self.auth.login(username, password)

    def test_overlong_password_is_not_truncated_into_a_valid_login(self):
        token = self.auth.login("admin.user", "correct horse battery 42")
        self.assertTrue(self.auth.revoke_session(token))
        with self.assertRaises(AuthenticationError):
            self.auth.login("admin.user", "correct horse battery 42" + ("x" * 1100))

    def test_session_revocation_is_idempotent(self):
        token = self.auth.login("admin.user", "correct horse battery 42")
        self.assertTrue(self.auth.revoke_session(token))
        self.assertFalse(self.auth.revoke_session(token))
        with self.assertRaises(AuthenticationError):
            self.auth.authenticate(token)

    def test_session_token_rejects_non_urlsafe_characters(self):
        token = self.auth.login("admin.user", "correct horse battery 42")
        with self.assertRaises(AuthenticationError):
            self.auth.authenticate(token + "ñ")
        self.assertFalse(self.auth.revoke_session(token + "ñ"))

    def test_expired_session_is_rejected(self):
        token = self.auth.login("admin.user", "correct horse battery 42")
        import hashlib
        token_hash = hashlib.sha256(token.encode("ascii")).hexdigest()
        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                "UPDATE nova_sessions SET expires_at = 0 WHERE token_hash = ?", (token_hash,)
            )
        with self.assertRaises(AuthenticationError):
            self.auth.authenticate(token)

    def test_disabling_user_revokes_existing_sessions(self):
        token = self.auth.login("admin.user", "correct horse battery 42")
        self.auth.set_user_active(self.admin.user_id, False)
        with self.assertRaises(AuthenticationError):
            self.auth.authenticate(token)

    def test_password_change_revokes_all_sessions(self):
        first = self.auth.login("admin.user", "correct horse battery 42")
        second = self.auth.login("admin.user", "correct horse battery 42")
        self.assertEqual(self.auth.change_password(self.admin.user_id, "new secure password 43"), 2)
        for token in (first, second):
            with self.subTest(token=token), self.assertRaises(AuthenticationError):
                self.auth.authenticate(token)
        replacement = self.auth.login("admin.user", "new secure password 43")
        self.assertEqual(self.auth.authenticate(replacement), self.admin)

    def test_login_rate_limit_blocks_after_five_failures_and_resets(self):
        self.assertEqual(self.auth.login_blocked_seconds("admin.user", "127.0.0.1", now=1000), 0)
        for attempt in range(4):
            self.assertEqual(self.auth.record_login_failure("admin.user", "127.0.0.1", now=1000 + attempt), 0)
        self.assertEqual(self.auth.record_login_failure("admin.user", "127.0.0.1", now=1004), 900)
        self.assertEqual(self.auth.login_blocked_seconds("admin.user", "127.0.0.1", now=1005), 899)
        self.assertEqual(self.auth.login_blocked_seconds("admin.user", "127.0.0.2", now=1005), 0)
        self.assertEqual(self.auth.login_blocked_seconds("admin.user", "127.0.0.1", now=1905), 0)

    def test_login_rate_limit_success_cleanup_and_persistence(self):
        for attempt in range(4):
            self.assertEqual(
                self.auth.record_login_failure("admin.user", "127.0.0.1", now=1000 + attempt),
                0,
            )
        self.assertEqual(
            self.auth.record_login_failure("admin.user", "127.0.0.1", now=1004),
            900,
        )
        reopened = AuthStore(self.db_path)
        self.assertGreater(
            reopened.login_blocked_seconds("admin.user", "127.0.0.1", now=1005),
            0,
        )
        reopened.clear_login_failures("admin.user", "127.0.0.1")
        self.assertEqual(
            self.auth.login_blocked_seconds("admin.user", "127.0.0.1", now=1005),
            0,
        )

    def test_client_rate_limit_aggregates_failures_across_usernames(self):
        for attempt in range(19):
            self.assertEqual(
                self.auth.record_client_login_failure("127.0.0.1", now=2000 + attempt),
                0,
            )
        self.assertEqual(self.auth.client_login_blocked_seconds("127.0.0.1", now=2018), 0)
        self.assertEqual(
            self.auth.record_client_login_failure("127.0.0.1", now=2019),
            900,
        )
        reopened = AuthStore(self.db_path)
        self.assertGreater(reopened.client_login_blocked_seconds("127.0.0.1", now=2020), 0)
        self.assertEqual(reopened.client_login_blocked_seconds("127.0.0.2", now=2020), 0)
        reopened.clear_client_login_failures("127.0.0.1")
        self.assertEqual(reopened.client_login_blocked_seconds("127.0.0.1", now=2020), 0)
    def test_auth_store_reports_whether_accounts_exist(self):
        self.assertTrue(self.auth.has_users())
        empty_path = Path(self.temp_dir.name) / "empty.sqlite3"
        empty = AuthStore(empty_path)
        self.assertFalse(empty.has_users())
    def test_user_input_and_session_lifetime_are_validated(self):
        for username, password, role in (
            ("ab", "correct horse battery 42", "admin"),
            ("valid.user", "short", "admin"),
            ("valid.user", "correct horse battery 42", "root"),
        ):
            with self.subTest(username=username, role=role), self.assertRaises(SecurityInputError):
                self.auth.create_user(username, password, role)
        with self.assertRaises(SecurityInputError):
            self.auth.login("admin.user", "correct horse battery 42", expires_in_seconds=10)
        with self.assertRaises(SecurityInputError):
            self.auth.create_user("admin.user", "correct horse battery 42", "admin")


class AuthorizationTests(unittest.TestCase):
    def test_permission_matrix_is_explicit_and_default_deny(self):
        admin = AuthStoreTestsPrincipal(1, "admin", "admin")
        operator = AuthStoreTestsPrincipal(2, "operator", "operator")
        viewer = AuthStoreTestsPrincipal(3, "viewer", "viewer")
        for principal in (admin, operator, viewer):
            require_permission(principal, "docker.read")
            require_permission(principal, "system.read")
        require_permission(operator, "docker.lifecycle")
        require_permission(operator, "docker.restart_policy")
        require_permission(admin, "docker.create")
        require_permission(admin, "users.manage")
        for principal, permission in (
            (viewer, "docker.lifecycle"),
            (viewer, "docker.create"),
            (operator, "docker.create"),
            (operator, "users.manage"),
            (admin, "arbitrary.command"),
        ):
            with self.subTest(role=principal.role, permission=permission):
                with self.assertRaises(AuthorizationError):
                    require_permission(principal, permission)


class AuthStoreTestsPrincipal:
    def __init__(self, user_id, username, role):
        self.user_id = user_id
        self.username = username
        self.role = role


class AuditLogTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = Path(self.temp_dir.name) / "audit.sqlite3"
        AuthStore(self.db_path)
        self.audit = AuditLog(self.db_path)

    def test_audit_records_actor_action_resource_and_result(self):
        event_id = self.audit.record(
            actor=None,
            action="auth.login",
            resource_type="session",
            resource_id="session-opaque-id",
            outcome="denied",
            reason_code="invalid_credentials",
            request_id="request-123",
        )
        events = self.audit.list_events()
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.id, event_id)
        self.assertIsNone(event.actor_user_id)
        self.assertEqual(event.action, "auth.login")
        self.assertEqual(event.outcome, "denied")
        self.assertEqual(event.reason_code, "invalid_credentials")

    def test_audit_is_append_only(self):
        self.audit.record(
            actor=None,
            action="docker.stop",
            resource_type="container",
            resource_id="0123456789ab",
            outcome="success",
        )
        with sqlite3.connect(self.db_path) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("UPDATE nova_audit_events SET outcome = 'failure' WHERE id = 1")
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("DELETE FROM nova_audit_events WHERE id = 1")
        self.assertEqual(len(self.audit.list_events()), 1)

    def test_audit_rejects_free_form_or_invalid_fields_and_clamps_limit(self):
        with self.assertRaises(SecurityInputError):
            self.audit.record(
                actor=None, action="docker stop; rm", resource_type="container",
                resource_id="id", outcome="success"
            )
        with self.assertRaises(SecurityInputError):
            self.audit.record(
                actor=None, action="docker.stop", resource_type="container",
                resource_id="id\nsecret", outcome="success"
            )
        for index in range(3):
            self.audit.record(
                actor=None, action="system.read", resource_type="host",
                resource_id=f"host-{index}", outcome="success"
            )
        self.assertEqual(len(self.audit.list_events(limit=2)), 2)


if __name__ == "__main__":
    unittest.main()
