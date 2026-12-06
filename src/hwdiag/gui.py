"""Tkinter desktop application for Spoofer Diagnostics."""
from __future__ import annotations

import json
import threading
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from typing import Any

from hwdiag import __version__
from hwdiag.collectors import collect_inventory
from hwdiag.diagnostics import run_checks
from hwdiag.history import compare_hardware_snapshots, load_history, save_scan
from hwdiag.reporting import build_report, render_html, render_json


class SpooferDiagnosticsApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(f"Spoofer Diagnostics — v{__version__}")
        self.root.geometry("1040x720")
        self.root.minsize(820, 580)
        self.root.configure(bg="#101722")
        self.report: dict[str, Any] | None = None
        self._scan_active = False
        self._closing = False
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
        style.configure("TFrame", background="#101722")
        style.configure("Panel.TFrame", background="#182333")
        style.configure("TLabel", background="#101722", foreground="#e8eef7", font=("Segoe UI", 10))
        style.configure("Muted.TLabel", foreground="#9aabc0", font=("Segoe UI", 9))
        style.configure("Title.TLabel", font=("Segoe UI Semibold", 21), foreground="#ffffff")
        style.configure("Heading.TLabel", font=("Segoe UI Semibold", 12), foreground="#ffffff")
        style.configure("TButton", font=("Segoe UI Semibold", 10), padding=(12, 8))
        style.configure("Accent.TButton", background="#3478f6", foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#2865d5")])
        style.configure("TNotebook", background="#101722", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(16, 10), background="#182333", foreground="#dce6f4")
        style.map("TNotebook.Tab", background=[("selected", "#26364b")])
        style.configure("Treeview", background="#182333", fieldbackground="#182333",
                        foreground="#e8eef7", rowheight=28, borderwidth=0)
        style.configure("Treeview.Heading", background="#26364b", foreground="#ffffff",
                        font=("Segoe UI Semibold", 9))

    def _build_layout(self) -> None:
        header = ttk.Frame(self.root, padding=(24, 20, 24, 12))
        header.pack(fill="x")
        title_area = ttk.Frame(header)
        title_area.pack(side="left", fill="x", expand=True)
        ttk.Label(title_area, text="SPOOFER DIAGNOSTICS", style="Title.TLabel").pack(anchor="w")
        ttk.Label(title_area, text="Hardware intelligence • System health • Read-only inspection",
                  style="Muted.TLabel").pack(anchor="w", pady=(3, 0))
        self.scan_button = ttk.Button(header, text="↻  Run full scan", style="Accent.TButton", command=self.scan)
        self.scan_button.pack(side="right", padx=(12, 0))

        self.status_var = tk.StringVar(value="Ready")
        status_row = ttk.Frame(self.root, padding=(24, 2, 24, 6))
        status_row.pack(fill="x")
        ttk.Label(status_row, textvariable=self.status_var, style="Muted.TLabel").pack(side="left")
        self.progress = ttk.Progressbar(status_row, mode="indeterminate", length=150)
        self.progress.pack(side="right")

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=20, pady=(8, 16))
        self.overview_tab = ttk.Frame(self.tabs, padding=18)
        self.hardware_tab = ttk.Frame(self.tabs, padding=18)
        self.diagnostics_tab = ttk.Frame(self.tabs, padding=18)
        self.reports_tab = ttk.Frame(self.tabs, padding=18)
        self.settings_tab = ttk.Frame(self.tabs, padding=18)
        for tab, label in [(self.overview_tab, "Overview"), (self.hardware_tab, "Hardware"),
                           (self.diagnostics_tab, "Diagnostics"), (self.reports_tab, "Reports"),
                           (self.settings_tab, "About & safety")]:
            self.tabs.add(tab, text=label)
        self._build_overview()
        self._build_hardware()
        self._build_diagnostics()
        self._build_reports()
        self._build_settings()

    def _build_overview(self) -> None:
        ttk.Label(self.overview_tab, text="System overview", style="Heading.TLabel").pack(anchor="w")
        self.summary = {}
        grid = ttk.Frame(self.overview_tab)
        grid.pack(fill="x", pady=16)
        fields = [("Operating system", "os"), ("Computer", "computer"), ("Processor", "cpu"),
                  ("Memory", "memory"), ("Graphics", "gpu"), ("BIOS", "bios")]
        for index, (label, key) in enumerate(fields):
            card = ttk.Frame(grid, style="Panel.TFrame", padding=14)
            card.grid(row=index // 2, column=index % 2, sticky="nsew", padx=6, pady=6)
            ttk.Label(card, text=label.upper(), style="Muted.TLabel").pack(anchor="w")
            value = tk.StringVar(value="Waiting for first scan…")
            ttk.Label(card, textvariable=value, background="#182333", foreground="#ffffff",
                      font=("Segoe UI Semibold", 11), wraplength=390).pack(anchor="w", pady=(8, 0))
            self.summary[key] = value
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        note = ttk.Frame(self.overview_tab, style="Panel.TFrame", padding=14)
        note.pack(fill="x", padx=6, pady=8)
        ttk.Label(note, text="PRIVACY BY DESIGN", background="#182333",
                  foreground="#78a9ff", font=("Segoe UI Semibold", 9)).pack(anchor="w")
        ttk.Label(note, text="This build performs read-only inspection. It does not modify firmware, "
                  "registry, drivers, network settings, or hardware identifiers.",
                  background="#182333", foreground="#c4d0df", wraplength=850).pack(anchor="w", pady=(6, 0))

    def _tree(self, parent: ttk.Frame, columns: tuple[str, ...], headings: tuple[str, ...]) -> ttk.Treeview:
        holder = ttk.Frame(parent)
        holder.pack(fill="both", expand=True, pady=(12, 0))
        tree = ttk.Treeview(holder, columns=columns, show="headings")
        for col, heading in zip(columns, headings):
            tree.heading(col, text=heading)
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

    def _build_hardware(self) -> None:
        ttk.Label(self.hardware_tab, text="Collected hardware inventory", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self.hardware_tab, text="Only non-unique model and capability information is displayed.",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 0))
        self.hardware_tree = self._tree(self.hardware_tab, ("category", "property", "value"),
                                        ("Category", "Property", "Value"))
        self.hardware_tree.column("category", width=150)
        self.hardware_tree.column("property", width=230)
        self.hardware_tree.column("value", width=500)

    def _build_diagnostics(self) -> None:
        ttk.Label(self.diagnostics_tab, text="System checks", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self.diagnostics_tab, text="Checks are informational and evidence-based; warnings are not automatic diagnoses.",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 0))
        self.check_tree = self._tree(self.diagnostics_tab, ("status", "name", "detail"),
                                      ("Status", "Check", "Evidence"))
        self.check_tree.column("status", width=100)
        self.check_tree.column("name", width=230)
        self.check_tree.column("detail", width=540)

    def _build_reports(self) -> None:
        ttk.Label(self.reports_tab, text="Reports & scan history", style="Heading.TLabel").pack(anchor="w")
        actions = ttk.Frame(self.reports_tab)
        actions.pack(fill="x", pady=12)
        ttk.Button(actions, text="Export JSON", command=self.export_json).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Export HTML", command=self.export_html).pack(side="left", padx=(0, 8))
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

    def _on_close(self) -> None:
        self._closing = True
        self.root.destroy()

    def scan(self) -> None:
        if self._scan_active or self._closing:
            return
        self._scan_active = True
        self.scan_button.state(["disabled"])
        self.progress.start(12)
        self.status_var.set("Scanning system…")
        self.root.update_idletasks()

        def worker() -> None:
            try:
                inventory = collect_inventory()
                checks = run_checks(inventory)
                report = build_report(inventory)
                report["checks"] = checks
                error = None
            except Exception as exc:  # surfaced to the UI; no silent failure
                report, error = None, str(exc)
            try:
                self.root.after(0, lambda: self._scan_finished(report, error))
            except tk.TclError:
                pass  # Window closed while the scan worker was running.

        threading.Thread(target=worker, daemon=True).start()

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
            self.status_var.set(f"Scan succeeded; history could not be saved: {exc}")
        self._populate(report)
        self._show_history()
        stamp = datetime.now().strftime("%H:%M:%S")
        self.status_var.set(f"Scan completed at {stamp} • {len(report['checks'])} checks • Read-only")

    def _populate(self, report: dict[str, Any]) -> None:
        inv = report.get("inventory", {})
        os_info, computer = inv.get("operating_system", {}), inv.get("computer", {})
        cpu, bios = inv.get("processor", {}), inv.get("bios", {})
        graphics = inv.get("graphics", [])
        ram = computer.get("TotalPhysicalMemory") or (inv.get("native_system") or {}).get("physical_memory_bytes")
        self.summary["os"].set(os_info.get("Caption") or os_info.get("system") or "Not reported")
        self.summary["computer"].set(" ".join(str(x) for x in
            [computer.get("Manufacturer"), computer.get("Model")] if x) or "Not reported")
        self.summary["cpu"].set(cpu.get("Name") or cpu.get("name") or "Not reported")
        self.summary["memory"].set(f"{ram / (1024 ** 3):.1f} GiB" if isinstance(ram, (int, float)) else "Not reported")
        self.summary["gpu"].set(", ".join(x.get("Name", "Unknown") for x in graphics) or "Not reported")
        self.summary["bios"].set(bios.get("SMBIOSBIOSVersion") or "Not reported")

        for tree in (self.hardware_tree, self.check_tree):
            for item in tree.get_children():
                tree.delete(item)
        native = inv.get("native_system") or {}
        groups = [("Operating system", inv.get("operating_system", {})),
                  ("Computer", inv.get("computer", {})), ("Processor", inv.get("processor", {})),
                  ("Motherboard", inv.get("baseboard", {})), ("BIOS", inv.get("bios", {}))]
        if native:
            groups.append(("Native system", {key: value for key, value in native.items() if key != "volumes"}))
            groups += [("Native storage volume", item) for item in native.get("volumes", [])]
        groups += [("Graphics", item) for item in inv.get("graphics", [])]
        groups += [("Memory module", item) for item in inv.get("memory_modules", [])]
        groups += [("Disk", item) for item in inv.get("disks", [])]
        groups += [("Network adapter", item) for item in inv.get("network_adapters", [])]
        groups += [("Storage volume", item) for item in inv.get("volumes", [])]
        groups += [("Device issue", item) for item in inv.get("device_issues", [])]
        for category, values in groups:
            for key, value in values.items():
                self.hardware_tree.insert("", "end", values=(category, key, str(value)))
        for check in report["checks"]:
            self.check_tree.insert("", "end", values=(check["status"], check["name"], check["detail"]))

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

    def _export(self, kind: str) -> None:
        if not self.report:
            messagebox.showinfo("No report yet", "Run a scan before exporting a report.")
            return
        extension = ".json" if kind == "json" else ".html"
        path = filedialog.asksaveasfilename(defaultextension=extension,
            filetypes=[("JSON report", "*.json")] if kind == "json" else [("HTML report", "*.html")],
            initialfile=f"spoofer-diagnostics-{datetime.now():%Y%m%d-%H%M%S}{extension}")
        if not path:
            return
        content = render_json(self.report) if kind == "json" else render_html(self.report)
        try:
            Path(path).write_text(content + "\n", encoding="utf-8")
            messagebox.showinfo("Export complete", f"Report saved to:\n{path}")
        except OSError as exc:
            messagebox.showerror("Export failed", str(exc))


def run_app() -> None:
    root = tk.Tk()
    SpooferDiagnosticsApp(root)
    root.mainloop()
