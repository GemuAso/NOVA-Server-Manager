import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from nova.core.helper_registry import (
    HelperRegistry,
    HelperRegistryError,
    RegistryConflictError,
    ResourceNotRegisteredError,
)


CONTAINER_ID = "a" * 64
CREATED = "2026-12-14T12:00:00.123456789Z"


def inspect_snapshot(container_id=CONTAINER_ID, *, created=CREATED, name="/demo", image="example/demo:1"):
    return {
        "Id": container_id,
        "Created": created,
        "Name": name,
        "Config": {"Image": image},
    }


class HelperRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = Path(self.temp_dir.name) / "helper.sqlite3"
        self.registry = HelperRegistry(self.db_path, expected_owner_uid=os.getuid())

    def inspector(self, snapshot=None):
        return Mock(return_value=snapshot or inspect_snapshot())

    def test_database_is_created_with_restrictive_permissions(self):
        self.assertEqual(stat.S_IMODE(self.db_path.stat().st_mode), 0o600)
        self.assertEqual(self.db_path.stat().st_uid, os.getuid())

    def test_registration_requires_full_id_and_helper_inspection(self):
        inspect = self.inspector()
        registered = self.registry.register_discovered(CONTAINER_ID, inspector=inspect)
        inspect.assert_called_once_with(CONTAINER_ID)
        self.assertEqual(registered["container_id"], CONTAINER_ID)
        self.assertEqual(registered["name"], "demo")
        self.assertEqual(registered["image"], "example/demo:1")

    def test_registration_is_idempotent_and_updates_verified_metadata(self):
        first = self.registry.register_discovered(CONTAINER_ID, inspector=self.inspector())
        second = self.registry.register_discovered(
            CONTAINER_ID, inspector=self.inspector(inspect_snapshot(name="/renamed", image="example/demo:2"))
        )
        self.assertEqual(first["registered_at"], second["registered_at"])
        self.assertEqual(second["name"], "renamed")
        self.assertEqual(second["image"], "example/demo:2")
        self.assertEqual(len(self.registry.list_registered()), 1)

    def test_registration_rejects_short_or_invalid_ids_before_inspect(self):
        inspect = self.inspector()
        for invalid in ("a" * 12, "../etc/passwd", "g" * 64):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.registry.register_discovered(invalid, inspector=inspect)
        inspect.assert_not_called()

    def test_registration_rejects_inspect_id_mismatch(self):
        with self.assertRaises(RegistryConflictError):
            self.registry.register_discovered(CONTAINER_ID, inspector=self.inspector(inspect_snapshot("b" * 64)))
        self.assertEqual(self.registry.list_registered(), [])

    def test_existing_registration_rejects_creation_identity_change(self):
        self.registry.register_discovered(CONTAINER_ID, inspector=self.inspector())
        changed = inspect_snapshot(created="2026-12-15T12:00:00Z")
        with self.assertRaises(RegistryConflictError):
            self.registry.register_discovered(CONTAINER_ID, inspector=self.inspector(changed))

    def test_each_operation_revalidates_daemon_identity(self):
        self.registry.register_discovered(CONTAINER_ID, inspector=self.inspector())
        inspect = self.inspector(inspect_snapshot(name="/live-name"))
        result = self.registry.verify_registered(CONTAINER_ID, inspector=inspect)
        inspect.assert_called_once_with(CONTAINER_ID)
        self.assertEqual(result["name"], "live-name")

    def test_unregistered_or_replaced_resources_are_denied(self):
        with self.assertRaises(ResourceNotRegisteredError):
            self.registry.verify_registered(CONTAINER_ID, inspector=self.inspector())
        self.registry.register_discovered(CONTAINER_ID, inspector=self.inspector())
        with self.assertRaises(RegistryConflictError):
            self.registry.verify_registered(
                CONTAINER_ID,
                inspector=self.inspector(inspect_snapshot(created="2026-12-15T12:00:00Z")),
            )

    def test_unregister_removes_only_registry_record(self):
        self.registry.register_discovered(CONTAINER_ID, inspector=self.inspector())
        self.assertTrue(self.registry.unregister(CONTAINER_ID))
        self.assertFalse(self.registry.unregister(CONTAINER_ID))
        self.assertEqual(self.registry.list_registered(), [])

    def test_parent_directory_must_be_private_and_owned(self):
        os.chmod(self.temp_dir.name, 0o750)
        try:
            with self.assertRaises(HelperRegistryError):
                HelperRegistry(self.db_path, expected_owner_uid=os.getuid())
        finally:
            os.chmod(self.temp_dir.name, 0o700)
        with self.assertRaises(HelperRegistryError):
            HelperRegistry(self.db_path, expected_owner_uid=os.getuid() + 1)

    def test_symlink_parent_and_database_are_rejected(self):
        with tempfile.TemporaryDirectory() as outer:
            parent_link = Path(outer) / "link"
            parent_link.symlink_to(self.temp_dir.name, target_is_directory=True)
            with self.assertRaises(HelperRegistryError):
                HelperRegistry(parent_link / "db.sqlite3", expected_owner_uid=os.getuid())
        self.db_path.unlink()
        target = Path(self.temp_dir.name) / "target.sqlite3"
        target.write_text("not a database", encoding="utf-8")
        self.db_path.symlink_to(target)
        with self.assertRaises(HelperRegistryError):
            HelperRegistry(self.db_path, expected_owner_uid=os.getuid())

    def test_existing_database_must_be_private_and_regular(self):
        self.db_path.chmod(0o644)
        with self.assertRaises(HelperRegistryError):
            HelperRegistry(self.db_path, expected_owner_uid=os.getuid())


    def register(self):
        return self.registry.register_discovered(CONTAINER_ID, inspector=self.inspector())

    def begin(self, request_id="0123456789abcdef0123456789abcdef", operation="docker.start", parameters=None):
        return self.registry.begin_request(
            request_id, operation, CONTAINER_ID, parameters or {},
            peer_uid=os.getuid(), peer_pid=os.getpid(),
        )

    def test_request_ledger_creates_once_and_prevents_duplicate_execution(self):
        self.register()
        first = self.begin()
        duplicate = self.begin()
        self.assertEqual(first["status"], "pending")
        self.assertTrue(first["created"])
        self.assertFalse(duplicate["created"])
        self.assertEqual(len(self.registry.list_audit_events()), 1)
        self.assertEqual(self.registry.list_audit_events()[0]["phase"], "started")

    def test_request_id_cannot_be_reused_for_different_operation(self):
        self.register()
        self.begin()
        with self.assertRaises(RegistryConflictError):
            self.begin(operation="docker.stop")

    def test_completed_request_replay_returns_result_without_new_audit(self):
        self.register()
        self.begin()
        completed = self.registry.complete_request(
            "0123456789abcdef0123456789abcdef",
            outcome="success", peer_uid=os.getuid(), peer_pid=os.getpid(),
        )
        replay = self.begin()
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(completed["outcome"], "success")
        self.assertFalse(replay["created"])
        self.assertEqual(replay["outcome"], "success")
        self.assertEqual(len(self.registry.list_audit_events()), 2)

    def test_pending_request_replay_is_not_marked_executable(self):
        self.register()
        self.begin()
        replay = self.begin()
        self.assertEqual(replay["status"], "pending")
        self.assertFalse(replay["created"])

    def test_request_validation_rejects_unknown_operations_and_parameters(self):
        self.register()
        with self.assertRaises(ValueError):
            self.begin(operation="docker.exec")
        with self.assertRaises(ValueError):
            self.begin(operation="docker.logs", parameters={"lines": 501})
        with self.assertRaises(ValueError):
            self.begin(operation="docker.start", parameters={"shell": "true"})

    def test_completion_requires_started_request_and_stable_reason_code(self):
        with self.assertRaises(HelperRegistryError):
            self.registry.complete_request(
                "0123456789abcdef0123456789abcdef",
                outcome="success", peer_uid=os.getuid(), peer_pid=os.getpid(),
            )
        self.register()
        self.begin()
        with self.assertRaises(ValueError):
            self.registry.complete_request(
                "0123456789abcdef0123456789abcdef",
                outcome="success", reason_code="raw exception or secret",
                peer_uid=os.getuid(), peer_pid=os.getpid(),
            )

    def test_completed_request_cannot_be_rewritten(self):
        self.register()
        self.begin()
        self.registry.complete_request(
            "0123456789abcdef0123456789abcdef",
            outcome="success", peer_uid=os.getuid(), peer_pid=os.getpid(),
        )
        with self.assertRaises(RegistryConflictError):
            self.registry.complete_request(
                "0123456789abcdef0123456789abcdef",
                outcome="failure", peer_uid=os.getuid(), peer_pid=os.getpid(),
            )

    def test_audit_events_reject_update_and_delete(self):
        self.register()
        self.begin()
        import sqlite3
        with sqlite3.connect(self.db_path) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("UPDATE helper_audit_events SET outcome='success' WHERE id=1")
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("DELETE FROM helper_audit_events WHERE id=1")


if __name__ == "__main__":
    unittest.main()
