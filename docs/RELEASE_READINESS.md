# v0.3.0 Release Readiness

The native-integrated build is a candidate release, not yet a stable production release.

Automated CI is expected to verify the Python unit tests, MSVC C++20 build, CTest smoke test, actual Python-to-DLL call, PyInstaller bundling, and packaged GUI startup.

A successful hosted CI run still cannot verify the user's physical Windows machine. Before calling this stable, run the release checklist on real Windows 10 and Windows 11 systems using a standard non-administrator account, compare reported values with Windows tools, and verify history comparison plus JSON/HTML exports.

The release remains read-only. It intentionally does not collect or modify persistent hardware identifiers and does not implement anti-cheat, account-ban, or device-ban evasion.
