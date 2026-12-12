import unittest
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

if __name__ == "__main__": unittest.main()
