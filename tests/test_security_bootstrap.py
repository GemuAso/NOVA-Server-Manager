import sqlite3
import tempfile
import unittest
from pathlib import Path

from nova.core.security import AuthStore, SecurityInputError
from nova.security_cli import bootstrap_admin


class FirstAdminBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = Path(self.temp_dir.name) / "nova-security.sqlite3"

    def test_bootstrap_creates_exactly_one_admin_with_private_database(self):
        username = bootstrap_admin(
            self.db_path, "First.Admin", "a sufficiently long password", "a sufficiently long password"
        )
        self.assertEqual(username, "first.admin")
        self.assertEqual(self.db_path.stat().st_mode & 0o777, 0o600)

        store = AuthStore(self.db_path)
        token = store.login("first.admin", "a sufficiently long password")
        self.assertEqual(store.authenticate(token).role, "admin")
        with sqlite3.connect(self.db_path) as connection:
            row = connection.execute(
                "SELECT role, password_hash FROM nova_users WHERE username = ?",
                ("first.admin",),
            ).fetchone()
        self.assertEqual(row[0], "admin")
        self.assertNotEqual(row[1], b"a sufficiently long password")

    def test_bootstrap_refuses_existing_database_path(self):
        bootstrap_admin(
            self.db_path, "First.Admin", "a sufficiently long password", "a sufficiently long password"
        )
        with self.assertRaisesRegex(SecurityInputError, "existing database"):
            bootstrap_admin(
                self.db_path, "Second.Admin", "another long password", "another long password"
            )
        store = AuthStore(self.db_path)
        with self.assertRaises(SecurityInputError):
            store.create_first_admin("Second.Admin", "another long password")

    def test_bootstrap_rejects_mismatched_password_confirmation(self):
        with self.assertRaisesRegex(SecurityInputError, "does not match"):
            bootstrap_admin(self.db_path, "First.Admin", "a sufficiently long password", "not the same")
        self.assertFalse(self.db_path.exists())

    def test_bootstrap_requires_existing_parent_directory(self):
        missing_path = self.db_path.parent / "missing" / "security.sqlite3"
        with self.assertRaisesRegex(SecurityInputError, "parent directory"):
            bootstrap_admin(
                missing_path, "First.Admin", "a sufficiently long password", "a sufficiently long password"
            )
        self.assertFalse(missing_path.parent.exists())

    def test_bootstrap_does_not_create_an_account_after_invalid_username(self):
        with self.assertRaises(SecurityInputError):
            bootstrap_admin(
                self.db_path, "x", "a sufficiently long password", "a sufficiently long password"
            )
        self.assertFalse(self.db_path.exists())


if __name__ == "__main__":
    unittest.main()
