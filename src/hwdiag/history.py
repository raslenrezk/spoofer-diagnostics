"""Local scan history with bounded retention and atomic writes."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

APP_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SpooferDiagnostics"
HISTORY_FILE = APP_DIR / "history.json"
MAX_HISTORY = 30


def load_history() -> list[dict[str, Any]]:
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def save_scan(report: dict[str, Any]) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    history = load_history()
    inventory = report.get("inventory", {})
    history.insert(0, {
        "generated_at": report.get("generated_at"),
        "computer": inventory.get("computer", {}),
        "processor": inventory.get("processor", {}),
        "operating_system": inventory.get("operating_system", {}),
        "check_count": len(report.get("checks", [])),
    })
    temp = HISTORY_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(history[:MAX_HISTORY], indent=2), encoding="utf-8")
    temp.replace(HISTORY_FILE)
