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
            (0, "cron.service loaded active running Regular background program processing daemon\nssh.service loaded active running OpenBSD Secure Shell server\n", None, False),
            (0, "cron.service enabled enabled\nssh.service enabled enabled\nexample.service disabled disabled\n", None, False),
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

    def test_list_units_supports_offset_pagination(self):
        responses = [
            (0, "alpha.service loaded active running Alpha\nbeta.service loaded active running Beta\n", None, False),
            (0, "alpha.service enabled enabled\nbeta.service disabled disabled\ngamma.service static -\\n", None, False),
        ]
        with patch.object(systemd, "_run", side_effect=responses):
            result = systemd.list_service_units(limit=1, offset=1)

        self.assertEqual(result["total_count"], 3)
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["offset"], 1)
        self.assertEqual(result["limit"], 1)
        self.assertEqual([item["unit"] for item in result["units"]], ["beta.service"])
        self.assertTrue(result["truncated"])
        self.assertEqual(result["next_offset"], 2)
        self.assertFalse(result["collection_truncated"])

    def test_list_units_reports_capture_truncation(self):
        responses = [
            (0, "alpha.service loaded active running Alpha\n", None, True),
            (0, "alpha.service enabled enabled\n", None, False),
        ]
        with patch.object(systemd, "_run", side_effect=responses):
            result = systemd.list_service_units()

        self.assertTrue(result["collection_truncated"])

    def test_list_units_clamps_pagination_parameters(self):
        responses = [
            (0, "alpha.service loaded active running Alpha\n", None, False),
            (0, "alpha.service enabled enabled\n", None, False),
        ]
        with patch.object(systemd, "_run", side_effect=responses):
            result = systemd.list_service_units(limit=0, offset=-10)

        self.assertEqual(result["limit"], 1)
        self.assertEqual(result["offset"], 0)

    def test_get_unit_details_uses_fixed_systemctl_arguments(self):
        with patch.object(systemd, "_run", return_value=(0, "Id=ssh.service\nActiveState=active\n", None, False)) as run:
            result = systemd.get_service_unit("ssh.service")
        self.assertTrue(result["available"])
        self.assertEqual(result["properties"]["ActiveState"], "active")
        self.assertEqual(run.call_args.args[0][-1], "ssh.service")

    def test_logs_limit_is_clamped_and_unit_is_validated(self):
        with patch.object(systemd, "_run", return_value=(0, "line one\nline two\n", None, False)) as run:
            result = systemd.get_service_logs("cron.service", 9999)
        self.assertTrue(result["available"])
        self.assertEqual(result["lines"], ["line one", "line two"])
        self.assertIn("--lines", run.call_args.args[0])
        self.assertIn("500", run.call_args.args[0])
        with self.assertRaises(ValueError):
            systemd.get_service_logs("../bad.service")


if __name__ == "__main__":
    unittest.main()
