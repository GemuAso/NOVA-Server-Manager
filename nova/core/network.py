"""Read-only network diagnostics for Linux hosts.

No network profiles, links, routes, DNS settings, or firewall rules are changed.
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
from typing import Any

_MAX_OUTPUT = 256 * 1024
_SAFE_ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"}


def _run(args: list[str], timeout: float = 4.0) -> tuple[int | None, str, str | None]:
    """Run a fixed, internally constructed command without a shell."""
    executable = shutil.which(args[0])
    if executable is None:
        return None, "", f"{args[0]} is not installed or not in PATH"
    try:
        result = subprocess.run(
            [executable, *args[1:]],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            env=_SAFE_ENV,
        )
        return result.returncode, result.stdout[:_MAX_OUTPUT], result.stderr[:2000] or None
    except subprocess.TimeoutExpired:
        return None, "", f"{args[0]} timed out after {timeout:g}s"
    except OSError as exc:
        return None, "", f"Could not execute {args[0]}: {exc.__class__.__name__}"


def _json_command(args: list[str]) -> tuple[list[Any], str | None]:
    code, output, error = _run(args)
    if code != 0:
        return [], error or f"{args[0]} query failed"
    try:
        value = json.loads(output or "[]")
        if not isinstance(value, list):
            raise ValueError
        return value, None
    except (ValueError, TypeError):
        return [], f"{args[0]} returned data that could not be parsed"


def _split_nmcli_line(line: str) -> list[str]:
    """Split nmcli terse output while respecting backslash-escaped separators."""
    fields: list[str] = []
    current: list[str] = []
    escaped = False
    for char in line:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":":
            fields.append("".join(current))
            current = []
        else:
            current.append(char)
    if escaped:
        current.append("\\")
    fields.append("".join(current))
    return fields


def _network_manager_profiles() -> tuple[list[dict[str, str]], str | None]:
    if shutil.which("nmcli") is None:
        return [], "nmcli is not installed"
    code, output, error = _run([
        "nmcli", "--terse", "--escape", "yes",
        "--fields", "NAME,UUID,TYPE,DEVICE", "connection", "show",
    ])
    if code != 0:
        return [], error or "NetworkManager profile query failed"
    profiles: list[dict[str, str]] = []
    for line in output.splitlines()[:300]:
        fields = _split_nmcli_line(line)
        if len(fields) != 4:
            continue
        name, uuid, connection_type, device = fields
        profiles.append({
            "name": name,
            "uuid": uuid,
            "type": connection_type,
            "device": device or "",
        })
    return profiles, None


def _resolver_config() -> dict[str, Any]:
    path = "/etc/resolv.conf"
    result: dict[str, Any] = {
        "source": path,
        "nameservers": [],
        "search_domains": [],
        "options": [],
        "error": None,
    }
    try:
        with open(path, "r", encoding="utf-8") as handle:
            for raw_line in handle:
                line = raw_line.split("#", 1)[0].strip()
                if not line:
                    continue
                parts = line.split()
                if parts[0] == "nameserver" and len(parts) >= 2:
                    result["nameservers"].append(parts[1])
                elif parts[0] in {"search", "domain"}:
                    result["search_domains"].extend(parts[1:])
                elif parts[0] == "options":
                    result["options"].extend(parts[1:])
    except (OSError, UnicodeError) as exc:
        result["error"] = f"Could not read resolver configuration: {exc.__class__.__name__}"
    return result


def _resolver_diagnostics() -> dict[str, Any]:
    if shutil.which("resolvectl") is None:
        return _resolver_config()
    code, output, error = _run(["resolvectl", "dns"])
    if code != 0:
        fallback = _resolver_config()
        fallback["error"] = error or "resolvectl query failed"
        return fallback

    servers: dict[str, list[str]] = {}
    for line in output.splitlines():
        if ":" not in line:
            continue
        scope, values = line.split(":", 1)
        servers[scope.strip() or "global"] = values.split()
    fallback = _resolver_config()
    return {
        "source": "resolvectl",
        "servers_by_link": servers,
        "nameservers": sorted({server for values in servers.values() for server in values}),
        "search_domains": fallback["search_domains"],
        "options": fallback["options"],
        "error": fallback["error"],
    }


def get_network_diagnostics() -> dict[str, Any]:
    """Return interface, route, resolver and network-backend inventory."""
    links, link_error = _json_command(["ip", "-j", "-details", "link", "show"])
    address_data, address_error = _json_command(["ip", "-j", "address", "show"])
    route_data, route_error = _json_command(["ip", "-j", "route", "show", "table", "all"])

    addresses_by_name: dict[str, list[dict[str, Any]]] = {}
    for item in address_data:
        ifname = item.get("ifname")
        if not isinstance(ifname, str):
            continue
        addresses: list[dict[str, Any]] = []
        for address in item.get("addr_info", []):
            if not isinstance(address, dict) or not address.get("local"):
                continue
            addresses.append({
                "family": address.get("family"),
                "address": address.get("local"),
                "prefix_length": address.get("prefixlen"),
                "scope": address.get("scope"),
                "broadcast": address.get("broadcast"),
            })
        addresses_by_name[ifname] = addresses

    interfaces: list[dict[str, Any]] = []
    for item in links:
        if not isinstance(item, dict):
            continue
        name = item.get("ifname")
        if not isinstance(name, str):
            continue
        link_info = item.get("linkinfo") if isinstance(item.get("linkinfo"), dict) else {}
        interfaces.append({
            "name": name,
            "index": item.get("ifindex"),
            "state": item.get("operstate", "UNKNOWN"),
            "flags": item.get("flags", []),
            "mtu": item.get("mtu"),
            "mac": item.get("address"),
            "link_type": item.get("link_type"),
            "kind": link_info.get("info_kind"),
            "addresses": addresses_by_name.get(name, []),
        })

    nm_active_code, nm_active_output, nm_active_error = _run(
        ["systemctl", "is-active", "NetworkManager"]
    )
    networkd_active_code, networkd_active_output, networkd_active_error = _run(
        ["systemctl", "is-active", "systemd-networkd"]
    )
    netplan_files = sorted(
        path for pattern in ("/etc/netplan/*.yaml", "/etc/netplan/*.yml")
        for path in glob.glob(pattern)
    )
    profiles, profiles_error = _network_manager_profiles()

    backends = {
        "network_manager": {
            "installed": shutil.which("nmcli") is not None,
            "service_active": nm_active_code == 0,
            "service_state": nm_active_output.strip() or (
                "unknown" if nm_active_code is None else "inactive"
            ),
            "profiles": profiles,
            "profiles_error": profiles_error,
            "service_error": nm_active_error,
        },
        "netplan": {
            "installed": shutil.which("netplan") is not None,
            "configuration_files": [os.path.basename(path) for path in netplan_files],
        },
        "systemd_networkd": {
            "installed": shutil.which("networkctl") is not None,
            "service_active": networkd_active_code == 0,
            "service_state": networkd_active_output.strip() or (
                "unknown" if networkd_active_code is None else "inactive"
            ),
            "service_error": networkd_active_error,
        },
    }

    resolver = _resolver_diagnostics()
    return {
        "available": link_error is None and address_error is None,
        "interfaces": interfaces,
        "routes": route_data,
        "backends": backends,
        "dns": resolver,
        "errors": {
            "links": link_error,
            "addresses": address_error,
            "routes": route_error,
        },
        "read_only": True,
    }
