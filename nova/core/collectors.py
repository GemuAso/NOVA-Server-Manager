"""Read-only Linux host collectors. No privileged or mutating operations."""
from __future__ import annotations
import glob, json, os, platform, shutil, subprocess
from typing import Any

def _read_text(path: str) -> str | None:
    try:
        with open(path, "r", encoding="utf-8") as handle: return handle.read()
    except (OSError, UnicodeError): return None

def _command(args: list[str], timeout: float = 3.0) -> tuple[int | None, str, str | None]:
    executable = shutil.which(args[0])
    if executable is None: return None, "", f"{args[0]} is not installed or not in PATH"
    try:
        result = subprocess.run([executable, *args[1:]], capture_output=True, text=True, timeout=timeout, check=False, env={**os.environ, "LC_ALL": "C"})
        return result.returncode, result.stdout[:65536], result.stderr[:2000] or None
    except subprocess.TimeoutExpired: return None, "", f"{args[0]} timed out after {timeout:g}s"
    except OSError as exc: return None, "", f"Could not execute {args[0]}: {exc.__class__.__name__}"

def _cpu_model() -> str | None:
    content = _read_text("/proc/cpuinfo")
    if not content:
        return None

    models: dict[str, str] = {}
    for line in content.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if value and key in {"model name", "hardware"} and key not in models:
            models[key] = value

    return models.get("model name") or models.get("hardware")

def _memory() -> dict[str, int] | None:
    content = _read_text("/proc/meminfo")
    if not content: return None
    values: dict[str, int] = {}
    for line in content.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].rstrip(":") in {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"}:
            try: values[parts[0].rstrip(":")] = int(parts[1]) * 1024
            except ValueError: continue
    if "MemTotal" not in values: return None
    total, available = values["MemTotal"], values.get("MemAvailable", 0)
    return {"total_bytes": total, "available_bytes": available, "used_bytes": max(total - available, 0), "swap_total_bytes": values.get("SwapTotal", 0), "swap_free_bytes": values.get("SwapFree", 0)}


def _power_supply() -> dict[str, Any]:
    batteries: list[dict[str, Any]] = []
    external_online: list[bool] = []
    for supply in glob.glob("/sys/class/power_supply/*"):
        supply_type = (_read_text(f"{supply}/type") or "").strip().lower()
        if supply_type == "battery":
            raw_capacity = (_read_text(f"{supply}/capacity") or "").strip()
            try:
                capacity = int(raw_capacity)
                if not 0 <= capacity <= 100:
                    capacity = None
            except ValueError:
                capacity = None
            status = (_read_text(f"{supply}/status") or "").strip() or None
            batteries.append({"percentage": capacity, "status": status})
        elif supply_type in {"mains", "usb", "usb_c", "usb_pd", "wireless"}:
            raw_online = (_read_text(f"{supply}/online") or "").strip()
            if raw_online in {"0", "1"}:
                external_online.append(raw_online == "1")

    battery = batteries[0] if batteries else None
    return {
        "battery": {
            "available": bool(batteries),
            "percentage": battery["percentage"] if battery else None,
            "status": battery["status"] if battery else None,
        },
        "external_power": {
            "available": bool(external_online),
            "connected": any(external_online) if external_online else None,
        },
    }

def get_system_info() -> dict[str, Any]:
    uptime_text = _read_text("/proc/uptime") or ""
    try: uptime_seconds = int(float(uptime_text.split()[0]))
    except (ValueError, IndexError): uptime_seconds = None
    try:
        disk = shutil.disk_usage("/")
        disk_info = {"total_bytes": disk.total, "used_bytes": disk.used, "free_bytes": disk.free}
    except OSError: disk_info = None
    try: load = [float(item) for item in (_read_text("/proc/loadavg") or "").split()[:3]]
    except ValueError: load = []
    return {"hostname": platform.node(), "os": platform.platform(), "distribution": _read_text("/etc/os-release"), "kernel": platform.release(), "architecture": platform.machine(), "cpu_model": _cpu_model(), "cpu_logical_count": os.cpu_count(), "load_average": load, "uptime_seconds": uptime_seconds, "memory": _memory(), "root_filesystem": disk_info, "power": _power_supply()}

def get_network_info() -> dict[str, Any]:
    code, output, error = _command(["ip", "-j", "address", "show"])
    interfaces: list[dict[str, Any]] = []
    if code == 0:
        try:
            for item in json.loads(output):
                addresses = [{"address": a.get("local"), "prefix_length": a.get("prefixlen"), "family": a.get("family")} for a in item.get("addr_info", []) if a.get("local")]
                interfaces.append({"name": item.get("ifname"), "state": item.get("operstate", "UNKNOWN"), "mtu": item.get("mtu"), "mac": item.get("address"), "addresses": addresses})
        except (ValueError, TypeError): error = "ip returned data that could not be parsed"
    route_code, route_output, route_error = _command(["ip", "-j", "route", "show", "default"])
    routes: list[dict[str, Any]] = []
    if route_code == 0:
        try: routes = json.loads(route_output)
        except (ValueError, TypeError): route_error = "ip returned default-route data that could not be parsed"
    return {"interfaces": interfaces, "default_routes": routes, "available": code == 0, "error": error if code != 0 else None, "route_error": route_error if route_code != 0 else None}

def get_systemd_services(limit: int = 40) -> dict[str, Any]:
    code, output, error = _command(["systemctl", "list-units", "--type=service", "--state=running", "--no-legend", "--no-pager"])
    services = []
    if code == 0:
        for line in output.splitlines()[:limit]:
            parts = line.split(None, 4)
            if len(parts) >= 4: services.append({"unit": parts[0], "load": parts[1], "active": parts[2], "sub": parts[3], "description": parts[4] if len(parts) > 4 else ""})
    return {"available": code == 0, "count": len(services), "services": services, "error": error if code != 0 else None}

def get_docker_info(limit: int = 40) -> dict[str, Any]:
    version_code, version_output, version_error = _command(["docker", "info", "--format", "{{.ServerVersion}}"])
    if version_code != 0: return {"available": False, "version": None, "containers": [], "error": version_error or "Docker daemon unavailable or access denied"}
    list_code, list_output, list_error = _command(["docker", "ps", "--format", "{{json .}}"])
    containers = []
    if list_code == 0:
        for line in list_output.splitlines()[:limit]:
            try:
                item = json.loads(line)
                containers.append({"id": item.get("ID"), "name": item.get("Names"), "image": item.get("Image"), "status": item.get("Status"), "ports": item.get("Ports")})
            except ValueError: continue
    return {"available": True, "version": version_output.strip() or None, "running_containers": len(containers), "containers": containers, "error": list_error if list_code != 0 else None}
