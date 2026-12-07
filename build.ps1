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

$CMake = Get-Command cmake -ErrorAction SilentlyContinue
if (-not $CMake) { throw "CMake 3.24+ is required to build the native C++20 engine." }
& $CMake.Source -S native -B build-native -A x64
if ($LASTEXITCODE -ne 0) { throw "Native CMake configure failed ($LASTEXITCODE)" }
& $CMake.Source --build build-native --config Release --parallel
if ($LASTEXITCODE -ne 0) { throw "Native C++ build failed ($LASTEXITCODE)" }
$CTest = Get-Command ctest -ErrorAction Stop
& $CTest.Source --test-dir build-native -C Release --output-on-failure
if ($LASTEXITCODE -ne 0) { throw "Native C++ smoke tests failed ($LASTEXITCODE)" }
$NativeDll = Join-Path (Get-Location) "build-native\Release\hwdiag_native.dll"
if (-not (Test-Path $NativeDll)) { throw "Native DLL was not produced: $NativeDll" }

& $VenvPython -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "Unit tests failed ($LASTEXITCODE)" }

if (Test-Path "build") { Remove-Item "build" -Recurse -Force }
if (Test-Path "dist") { Remove-Item "dist" -Recurse -Force }

& $VenvPython -m PyInstaller --noconfirm --clean --onefile --windowed --name "SpooferDiagnostics" --collect-all hwdiag --collect-all PySide6 --collect-all shiboken6 --hidden-import PySide6.QtQuickControls2 --add-data "src\hwdiag\qml;hwdiag\qml" --add-binary "$NativeDll;." src\hwdiag\__main__.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed ($LASTEXITCODE)" }

$Executable = Join-Path (Get-Location) "dist\SpooferDiagnostics.exe"
if (-not (Test-Path $Executable)) { throw "Expected executable was not produced: $Executable" }
$Size = (Get-Item $Executable).Length
if ($Size -lt 1000000) { throw "Executable is unexpectedly small ($Size bytes)" }

$RootExecutable = Join-Path (Get-Location) "SpooferDiagnostics.exe"
Copy-Item -LiteralPath $Executable -Destination $RootExecutable -Force
if (-not (Test-Path $RootExecutable)) { throw "Root desktop executable was not created: $RootExecutable" }

$InnoCompiler = Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"
if (Test-Path $InnoCompiler) {
    & $InnoCompiler "installer\SpooferDiagnostics.iss"
    if ($LASTEXITCODE -ne 0) { throw "Windows installer build failed ($LASTEXITCODE)" }
    Write-Host "Per-user installer: dist\SpooferDiagnostics-Setup-0.7.0.exe"
} else {
    Write-Warning "Inno Setup 6 was not found. The portable executable is ready; install Inno Setup 6 and compile installer\SpooferDiagnostics.iss to also create the installer."
}

Write-Host "Build and tests passed."
Write-Host "Standalone desktop app: $RootExecutable"
Write-Host "Build output: $Executable"
Write-Host "Copy SpooferDiagnostics.exe to the Windows PC and double-click it, or run the per-user setup installer."
