"""Qt Quick desktop frontend for Spoofer Diagnostics.

The presentation layer is Qt/QML; collection and report logic remain in the
existing, tested Python service. Scans execute on a worker thread.
"""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Property, QRunnable, QThreadPool, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QFileDialog

from hwdiag import __version__
from hwdiag.history import compare_hardware_snapshots, load_history, save_scan
from hwdiag.logging_config import configure_logging
from hwdiag.reporting import render_html, render_json, render_text
from hwdiag.service import run_scan

LOGGER = logging.getLogger("hwdiag")


def _configure_palette(app: QApplication) -> None:
    """Set a consistent dark palette for Qt Quick Controls' native defaults."""
    palette = QPalette()
    colors = {
        QPalette.ColorRole.Window: "#0b1018",
        QPalette.ColorRole.WindowText: "#e8eef7",
        QPalette.ColorRole.Base: "#111a27",
        QPalette.ColorRole.AlternateBase: "#172333",
        QPalette.ColorRole.ToolTipBase: "#172333",
        QPalette.ColorRole.ToolTipText: "#f1f5fb",
        QPalette.ColorRole.Text: "#e0e9f4",
        QPalette.ColorRole.Button: "#172333",
        QPalette.ColorRole.ButtonText: "#e8eef7",
        QPalette.ColorRole.BrightText: "#ffffff",
        QPalette.ColorRole.Highlight: "#347be8",
        QPalette.ColorRole.HighlightedText: "#ffffff",
        QPalette.ColorRole.PlaceholderText: "#8b9bb0",
        QPalette.ColorRole.Light: "#2b3a4d",
        QPalette.ColorRole.Mid: "#263548",
        QPalette.ColorRole.Dark: "#0b1018",
        QPalette.ColorRole.Shadow: "#070b11",
    }
    for role, value in colors.items():
        palette.setColor(role, QColor(value))
    app.setPalette(palette)


class WorkerSignals(QObject):
    finished = Signal(object)
    failed = Signal(str)


class ScanWorker(QRunnable):
    def __init__(self) -> None:
        super().__init__()
        self.signals = WorkerSignals()

    def run(self) -> None:
        try:
            self.signals.finished.emit(run_scan())
        except Exception as exc:
            self.signals.failed.emit(str(exc))


CATEGORY_DEFINITIONS = (
    ("Processor", "processor"),
    ("Processor packages", "processors"),
    ("Graphics", "graphics"),
    ("Memory modules", "memory_modules"),
    ("Storage devices", "disks"),
    ("Disk partitions", "partitions"),
    ("Physical disk health", "physical_disks"),
    ("Volumes", "volumes"),
    ("Native system facts", "native_system"),
    ("Motherboard", "baseboard"),
    ("BIOS / firmware", "bios"),
    ("Network adapters", "network_adapters"),
    ("Audio devices", "audio_devices"),
    ("USB controllers", "usb_controllers"),
    ("Displays", "monitors"),
    ("Expansion slots", "system_slots"),
    ("Batteries", "batteries"),
    ("TPM", "tpm"),
    ("Platform security", "secure_boot"),
    ("Operating system", "operating_system"),
    ("Device issues", "device_issues"),
)


def _display_value(value: Any) -> str:
    if value is None or value == "":
        return "Not reported"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


class DiagnosticsController(QObject):
    changed = Signal()
    busyChanged = Signal()
    statusChanged = Signal()
    hardwareChanged = Signal()
    historyChanged = Signal()
    diagnosticsChanged = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._busy = False
        self._status = "Ready to scan"
        self._report: dict[str, Any] | None = None
        self._selected_category = "processor"
        self._hardware_filter = ""
        self._summary_cards: list[dict[str, str]] = []
        self._categories: list[dict[str, Any]] = []
        self._hardware_rows: list[dict[str, str]] = []
        self._diagnostic_rows: list[dict[str, str]] = []
        self._history_rows: list[dict[str, str]] = []
        self._comparison_rows: list[dict[str, str]] = []
        self._history_message = "No previous scans yet"
        self._history = load_history()
        self._pool = QThreadPool.globalInstance()
        self._active_worker: ScanWorker | None = None
        self._refresh_history_rows()

    @Property(bool, notify=busyChanged)
    def busy(self) -> bool:
        return self._busy

    @Property(str, notify=statusChanged)
    def status(self) -> str:
        return self._status

    @Property(str, constant=True)
    def version(self) -> str:
        return __version__

    @Property("QVariantList", notify=changed)
    def summaryCards(self) -> list[dict[str, str]]:
        return self._summary_cards

    @Property("QVariantList", notify=hardwareChanged)
    def hardwareCategories(self) -> list[dict[str, Any]]:
        return self._categories

    @Property("QVariantList", notify=hardwareChanged)
    def hardwareRows(self) -> list[dict[str, str]]:
        return self._hardware_rows

    @Property("QVariantList", notify=diagnosticsChanged)
    def diagnosticRows(self) -> list[dict[str, str]]:
        return self._diagnostic_rows

    @Property("QVariantList", notify=historyChanged)
    def historyRows(self) -> list[dict[str, str]]:
        return self._history_rows

    @Property(str, notify=historyChanged)
    def historyMessage(self) -> str:
        return self._history_message

    @Property("QVariantList", notify=historyChanged)
    def comparisonRows(self) -> list[dict[str, str]]:
        return self._comparison_rows

    @Property(str, notify=changed)
    def summaryText(self) -> str:
        return self.reportSummary()

    def _set_busy(self, value: bool) -> None:
        if self._busy != value:
            self._busy = value
            self.busyChanged.emit()

    def _set_status(self, value: str) -> None:
        self._status = value
        self.statusChanged.emit()

    @Slot()
    def startScan(self) -> None:
        if self._busy:
            return
        self._set_busy(True)
        self._set_status("Scanning hardware and system health…")
        worker = ScanWorker()
        self._active_worker = worker
        worker.signals.finished.connect(self._scan_finished)
        worker.signals.failed.connect(self._scan_failed)
        self._pool.start(worker)

    @Slot(object)
    def _scan_finished(self, report: dict[str, Any]) -> None:
        self._active_worker = None
        self._report = report
        try:
            save_scan(report)
            self._history = load_history()
            self._refresh_history_rows()
        except Exception:
            LOGGER.exception("Unable to save scan history")
        self._build_view_models()
        self._set_busy(False)
        inventory = report.get("inventory", {})
        errors = inventory.get("collection_errors") or {}
        count = len(errors)
        stamp = datetime.now().strftime("%H:%M")
        self._set_status(
            f"Scan completed at {stamp}" if not count
            else f"Scan completed with {count} unavailable section(s)"
        )
        LOGGER.info("Scan completed; partial sections=%s", sorted(errors))
        self.changed.emit()

    @Slot(str)
    def _scan_failed(self, message: str) -> None:
        self._active_worker = None
        self._set_busy(False)
        self._set_status(f"Scan failed: {message}")
        LOGGER.error("Scan failed: %s", message)

    def _build_view_models(self) -> None:
        if not self._report:
            return
        inventory = self._report.get("inventory", {})
        checks = self._report.get("checks", [])
        cpu = inventory.get("processor", {}).get("Name", "Not detected")
        gpu_items = inventory.get("graphics", [])
        gpu = gpu_items[0].get("Name", "Not detected") if gpu_items else "Not detected"
        native_memory = (inventory.get("native_system") or {}).get("physical_memory_bytes")
        cim_memory = (inventory.get("computer") or {}).get("TotalPhysicalMemory")
        memory = native_memory if isinstance(native_memory, (int, float)) and native_memory > 0 else cim_memory
        if isinstance(memory, (int, float)) and not isinstance(memory, bool) and memory > 0:
            ram = f"{memory / (1024 ** 3):.0f} GB"
        else:
            module_bytes = 0
            for module in inventory.get("memory_modules", []):
                capacity = module.get("CapacityBytes", module.get("Capacity"))
                if isinstance(capacity, (int, float)) and not isinstance(capacity, bool) and capacity > 0:
                    module_bytes += capacity
            ram = f"{module_bytes / (1024 ** 3):.0f} GB" if module_bytes else "Not reported"
        storage = inventory.get("disks", [])
        ok = sum(1 for item in checks if str(item.get("status", "")).upper() == "OK")
        warning = sum(1 for item in checks if str(item.get("status", "")).upper() == "WARNING")
        self._summary_cards = [
            {"label": "PROCESSOR", "value": str(cpu), "meta": "System processor"},
            {"label": "GRAPHICS", "value": str(gpu), "meta": f"{len(gpu_items)} adapter(s) detected"},
            {"label": "MEMORY", "value": ram, "meta": f"{len(inventory.get('memory_modules', []))} module(s)"},
            {"label": "STORAGE", "value": str(len(storage)), "meta": "Physical drive(s)"},
        ]
        self._diagnostic_rows = [
            {"name": str(c.get("name", "Unnamed check")),
             "detail": str(c.get("detail", "")),
             "status": str(c.get("status", "INFO")).upper()}
            for c in checks
        ]
        self._categories = []
        for label, key in CATEGORY_DEFINITIONS:
            value = inventory.get(key)
            if value is None:
                continue
            count = len(value) if isinstance(value, list) else (len(value) if isinstance(value, dict) else 1)
            self._categories.append({"label": label, "key": key, "count": str(count)})
        self._refresh_hardware_rows()
        self.diagnosticsChanged.emit()
        self.hardwareChanged.emit()
        self.changed.emit()

    def _refresh_hardware_rows(self) -> None:
        if not self._report:
            self._hardware_rows = []
            self.hardwareChanged.emit()
            return
        inventory = self._report.get("inventory", {})
        value = inventory.get(self._selected_category)
        entries = value if isinstance(value, list) else ([value] if isinstance(value, dict) else [{"Value": value}])
        rows: list[dict[str, str]] = []
        for index, entry in enumerate(entries, 1):
            if isinstance(entry, dict):
                for key, val in entry.items():
                    if val is None or val == "":
                        continue
                    rows.append({"name": str(key), "value": _display_value(val), "item": f"DEVICE {index:02d}"})
            else:
                rows.append({"name": f"Item {index}", "value": _display_value(entry), "item": f"DEVICE {index:02d}"})
        query = self._hardware_filter.casefold().strip()
        if query:
            rows = [r for r in rows if query in r["name"].casefold() or query in r["value"].casefold()]
        self._hardware_rows = rows
        self.hardwareChanged.emit()

    @Slot(str)
    def selectCategory(self, key: str) -> None:
        self._selected_category = key
        self._refresh_hardware_rows()

    @Slot(str)
    def filterHardware(self, query: str) -> None:
        self._hardware_filter = query
        self._refresh_hardware_rows()

    @Slot(str)
    def copyValue(self, value: str) -> None:
        """Copy a displayed, already-filtered inventory value to the clipboard."""
        QApplication.clipboard().setText(value)
        self._set_status("Hardware value copied to clipboard")

    @Slot()
    def refreshHistory(self) -> None:
        self._history = load_history()
        self._refresh_history_rows()

    def _refresh_history_rows(self) -> None:
        self._history_rows = []
        self._comparison_rows = []
        for item in self._history:
            computer = item.get("computer") or {}
            processor = item.get("processor") or {}
            computer_label = " ".join(
                str(computer.get(field)).strip()
                for field in ("Manufacturer", "Model")
                if computer.get(field)
            ) or str(computer.get("Name") or "This PC")
            self._history_rows.append({
                "date": str(item.get("generated_at", "Unknown date")),
                "computer": computer_label,
                "processor": str(processor.get("Name", "Processor not reported")),
                "checks": str(item.get("check_count", 0)),
            })
        if len(self._history) >= 2:
            self._history_message = f"{len(self._history)} saved scans · newest two available to compare"
        elif self._history:
            self._history_message = "One saved scan · another scan is needed for comparison"
        else:
            self._history_message = "No previous scans yet"
        self.historyChanged.emit()

    @Slot()
    def compareHistory(self) -> None:
        self._comparison_rows = []
        if len(self._history) < 2:
            self._history_message = "Run another scan to compare hardware history."
        else:
            older = self._history[1].get("hardware_snapshot", {})
            newer = self._history[0].get("hardware_snapshot", {})
            changes = compare_hardware_snapshots(older, newer)
            if not changes:
                self._history_message = "No verified inventory changes between the two latest scans."
            else:
                labels = ", ".join(item["category"].replace("_", " ") for item in changes[:5])
                suffix = f" and {len(changes) - 5} more" if len(changes) > 5 else ""
                self._history_message = f"{len(changes)} change group(s): {labels}{suffix}"
                for item in changes:
                    before = _display_value(item.get("before"))
                    after = _display_value(item.get("after"))
                    self._comparison_rows.append({
                        "category": str(item.get("category", "Unknown")).replace("_", " "),
                        "before": before if len(before) <= 180 else before[:177] + "…",
                        "after": after if len(after) <= 180 else after[:177] + "…",
                    })
        self.historyChanged.emit()

    @Slot(str)
    def exportReport(self, format_name: str) -> None:
        if not self._report:
            self._set_status("Run a scan before exporting a report.")
            return
        formats = {
            "json": ("JSON report (*.json)", render_json),
            "html": ("HTML report (*.html)", render_html),
            "text": ("Text report (*.txt)", render_text),
        }
        if format_name not in formats:
            return
        filter_text, renderer = formats[format_name]
        default_name = f"SpooferDiagnostics-{datetime.now():%Y%m%d-%H%M%S}.{format_name if format_name != 'text' else 'txt'}"
        destination, _ = QFileDialog.getSaveFileName(None, "Export diagnostic report", default_name, filter_text)
        if not destination:
            return
        try:
            Path(destination).write_text(renderer(self._report) + "\n", encoding="utf-8")
            self._set_status(f"Report exported: {Path(destination).name}")
            LOGGER.info("Report exported: %s", destination)
        except OSError as exc:
            self._set_status(f"Export failed: {exc}")
            LOGGER.exception("Report export failed")

    @Slot(result=str)
    def reportSummary(self) -> str:
        if not self._report:
            return "No scan report yet. Start a scan to populate this workspace."
        inventory = self._report.get("inventory", {})
        return (
            f"{len(inventory)} inventory sections collected · "
            f"{len(self._report.get('checks', []))} diagnostic checks · "
            f"{len(inventory.get('collection_errors') or {})} partial sections"
        )


def create_qml_engine() -> tuple[QQmlApplicationEngine, DiagnosticsController]:
    controller = DiagnosticsController()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("diagnostics", controller)
    qml_file = Path(__file__).parent / "qml" / "Main.qml"
    engine.load(str(qml_file))
    if not engine.rootObjects():
        raise RuntimeError(f"Unable to load Qt Quick interface: {qml_file}")
    return engine, controller


def validate_qml_startup() -> bool:
    """Load the complete QML tree without entering the desktop event loop."""
    app = QApplication.instance() or QApplication(["hwdiag-qml-smoke"])
    QQuickStyle.setStyle("Basic")
    _configure_palette(app)
    engine, _controller = create_qml_engine()
    # Keep both wrappers alive until the QML root is constructed.
    return bool(engine.rootObjects())


def run_app() -> None:
    configure_logging()
    app = QApplication(sys.argv)
    app.setApplicationName("Spoofer Diagnostics")
    app.setOrganizationName("Spoofer Diagnostics")
    QQuickStyle.setStyle("Basic")
    _configure_palette(app)
    engine, controller = create_qml_engine()
    QTimer.singleShot(350, controller.startScan)
    app.exec()
