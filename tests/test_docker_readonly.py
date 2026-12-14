import json
import unittest
from unittest.mock import patch

from nova.core import docker


class DockerReadOnlyTests(unittest.TestCase):
    def test_daemon_unavailable_is_reported_without_listing(self):
        with patch.object(docker, "_run", return_value=(1, "", "Cannot connect to the Docker daemon")) as run:
            result = docker.list_containers()
        self.assertFalse(result["available"])
        self.assertFalse(result["daemon_available"])
        self.assertIn("daemon unavailable", result["error"])
        self.assertEqual(run.call_count, 1)

    def test_inventory_includes_stopped_containers_and_compose_projects(self):
        container = {
            "ID": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            "Names": "app-db",
            "Image": "postgres:16",
            "State": "exited",
            "Status": "Exited (0) 2 hours ago",
            "Ports": "",
            "Labels": "com.docker.compose.project=app,com.docker.compose.project.working_dir=/srv/app",
        }
        responses = [
            (0, "27.5.1\n", None),
            (0, json.dumps(container) + "\n", None),
        ]
        with patch.object(docker, "_run", side_effect=responses):
            result = docker.list_containers()
        self.assertTrue(result["available"])
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["containers"][0]["state"], "exited")
        self.assertEqual(result["compose_projects"][0]["name"], "app")
        self.assertEqual(result["compose_projects"][0]["working_dir"], "/srv/app")

    def test_limit_is_clamped_and_invalid_container_ids_are_ignored(self):
        invalid = {"ID": "not-an-id", "Names": "bad"}
        with patch.object(docker, "_run", side_effect=[
            (0, "27.5.1\n", None),
            (0, json.dumps(invalid) + "\n", None),
        ]):
            result = docker.list_containers(9999)
        self.assertEqual(result["count"], 0)
        self.assertFalse(result["truncated"])


if __name__ == "__main__":
    unittest.main()
