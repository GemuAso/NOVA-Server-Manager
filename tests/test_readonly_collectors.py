import unittest
from unittest.mock import patch
from nova.core import collectors
from nova.api.main import dashboard, health
from nova.core.collectors import get_docker_info, get_network_info, get_system_info, get_systemd_services

class ReadOnlyCollectorTests(unittest.TestCase):
    def test_system_info_has_expected_shape(self):
        data = get_system_info()
        for key in ("hostname", "os", "kernel", "architecture", "cpu_logical_count", "memory", "root_filesystem"): self.assertIn(key, data)
        self.assertIsInstance(data["cpu_logical_count"], int)
    def test_network_info_has_expected_shape(self):
        data = get_network_info(); self.assertIn("interfaces", data); self.assertIn("default_routes", data); self.assertIsInstance(data["interfaces"], list)
    def test_systemd_info_has_expected_shape(self):
        data = get_systemd_services(); self.assertIn("available", data); self.assertIn("services", data); self.assertIsInstance(data["services"], list)
    def test_docker_info_has_expected_shape(self):
        data = get_docker_info(); self.assertIn("available", data); self.assertIn("containers", data); self.assertIsInstance(data["containers"], list)
    def test_health_identifies_read_only_mode(self):
        data = health(); self.assertEqual(data["status"], "ok"); self.assertEqual(data["mode"], "development-read-only")
    def test_dashboard_contains_read_only_notice(self):
        response = dashboard(); self.assertIn("text/html", response.media_type); self.assertIn("solo lectura", response.body.decode("utf-8"))


    def test_cpu_model_prefers_model_name_over_processor_id(self):
        cpuinfo = """processor : 0
vendor_id : AuthenticAMD
model name : AMD A9-9425 RADEON R5
processor : 1
model name : AMD A9-9425 RADEON R5
"""
        with patch.object(collectors, "_read_text", return_value=cpuinfo):
            self.assertEqual(collectors._cpu_model(), "AMD A9-9425 RADEON R5")

    def test_cpu_model_uses_hardware_when_model_name_is_absent(self):
        cpuinfo = """processor : 0
Hardware : Raspberry Pi 4 Model B Rev 1.5
"""
        with patch.object(collectors, "_read_text", return_value=cpuinfo):
            self.assertEqual(
                collectors._cpu_model(),
                "Raspberry Pi 4 Model B Rev 1.5",
            )

    def test_cpu_model_does_not_return_processor_number(self):
        cpuinfo = """processor : 0
processor : 1
"""
        with patch.object(collectors, "_read_text", return_value=cpuinfo):
            self.assertIsNone(collectors._cpu_model())

    def test_cpu_model_returns_none_when_cpuinfo_is_unavailable(self):
        with patch.object(collectors, "_read_text", return_value=None):
            self.assertIsNone(collectors._cpu_model())


if __name__ == "__main__": unittest.main()
