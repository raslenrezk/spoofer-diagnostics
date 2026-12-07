# Changelog

## 0.7.0 — Qt Quick desktop redesign

- Replace the legacy Tkinter interface with a custom Qt Quick/QML desktop experience.
- Add a responsive workspace with overview, hardware inventory, diagnostics, report/history, and about screens.
- Keep Windows collection and report generation in the existing Python service; run scans on a worker thread to keep the UI responsive.
- Add search/filter for inventory properties, diagnostic summaries, history comparison, and native report export dialogs.
- Bundle QML assets and PySide6 runtime for standalone Windows distribution.
- Correct RAM summary fallbacks across native Win32, CIM computer totals, and per-module capacity data.
- Expose disk partitions and native system facts in the hardware inventory; show before/after values in history comparisons.
- Improve muted-label contrast throughout the dark interface and correct setup/download documentation.

## 0.6.1 — Consistent command-line reporting

- Route CLI scans through the shared application scan service so command-line reports include the same diagnostic checks as the desktop app.
- Add self-contained HTML output to the CLI alongside text and JSON.
- Convert scan failures into a clear non-zero CLI result instead of an unhandled traceback.
- Add CLI regression tests for all report formats and output-file failures.

## 0.6.0 — Collection resilience

- Isolated each Windows CIM inventory section so an inaccessible or unsupported provider no longer discards unrelated hardware results.
- Added explicit per-section collection error reporting; unavailable data remains distinct from a detected hardware fault.
- Surfaced partial-collection details in diagnostics and JSON/HTML/text reports; incremented the report schema to 1.2.
- Kept the portable collector schema consistent and added regression coverage for partial results and HTML escaping.
- Moved scan orchestration into an interface-independent service and routed worker results through a main-thread queue, keeping all Tk operations on the UI thread.
- Added a live Windows inventory smoke test to CI and reduced workflow permissions to read-only; build artifacts are published without committing generated binaries.

## 0.5.0 — Desktop workflow improvements

- Added processor-package enumeration, Windows physical-disk health signals, TPM readiness/version and Secure Boot state where supported.
- Added diagnostics summary counters and corresponding inventory, history and report fields.
- Optional platform-security and storage-provider queries degrade to unavailable rather than aborting the full inventory.

- Added instant local search across the hardware inventory and copy-selected rows for troubleshooting notes.
- Added plain-text report export alongside JSON and HTML, plus a one-click history refresh.
- Kept the existing lightweight Tkinter runtime and read-only collection boundary to avoid adding fragile runtime dependencies.


## 0.4.0 — Expanded inventory and desktop redesign

- Reworked the desktop UI with a modern dark layout, navigation, overview cards, and clearer diagnostic status presentation.
- Expanded Windows CIM inventory with CPU cache and virtualization capabilities, memory-module layout, GPU driver/display modes, disk geometry and partitions, richer OS/BIOS facts, physical network adapters, audio devices, USB controllers, displays, system expansion slots, and battery information.
- Added expanded categories to the hardware view and HTML/text exports; portable inventory schema remains consistent.
- Continued to omit serial numbers, UUIDs, MAC/IP addresses, PnP instance IDs, and other persistent identifiers.
- Added regression tests for expanded collector schema and identifier exclusions.


## 0.3.1 — Evidence correctness patch

- Missing CPU and unknown GPU data are reported as INFO instead of incorrectly appearing healthy or faulty.
- Native physical-memory facts are used when CIM does not return installed memory.
- Invalid battery percentages are treated as unavailable evidence rather than valid readings.


## 0.3.0 — Native-integrated desktop build

- Added a C++20 / Win32 diagnostics DLL with a stable C ABI.
- Integrated the native DLL into the Windows inventory scan through a validated Python bridge.
- Added native processor architecture/count, page size, physical-memory, and fixed-volume capacity facts.
- Bundled the native DLL into the PyInstaller one-file Windows executable.
- Added strict native JSON schema validation and graceful fallback when the native component is unavailable.
- Added privacy-safe hardware snapshots to local scan history and a two-scan comparison window.
- Expanded Python tests and Windows CI to compile/test the native engine and exercise the real Python-to-DLL path.
- Continued to exclude serial numbers, SMBIOS UUIDs, MAC/IP addresses, PnP instance IDs, and identifier modification.
- Physical testing on retail Windows 10/11 hardware remains a release gate.
