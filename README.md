# Spoofer Diagnostics

A Windows-first desktop application for hardware inventory, system checks, and privacy-conscious troubleshooting. It includes a real Tkinter GUI, read-only Windows CIM collection, local scan history, and JSON/HTML report export.

## Current status

**v0.2.0 — desktop application foundation.** The graphical application, hardware inventory views, diagnostic checks, local history, and report exporters are implemented. Windows build and test automation is configured in GitHub Actions. The project still needs a successful Windows CI run and hands-on testing on a Windows 10/11 machine before it should be called production-ready.

## Features

- Desktop GUI with Overview, Hardware, Diagnostics, Reports, and About tabs.
- Background scan with progress feedback so the interface remains responsive; failed scans preserve the last successful report.
- Windows CIM inventory: OS, computer model, CPU, motherboard, BIOS, graphics adapters, memory modules, disks, and physical network adapter models/capabilities.
- Evidence-based checks for device-manager errors, reported disk status, low storage, battery charge, graphics status, and system uptime. Unknown health values remain INFO rather than being presented as healthy.
- Local scan history (last 30 scans) under the current Windows user's LocalAppData folder.
- Export self-contained JSON and HTML reports.
- Portable fallback for non-Windows systems.
- No third-party runtime dependencies; Tkinter ships with standard Windows Python installations.

## Privacy and safety scope

This build performs read-only inspection. It does not write firmware, registry, drivers, disk metadata, network settings, or hardware identifiers. It does not generate, alter, mask, or rotate hardware identifiers, or attempt to bypass bans, anti-cheat, account restrictions, or platform enforcement.

The collector intentionally excludes serial numbers, SMBIOS UUIDs, MAC addresses, IP addresses, PnP instance IDs, and other unique identifiers. Review exported reports before sharing them.

## Run on Windows

Install Python 3.11 or newer from python.org and ensure the Tcl/Tk component is included. Then, from the repository directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
spoofer-diagnostics
```

Or launch the GUI without installing the console entry point:

```powershell
python -m hwdiag
```

The scan starts automatically when the window opens. You can also click **Run full scan** at any time.

## Build a Windows executable

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\build.ps1
```

The portable folder build is written to `dist\SpooferDiagnostics\`. Distribute the entire folder, not only the executable, unless you later switch to a one-file build and test it thoroughly.

## Tests

```powershell
python -m unittest discover -s tests -v
```

GitHub Actions runs unit tests, verifies Tkinter, builds the GUI, checks that the executable exists, and uploads the portable folder on Windows. The build is published as a workflow artifact; it is not an installer or a signed release.

## Known limitations / next development steps

- Hardware checks are informational heuristics, not a replacement for OEM diagnostics or Windows Device Manager.
- The portable non-Windows fallback intentionally provides less detail.
- GPU memory values reported by CIM can be driver-dependent.
- The current GUI is a functional first desktop release, not yet a polished signed installer.
- Validate CIM collection, all hardware categories, exports, and scan history on physical Windows 10 and Windows 11 systems. CI verifies tests, Tkinter availability, and executable creation, but does not replace physical-device testing.
- Add additional diagnostic coverage only when it can be collected safely and reliably.

## Development

The Python package is under `src/hwdiag`. The GUI is `gui.py`; collection is `collectors.py`; diagnostic rules are `diagnostics.py`; reports are `reporting.py`; local history is `history.py`.
