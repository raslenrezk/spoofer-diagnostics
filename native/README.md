# Native Windows probe

This C++20 / Win32 component is the native foundation for hardware facts that benefit from a native implementation. It is a read-only DLL with a small C ABI so the desktop application can call it through ctypes without launching a shell.

## Contract

- `hwdiag_collect_json()` returns a heap-allocated UTF-8 JSON document.
- The caller must release it with `hwdiag_free_string()`.
- Schema v1 reports processor architecture/count, page size, physical-memory totals, and fixed-volume capacity/free-space values.
- It deliberately does not collect serial numbers, SMBIOS UUIDs, MAC addresses, PnP instance IDs, or other persistent unique identifiers.
- Failures are represented as unavailable fields where possible; C++ exceptions never cross the exported ABI.

## Build and smoke test

Run from a Visual Studio Developer PowerShell:

```powershell
cmake -S . -B build -A x64
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

The DLL is an engine component, not a separate user-facing application. Python integration and packaging follow after the native contract passes Windows CI.
