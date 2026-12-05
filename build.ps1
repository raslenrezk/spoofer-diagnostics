# Build a portable Windows GUI executable. Run from the repository root.
$ErrorActionPreference = "Stop"
py -3.11 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e ".[build]"
& .\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --name "SpooferDiagnostics" --collect-all hwdiag src\hwdiag\__main__.py
Write-Host "Build complete: dist\SpooferDiagnostics\SpooferDiagnostics.exe"
