"""Read-only Docker inventory adapter. No container mutations are exposed."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from typing import Any

_CONTAINER_ID_RE = re.compile(r"^[0-9a-fA-F]{12,64}$")
_MAX_OUTPUT = 256 * 1024


def _run(args: list[str], timeout: float = 6.0) -> tuple[int | None, str, str | None, bool]:
    executable = shutil.which(args[0])
    if executable is None:
        return None, "", f"{args[0]} is not installed or not in PATH", False
    try:
        result = subprocess.run(
            [executable, *args[1:]],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"},
        )
        return result.returncode, result.stdout[:_MAX_OUTPUT], result.stderr[:2000] or None, len(result.stdout) > _MAX_OUTPUT
    except subprocess.TimeoutExpired:
        return None, "", f"{args[0]} timed out after {timeout:g}s", False
    except OSError as exc:
        return None, "", f"Could not execute {args[0]}: {exc.__class__.__name__}", False


def list_containers(limit: int = 100) -> dict[str, Any]:
    limit = max(1, min(int(limit), 300))
    version_code, version_output, version_error, version_truncated = _run(
        ["docker", "info", "--format", "{{.ServerVersion}}"]
    )
    if version_code != 0:
        cli_available = shutil.which("docker") is not None
        error = version_error or "Docker daemon unavailable or access denied"
        if version_code == 1 and version_error:
            lowered = version_error.lower()
            if "permission denied" in lowered:
                error = "Docker CLI available but daemon access denied"
            elif "cannot connect" in lowered or "is the docker daemon running" in lowered:
                error = "Docker CLI available but daemon unavailable"
        return {
            "available": False,
            "cli_available": cli_available,
            "daemon_available": False,
            "version": None,
            "containers": [],
            "count": 0,
            "error": error,
            "collection_truncated": version_truncated,
        }

    code, output, error, output_truncated = _run(["docker", "ps", "--all", "--no-trunc", "--format", "{{json .}}"])
    if code != 0:
        return {
            "available": False,
            "cli_available": True,
            "daemon_available": True,
            "version": version_output.strip() or None,
            "containers": [],
            "count": 0,
            "error": error or "Docker container inventory query failed",
            "collection_truncated": output_truncated,
        }

    containers: list[dict[str, Any]] = []
    projects: dict[str, dict[str, Any]] = {}
    for line in output.splitlines():
        try:
            item = json.loads(line)
        except (ValueError, TypeError):
            continue
        container_id = str(item.get("ID") or "")
        if not _CONTAINER_ID_RE.fullmatch(container_id):
            continue
        labels_raw = item.get("Labels") or ""
        labels: dict[str, str] = {}
        for pair in labels_raw.split(","):
            if "=" in pair:
                key, value = pair.split("=", 1)
                labels[key] = value
        project = labels.get("com.docker.compose.project")
        working_dir = labels.get("com.docker.compose.project.working_dir")
        name = str(item.get("Names") or "")
        container = {
            "id": container_id,
            "name": name,
            "image": item.get("Image"),
            "state": item.get("State"),
            "status": item.get("Status"),
            "ports": item.get("Ports"),
            "compose_project": project,
        }
        containers.append(container)
        if project:
            entry = projects.setdefault(project, {"name": project, "working_dir": working_dir, "containers": 0})
            entry["containers"] += 1
            if not entry["working_dir"] and working_dir:
                entry["working_dir"] = working_dir

    containers.sort(key=lambda item: (item["name"].lower(), item["id"]))
    all_count = len(containers)
    return {
        "available": True,
        "cli_available": True,
        "daemon_available": True,
        "version": version_output.strip() or None,
        "count": min(all_count, limit),
        "truncated": all_count > limit or output_truncated,
        "collection_truncated": output_truncated,
        "total_count": all_count,
        "containers": containers[:limit],
        "compose_projects": sorted(projects.values(), key=lambda item: item["name"].lower()),
        "error": None,
    }
