import unittest
from unittest.mock import patch

from nova.api import main


class DashboardApiTests(unittest.TestCase):
    def test_systemd_endpoint_forwards_limit_and_offset(self):
        expected = {"available": True, "units": [], "count": 0, "total_count": 0}
        with patch.object(main, "list_service_units", return_value=expected) as mocked:
            result = main.systemd_units(limit=50, offset=100)

        self.assertEqual(result, expected)
        mocked.assert_called_once_with(limit=50, offset=100)

    def test_dashboard_serves_module_navigation_and_read_only_warning(self):
        response = main.dashboard()
        content = response.body.decode("utf-8")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Servicios systemd", content)
        self.assertIn("Docker / Compose", content)
        self.assertIn("Red y conectividad", content)
        self.assertIn("solo lectura", content.lower())
        self.assertIn("textContent", content)
        self.assertNotIn("innerHTML", content)


if __name__ == "__main__":
    unittest.main()
