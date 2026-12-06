"""Report serialization for collected diagnostics."""
from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from typing import Any


def build_report(inventory: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "1.2",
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
        ("Processor packages", {"count": len(inventory.get("processors", []))}),
        ("TPM", inventory.get("tpm", {})),
        ("Platform security", {"Secure Boot": inventory.get("secure_boot")}),
        ("Baseboard", inventory.get("baseboard", {})),
        ("BIOS", inventory.get("bios", {})),
        ("Native system", {key: value for key, value in (inventory.get("native_system") or {}).items() if key != "volumes"}),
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
    collection_errors = inventory.get("collection_errors")
    if isinstance(collection_errors, dict) and collection_errors:
        lines.append("[Partially unavailable inventory sections]")
        for section, reason in sorted(collection_errors.items()):
            lines.append(f"  {section}: {reason}")
        lines.append("")
    for title, key in [("Processor packages", "processors"), ("Physical disk health", "physical_disks"),
                       ("Graphics", "graphics"), ("Memory modules", "memory_modules"),
                       ("Disks", "disks"), ("Disk partitions", "partitions"), ("Network adapters", "network_adapters"),
                       ("Audio devices", "audio_devices"), ("USB controllers", "usb_controllers"),
                       ("Displays and monitors", "monitors"), ("System slots", "system_slots"),
                       ("Batteries", "batteries"), ("Storage volumes", "volumes"),
                       ("Native storage volumes", "native_volumes"), ("Device issues", "device_issues")]:
        lines.append(f"[{title}]")
        items = (inventory.get("native_system") or {}).get("volumes", []) if key == "native_volumes" else inventory.get(key, [])
        if not items:
            lines.append("  Not available")
        for index, item in enumerate(items, 1):
            lines.append(f"  Device {index}")
            for field, value in item.items():
                lines.append(f"    {field}: {value if value not in (None, '') else 'Not reported'}")
        lines.append("")
    checks = report.get("checks", [])
    if checks:
        lines.append("[Diagnostics]")
        for check in checks:
            lines.append(f"  {check.get('status', 'INFO')}: {check.get('name', '')} — {check.get('detail', '')}")
        lines.append("")
    native_warning = inventory.get("native_probe_warning")
    if native_warning:
        lines.extend(["[Native probe warning]", f"  {native_warning}", ""])
    warning = inventory.get("collection_warning")
    if warning:
        lines.extend(["[Warning]", f"  {warning}", ""])
    lines.append("Unique hardware identifiers and serial numbers are not collected.")
    return "\n".join(lines)


def render_html(report: dict[str, Any]) -> str:
    """Render a self-contained HTML report; all collected values are escaped."""
    inventory = report.get("inventory", {})
    chunks = ["""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Spoofer Diagnostics Report</title><style>
:root{color-scheme:dark}body{font:15px/1.55 Segoe UI,Arial,sans-serif;background:#101722;color:#e8eef7;margin:0;padding:32px}
main{max-width:1000px;margin:auto}h1{margin-bottom:4px}h2{font-size:18px;color:#9fc1ff;margin-top:28px}
small,.muted{color:#9aabc0}.panel{background:#182333;border:1px solid #2b3b50;border-radius:12px;padding:16px;margin:12px 0}
table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:8px;border-bottom:1px solid #2b3b50;vertical-align:top}
th{color:#9fc1ff;width:30%}.status{font-weight:700}footer{margin-top:32px;color:#9aabc0;font-size:13px}
</style></head><body><main>"""]
    esc = lambda value: html.escape(str(value if value not in (None, "") else "Not reported"))
    chunks.append(f"<h1>Spoofer Diagnostics</h1><div class='muted'>Generated {esc(report.get('generated_at'))} · READ-ONLY</div>")
    sections = [
        ("Operating system", inventory.get("operating_system", {})),
        ("Computer", inventory.get("computer", {})),
        ("Processor", inventory.get("processor", {})),
        ("Processor packages", {"count": len(inventory.get("processors", []))}),
        ("TPM", inventory.get("tpm", {})),
        ("Platform security", {"Secure Boot": inventory.get("secure_boot")}),
        ("Motherboard", inventory.get("baseboard", {})),
        ("BIOS", inventory.get("bios", {})),
        ("Native system", {key: value for key, value in (inventory.get("native_system") or {}).items() if key != "volumes"}),
    ]
    for title, values in sections:
        chunks.append(f"<h2>{esc(title)}</h2><div class='panel'><table>")
        for key, value in (values or {}).items():
            chunks.append(f"<tr><th>{esc(key)}</th><td>{esc(value)}</td></tr>")
        if not values:
            chunks.append("<tr><td>Not available</td></tr>")
        chunks.append("</table></div>")
    collection_errors = inventory.get("collection_errors")
    if isinstance(collection_errors, dict) and collection_errors:
        chunks.append("<h2>Partially unavailable inventory sections</h2><div class='panel'><table>")
        for section, reason in sorted(collection_errors.items()):
            chunks.append(f"<tr><th>{esc(section)}</th><td>{esc(reason)}</td></tr>")
        chunks.append("</table></div>")
    for title, key in [("Processor packages", "processors"), ("Physical disk health", "physical_disks"),
                       ("Graphics", "graphics"), ("Memory modules", "memory_modules"),
                       ("Disks", "disks"), ("Disk partitions", "partitions"), ("Network adapters", "network_adapters"),
                       ("Audio devices", "audio_devices"), ("USB controllers", "usb_controllers"),
                       ("Displays and monitors", "monitors"), ("System slots", "system_slots"),
                       ("Batteries", "batteries"), ("Storage volumes", "volumes"),
                       ("Native storage volumes", "native_volumes"), ("Device issues", "device_issues")]:
        chunks.append(f"<h2>{esc(title)}</h2><div class='panel'>")
        items = (inventory.get("native_system") or {}).get("volumes", []) if key == "native_volumes" else inventory.get(key, [])
        if not items:
            chunks.append("<span class='muted'>Not available</span>")
        for item in items:
            chunks.append("<table>")
            for field, value in item.items():
                chunks.append(f"<tr><th>{esc(field)}</th><td>{esc(value)}</td></tr>")
            chunks.append("</table>")
        chunks.append("</div>")
    checks = report.get("checks", [])
    if checks:
        chunks.append("<h2>Diagnostics</h2><div class='panel'><table>")
        for check in checks:
            chunks.append(f"<tr><th class='status'>{esc(check.get('status'))}</th>"
                          f"<td><strong>{esc(check.get('name'))}</strong><br>{esc(check.get('detail'))}</td></tr>")
        chunks.append("</table></div>")
    if inventory.get("native_probe_warning"):
        chunks.append(f"<h2>Native probe warning</h2><div class='panel'>{esc(inventory['native_probe_warning'])}</div>")
    if inventory.get("collection_warning"):
        chunks.append(f"<h2>Collection warning</h2><div class='panel'>{esc(inventory['collection_warning'])}</div>")
    chunks.append("<footer>Unique hardware identifiers and serial numbers are not collected. "
                  "This report was generated by read-only inspection.</footer></main></body></html>")
    return "".join(chunks)
