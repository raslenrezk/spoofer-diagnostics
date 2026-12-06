"""Local scan history with bounded retention, corruption recovery, and atomic writes."""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

APP_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SpooferDiagnostics"
HISTORY_FILE = APP_DIR / "history.json"
MAX_HISTORY = 30
SNAPSHOT_FIELDS = ("operating_system", "computer", "processor", "processors", "baseboard", "bios",
                   "graphics", "memory_modules", "disks", "physical_disks", "network_adapters",
                   "volumes", "native_system", "tpm", "secure_boot", "collection_errors")


def load_history() -> list[dict[str, Any]]:
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, UnicodeError, json.JSONDecodeError):
        return []
    if not isinstance(data, list):
        return []
    return [entry for entry in data if isinstance(entry, dict)]


def _read_history_for_update() -> list[dict[str, Any]]:
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, UnicodeError, json.JSONDecodeError):
        # Preserve the damaged file for troubleshooting instead of silently
        # replacing the only copy when the next scan is saved.
        if HISTORY_FILE.exists():
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            backup = HISTORY_FILE.with_name(f"history.corrupt-{stamp}.json")
            try:
                HISTORY_FILE.replace(backup)
            except OSError:
                pass
        return []
    return [entry for entry in data if isinstance(entry, dict)] if isinstance(data, list) else []


def save_scan(report: dict[str, Any]) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    history = _read_history_for_update()
    inventory = report.get("inventory", {})
    snapshot = {key: inventory.get(key) for key in SNAPSHOT_FIELDS if key in inventory}
    snapshot["_primary_source"] = inventory.get("source")
    history.insert(0, {
        "generated_at": report.get("generated_at"),
        "computer": inventory.get("computer", {}),
        "processor": inventory.get("processor", {}),
        "operating_system": inventory.get("operating_system", {}),
        "check_count": len(report.get("checks", [])),
        "hardware_snapshot": snapshot,
    })
    payload = json.dumps(history[:MAX_HISTORY], indent=2, ensure_ascii=False)
    temp = HISTORY_FILE.with_name(f"history.{os.getpid()}.tmp")
    try:
        temp.write_text(payload, encoding="utf-8")
        os.replace(temp, HISTORY_FILE)
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass


def compare_hardware_snapshots(older: dict[str, Any], newer: dict[str, Any]) -> list[dict[str, Any]]:
    """Compare only categories present in both scans from the same primary collector."""
    old_source = older.get("_primary_source")
    new_source = newer.get("_primary_source")
    if old_source != new_source:
        return [{"category": "collection_source", "before": old_source, "after": new_source}]

    old_errors = older.get("collection_errors")
    new_errors = newer.get("collection_errors")
    old_errors = old_errors if isinstance(old_errors, dict) else {}
    new_errors = new_errors if isinstance(new_errors, dict) else {}

    changes: list[dict[str, Any]] = []
    for category in SNAPSHOT_FIELDS:
        if category == "collection_errors":
            continue
        # A failed provider makes that category incomparable. Do not interpret
        # its empty/partial result as hardware removal or replacement.
        if category in old_errors or category in new_errors:
            continue
        # Missing data means "not collected", not "device removed".
        if category not in older or category not in newer:
            continue
        before = older[category]
        after = newer[category]
        if json.dumps(before, sort_keys=True, ensure_ascii=False) != json.dumps(after, sort_keys=True, ensure_ascii=False):
            changes.append({"category": category, "before": before, "after": after})

    if old_errors != new_errors:
        changes.append({
            "category": "collection_availability",
            "before": old_errors,
            "after": new_errors,
        })
    return changes
