#Requires -Version 5.0
# Build Folio for Windows: icon -> frontend -> PyInstaller (onedir .exe).
$ErrorActionPreference = "Stop"

Set-Location -Path $PSScriptRoot

Write-Host "==> Building icon..."
.venv\Scripts\python assets\make_ico.py

Write-Host "==> Building frontend..."
Push-Location webui
npm run build
Pop-Location

Write-Host "==> Building app bundle..."
.venv\Scripts\pyinstaller image2pdf.spec --noconfirm

Write-Host ""
Write-Host "Done: dist\Folio\Folio.exe"
