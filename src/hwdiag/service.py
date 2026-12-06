"""Application scan orchestration, independent of the desktop interface."""
from __future__ import annotations

from typing import Any

from hwdiag.collectors import collect_inventory
from hwdiag.diagnostics import run_checks
from hwdiag.reporting import build_report


def run_scan() -> dict[str, Any]:
    """Collect inventory and produce one complete report for any front end.

    Exceptions deliberately propagate to the caller so the GUI, CLI, or a
    future integration can present a failure without silently fabricating data.
    """
    inventory = collect_inventory()
    report = build_report(inventory)
    report["checks"] = run_checks(inventory)
    return report
