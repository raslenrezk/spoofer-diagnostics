"""Report serialization for collected diagnostics."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any


def build_report(inventory: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "application": "Spoofer Diagnostics",
        "mode": "read_only",
        "inventory": inventory,
    }


def render_json(report: dict[str, Any]) -> str:
    return json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True)


def render_text(report: dict[str, Any]) -> str:
    inventory = report.get("inventory", {})
    sections = [
        ("Operating system", inventory.get("operating_system", {})),
        ("Computer", inventory.get("computer", {})),
        ("Processor", inventory.get("processor", {})),
        ("Baseboard", inventory.get("baseboard", {})),
        ("BIOS", inventory.get("bios", {})),
    ]
    lines = [
        "SPOOFER DIAGNOSTICS",
        f"Generated: {report.get('generated_at', 'unknown')}",
        "Collection mode: READ ONLY",
        "",
    ]
    for title, values in sections:
        lines.append(f"[{title}]")
        if not values:
            lines.append("  Not available")
        else:
            for key, value in values.items():
                lines.append(f"  {key}: {value if value not in (None, '') else 'Not reported'}")
        lines.append("")
    warning = inventory.get("collection_warning")
    if warning:
        lines.extend(["[Warning]", f"  {warning}", ""])
    lines.append("Unique hardware identifiers and serial numbers are not collected.")
    return "\n".join(lines)
