"""Evidence-based checks over the read-only inventory."""
from __future__ import annotations

from datetime import datetime
from typing import Any


def run_checks(inventory: dict[str, Any]) -> list[dict[str, str]]:
    checks: list[dict[str, str]] = []

    def add(name: str, status: str, detail: str) -> None:
        checks.append({"name": name, "status": status, "detail": detail})

    os_info = inventory.get("operating_system") or {}
    cpu = inventory.get("processor") or {}
    computer = inventory.get("computer") or {}
    board = inventory.get("baseboard") or {}
    bios = inventory.get("bios") or {}
    native = inventory.get("native_system") or {}

    if os_info.get("Caption") or os_info.get("system"):
        add("Operating system detected", "OK", str(os_info.get("Caption") or os_info.get("system")))
    else:
        add("Operating system details", "INFO", "Detailed OS information was not available.")

    if cpu.get("Name") or cpu.get("name"):
        add("Processor detected", "OK", str(cpu.get("Name") or cpu.get("name")))
    else:
        add("Processor details", "INFO", "Processor model was not returned; this is missing inventory data, not a hardware fault.")

    memory = computer.get("TotalPhysicalMemory") or native.get("physical_memory_bytes")
    if isinstance(memory, (int, float)) and memory > 0:
        gib = memory / (1024 ** 3)
        status = "WARNING" if gib < 4 else "OK"
        detail = f"{gib:.1f} GiB detected" + ("; low memory may limit modern workloads." if gib < 4 else "")
        add("Installed memory", status, detail)
    else:
        add("Installed memory", "INFO", "Memory capacity was not reported.")

    add("Motherboard information", "OK" if board.get("Product") else "INFO",
        str(board.get("Product") or "Board model not reported"))

    processors = inventory.get("processors") or []
    if len(processors) > 1:
        add("Processor sockets", "OK", f"{len(processors)} processor package(s) returned by Windows.")
    elif len(processors) == 1:
        add("Processor sockets", "OK", "One processor package returned by Windows.")
    elif cpu:
        add("Processor sockets", "INFO", "A processor was detected, but package enumeration was unavailable.")

    tpm = inventory.get("tpm") or {}
    if tpm.get("TpmPresent") is True:
        tpm_ready = tpm.get("TpmReady")
        tpm_status = "OK" if tpm_ready is True else ("WARNING" if tpm_ready is False else "INFO")
        version = tpm.get("SpecVersion") or tpm.get("ManufacturerVersion") or "version not reported"
        add("Trusted Platform Module", tpm_status,
            f"TPM present; ready: {tpm_ready if tpm_ready is not None else 'not reported'}; {version}.")
    elif tpm.get("TpmPresent") is False:
        add("Trusted Platform Module", "INFO", "Windows reports no TPM. This may be expected on some systems.")
    else:
        add("Trusted Platform Module", "INFO", "TPM state is unavailable; this is not evidence of a hardware fault.")

    secure_boot = inventory.get("secure_boot")
    if secure_boot is True:
        add("UEFI Secure Boot", "OK", "Windows confirms Secure Boot is enabled.")
    elif secure_boot is False:
        add("UEFI Secure Boot", "INFO", "Secure Boot is reported as disabled. This may be intentional or unsupported by the boot mode.")
    else:
        add("UEFI Secure Boot", "INFO", "Secure Boot state could not be queried (for example, legacy BIOS boot or restricted firmware access).")

    for physical_disk in inventory.get("physical_disks") or []:
        health = str(physical_disk.get("HealthStatus") or "").strip().lower()
        if health in {"healthy"}:
            result = "OK"
        elif health in {"warning", "unhealthy"}:
            result = "WARNING"
        else:
            result = "INFO"
        operational = physical_disk.get("OperationalStatus")
        add("Storage provider health", result,
            f"{physical_disk.get('FriendlyName', 'Physical disk')}: {physical_disk.get('HealthStatus') or 'health not reported'}; "
            f"operational state: {operational if operational is not None else 'not reported'}. "
            "Provider data is not a substitute for a vendor SMART diagnostic.")
    add("BIOS information", "OK" if bios.get("SMBIOSBIOSVersion") else "INFO",
        str(bios.get("SMBIOSBIOSVersion") or "BIOS version not reported"))

    gpu_items = inventory.get("graphics") or []
    if gpu_items:
        for gpu in gpu_items:
            status = str(gpu.get("Status") or "").strip().lower()
            if status == "ok":
                result = "OK"
            elif status in {"", "unknown", "not reported"}:
                result = "INFO"
            else:
                result = "WARNING"
            add("Graphics adapter status", result,
                f"{gpu.get('Name', 'Unknown')}: {gpu.get('Status') or 'driver status not reported'}")
    else:
        add("Graphics adapter(s)", "INFO", "No graphics adapter details were returned.")

    disks = inventory.get("disks") or []
    if disks:
        for disk in disks:
            status = str(disk.get("Status") or "").strip().lower()
            if status in {"pred fail", "error", "degraded", "lost comm"}:
                result = "WARNING"
            elif status == "ok":
                result = "OK"
            else:
                result = "INFO"
            add("Disk-reported status", result,
                f"{disk.get('Model', 'Disk')}: {disk.get('Status') or 'health status not reported'} "
                "(basic Windows status; not a full SMART test)")
    elif inventory.get("source") == "windows_cim":
        add("Physical disks", "INFO", "No physical disk details were returned by CIM.")

    device_issues = inventory.get("device_issues") or []
    if device_issues:
        add("Windows device-manager status", "WARNING",
            f"{len(device_issues)} device(s) report a Configuration Manager error.")
        for device in device_issues[:20]:
            add("Device issue", "WARNING",
                f"{device.get('Name', 'Unknown device')}: error code "
                f"{device.get('ConfigManagerErrorCode', 'unknown')}")
        if len(device_issues) > 20:
            add("Additional device issues", "INFO",
                f"{len(device_issues) - 20} additional entries omitted from the detailed list.")
    else:
        add("Windows device-manager status", "OK" if inventory.get("source") == "windows_cim" else "INFO",
            "No devices with a reported Configuration Manager error were returned."
            if inventory.get("source") == "windows_cim" else "Device Manager checks require Windows CIM.")

    volumes = inventory.get("volumes") or []
    checked_volumes = 0
    for volume in volumes:
        size, free = volume.get("Size"), volume.get("FreeSpace")
        if isinstance(size, (int, float)) and size > 0 and isinstance(free, (int, float)):
            checked_volumes += 1
            free = max(0, min(free, size))
            free_percent = free / size * 100
            drive = volume.get("DeviceID", "Volume")
            status = "WARNING" if free_percent < 10 else "OK"
            add(f"Storage space — {drive}", status,
                f"{free / (1024 ** 3):.1f} GiB free of {size / (1024 ** 3):.1f} GiB ({free_percent:.0f}% free)")
    if volumes and not checked_volumes:
        add("Storage volume capacity", "INFO", "Volume capacity values were unavailable or invalid.")
    elif not volumes and inventory.get("source") == "windows_cim":
        add("Storage volumes", "INFO", "No fixed volumes were returned by CIM.")

    for battery in inventory.get("batteries") or []:
        charge = battery.get("EstimatedChargeRemaining")
        status_code = battery.get("BatteryStatus")
        if isinstance(charge, (int, float)) and not isinstance(charge, bool) and 0 <= charge <= 100:
            status = "WARNING" if charge <= 10 else "OK"
            detail = f"{charge}% remaining"
        else:
            status, detail = "INFO", "Charge percentage was not reported or was outside the valid 0–100 range."
        if status_code is not None:
            detail += f"; Windows battery status code {status_code}"
        add("Battery status", status, f"{battery.get('Name', 'Battery')}: {detail}")

    boot_time = os_info.get("LastBootUpTime")
    if boot_time:
        try:
            boot = datetime.fromisoformat(str(boot_time).replace("Z", "+00:00"))
            elapsed = datetime.now(boot.tzinfo) - boot if boot.tzinfo else datetime.now() - boot
            hours = max(0, int(elapsed.total_seconds() // 3600))
            add("System uptime", "INFO", f"Approximately {hours} hours since last boot.")
        except (ValueError, TypeError, OverflowError):
            add("System uptime", "INFO", "Windows reported a boot time that could not be parsed.")

    if native:
        logical = native.get("logical_processor_count")
        add("Native Win32 probe", "OK", "Native system facts were collected and schema-validated.")
        add("Logical processor count", "OK" if isinstance(logical, int) and logical > 0 else "INFO",
            f"{logical} logical processor(s) reported" if logical else "Processor count unavailable.")
        native_memory = native.get("physical_memory_bytes")
        if isinstance(native_memory, int) and native_memory > 0:
            add("Native physical memory cross-check", "INFO",
                f"{native_memory / (1024 ** 3):.1f} GiB reported by Win32 GlobalMemoryStatusEx.")
        for volume in native.get("volumes") or []:
            total, free = volume.get("total_bytes"), volume.get("free_bytes")
            if isinstance(total, int) and total > 0 and isinstance(free, int):
                percent = max(0, min(free, total)) / total * 100
                add(f"Native storage capacity — {volume.get('root', 'Volume')}",
                    "WARNING" if percent < 10 else "OK",
                    f"{free / (1024 ** 3):.1f} GiB free of {total / (1024 ** 3):.1f} GiB ({percent:.0f}% free); native Win32 source.")
    if inventory.get("native_probe_warning"):
        add("Native probe availability", "INFO", str(inventory["native_probe_warning"]))

    collection_errors = inventory.get("collection_errors")
    if isinstance(collection_errors, dict) and collection_errors:
        failed_sections = sorted(str(section).replace("_", " ") for section in collection_errors)
        detail = ", ".join(failed_sections[:12])
        if len(failed_sections) > 12:
            detail += f", and {len(failed_sections) - 12} more"
        add("Partial inventory collection", "INFO",
            f"Windows could not return data for {len(failed_sections)} section(s): {detail}. "
            "Other sections were retained; unavailable data is not treated as a device fault.")

    if inventory.get("collection_warning"):
        add("Collection method", "WARNING", str(inventory["collection_warning"]))
    elif isinstance(collection_errors, dict) and collection_errors:
        add("Collection method", "INFO",
            "The primary collector completed with one or more unavailable sections; review the partial collection details.")
    else:
        add("Collection method", "OK", "Primary read-only collector completed.")

    return checks
