# Changelog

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
