"""Read-only system information collection.

Windows collection uses PowerShell CIM queries and deliberately excludes
serial numbers, UUIDs, MAC/IP addresses, PnP instance IDs, and other unique IDs.
"""
from __future__ import annotations

import json
import platform
import shutil
import subprocess
from typing import Any

from hwdiag.native_bridge import collect_native_system_facts


def _run_powershell_json(script: str, timeout: int = 35) -> Any:
    executable = shutil.which("powershell") or shutil.which("pwsh")
    if not executable:
        raise RuntimeError("PowerShell was not found")

    completed = subprocess.run(
        [executable, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if completed.returncode != 0:
        message = completed.stderr.strip() or "PowerShell CIM query failed"
        raise RuntimeError(message[-2000:])
    output = completed.stdout.strip().lstrip("\ufeff")
    if not output:
        return None
    try:
        return json.loads(output)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Windows returned invalid diagnostic data: {exc}") from exc


def _as_list(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return [value] if isinstance(value, dict) else []


def collect_windows_inventory() -> dict[str, Any]:
    """Collect non-unique hardware model, capacity, and health data using CIM."""
    script = r"""
$ErrorActionPreference = 'Stop'
$os = Get-CimInstance Win32_OperatingSystem |
  Select-Object Caption, Version, BuildNumber, OSArchitecture, LastBootUpTime
$computer = Get-CimInstance Win32_ComputerSystem |
  Select-Object Manufacturer, Model, SystemType, TotalPhysicalMemory
$cpu = Get-CimInstance Win32_Processor |
  Select-Object -First 1 Name, Manufacturer, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed
$board = Get-CimInstance Win32_BaseBoard |
  Select-Object -First 1 Manufacturer, Product, Version
$bios = Get-CimInstance Win32_BIOS |
  Select-Object -First 1 Manufacturer, SMBIOSBIOSVersion, ReleaseDate
$graphics = @(Get-CimInstance Win32_VideoController |
  Select-Object Name, AdapterCompatibility, DriverVersion, VideoModeDescription, AdapterRAM, Status)
$memory = @(Get-CimInstance Win32_PhysicalMemory |
  Select-Object Manufacturer, Capacity, Speed, ConfiguredClockSpeed, SMBIOSMemoryType)
$disks = @(Get-CimInstance Win32_DiskDrive |
  Select-Object Model, Manufacturer, InterfaceType, MediaType, Size, FirmwareRevision, Status, StatusInfo, Availability)
$network = @(Get-CimInstance Win32_NetworkAdapter |
  Where-Object { $_.PhysicalAdapter -eq $true } |
  Select-Object Name, Manufacturer, AdapterType, Speed, NetEnabled, PhysicalAdapter, NetConnectionStatus)
$volumes = @(Get-CimInstance Win32_LogicalDisk |
  Where-Object { $_.DriveType -eq 3 } |
  Select-Object DeviceID, VolumeName, FileSystem, Size, FreeSpace, DriveType)
$deviceIssues = @(Get-CimInstance Win32_PnPEntity |
  Where-Object { $_.ConfigManagerErrorCode -ne 0 } |
  Select-Object Name, Manufacturer, ConfigManagerErrorCode, Status)
$batteries = @(Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue |
  Select-Object Name, BatteryStatus, EstimatedChargeRemaining, EstimatedRunTime, Status)
$result = [ordered]@{
  operating_system = $os
  computer = $computer
  processor = $cpu
  baseboard = $board
  bios = $bios
  graphics = $graphics
  memory_modules = $memory
  disks = $disks
  network_adapters = $network
  volumes = $volumes
  device_issues = $deviceIssues
  batteries = $batteries
}
$result | ConvertTo-Json -Depth 5 -Compress
"""
    data = _run_powershell_json(script)
    if not isinstance(data, dict):
        raise RuntimeError("Unexpected response from Windows CIM query")
    return {
        "source": "windows_cim",
        "operating_system": data.get("operating_system") or {},
        "computer": data.get("computer") or {},
        "processor": data.get("processor") or {},
        "baseboard": data.get("baseboard") or {},
        "bios": data.get("bios") or {},
        "graphics": _as_list(data.get("graphics")),
        "memory_modules": _as_list(data.get("memory_modules")),
        "disks": _as_list(data.get("disks")),
        "network_adapters": _as_list(data.get("network_adapters")),
        "volumes": _as_list(data.get("volumes")),
        "device_issues": _as_list(data.get("device_issues")),
        "batteries": _as_list(data.get("batteries")),
    }


def collect_portable_inventory() -> dict[str, Any]:
    """Collect safe platform details without querying unique identifiers."""
    return {
        "source": "python_platform",
        "operating_system": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
        },
        "computer": {},
        "processor": {"name": platform.processor()},
        "baseboard": {},
        "bios": {},
        "graphics": [],
        "memory_modules": [],
        "disks": [],
        "network_adapters": [],
        "volumes": [],
        "device_issues": [],
        "batteries": [],
    }


def collect_inventory() -> dict[str, Any]:
    """Collect the primary inventory and enrich it with optional native Win32 facts."""
    if platform.system() != "Windows":
        return collect_portable_inventory()

    try:
        inventory = collect_windows_inventory()
    except (RuntimeError, OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        inventory = collect_portable_inventory()
        inventory["collection_warning"] = (
            "Windows CIM collection failed; portable platform data was used. "
            f"Reason: {exc}"
        )

    try:
        native = collect_native_system_facts()
        if native is not None:
            inventory["native_system"] = native
            inventory["collection_sources"] = sorted({
                str(inventory.get("source", "unknown")), "win32_native"
            })
    except (OSError, RuntimeError, ValueError, UnicodeError, AttributeError, TypeError) as exc:
        # The native extension is an enhancement, never a single point of failure.
        inventory["native_probe_warning"] = f"Native probe unavailable: {exc}"
    return inventory
