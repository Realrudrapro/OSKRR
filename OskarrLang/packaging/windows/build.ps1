# Build dist\oskarr.exe and, if Inno Setup 6 is installed, the installer.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\..")
py -m venv .venv-build
& .\.venv-build\Scripts\python.exe -m pip install --upgrade pip pyinstaller
& .\.venv-build\Scripts\pyinstaller.exe --clean --noconfirm --onefile --console --name oskarr oskarr_launcher.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
& .\dist\oskarr.exe --version
$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (Test-Path $iscc) {
    & $iscc packaging\windows\oskarr.iss
} else {
    Write-Host "Inno Setup 6 not found; skipped the installer. dist\oskarr.exe is ready."
}
