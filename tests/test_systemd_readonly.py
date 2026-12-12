import unittest
from unittest.mock import patch

from nova.core import systemd


class SystemdReadOnlyTests(unittest.TestCase):
    def test_validate_unit_name_rejects_paths_and_arguments(self):
        for value in ("../../ssh.service", "ssh.service;id", "ssh", "-x.service", "foo.service extra"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                systemd.validate_unit_name(value)

    def test_list_units_combines_runtime_and_enablement_state(self):
        responses = [
            (0, "cron.service loaded active running Regular background program processing daemon\nssh.service loaded active running OpenBSD Secure Shell server\n", None),
            (0, "cron.service enabled enabled\nssh.service enabled enabled\nexample.service disabled disabled\n", None),
        ]
        with patch.object(systemd, "_run", side_effect=responses) as run:
            result = systemd.list_service_units()
        self.assertTrue(result["available"])
        self.assertEqual(result["count"], 3)
        cron = next(item for item in result["units"] if item["unit"] == "cron.service")
        self.assertEqual(cron["active"], "active")
        self.assertEqual(cron["unit_file_state"], "enabled")
        example = next(item for item in result["units"] if item["unit"] == "example.service")
        self.assertEqual(example["active"], "inactive")
        self.assertEqual(example["unit_file_state"], "disabled")
        self.assertEqual(run.call_count, 2)

    def test_get_unit_details_uses_fixed_systemctl_arguments(self):
        with patch.object(systemd, "_run", return_value=(0, "Id=ssh.service\nActiveState=active\n", None)) as run:
            result = systemd.get_service_unit("ssh.service")
        self.assertTrue(result["available"])
        self.assertEqual(result["properties"]["ActiveState"], "active")
        self.assertEqual(run.call_args.args[0][-1], "ssh.service")

    def test_logs_limit_is_clamped_and_unit_is_validated(self):
        with patch.object(systemd, "_run", return_value=(0, "line one\nline two\n", None)) as run:
            result = systemd.get_service_logs("cron.service", 9999)
        self.assertTrue(result["available"])
        self.assertEqual(result["lines"], ["line one", "line two"])
        self.assertIn("--lines", run.call_args.args[0])
        self.assertIn("500", run.call_args.args[0])
        with self.assertRaises(ValueError):
            systemd.get_service_logs("../bad.service")


if __name__ == "__main__":
    unittest.main()
