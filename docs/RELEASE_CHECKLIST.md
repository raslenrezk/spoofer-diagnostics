# v0.3.0 Release Validation Checklist

## Automated Windows CI gates

- [ ] Python unit tests pass.
- [ ] MSVC compiles the C++20 native library with warnings treated as errors.
- [ ] CTest native smoke test passes.
- [ ] Python loads the actual built DLL and validates its JSON response.
- [ ] PyInstaller produces the single-file desktop executable with the native DLL bundled.
- [ ] Packaged GUI remains running during the startup smoke test.
- [ ] CI uploads the executable artifact.

## Physical Windows validation — required before a public stable release

- [ ] Windows 10 x64, standard non-administrator account.
- [ ] Windows 11 x64, standard non-administrator account.
- [ ] Confirm OS, CPU, motherboard, BIOS, GPU, memory, storage and network model data against Windows tools.
- [ ] Confirm native memory and fixed-volume capacity values against Task Manager and Explorer.
- [ ] Confirm unavailable/permission-denied values are reported as unavailable, not as healthy.
- [ ] Run repeated scans and compare two snapshots; verify unchanged hardware produces no false changes.
- [ ] Change a non-unique test fixture or attach a test device and verify the comparison identifies the affected category.
- [ ] Export JSON and HTML; verify output opens and contains the same evidence as the UI.
- [ ] Verify history retention, corrupted-history recovery, and application restart.
- [ ] Verify the scan completes without administrator elevation and without modifying system state.

## Release security and distribution

- [ ] Review the final executable and dependencies.
- [ ] Add Authenticode signing and timestamping before broad distribution.
- [ ] Build a proper installer with clear uninstall behavior.
- [ ] Define update integrity and rollback behavior before adding automatic updates.
- [ ] Review privacy disclosures and exported reports before sharing.

The CI artifact is a test build, not a signed production release. Passing CI does not replace the physical-device checks above.
