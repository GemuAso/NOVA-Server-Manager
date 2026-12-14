import tempfile
import unittest
from pathlib import Path

from nova.core.docker_admin import (
    DockerRegistry,
    build_action_plan,
    validate_container_id,
    validate_restart_policy,
)


class DockerRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = Path(self.temp_dir.name) / "nova-test.sqlite3"
        self.registry = DockerRegistry(self.db_path)
        self.container_id = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"

    def register(self):
        return self.registry.register(self.container_id, "test-app", "example/app:1")

    def test_registration_is_explicit_persistent_and_idempotent(self):
        first = self.register()
        second = self.registry.register(self.container_id.upper(), "test-app", "example/app:1")
        self.assertEqual(first["container_id"], self.container_id)
        self.assertEqual(second["registered_at"], first["registered_at"])
        self.assertEqual(len(self.registry.list_registered()), 1)

        reopened = DockerRegistry(self.db_path)
        self.assertEqual(reopened.get(self.container_id)["name"], "test-app")

    def test_registration_updates_snapshot_without_changing_identity_or_timestamp(self):
        first = self.register()
        updated = self.registry.register(self.container_id, "renamed-app", "example/app:2", "compose")
        self.assertEqual(updated["name"], "renamed-app")
        self.assertEqual(updated["image"], "example/app:2")
        self.assertEqual(updated["source"], "compose")
        self.assertEqual(updated["registered_at"], first["registered_at"])

    def test_unregister_removes_only_registry_entry(self):
        self.register()
        self.assertTrue(self.registry.unregister(self.container_id))
        self.assertFalse(self.registry.unregister(self.container_id))
        self.assertEqual(self.registry.list_registered(), [])

    def test_invalid_registration_data_is_rejected(self):
        invalid = [
            ("../etc/passwd", "app", "image:1", "docker"),
            (self.container_id, "-bad", "image:1", "docker"),
            (self.container_id, "app", "image with spaces", "docker"),
            (self.container_id, "app", "image:1", "shell"),
        ]
        for container_id, name, image, source in invalid:
            with self.subTest(container_id=container_id, name=name, image=image, source=source):
                with self.assertRaises(ValueError):
                    self.registry.register(container_id, name, image, source)

    def test_container_id_is_normalized_and_rejects_arguments(self):
        self.assertEqual(validate_container_id(self.container_id.upper()), self.container_id)
        for value in ("--all", "abc;id", "../container", "g" * 64, "a" * 11):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_container_id(value)

    def test_action_plan_requires_explicit_registration(self):
        with self.assertRaisesRegex(ValueError, "not registered"):
            build_action_plan(self.registry, self.container_id, "start")

    def test_lifecycle_plans_use_only_fixed_arguments_and_require_confirmation(self):
        self.register()
        expected = {
            "start": ("docker", "start", self.container_id),
            "stop": ("docker", "stop", "--time", "10", self.container_id),
            "restart": ("docker", "restart", "--time", "10", self.container_id),
        }
        for action, argv in expected.items():
            with self.subTest(action=action):
                plan = build_action_plan(self.registry, self.container_id, action)
                self.assertEqual(plan.argv, argv)
                self.assertTrue(plan.mutating)
                self.assertTrue(plan.requires_confirmation)
                self.assertFalse(hasattr(plan, "execute"))

    def test_read_only_plans_are_fixed_and_do_not_require_confirmation(self):
        self.register()
        detail = build_action_plan(self.registry, self.container_id, "detail")
        logs = build_action_plan(self.registry, self.container_id, "logs", log_lines=9999)
        policy = build_action_plan(self.registry, self.container_id, "restart_policy")
        self.assertEqual(detail.argv, ("docker", "inspect", "--type", "container", self.container_id))
        self.assertEqual(logs.argv, ("docker", "logs", "--tail", "500", "--timestamps", self.container_id))
        self.assertIn("{{json .HostConfig.RestartPolicy}}", policy.argv)
        for plan in (detail, logs, policy):
            self.assertFalse(plan.mutating)
            self.assertFalse(plan.requires_confirmation)

    def test_log_lines_are_clamped_and_invalid_values_rejected(self):
        self.register()
        self.assertIn("1", build_action_plan(self.registry, self.container_id, "logs", log_lines=0).argv)
        with self.assertRaises(ValueError):
            build_action_plan(self.registry, self.container_id, "logs", log_lines="many")

    def test_restart_policy_update_is_allowlisted_and_separately_confirmed(self):
        self.register()
        plan = build_action_plan(
            self.registry, self.container_id, "set_restart_policy", restart_policy="on-failure:5"
        )
        self.assertEqual(
            plan.argv, ("docker", "update", "--restart=on-failure:5", self.container_id)
        )
        self.assertTrue(plan.mutating)
        self.assertTrue(plan.requires_confirmation)
        for policy in ("--help", "always;id", "on-failure:0", "on-failure:100", "unless-stopped extra"):
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                validate_restart_policy(policy)

    def test_restart_policy_requires_explicit_value_and_action_is_closed(self):
        self.register()
        with self.assertRaises(ValueError):
            build_action_plan(self.registry, self.container_id, "set_restart_policy")
        with self.assertRaises(ValueError):
            build_action_plan(self.registry, self.container_id, "exec")


if __name__ == "__main__":
    unittest.main()
