import unittest
from unittest.mock import patch

from nova.core import collectors


class PowerSupplyTests(unittest.TestCase):
    def test_reports_battery_percentage_status_and_external_power(self):
        values = {
            "/sys/class/power_supply/BAT0/type": "Battery",
            "/sys/class/power_supply/BAT0/capacity": "73",
            "/sys/class/power_supply/BAT0/status": "Charging",
            "/sys/class/power_supply/AC/type": "Mains",
            "/sys/class/power_supply/AC/online": "1",
        }
        with patch.object(collectors.glob, "glob", return_value=[
            "/sys/class/power_supply/BAT0", "/sys/class/power_supply/AC"
        ]), patch.object(collectors, "_read_text", side_effect=lambda path: values.get(path)):
            result = collectors._power_supply()
        self.assertEqual(result["battery"], {
            "available": True, "percentage": 73, "status": "Charging"
        })
        self.assertEqual(result["external_power"], {
            "available": True, "connected": True
        })

    def test_reports_unavailable_when_host_has_no_battery_or_power_supply(self):
        with patch.object(collectors.glob, "glob", return_value=[]):
            result = collectors._power_supply()
        self.assertEqual(result["battery"], {
            "available": False, "percentage": None, "status": None
        })
        self.assertEqual(result["external_power"], {
            "available": False, "connected": None
        })

    def test_invalid_capacity_is_unavailable_but_status_is_preserved(self):
        values = {
            "/sys/class/power_supply/BAT0/type": "Battery",
            "/sys/class/power_supply/BAT0/capacity": "unknown",
            "/sys/class/power_supply/BAT0/status": "Discharging",
        }
        with patch.object(collectors.glob, "glob", return_value=[
            "/sys/class/power_supply/BAT0"
        ]), patch.object(collectors, "_read_text", side_effect=lambda path: values.get(path)):
            result = collectors._power_supply()
        self.assertTrue(result["battery"]["available"])
        self.assertIsNone(result["battery"]["percentage"])
        self.assertEqual(result["battery"]["status"], "Discharging")


if __name__ == "__main__":
    unittest.main()
