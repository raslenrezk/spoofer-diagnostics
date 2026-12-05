"""Evidence-based checks over the read-only inventory."""
from __future__ import annotations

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

    if os_info.get("Caption") or os_info.get("system"):
        add("Operating system detected", "OK", str(os_info.get("Caption") or os_info.get("system")))
    else:
        add("Operating system details", "INFO", "Detailed OS information was not available.")

    if cpu.get("Name") or cpu.get("name"):
        add("Processor detected", "OK", str(cpu.get("Name") or cpu.get("name")))
    else:
        add("Processor details", "WARNING", "Processor model was not returned by the collector.")

    memory = computer.get("TotalPhysicalMemory")
    if isinstance(memory, (int, float)) and memory > 0:
        gib = memory / (1024 ** 3)
        status = "WARNING" if gib < 4 else "OK"
        detail = f"{gib:.1f} GiB detected" + ("; low memory may limit modern workloads." if gib < 4 else "")
        add("Installed memory", status, detail)
    else:
        add("Installed memory", "INFO", "Memory capacity was not reported.")

    add("Motherboard information", "OK" if board.get("Product") else "INFO",
        str(board.get("Product") or "Board model not reported"))
    add("BIOS information", "OK" if bios.get("SMBIOSBIOSVersion") else "INFO",
        str(bios.get("SMBIOSBIOSVersion") or "BIOS version not reported"))

    gpu_items = inventory.get("graphics") or []
    if gpu_items:
        add("Graphics adapter(s)", "OK", ", ".join(str(x.get("Name", "Unknown")) for x in gpu_items))
    else:
        add("Graphics adapter(s)", "INFO", "No graphics adapter details were returned.")

    if inventory.get("collection_warning"):
        add("Collection method", "WARNING", str(inventory["collection_warning"]))
    else:
        add("Collection method", "OK", "Primary read-only collector completed.")

    return checks
