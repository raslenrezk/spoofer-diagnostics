# Spoofer Diagnostics

A Windows-first, read-only hardware and system inventory tool. The project is being developed as a diagnostic utility: it collects non-unique hardware model information, checks system consistency, and exports reports for troubleshooting.

## Current status

**Early development — v0.1.0 foundation.** The initial CLI collects basic operating-system and hardware model information through read-only Windows CIM queries, with a portable fallback for non-Windows systems.

## Safety and scope

- Read-only system inspection; no device configuration changes.
- Does not write firmware, registry, drivers, disk metadata, network settings, or hardware identifiers.
- Does not generate, alter, mask, or rotate hardware identifiers.
- Does not attempt to bypass bans, anti-cheat, account restrictions, or platform enforcement.
- Reports intentionally omit hardware serial numbers, MAC addresses, and other unique device identifiers.

## Requirements

- Python 3.11 or newer
- Windows 10/11 recommended
- No third-party runtime dependencies

## Run from source

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
hwdiag scan
```

Export a JSON report:

```powershell
hwdiag scan --format json --output report.json
```

On non-Windows systems, the portable fallback reports the OS and Python-visible platform information.

## Development

Run tests:

```powershell
python -m unittest discover -s tests -v
```

## Roadmap

1. Read-only inventory and structured data model
2. Validation and consistency checks with evidence and confidence
3. JSON, text, and HTML report exporters
4. Desktop UI
5. Automated tests using simulated hardware profiles
6. Windows packaging and signed release workflow

All future collection modules must remain read-only and must not expose unique hardware identifiers by default.
