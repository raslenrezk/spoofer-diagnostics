# Build and verify the standalone Windows desktop executable. Run from the repository root.
$ErrorActionPreference = "Stop"
$Python = (Get-Command py -ErrorAction Stop).Source

if (Test-Path ".venv") {
    Write-Host "Reusing existing .venv"
} else {
    & $Python -3.11 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Python virtual environment creation failed ($LASTEXITCODE)" }
}

$VenvPython = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) { throw "Virtual environment Python was not created." }

& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed ($LASTEXITCODE)" }
& $VenvPython -m pip install -e ".[build]"
if ($LASTEXITCODE -ne 0) { throw "Project/build dependency installation failed ($LASTEXITCODE)" }

& $VenvPython -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "Unit tests failed ($LASTEXITCODE)" }

if (Test-Path "build") { Remove-Item "build" -Recurse -Force }
if (Test-Path "dist") { Remove-Item "dist" -Recurse -Force }

& $VenvPython -m PyInstaller --noconfirm --clean --onefile --windowed --name "SpooferDiagnostics" --collect-all hwdiag src\hwdiag\__main__.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed ($LASTEXITCODE)" }

$Executable = Join-Path (Get-Location) "dist\SpooferDiagnostics.exe"
if (-not (Test-Path $Executable)) { throw "Expected executable was not produced: $Executable" }
$Size = (Get-Item $Executable).Length
if ($Size -lt 1000000) { throw "Executable is unexpectedly small ($Size bytes)" }

Write-Host "Build and tests passed."
Write-Host "Standalone desktop app: $Executable"
Write-Host "Copy SpooferDiagnostics.exe to the Windows PC and double-click it."
