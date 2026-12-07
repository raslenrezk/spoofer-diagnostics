# Release readiness — v0.7.0

## Release status

**Candidate release; not yet approved as production-ready.**

The v0.7.0 candidate replaces the legacy Tkinter desktop interface with Qt Quick/QML and packages a standalone Windows executable plus a per-user installer. Automated CI validates the Python test suite, live Windows inventory collection, native C++20 build and smoke test, Python-to-DLL integration, QML loading, packaged GUI startup, and installer/uninstaller flow.

A green hosted CI run is necessary but not sufficient. It does not validate rendering quality on physical GPUs, hardware-provider behavior across OEM systems, or the full customer experience on real Windows installations.

## Required release gates

- [ ] Merge only after the current PR head has a successful Windows CI run.
- [ ] Install and launch the portable executable on a physical Windows 10 x64 machine.
- [ ] Install and launch the per-user installer on a physical Windows 10 x64 machine.
- [ ] Repeat both installation paths on a physical Windows 11 x64 machine.
- [ ] Verify overview values against Windows Settings, Task Manager, Device Manager, and PowerShell/CIM.
- [ ] Verify all hardware categories, search, copy, diagnostic status counts, and partial-collection messaging.
- [ ] Verify scan history retention, corruption recovery, refresh, and comparison behavior.
- [ ] Export JSON, HTML, and TXT reports; reopen each and verify content and HTML escaping.
- [ ] Verify uninstall removes installed application files and leaves user scan history/logs behavior documented.
- [ ] Review logs and reports for accidental collection of persistent unique identifiers.
- [ ] Build from a clean checkout using the documented PowerShell build script.
- [ ] Decide whether to obtain a trusted code-signing certificate before public distribution.

## Known limitations

- Hardware checks are informational evidence-based heuristics, not a replacement for OEM diagnostics or a full SMART test.
- Windows CIM and storage/security providers can be unavailable or access-restricted; the app must disclose partial collection rather than infer a device fault.
- The native C++ probe is read-only and supplements inventory with architecture, processor count, memory and fixed-volume capacity.
- Persistent unique hardware identifiers are intentionally excluded. This application does not alter hardware identifiers or bypass platform enforcement.
- The installer and executable are unsigned unless a maintainer signs the release with a trusted certificate.
- Physical Windows 10/11 testing remains a maintainer/customer-machine release gate and cannot be completed by hosted CI alone.

## Release decision

Do not label this candidate a stable production release until every applicable physical-machine gate above has been completed and recorded. If a gate cannot be completed, disclose it explicitly in the release notes rather than implying validation.
