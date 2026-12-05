"""Read-only system information collection.

Windows collection uses PowerShell CIM queries and deliberately excludes
serial numbers, UUIDs, MAC addresses, and other unique device identifiers.
"""
from __future__ import annotations

import json
import platform
import shutil
import subprocess
from typing import Any


def _run_powershell_json(script: str, timeout: int = 15) -> Any:
    executable = shutil.which("powershell") or shutil.which("pwsh")
    if not executable:
        raise RuntimeError("PowerShell was not found")

    completed = subprocess.run(
        [executable, "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if completed.returncode != 0:
        message = completed.stderr.strip() or "PowerShell CIM query failed"
        raise RuntimeError(message)
    output = completed.stdout.strip()
    if not output:
        return None
    return json.loads(output)


def collect_windows_inventory() -> dict[str, Any]:
    """Collect non-unique hardware model data using read-only CIM queries."""
    script = r"""
$ErrorActionPreference = 'Stop'
$os = Get-CimInstance Win32_OperatingSystem |
  Select-Object Caption, Version, BuildNumber, OSArchitecture
$computer = Get-CimInstance Win32_ComputerSystem |
  Select-Object Manufacturer, Model, SystemType, TotalPhysicalMemory
$cpu = Get-CimInstance Win32_Processor |
  Select-Object -First 1 Name, Manufacturer, NumberOfCores, NumberOfLogicalProcessors
$board = Get-CimInstance Win32_BaseBoard |
  Select-Object -First 1 Manufacturer, Product
$bios = Get-CimInstance Win32_BIOS |
  Select-Object -First 1 Manufacturer, SMBIOSBIOSVersion, ReleaseDate
$result = [ordered]@{
  operating_system = $os
  computer = $computer
  processor = $cpu
  baseboard = $board
  bios = $bios
}
$result | ConvertTo-Json -Depth 4 -Compress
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
    }


def collect_inventory() -> dict[str, Any]:
    """Select the best available read-only collector."""
    if platform.system() == "Windows":
        try:
            return collect_windows_inventory()
        except (RuntimeError, OSError, subprocess.SubprocessError, json.JSONDecodeError):
            fallback = collect_portable_inventory()
            fallback["collection_warning"] = (
                "Windows CIM collection failed; portable platform data was used."
            )
            return fallback
    return collect_portable_inventory()
