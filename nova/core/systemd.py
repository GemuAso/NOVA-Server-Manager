"""Read-only systemd inventory and inspection adapter.

This module deliberately exposes no service mutation operations.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from typing import Any

_UNIT_RE = re.compile(r"^[A-Za-z0-9_.@:-]+\.service$")
_MAX_OUTPUT = 128 * 1024


def validate_unit_name(unit: str) -> str:
    if not isinstance(unit, str) or unit.startswith("-") or not _UNIT_RE.fullmatch(unit):
        raise ValueError("Invalid systemd service unit name")
    return unit


def _run(
    args: list[str],
    timeout: float = 5.0,
) -> tuple[int | None, str, str | None, bool]:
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
        truncated = len(result.stdout) > _MAX_OUTPUT
        return (
            result.returncode,
            result.stdout[:_MAX_OUTPUT],
            result.stderr[:2000] or None,
            truncated,
        )
    except subprocess.TimeoutExpired:
        return None, "", f"{args[0]} timed out after {timeout:g}s", False
    except OSError as exc:
        return None, "", f"Could not execute {args[0]}: {exc.__class__.__name__}", False


def list_service_units(limit: int = 200, offset: int = 0) -> dict[str, Any]:
    limit = max(1, min(int(limit), 500))
    offset = max(0, int(offset))

    code, output, error, runtime_truncated = _run(
        ["systemctl", "list-units", "--all", "--type=service", "--no-legend", "--no-pager"]
    )
    if code != 0:
        return {
            "available": False,
            "units": [],
            "count": 0,
            "total_count": 0,
            "offset": offset,
            "limit": limit,
            "truncated": False,
            "next_offset": None,
            "collection_truncated": runtime_truncated,
            "error": error or "systemctl query failed",
        }

    units: dict[str, dict[str, str]] = {}
    for line in output.splitlines():
        parts = line.split(None, 4)
        if len(parts) < 4 or not parts[0].endswith(".service"):
            continue
        name = parts[0]
        if not _UNIT_RE.fullmatch(name):
            continue
        units[name] = {
            "unit": name,
            "load": parts[1],
            "active": parts[2],
            "sub": parts[3],
            "description": parts[4] if len(parts) > 4 else "",
            "unit_file_state": "unknown",
        }

    file_code, file_output, file_error, files_truncated = _run(
        ["systemctl", "list-unit-files", "--type=service", "--no-legend", "--no-pager"]
    )
    if file_code == 0:
        for line in file_output.splitlines():
            parts = line.split()
            if len(parts) < 2 or not parts[0].endswith(".service"):
                continue
            name = parts[0]
            if not _UNIT_RE.fullmatch(name):
                continue
            item = units.setdefault(name, {
                "unit": name,
                "load": "unknown",
                "active": "inactive",
                "sub": "dead",
                "description": "",
                "unit_file_state": "unknown",
            })
            item["unit_file_state"] = parts[1]
    else:
        file_error = file_error or "systemctl list-unit-files query failed"

    result = sorted(units.values(), key=lambda item: item["unit"])
    total_count = len(result)
    page = result[offset:offset + limit]
    has_more = offset + len(page) < total_count

    return {
        "available": True,
        "count": len(page),
        "total_count": total_count,
        "offset": offset,
        "limit": limit,
        "units": page,
        "truncated": has_more,
        "next_offset": offset + len(page) if has_more else None,
        "collection_truncated": runtime_truncated or files_truncated,
        "error": file_error,
    }


def get_service_unit(unit: str) -> dict[str, Any]:
    name = validate_unit_name(unit)
    code, output, error, _ = _run([
        "systemctl", "show", "--no-pager",
        "--property=Id,Description,LoadState,ActiveState,SubState,UnitFileState,FragmentPath",
        name,
    ])
    if code != 0:
        return {"available": False, "unit": name, "properties": {}, "error": error or "systemctl query failed"}
    properties: dict[str, str] = {}
    for line in output.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            properties[key] = value
    return {"available": True, "unit": name, "properties": properties, "error": None}


def get_service_logs(unit: str, lines: int = 100) -> dict[str, Any]:
    name = validate_unit_name(unit)
    count = max(1, min(int(lines), 500))
    code, output, error, _ = _run([
        "journalctl", "--unit", name, "--lines", str(count), "--no-pager", "--output=short-iso"
    ], timeout=8.0)
    return {
        "available": code == 0,
        "unit": name,
        "lines": output.splitlines(),
        "error": error if code != 0 else None,
    }
