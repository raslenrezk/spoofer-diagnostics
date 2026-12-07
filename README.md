# Spoofer Diagnostics

A Windows-first native desktop application for hardware inventory, system checks, and privacy-conscious troubleshooting. It includes a Qt Quick GUI, read-only Windows CIM collection, local scan history, and JSON/HTML/text report export.

## Current status

**v0.7.0 — Qt Quick desktop redesign.** The GUI, hardware inventory views, diagnostic checks, local history, and report exporters are implemented. Windows CI builds and smoke-tests a standalone, single-file Windows executable and a per-user Windows installer. Physical Windows 10/11 hardware validation is still required before calling the app production-ready.

## Features

- Modern Qt Quick desktop GUI with a custom dark design system, responsive navigation, hardware inventory, diagnostics, report exports and scan history. The interface is GPU-accelerated and is not a browser app.
- Background scan with progress feedback so the interface remains responsive; failed scans preserve the last successful report.
- Independent Windows inventory sections: one inaccessible CIM/provider query is recorded without discarding unrelated hardware results. Partial collection is disclosed in diagnostics and exports.
- Expanded Windows CIM inventory: OS and platform details; CPU cache, clock, topology and virtualization capabilities; motherboard and BIOS; GPU driver and display modes; per-module RAM configuration; disk models, geometry and partitions; logical volumes; physical network adapters; audio devices; USB controllers; displays; expansion slots; batteries; and Device Manager-reported problem devices.
- Optional C++20/Win32 engine integrated through a narrow C ABI and Python `ctypes` bridge; reports processor architecture/count, page size, physical/available memory, and fixed-volume capacity.
- Native DLL discovery works in source and PyInstaller one-file builds; validated native facts supplement rather than replace CIM inventory.
- Native response validation rejects unexpected fields and inconsistent memory/volume values; native failures are isolated from the main scan.
- Evidence-based checks for device-manager errors, reported disk status, low storage, battery charge, graphics status, and system uptime. Missing/unknown health values remain INFO rather than being presented as healthy or faulty.
- Local scan history (last 30 scans) under the current Windows user's LocalAppData folder, with privacy-safe hardware snapshots and a two-scan comparison view that accounts for incomplete collection.
- Rotating application logs for troubleshooting unexpected scan, export, and interface errors (`%LOCALAPPDATA%\SpooferDiagnostics\logs\app.log`).
- Export self-contained JSON, HTML, and plain-text reports.
- Search/filter hardware inventory instantly and copy selected rows to the clipboard.
- Inspect processor packages, physical-disk provider health, TPM readiness/version and Secure Boot state where Windows exposes them.
- Review a diagnostics summary with passed, warning, informational and total check counts.
- Refresh local scan history without restarting the application.
- Portable fallback for non-Windows systems.
- The packaged Windows executable bundles Python, PySide6/Qt Quick, the application package, QML interface and native DLL; Python does not need to be installed on customer machines.
- Per-user Windows installer (no administrator rights required) alongside the portable executable.

## Privacy and safety scope

This build performs read-only inspection. It does not write firmware, registry, drivers, disk metadata, network settings, or hardware identifiers. It does not generate, alter, mask, or rotate hardware identifiers, or attempt to bypass bans, anti-cheat, account restrictions, or platform enforcement.

The collector intentionally excludes serial numbers, SMBIOS UUIDs, MAC addresses, IP addresses, PnP instance IDs, and other unique identifiers. Review exported reports before sharing them.

## Run the Windows desktop app

1. Open the repository's **Actions** tab.
2. Open the latest successful **Windows CI** run.
3. Download the `SpooferDiagnostics-QtQuick-Windows-x64` artifact.
4. Extract the ZIP.
5. Run `SpooferDiagnostics-Setup-0.7.0.exe` to install the app for the current Windows user, or double-click `SpooferDiagnostics.exe` for portable use.

The app opens as a normal Windows desktop window. It does not open a browser and does not require Python to be installed on the test PC. The first launch can take a little longer because the one-file executable extracts its bundled runtime. Windows SmartScreen may show an unknown-publisher warning because this project is not code-signed; only run a build you downloaded from this repository and trust.

The scan starts automatically when the window opens. You can also click **Run scan** at any time.

## Run from source

Install Python 3.11 or newer from python.org. The desktop interface uses PySide6, which is installed with the project dependencies. Then, from the repository directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m hwdiag
```

## Generate a command-line report

The `hwdiag` command uses the same scan service and diagnostic checks as the desktop application:

```powershell
hwdiag scan --format text
hwdiag scan --format json --output .\reports\system.json
hwdiag scan --format html --output .\reports\system.html
```

The CLI supports text, JSON, and self-contained HTML reports. It does not start the desktop interface.

## Build a Windows executable yourself

On Windows with Python 3.11, the Python launcher, CMake 3.24+, and Visual Studio C++ Build Tools installed:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\build.ps1
```

The standalone executable is written to `dist\SpooferDiagnostics.exe`.

## Tests

```powershell
python -m unittest discover -s tests -v
```

GitHub Actions runs the Python unit suite, a live Windows inventory smoke test, configures/builds/tests the C++20 engine with MSVC and CTest, exercises the real Python-to-DLL bridge, loads the Qt Quick/QML interface headlessly, builds and launches the packaged GUI, builds the Inno Setup installer, silently installs and uninstalls it, and uploads both outputs as a 30-day workflow artifact. The artifact contains the fresh root-level portable executable and per-user installer; neither is digitally signed.

## Known limitations / next development steps

- Hardware checks are informational heuristics, not a replacement for OEM diagnostics or Windows Device Manager.
- Individual Windows providers can be unavailable or access-restricted; the current release preserves successful sections and reports unavailable sections explicitly.
- The portable non-Windows fallback intentionally provides less detail.
- GPU memory values reported by CIM can be driver-dependent.
- The per-user installer is unsigned; a trusted code-signing certificate is still required for publisher verification and a clean SmartScreen experience.
- Validate CIM collection, all hardware categories, exports, and scan history on physical Windows 10 and Windows 11 systems. CI verifies tests, Qt Quick/QML loading, and packaged GUI startup, but does not replace physical-device testing.
- Add additional diagnostic coverage only when it can be collected safely and reliably.

## Development

The Python package is under `src/hwdiag`. The desktop entry point is `gui.py`; Qt/QML integration is in `qt_app.py` and `qml/Main.qml`; scan orchestration is `service.py`; Windows and portable collection is `collectors.py`; diagnostic rules are `diagnostics.py`; reports are `reporting.py`; local history is `history.py`; the optional native Windows probe is under `native/`.
