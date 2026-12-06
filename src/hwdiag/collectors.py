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
$sectionErrors = [ordered]@{}
function Get-CimSafe {
  param([string]$Section, [string]$ClassName)
  try {
    Get-CimInstance -ClassName $ClassName -ErrorAction Stop
  } catch {
    $script:sectionErrors[$Section] = $_.Exception.Message
    return $null
  }
}
$os = Get-CimSafe 'operating_system' 'Win32_OperatingSystem' |
  Select-Object Caption, Version, BuildNumber, OSArchitecture, LastBootUpTime, InstallDate, WindowsDirectory, SystemDirectory, NumberOfUsers
$computer = Get-CimSafe 'computer' 'Win32_ComputerSystem' |
  Select-Object Manufacturer, Model, SystemType, TotalPhysicalMemory, NumberOfLogicalProcessors, HypervisorPresent, PCSystemType, DomainRole, AutomaticManagedPagefile
$processors = @(Get-CimSafe 'processors' 'Win32_Processor' |
  Select-Object Name, Manufacturer, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed, CurrentClockSpeed, L2CacheSize, L3CacheSize, Architecture, Family, Stepping, VirtualizationFirmwareEnabled, VMMonitorModeExtensions, SecondLevelAddressTranslationExtensions)
$cpu = if ($processors.Count -gt 0) { $processors[0] } else { $null }
$board = Get-CimSafe 'baseboard' 'Win32_BaseBoard' |
  Select-Object -First 1 Manufacturer, Product, Version, HostingBoard
$bios = Get-CimSafe 'bios' 'Win32_BIOS' |
  Select-Object -First 1 Manufacturer, SMBIOSBIOSVersion, ReleaseDate, SMBIOSMajorVersion, SMBIOSMinorVersion, BIOSVersion, EmbeddedControllerMajorVersion, EmbeddedControllerMinorVersion
$graphics = @(Get-CimSafe 'graphics' 'Win32_VideoController' |
  Select-Object Name, AdapterCompatibility, VideoProcessor, DriverVersion, DriverDate, VideoModeDescription, CurrentHorizontalResolution, CurrentVerticalResolution, CurrentRefreshRate, CurrentBitsPerPixel, AdapterRAM, Status, Availability)
$memory = @(Get-CimSafe 'memory_modules' 'Win32_PhysicalMemory' |
  Select-Object Manufacturer, Capacity, Speed, ConfiguredClockSpeed, SMBIOSMemoryType, FormFactor, DataWidth, TotalWidth, DeviceLocator, BankLabel, MinVoltage, MaxVoltage, ConfiguredVoltage)
$disks = @(Get-CimSafe 'disks' 'Win32_DiskDrive' |
  Select-Object Model, Manufacturer, InterfaceType, MediaType, Size, FirmwareRevision, BytesPerSector, Partitions, TotalCylinders, TotalHeads, TotalSectors, TracksPerCylinder, SectorsPerTrack, Status, StatusInfo, Availability)
$partitions = @(Get-CimSafe 'partitions' 'Win32_DiskPartition' |
  Select-Object DiskIndex, Index, Type, Bootable, BootPartition, PrimaryPartition, Size, StartingOffset)
$network = @(Get-CimSafe 'network_adapters' 'Win32_NetworkAdapter' |
  Where-Object { $_.PhysicalAdapter -eq $true } |
  Select-Object Name, Manufacturer, AdapterType, ProductName, Speed, NetEnabled, PhysicalAdapter, NetConnectionStatus, ServiceName)
$volumes = @(Get-CimSafe 'volumes' 'Win32_LogicalDisk' |
  Where-Object { $_.DriveType -eq 3 } |
  Select-Object DeviceID, VolumeName, FileSystem, Size, FreeSpace, DriveType)
$audio = @(Get-CimSafe 'audio_devices' 'Win32_SoundDevice' |
  Select-Object Name, Manufacturer, ProductName, Status, Availability)
$usb = @(Get-CimSafe 'usb_controllers' 'Win32_USBController' |
  Select-Object Name, Manufacturer, ProtocolSupported, Status, Availability)
$monitors = @(Get-CimSafe 'monitors' 'Win32_DesktopMonitor' |
  Select-Object Name, MonitorManufacturer, MonitorType, ScreenWidth, ScreenHeight, PixelsPerXLogicalInch, PixelsPerYLogicalInch, Status, Availability)
$slots = @(Get-CimSafe 'system_slots' 'Win32_SystemSlot' |
  Select-Object SlotDesignation, SlotType, CurrentUsage, MaxDataWidth, Number, Shared, SupportsHotPlug, Status)
$deviceIssues = @(Get-CimSafe 'device_issues' 'Win32_PnPEntity' |
  Where-Object { $_.ConfigManagerErrorCode -ne 0 } |
  Select-Object Name, Manufacturer, ConfigManagerErrorCode, Status)
$batteries = @(Get-CimSafe 'batteries' 'Win32_Battery' |
  Select-Object Name, Description, BatteryStatus, Chemistry, DesignCapacity, FullChargeCapacity, EstimatedChargeRemaining, EstimatedRunTime, MaxBatteryError, Status)
$physicalDisks = @()
try {
  $physicalDisks = @(Get-PhysicalDisk -ErrorAction Stop |
    Select-Object FriendlyName, MediaType, BusType, Size, HealthStatus, OperationalStatus, FirmwareVersion, SpindleSpeed)
} catch { $physicalDisks = @(); $sectionErrors['physical_disks'] = $_.Exception.Message }
$tpm = $null
try {
  $tpm = Get-Tpm -ErrorAction Stop | Select-Object TpmPresent, TpmReady, TpmEnabled, TpmActivated, ManufacturerId, ManufacturerIdTxt, ManufacturerVersion, SpecVersion
} catch { $tpm = $null; $sectionErrors['tpm'] = $_.Exception.Message }
$secureBoot = $null
try { $secureBoot = [bool](Confirm-SecureBootUEFI -ErrorAction Stop) } catch { $secureBoot = $null; $sectionErrors['secure_boot'] = $_.Exception.Message }
$result = [ordered]@{
  collection_errors = $sectionErrors
  operating_system = $os
  computer = $computer
  processor = $cpu
  processors = $processors
  baseboard = $board
  bios = $bios
  graphics = $graphics
  memory_modules = $memory
  disks = $disks
  partitions = $partitions
  network_adapters = $network
  volumes = $volumes
  audio_devices = $audio
  usb_controllers = $usb
  monitors = $monitors
  system_slots = $slots
  device_issues = $deviceIssues
  batteries = $batteries
  physical_disks = $physicalDisks
  tpm = $tpm
  secure_boot = $secureBoot
}
$result | ConvertTo-Json -Depth 5 -Compress
"""
    data = _run_powershell_json(script)
    if not isinstance(data, dict):
        raise RuntimeError("Unexpected response from Windows CIM query")
    return {
        "source": "windows_cim",
        "collection_errors": data.get("collection_errors") if isinstance(data.get("collection_errors"), dict) else {},
        "operating_system": data.get("operating_system") or {},
        "computer": data.get("computer") or {},
        "processor": data.get("processor") or {},
        "processors": _as_list(data.get("processors")),
        "baseboard": data.get("baseboard") or {},
        "bios": data.get("bios") or {},
        "graphics": _as_list(data.get("graphics")),
        "memory_modules": _as_list(data.get("memory_modules")),
        "disks": _as_list(data.get("disks")),
        "partitions": _as_list(data.get("partitions")),
        "network_adapters": _as_list(data.get("network_adapters")),
        "audio_devices": _as_list(data.get("audio_devices")),
        "usb_controllers": _as_list(data.get("usb_controllers")),
        "monitors": _as_list(data.get("monitors")),
        "system_slots": _as_list(data.get("system_slots")),
        "volumes": _as_list(data.get("volumes")),
        "device_issues": _as_list(data.get("device_issues")),
        "batteries": _as_list(data.get("batteries")),
        "physical_disks": _as_list(data.get("physical_disks")),
        "tpm": data.get("tpm") or {},
        "secure_boot": data.get("secure_boot"),
    }


def collect_portable_inventory() -> dict[str, Any]:
    """Collect safe platform details without querying unique identifiers."""
    return {
        "source": "python_platform",
        "collection_errors": {},
        "operating_system": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
        },
        "computer": {},
        "processor": {"name": platform.processor()},
        "processors": [],
        "baseboard": {},
        "bios": {},
        "graphics": [],
        "memory_modules": [],
        "disks": [],
        "partitions": [],
        "network_adapters": [],
        "audio_devices": [],
        "usb_controllers": [],
        "monitors": [],
        "system_slots": [],
        "volumes": [],
        "device_issues": [],
        "batteries": [],
        "physical_disks": [],
        "tpm": {},
        "secure_boot": None,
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
