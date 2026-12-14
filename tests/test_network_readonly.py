import json
import unittest
from unittest.mock import patch

from nova.core import network


class NetworkDiagnosticsTests(unittest.TestCase):
    def _run_all(self, responses):
        with patch.object(network.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}"), \
             patch.object(network, "_run", side_effect=responses), \
             patch.object(network.glob, "glob", side_effect=lambda pattern: ["/etc/netplan/01-main.yaml"] if pattern.endswith("*.yaml") else []), \
             patch.object(network, "_resolver_config", return_value={
                 "source": "/etc/resolv.conf",
                 "nameservers": ["127.0.0.53"],
                 "search_domains": ["example.test"],
                 "options": ["edns0"],
                 "error": None,
             }):
            return network.get_network_diagnostics()

    def test_collects_interfaces_routes_backends_profiles_and_dns_read_only(self):
        links = [{
            "ifname": "enp1s0", "ifindex": 2, "operstate": "UP",
            "flags": ["BROADCAST", "UP"], "mtu": 1500,
            "address": "00:11:22:33:44:55", "link_type": "ether",
        }]
        addresses = [{
            "ifname": "enp1s0", "addr_info": [
                {"family": "inet", "local": "192.0.2.10", "prefixlen": 24, "scope": "global"},
                {"family": "inet6", "local": "2001:db8::10", "prefixlen": 64, "scope": "global"},
            ],
        }]
        routes = [{"dst": "default", "gateway": "192.0.2.1", "dev": "enp1s0"}]
        responses = [
            (0, json.dumps(links), None),
            (0, json.dumps(addresses), None),
            (0, json.dumps(routes), None),
            (0, "active\n", None),
            (3, "inactive\n", None),
            (0, "Home\\: Office:11111111-2222-3333-4444-555555555555:802-3-ethernet:enp1s0\n", None),
            (0, "Global: 1.1.1.1 1.0.0.1\nenp1s0: 192.0.2.53\n", None),
        ]
        result = self._run_all(responses)
        self.assertTrue(result["available"])
        self.assertTrue(result["read_only"])
        self.assertEqual(result["interfaces"][0]["name"], "enp1s0")
        self.assertEqual(len(result["interfaces"][0]["addresses"]), 2)
        self.assertEqual(result["routes"][0]["gateway"], "192.0.2.1")
        self.assertTrue(result["backends"]["network_manager"]["service_active"])
        self.assertEqual(result["backends"]["network_manager"]["profiles"][0]["name"], "Home: Office")
        self.assertEqual(result["backends"]["netplan"]["configuration_files"], ["01-main.yaml"])
        self.assertFalse(result["backends"]["systemd_networkd"]["service_active"])
        self.assertIn("1.1.1.1", result["dns"]["nameservers"])

    def test_missing_optional_tools_are_reported_without_failure(self):
        with patch.object(network.shutil, "which", side_effect=lambda name: "/usr/bin/ip" if name == "ip" else None), \
             patch.object(network, "_run", side_effect=[
                 (0, "[]", None), (0, "[]", None), (0, "[]", None),
                 (3, "inactive", None), (3, "inactive", None),
             ]), \
             patch.object(network.glob, "glob", return_value=[]), \
             patch.object(network, "_resolver_config", return_value={
                 "source": "/etc/resolv.conf", "nameservers": [], "search_domains": [],
                 "options": [], "error": None,
             }):
            result = network.get_network_diagnostics()
        self.assertTrue(result["available"])
        self.assertFalse(result["backends"]["network_manager"]["installed"])
        self.assertFalse(result["backends"]["netplan"]["installed"])
        self.assertFalse(result["backends"]["systemd_networkd"]["installed"])
        self.assertEqual(result["backends"]["network_manager"]["profiles"], [])

    def test_invalid_ip_json_is_reported(self):
        with patch.object(network.shutil, "which", side_effect=lambda name: "/usr/bin/ip" if name == "ip" else None), \
             patch.object(network, "_run", side_effect=[
                 (0, "not-json", None), (0, "[]", None), (0, "[]", None),
                 (3, "inactive", None), (3, "inactive", None),
             ]), \
             patch.object(network.glob, "glob", return_value=[]), \
             patch.object(network, "_resolver_config", return_value={
                 "source": "/etc/resolv.conf", "nameservers": [], "search_domains": [],
                 "options": [], "error": None,
             }):
            result = network.get_network_diagnostics()
        self.assertFalse(result["available"])
        self.assertIn("could not be parsed", result["errors"]["links"])

    def test_nmcli_escaped_fields_are_split_safely(self):
        self.assertEqual(
            network._split_nmcli_line(r"Office\: VLAN:uuid:type:eth0"),
            ["Office: VLAN", "uuid", "type", "eth0"],
        )


if __name__ == "__main__":
    unittest.main()
