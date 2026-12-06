"""Safe loader and schema validator for the optional native Win32 probe."""
from __future__ import annotations
import ctypes
import json
import os
import sys
from pathlib import Path
from typing import Any

_ALLOWED_TOP_LEVEL = {"schema_version", "source", "architecture", "logical_processor_count", "page_size_bytes", "physical_memory_bytes", "available_physical_memory_bytes", "volumes"}
_ALLOWED_VOLUME_KEYS = {"root", "total_bytes", "free_bytes", "available_bytes"}

def parse_native_document(document: str) -> dict[str, Any]:
    """Parse only the documented non-unique native schema; reject unexpected fields."""
    try:
        data = json.loads(document)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Native probe returned invalid JSON") from exc
    if not isinstance(data, dict) or set(data) - _ALLOWED_TOP_LEVEL:
        raise ValueError("Native probe returned an unsupported schema")
    if data.get("schema_version") != 1 or data.get("source") != "win32_native":
        raise ValueError("Native probe schema version or source is unsupported")
    def integer(name: str, maximum: int = (1 << 64) - 1) -> int | None:
        value = data.get(name)
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= maximum:
            raise ValueError(f"Native probe field {name} is invalid")
        return value
    architecture = integer("architecture", 0xFFFF)
    logical = integer("logical_processor_count", 4096)
    page_size = integer("page_size_bytes", 1024 * 1024)
    physical = integer("physical_memory_bytes")
    available = integer("available_physical_memory_bytes")
    if available is not None and physical is not None and available > physical:
        raise ValueError("Native probe available memory exceeds physical memory")
    raw_volumes = data.get("volumes")
    if not isinstance(raw_volumes, list) or len(raw_volumes) > 64:
        raise ValueError("Native probe volume list is invalid")
    volumes = []
    for item in raw_volumes:
        if not isinstance(item, dict) or set(item) - _ALLOWED_VOLUME_KEYS:
            raise ValueError("Native probe volume entry is invalid")
        root = item.get("root")
        if not isinstance(root, str) or len(root) != 3 or root[1:] != ":\\":
            raise ValueError("Native probe volume root is invalid")
        values = {"root": root}
        for key in ("total_bytes", "free_bytes", "available_bytes"):
            value = item.get(key)
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= (1 << 64) - 1:
                raise ValueError(f"Native probe volume field {key} is invalid")
            values[key] = value
        if values["free_bytes"] > values["total_bytes"] or values["available_bytes"] > values["total_bytes"]:
            raise ValueError("Native probe volume capacity values are inconsistent")
        volumes.append(values)
    return {"source": "win32_native", "architecture": architecture, "logical_processor_count": logical,
            "page_size_bytes": page_size, "physical_memory_bytes": physical,
            "available_physical_memory_bytes": available, "volumes": volumes}

def _candidate_paths() -> list[Path]:
    candidates: list[Path] = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "hwdiag_native.dll")
        candidates.append(Path(sys.executable).resolve().parent / "hwdiag_native.dll")
    else:
        root = Path(__file__).resolve().parents[2]
        candidates.extend((root / "build-native" / "Release" / "hwdiag_native.dll",
                          root / "native" / "build" / "Release" / "hwdiag_native.dll",
                          root / "hwdiag_native.dll"))
    return list(dict.fromkeys(candidates))

def collect_native_system_facts() -> dict[str, Any] | None:
    """Call the optional native DLL. Never fails the primary inventory scan."""
    if os.name != "nt":
        return None
    dll_path = next((path for path in _candidate_paths() if path.is_file()), None)
    if dll_path is None:
        return None
    library = ctypes.WinDLL(str(dll_path))
    collect = library.hwdiag_collect_json
    collect.argtypes = []
    collect.restype = ctypes.c_void_p
    release = library.hwdiag_free_string
    release.argtypes = [ctypes.c_void_p]
    release.restype = None
    pointer = collect()
    if not pointer:
        raise RuntimeError("Native probe failed to allocate its result")
    try:
        raw = ctypes.string_at(pointer, 1024 * 1024)
        if len(raw) == 1024 * 1024:
            raise ValueError("Native probe output exceeded the 1 MiB limit")
        return parse_native_document(raw.decode("utf-8", errors="strict"))
    finally:
        release(pointer)
