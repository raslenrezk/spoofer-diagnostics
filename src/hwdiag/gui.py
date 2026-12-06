"""Tkinter desktop application for Spoofer Diagnostics."""
from __future__ import annotations

import json
import logging
import queue
import threading
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from typing import Any

from hwdiag import __version__
from hwdiag.service import run_scan
from hwdiag.history import compare_hardware_snapshots, load_history, save_scan
from hwdiag.reporting import render_html, render_json, render_text
from hwdiag.logging_config import configure_logging


class SpooferDiagnosticsApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(f"Spoofer Diagnostics — v{__version__}")
        self.root.geometry("1240x800")
        self.root.minsize(980, 650)
        self.root.configure(bg="#101722")
        self.report: dict[str, Any] | None = None
        self._scan_active = False
        self._closing = False
        self._sort_directions: dict[tuple[str, str], bool] = {}
        self._check_rows: list[tuple[str, str, str]] = []
        self._scan_results: queue.Queue[tuple[dict[str, Any] | None, str | None]] = queue.Queue()
        self._poll_scheduled = False
        self._build_style()
        self._build_layout()
        self._show_history()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(350, self.scan)

    def _build_style(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", font=("Segoe UI", 10))
        style.configure("TFrame", background="#0b1220")
        style.configure("Panel.TFrame", background="#131f31")
        style.configure("Raised.TFrame", background="#19283d")
        style.configure("TLabel", background="#0b1220", foreground="#e7eef8")
        style.configure("Muted.TLabel", foreground="#91a2ba", background="#0b1220", font=("Segoe UI", 9))
        style.configure("PanelMuted.TLabel", foreground="#91a2ba", background="#131f31", font=("Segoe UI", 9))
        style.configure("Title.TLabel", font=("Segoe UI Semibold", 23), foreground="#f7faff")
        style.configure("PageTitle.TLabel", font=("Segoe UI Semibold", 17), foreground="#f7faff")
        style.configure("Heading.TLabel", font=("Segoe UI Semibold", 11), foreground="#f7faff")
        style.configure("Metric.TLabel", font=("Segoe UI Semibold", 16), foreground="#ffffff", background="#131f31")
        style.configure("TButton", font=("Segoe UI Semibold", 9), padding=(12, 8))
        style.configure("Accent.TButton", background="#3978f6", foreground="#ffffff", borderwidth=0)
        style.map("Accent.TButton", background=[("active", "#2e68dc"), ("disabled", "#26364d")])
        style.configure("TNotebook", background="#0b1220", borderwidth=0)
        style.configure("Treeview", background="#111d2d", fieldbackground="#111d2d",
                        foreground="#e7eef8", rowheight=34, borderwidth=0, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background="#1c2b40", foreground="#dce8f8",
                        font=("Segoe UI Semibold", 9), padding=(10, 9), relief="flat")
        style.map("Treeview", background=[("selected", "#244a80")],
                  foreground=[("selected", "#ffffff")])
        style.configure("Vertical.TScrollbar", background="#1c2b40", troughcolor="#0b1220",
                        bordercolor="#0b1220", arrowsize=12)


    def _build_layout(self) -> None:
        shell = ttk.Frame(self.root)
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(shell, bg="#0e1929", width=224)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        brand = tk.Frame(sidebar, bg="#0e1929")
        brand.pack(fill="x", padx=20, pady=(24, 30))
        mark = tk.Label(brand, text="SD", bg="#3978f6", fg="#ffffff",
                        font=("Segoe UI Semibold", 15), width=3, height=1, pady=8)
        mark.pack(side="left")
        brand_text = tk.Frame(brand, bg="#0e1929")
        brand_text.pack(side="left", padx=10)
        tk.Label(brand_text, text="SPOOFER", bg="#0e1929", fg="#f7faff",
                 font=("Segoe UI Semibold", 11)).pack(anchor="w")
        tk.Label(brand_text, text="DIAGNOSTICS", bg="#0e1929", fg="#8fa2bd",
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))

        tk.Label(sidebar, text="WORKSPACE", bg="#0e1929", fg="#667b98",
                 font=("Segoe UI Semibold", 8)).pack(anchor="w", padx=22, pady=(0, 10))
        self.nav_buttons = {}
        for key, label, glyph in [
            ("overview", "Overview", "◫"),
            ("hardware", "Hardware", "▦"),
            ("diagnostics", "Diagnostics", "◉"),
            ("reports", "Reports & history", "▤"),
            ("settings", "About & safety", "⚙"),
        ]:
            button = tk.Button(sidebar, text=f"  {glyph}    {label}", anchor="w",
                command=lambda page=key: self._show_page(page),
                bg="#0e1929", fg="#aebdd0", activebackground="#1b2c44",
                activeforeground="#ffffff", relief="flat", bd=0,
                font=("Segoe UI Semibold", 9), padx=16, pady=12, cursor="hand2")
            button.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[key] = button

        tk.Frame(sidebar, bg="#26374d", height=1).pack(fill="x", padx=18, pady=(24, 14))
        tk.Label(sidebar, text="READ-ONLY MODE", bg="#0e1929", fg="#71d6b0",
                 font=("Segoe UI Semibold", 8)).pack(anchor="w", padx=22)
        tk.Label(sidebar, text="Local inspection only.\nNo system changes are made.",
                 bg="#0e1929", fg="#7f91aa", justify="left",
                 font=("Segoe UI", 8)).pack(anchor="w", padx=22, pady=(7, 0))
        tk.Label(sidebar, text=f"VERSION  {__version__}", bg="#0e1929", fg="#60738e",
                 font=("Segoe UI", 8)).pack(side="bottom", anchor="w", padx=22, pady=18)

        main = ttk.Frame(shell)
        main.pack(side="left", fill="both", expand=True)
        header = tk.Frame(main, bg="#0b1220")
        header.pack(fill="x", padx=30, pady=(24, 16))
        title_box = tk.Frame(header, bg="#0b1220")
        title_box.pack(side="left", fill="x", expand=True)
        self.page_title = tk.Label(title_box, text="System overview", bg="#0b1220",
            fg="#f7faff", font=("Segoe UI Semibold", 21))
        self.page_title.pack(anchor="w")
        tk.Label(title_box, text="Hardware intelligence  /  System health  /  Evidence-based checks",
                 bg="#0b1220", fg="#8497b1", font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 0))
        self.scan_button = ttk.Button(header, text="↻  Run full scan",
                                      style="Accent.TButton", command=self.scan)
        self.scan_button.pack(side="right", padx=(14, 0))

        status = tk.Frame(main, bg="#111d2d", height=38)
        status.pack(fill="x", padx=30, pady=(0, 16))
        status.pack_propagate(False)
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(status, text="●", bg="#111d2d", fg="#71d6b0",
                 font=("Segoe UI", 9)).pack(side="left", padx=(12, 7))
        tk.Label(status, textvariable=self.status_var, bg="#111d2d", fg="#b7c6d9",
                 font=("Segoe UI", 9)).pack(side="left")
        self.progress = ttk.Progressbar(status, mode="indeterminate", length=150)
        self.progress.pack(side="right", padx=12, pady=10)

        self.page_host = ttk.Frame(main)
        self.page_host.pack(fill="both", expand=True, padx=30, pady=(0, 26))
        self.pages = {}
        self.overview_tab = ttk.Frame(self.page_host)
        self.hardware_tab = ttk.Frame(self.page_host)
        self.diagnostics_tab = ttk.Frame(self.page_host)
        self.reports_tab = ttk.Frame(self.page_host)
        self.settings_tab = ttk.Frame(self.page_host)
        self.pages = {"overview": self.overview_tab, "hardware": self.hardware_tab,
                      "diagnostics": self.diagnostics_tab, "reports": self.reports_tab,
                      "settings": self.settings_tab}
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")
        self.page_host.rowconfigure(0, weight=1)
        self.page_host.columnconfigure(0, weight=1)
        self._build_overview()
        self._build_hardware()
        self._build_diagnostics()
        self._build_reports()
        self._build_settings()
        self._show_page("overview")

    def _show_page(self, page: str) -> None:
        titles = {"overview": "System overview", "hardware": "Hardware inventory",
                  "diagnostics": "System diagnostics", "reports": "Reports & history",
                  "settings": "About & safety"}
        self.pages[page].tkraise()
        self.page_title.configure(text=titles[page])
        for key, button in self.nav_buttons.items():
            active = key == page
            button.configure(bg="#1b2d47" if active else "#0e1929",
                             fg="#ffffff" if active else "#aebdd0")


    def _build_overview(self) -> None:
        ttk.Label(self.overview_tab, text="Your PC at a glance",
                  style="PageTitle.TLabel").pack(anchor="w")
        ttk.Label(self.overview_tab, text="A clear snapshot of detected components and platform details.",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 12))
        self.summary = {}
        grid = ttk.Frame(self.overview_tab)
        grid.pack(fill="x", pady=(2, 14))
        fields = [("Operating system", "os"), ("Computer", "computer"),
                  ("Processor", "cpu"), ("Memory", "memory"),
                  ("Graphics", "gpu"), ("Motherboard", "motherboard"),
                  ("BIOS", "bios"), ("Storage", "storage"), ("Security", "security")]
        for index, (label, key) in enumerate(fields):
            card = ttk.Frame(grid, style="Panel.TFrame", padding=(16, 14))
            card.grid(row=index // 3, column=index % 3, sticky="nsew", padx=5, pady=5)
            ttk.Label(card, text=label.upper(), style="PanelMuted.TLabel").pack(anchor="w")
            value = tk.StringVar(value="Waiting for first scan…")
            ttk.Label(card, textvariable=value, style="Metric.TLabel",
                      wraplength=245).pack(anchor="w", pady=(10, 2))
            self.summary[key] = value
        for column in range(3):
            grid.columnconfigure(column, weight=1, uniform="summary")
        note = tk.Frame(self.overview_tab, bg="#13253a", padx=16, pady=14)
        note.pack(fill="x", padx=5, pady=(3, 8))
        tk.Label(note, text="●  PRIVACY-FIRST INSPECTION", bg="#13253a",
                 fg="#75d9b4", font=("Segoe UI Semibold", 9)).pack(anchor="w")
        tk.Label(note, text="This app reads hardware and system information only. It does not alter firmware, "
                 "registry settings, drivers, network configuration, or hardware identifiers.",
                 bg="#13253a", fg="#c3d0e0", font=("Segoe UI", 9),
                 wraplength=900, justify="left").pack(anchor="w", pady=(7, 0))


    def _tree(self, parent: ttk.Frame, columns: tuple[str, ...], headings: tuple[str, ...]) -> ttk.Treeview:
        holder = ttk.Frame(parent)
        holder.pack(fill="both", expand=True, pady=(12, 0))
        tree = ttk.Treeview(holder, columns=columns, show="headings")
        for col, heading in zip(columns, headings):
            tree.heading(col, text=heading, command=lambda column=col: self._sort_tree(tree, column))
            tree.column(col, width=220, anchor="w")
        vertical = ttk.Scrollbar(holder, orient="vertical", command=tree.yview)
        horizontal = ttk.Scrollbar(holder, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        holder.rowconfigure(0, weight=1)
        holder.columnconfigure(0, weight=1)
        return tree

    def _sort_tree(self, tree: ttk.Treeview, column: str) -> None:
        """Sort visible rows by the selected column; clicking again reverses order."""
        key = (str(tree), column)
        reverse = self._sort_directions.get(key, False)
        items = [(tree.set(item, column), item) for item in tree.get_children("")]
        items.sort(key=lambda pair: pair[0].casefold(), reverse=reverse)
        for index, (_, item) in enumerate(items):
            tree.move(item, "", index)
        self._sort_directions[key] = not reverse

    def _build_hardware(self) -> None:
        ttk.Label(self.hardware_tab, text="Collected hardware inventory", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self.hardware_tab, text="Only non-unique model and capability information is displayed.",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 0))
        toolbar = ttk.Frame(self.hardware_tab)
        toolbar.pack(fill="x", pady=(12, 0))
        ttk.Label(toolbar, text="Filter inventory", style="Muted.TLabel").pack(side="left", padx=(0, 10))
        self.hardware_search_var = tk.StringVar()
        search = ttk.Entry(toolbar, textvariable=self.hardware_search_var, width=34)
        search.pack(side="left", fill="x", expand=True)
        self.hardware_search_var.trace_add("write", lambda *_: self._filter_hardware())
        ttk.Button(toolbar, text="Copy selected", command=self._copy_hardware_selection).pack(side="left", padx=(8, 0))
        self._hardware_rows: list[tuple[str, str, str]] = []
        self.hardware_tree = self._tree(self.hardware_tab, ("category", "property", "value"),
                                        ("Category", "Property", "Value"))
        self.hardware_tree.column("category", width=170)
        self.hardware_tree.column("property", width=240)
        self.hardware_tree.column("value", width=560)

    def _build_diagnostics(self) -> None:
        ttk.Label(self.diagnostics_tab, text="System checks", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self.diagnostics_tab, text="Checks are informational and evidence-based; warnings are not automatic diagnoses.",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 0))
        filter_bar = ttk.Frame(self.diagnostics_tab)
        filter_bar.pack(fill="x", pady=(10, 0))
        ttk.Label(filter_bar, text="Filter checks", style="Muted.TLabel").pack(side="left", padx=(0, 10))
        self.check_search_var = tk.StringVar()
        ttk.Entry(filter_bar, textvariable=self.check_search_var).pack(side="left", fill="x", expand=True)
        self.check_search_var.trace_add("write", lambda *_: self._filter_checks())
        self.check_status_var = tk.StringVar(value="All statuses")
        status_filter = ttk.Combobox(filter_bar, textvariable=self.check_status_var, state="readonly",
                                     values=("All statuses", "OK", "WARNING", "INFO"), width=16)
        status_filter.pack(side="left", padx=(8, 0))
        status_filter.bind("<<ComboboxSelected>>", lambda *_: self._filter_checks())
        self.check_summary = {}
        summary_bar = ttk.Frame(self.diagnostics_tab)
        summary_bar.pack(fill="x", pady=(10, 4))
        for label, key, color in (("PASSED", "ok", "#71d6b0"), ("WARNINGS", "warning", "#f2c879"),
                                  ("INFO", "info", "#9eb4d1"), ("TOTAL", "total", "#e7eef8")):
            tile = tk.Frame(summary_bar, bg="#131f31", padx=14, pady=10)
            tile.pack(side="left", fill="x", expand=True, padx=(0, 8))
            tk.Label(tile, text=label, bg="#131f31", fg="#8296b1",
                     font=("Segoe UI Semibold", 8)).pack(anchor="w")
            value = tk.StringVar(value="—")
            tk.Label(tile, textvariable=value, bg="#131f31", fg=color,
                     font=("Segoe UI Semibold", 18)).pack(anchor="w", pady=(3, 0))
            self.check_summary[key] = value
        self.check_tree = self._tree(self.diagnostics_tab, ("status", "name", "detail"),
                                      ("Status", "Check", "Evidence"))
        self.check_tree.column("status", width=100)
        self.check_tree.column("name", width=230)
        self.check_tree.column("detail", width=540)
        self.check_tree.tag_configure("OK", foreground="#80d8b5")
        self.check_tree.tag_configure("WARNING", foreground="#f2c879")
        self.check_tree.tag_configure("ERROR", foreground="#ff8f8f")
        self.check_tree.tag_configure("INFO", foreground="#9eb4d1")

    def _build_reports(self) -> None:
        ttk.Label(self.reports_tab, text="Reports & scan history", style="Heading.TLabel").pack(anchor="w")
        actions = ttk.Frame(self.reports_tab)
        actions.pack(fill="x", pady=12)
        ttk.Button(actions, text="Export JSON", command=self.export_json).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Export HTML", command=self.export_html).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Export TXT", command=self.export_text).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Refresh history", command=self._show_history).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Compare two scans", command=self.compare_history).pack(side="left")
        self.history_tree = self._tree(self.reports_tab, ("date", "computer", "processor", "checks"),
                                       ("Scan date", "Computer", "Processor", "Checks"))
        self.history_tree.configure(selectmode="extended")
        self.history_tree.column("date", width=190)
        self.history_tree.column("computer", width=220)
        self.history_tree.column("processor", width=300)
        self.history_tree.column("checks", width=80)

    def _build_settings(self) -> None:
        ttk.Label(self.settings_tab, text="About this application", style="Heading.TLabel").pack(anchor="w")
        body = ("Spoofer Diagnostics is a Windows-first hardware inventory and troubleshooting tool.\n\n"
                f"Version: {__version__}\n"
                "Collection: Windows CIM plus an optional native C++20 Win32 probe; portable fallback when needed\n"
                "Storage: scan history is kept locally in your Windows user profile\n\n"
                "Privacy and safety\n"
                "• No serial numbers, SMBIOS UUIDs, MAC addresses, IP addresses, or PnP instance IDs are collected.\n"
                "• No firmware, registry, driver, disk, or network configuration is changed.\n"
                "• No identifiers are generated, masked, rotated, or rewritten.\n"
                "• No administrator privileges are required for the supported scan features.\n\n"
                "Native engine\n"
                "• The optional C++20 component reports processor architecture/count, memory totals and fixed-volume capacity.\n"
                "• Native results are schema-validated and never replace the primary collector.\n\n"
                "Use the Export buttons to save a report you choose to share.")
        ttk.Label(self.settings_tab, text=body, justify="left", wraplength=850).pack(anchor="w", pady=14)

    def _report_callback_exception(self, exc_type: type[BaseException],
                                   value: BaseException, traceback: Any) -> None:
        logging.getLogger("hwdiag").error(
            "Unhandled desktop UI callback exception",
            exc_info=(exc_type, value, traceback),
        )
        if not self._closing:
            messagebox.showerror(
                "Unexpected application error",
                "An unexpected interface error occurred. Technical details were saved to the local application log.",
            )

    def _on_close(self) -> None:
        self._closing = True
        self.root.destroy()

    def scan(self) -> None:
        if self._scan_active or self._closing:
            return
        self._scan_active = True
        self._schedule_scan_poll()
        self.scan_button.state(["disabled"])
        self.progress.start(12)
        self.status_var.set("Scanning system…")
        self.root.update_idletasks()

        def worker() -> None:
            try:
                report = run_scan()
                error = None
            except Exception as exc:  # surfaced to the UI; no silent failure
                logging.getLogger("hwdiag").exception("Inventory scan failed")
                report, error = None, str(exc)
            self._scan_results.put((report, error))

        threading.Thread(target=worker, name="hwdiag-inventory-scan", daemon=True).start()

    def _schedule_scan_poll(self) -> None:
        """Poll only while a scan is active; keep idle UI wakeups at zero."""
        if self._closing or self._poll_scheduled:
            return
        self._poll_scheduled = True
        self.root.after(100, self._poll_scan_result)

    def _poll_scan_result(self) -> None:
        """Consume worker results on Tk's main thread; workers never call Tk APIs."""
        self._poll_scheduled = False
        if self._closing:
            return
        try:
            report, error = self._scan_results.get_nowait()
        except queue.Empty:
            if self._scan_active:
                self._schedule_scan_poll()
            return
        self._scan_finished(report, error)
        if self._scan_active:
            self._schedule_scan_poll()

    def _scan_finished(self, report: dict[str, Any] | None, error: str | None) -> None:
        if self._closing:
            return
        self._scan_active = False
        self.progress.stop()
        self.scan_button.state(["!disabled"])
        if error or report is None:
            self.status_var.set("Scan failed")
            messagebox.showerror("Scan failed", error or "Unknown error")
            return
        self.report = report
        try:
            save_scan(report)
        except (OSError, ValueError, TypeError) as exc:
            logging.getLogger("hwdiag").exception("Scan completed but history could not be saved")
            self.status_var.set(f"Scan succeeded; history could not be saved: {exc}")
        self._populate(report)
        self._show_history()
        stamp = datetime.now().strftime("%H:%M:%S")
        self.status_var.set(f"Scan completed at {stamp} • {len(report['checks'])} checks • Read-only")

    def _populate(self, report: dict[str, Any]) -> None:
        inv = report.get("inventory", {})
        os_info, computer = inv.get("operating_system", {}), inv.get("computer", {})
        cpu, bios = inv.get("processor", {}), inv.get("bios", {})
        board = inv.get("baseboard", {})
        disks = inv.get("disks", [])
        graphics = inv.get("graphics", [])
        ram = computer.get("TotalPhysicalMemory") or (inv.get("native_system") or {}).get("physical_memory_bytes")
        self.summary["os"].set(os_info.get("Caption") or os_info.get("system") or "Not reported")
        self.summary["computer"].set(" ".join(str(x) for x in
            [computer.get("Manufacturer"), computer.get("Model")] if x) or "Not reported")
        self.summary["cpu"].set(cpu.get("Name") or cpu.get("name") or "Not reported")
        self.summary["memory"].set(f"{ram / (1024 ** 3):.1f} GiB" if isinstance(ram, (int, float)) else "Not reported")
        self.summary["gpu"].set(", ".join(x.get("Name", "Unknown") for x in graphics) or "Not reported")
        self.summary["motherboard"].set(" ".join(str(x) for x in
            [board.get("Manufacturer"), board.get("Product")] if x) or "Not reported")
        self.summary["bios"].set(bios.get("SMBIOSBIOSVersion") or "Not reported")
        disk_names = [str(item.get("Model")) for item in disks if item.get("Model")]
        self.summary["storage"].set(", ".join(disk_names[:2]) +
            (f"  +{len(disk_names) - 2} more" if len(disk_names) > 2 else "")
            if disk_names else "Not reported")
        tpm = inv.get("tpm") or {}
        secure_boot = inv.get("secure_boot")
        security_parts = []
        if tpm.get("TpmPresent") is True:
            security_parts.append("TPM ready" if tpm.get("TpmReady") is True else "TPM detected")
        elif tpm.get("TpmPresent") is False:
            security_parts.append("No TPM reported")
        if secure_boot is True:
            security_parts.append("Secure Boot on")
        elif secure_boot is False:
            security_parts.append("Secure Boot off")
        self.summary["security"].set(" • ".join(security_parts) if security_parts else "Not reported")

        for tree in (self.hardware_tree, self.check_tree):
            for item in tree.get_children():
                tree.delete(item)
        native = inv.get("native_system") or {}
        groups = [("Operating system", inv.get("operating_system", {})),
                  ("Computer", inv.get("computer", {})), ("Processor", inv.get("processor", {})),
                  ("Motherboard", inv.get("baseboard", {})), ("BIOS", inv.get("bios", {})),
                  ("TPM", inv.get("tpm", {})), ("Platform security", {"Secure Boot": inv.get("secure_boot")}),
                  ("Collection availability", inv.get("collection_errors", {}))]
        if native:
            groups.append(("Native system", {key: value for key, value in native.items() if key != "volumes"}))
            groups += [("Native storage volume", item) for item in native.get("volumes", [])]
        groups += [("Processor package", item) for item in inv.get("processors", [])]
        groups += [("Physical disk health", item) for item in inv.get("physical_disks", [])]
        groups += [("Graphics", item) for item in inv.get("graphics", [])]
        groups += [("Memory module", item) for item in inv.get("memory_modules", [])]
        groups += [("Disk", item) for item in inv.get("disks", [])]
        groups += [("Disk partition", item) for item in inv.get("partitions", [])]
        groups += [("Network adapter", item) for item in inv.get("network_adapters", [])]
        groups += [("Audio device", item) for item in inv.get("audio_devices", [])]
        groups += [("USB controller", item) for item in inv.get("usb_controllers", [])]
        groups += [("Display / monitor", item) for item in inv.get("monitors", [])]
        groups += [("System expansion slot", item) for item in inv.get("system_slots", [])]
        groups += [("Battery", item) for item in inv.get("batteries", [])]
        groups += [("Storage volume", item) for item in inv.get("volumes", [])]
        groups += [("Device issue", item) for item in inv.get("device_issues", [])]
        self._hardware_rows = []
        for category, values in groups:
            for key, value in values.items():
                self._hardware_rows.append((category, key, self._format_value(key, value)))
        self._filter_hardware()
        self._check_rows = [(str(item.get("status", "INFO")).upper(), str(item.get("name", "")),
                             str(item.get("detail", ""))) for item in report["checks"]]
        self._filter_checks()
        counts = {status: sum(1 for item in report["checks"] if str(item.get("status", "")).upper() == status)
                  for status in ("OK", "WARNING", "INFO")}
        self.check_summary["ok"].set(str(counts["OK"]))
        self.check_summary["warning"].set(str(counts["WARNING"]))
        self.check_summary["info"].set(str(counts["INFO"]))
        self.check_summary["total"].set(str(len(report["checks"])))
    def _filter_checks(self) -> None:
        if not hasattr(self, "check_tree"):
            return
        query = self.check_search_var.get().strip().casefold()
        selected_status = self.check_status_var.get()
        for item in self.check_tree.get_children():
            self.check_tree.delete(item)
        for row in self._check_rows:
            if selected_status != "All statuses" and row[0] != selected_status:
                continue
            if query and query not in " ".join(row).casefold():
                continue
            self.check_tree.insert("", "end", values=row, tags=(row[0],))

    def _filter_hardware(self) -> None:
        """Filter the collected inventory locally without starting another scan."""
        if not hasattr(self, "hardware_tree"):
            return
        query = self.hardware_search_var.get().strip().casefold()
        for item in self.hardware_tree.get_children():
            self.hardware_tree.delete(item)
        for row in self._hardware_rows:
            if not query or query in " ".join(row).casefold():
                self.hardware_tree.insert("", "end", values=row)

    def _copy_hardware_selection(self) -> None:
        selected = self.hardware_tree.selection()
        if not selected:
            messagebox.showinfo("Nothing selected", "Select one or more inventory rows first.")
            return
        lines = []
        for item in selected:
            values = self.hardware_tree.item(item, "values")
            lines.append(" | ".join(str(value) for value in values))
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(lines))
        self.status_var.set(f"Copied {len(lines)} inventory row(s) to clipboard")

    @staticmethod
    def _format_value(key: str, value: Any) -> str:
        """Format common byte-count fields for people, not raw CIM property names."""
        byte_keys = {"Capacity", "Size", "FreeSpace", "TotalPhysicalMemory",
                     "physical_memory_bytes", "available_memory_bytes", "DesignCapacity", "FullChargeCapacity",
                     "total_bytes", "free_bytes"}
        if key in byte_keys and isinstance(value, (int, float)) and value >= 0:
            gib = value / (1024 ** 3)
            return f"{gib:,.2f} GiB ({value:,} bytes)"
        if isinstance(value, bool):
            return "Yes" if value else "No"
        if value is None or value == "":
            return "Not reported"
        return str(value)

    def _show_history(self) -> None:
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        for index, entry in enumerate(load_history()):
            computer = entry.get("computer", {})
            cpu = entry.get("processor", {})
            os_info = entry.get("operating_system", {})
            self.history_tree.insert("", "end", iid=str(index), values=(
                entry.get("generated_at", ""),
                " ".join(str(x) for x in (computer.get("Manufacturer"), computer.get("Model")) if x),
                cpu.get("Name", cpu.get("name", "")),
                entry.get("check_count", 0),
            ))

    def compare_history(self) -> None:
        selected = self.history_tree.selection()
        if len(selected) != 2:
            messagebox.showinfo("Select two scans", "Select exactly two history rows to compare.")
            return
        try:
            indexes = sorted(int(item) for item in selected)
            entries = load_history()
            newer, older = entries[indexes[0]], entries[indexes[1]]
        except (ValueError, IndexError):
            messagebox.showerror("Comparison unavailable", "The selected history entries could not be loaded.")
            return
        old_snapshot = older.get("hardware_snapshot")
        new_snapshot = newer.get("hardware_snapshot")
        if not isinstance(old_snapshot, dict) or not isinstance(new_snapshot, dict):
            messagebox.showinfo("Older scan format", "One of these scans predates hardware snapshot support.")
            return
        changes = compare_hardware_snapshots(old_snapshot, new_snapshot)
        window = tk.Toplevel(self.root)
        window.title("Hardware snapshot comparison")
        window.geometry("820x600")
        window.minsize(620, 420)
        ttk.Label(window, text="Older scan → Newer scan", style="Heading.TLabel").pack(anchor="w", padx=16, pady=(14, 4))
        ttk.Label(window, text=f"{older.get('generated_at', 'Unknown date')}  →  {newer.get('generated_at', 'Unknown date')}", style="Muted.TLabel").pack(anchor="w", padx=16, pady=(0, 10))
        holder = ttk.Frame(window, padding=(16, 0, 16, 16))
        holder.pack(fill="both", expand=True)
        output = tk.Text(holder, wrap="word", bg="#182333", fg="#e8eef7", insertbackground="#ffffff", relief="flat", padx=12, pady=12)
        scrollbar = ttk.Scrollbar(holder, orient="vertical", command=output.yview)
        output.configure(yscrollcommand=scrollbar.set)
        output.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        if not changes:
            output.insert("end", "No differences found in the stored hardware inventory sections.")
        else:
            output.insert("end", f"{len(changes)} changed section(s) detected.\n\n")
            for change in changes:
                output.insert("end", f"=== {change['category'].replace('_', ' ').title()} ===\n")
                output.insert("end", "OLDER\n")
                output.insert("end", json.dumps(change["before"], indent=2, ensure_ascii=False, sort_keys=True))
                output.insert("end", "\n\nNEWER\n")
                output.insert("end", json.dumps(change["after"], indent=2, ensure_ascii=False, sort_keys=True))
                output.insert("end", "\n\n")
        output.configure(state="disabled")

    def export_json(self) -> None:
        self._export("json")

    def export_html(self) -> None:
        self._export("html")

    def export_text(self) -> None:
        self._export("txt")

    def _export(self, kind: str) -> None:
        if not self.report:
            messagebox.showinfo("No report yet", "Run a scan before exporting a report.")
            return
        formats = {
            "json": (".json", "JSON report", "*.json", render_json),
            "html": (".html", "HTML report", "*.html", render_html),
            "txt": (".txt", "Text report", "*.txt", render_text),
        }
        extension, label, pattern, renderer = formats[kind]
        path = filedialog.asksaveasfilename(defaultextension=extension,
            filetypes=[(label, pattern)],
            initialfile=f"spoofer-diagnostics-{datetime.now():%Y%m%d-%H%M%S}{extension}")
        if not path:
            return
        content = renderer(self.report)
        try:
            Path(path).write_text(content + "\n", encoding="utf-8")
            messagebox.showinfo("Export complete", f"Report saved to:\n{path}")
        except OSError as exc:
            logging.getLogger("hwdiag").exception("Report export failed")
            messagebox.showerror("Export failed", str(exc))


def run_app() -> None:
    configure_logging()
    root = tk.Tk()
    app = SpooferDiagnosticsApp(root)
    root.report_callback_exception = app._report_callback_exception
    try:
        root.mainloop()
    finally:
        logging.shutdown()
