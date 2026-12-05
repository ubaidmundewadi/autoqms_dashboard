# Windows PowerShell launcher for the standalone AUTOQMS Dashboard (Frappe v16.63.1)
# Frappe v16 requires a Linux environment, so this script runs setup_windows_wsl.sh inside WSL2 Ubuntu.

$ErrorActionPreference = "Stop"

Write-Host "=== AUTOQMS Frappe v16 Windows Setup (via WSL2) ===" -ForegroundColor Cyan

if (-not (Get-Command wsl.exe -ErrorAction SilentlyContinue)) {
    Write-Error "WSL2 is not installed. Run 'wsl --install -d Ubuntu-24.04' in an Administrator PowerShell, reboot, and re-run this script."
}

$distros = (& wsl.exe -l -q) 2>$null | Where-Object { $_ -and $_.Trim() -ne "" }
if (-not $distros) {
    Write-Host "No WSL2 Linux distro found. Installing Ubuntu 24.04..." -ForegroundColor Yellow
    & wsl.exe --install -d Ubuntu-24.04
    Write-Host "Please reboot Windows if prompted, complete Ubuntu user setup, and re-run .\scripts\setup_windows.ps1." -ForegroundColor Yellow
    exit 0
}

$RepoWinPath = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$RepoWslPath = (& wsl.exe wslpath -a ($RepoWinPath -replace "\\", "/")).Trim()

if (-not $RepoWslPath) {
    Write-Error "Could not convert repository path '$RepoWinPath' to a WSL path."
}

Write-Host "Running setup_windows_wsl.sh inside WSL2 for repo: $RepoWslPath" -ForegroundColor Green

# Normalize potential CRLF line endings before executing inside bash
$Cmd = "sed -i 's/\r$//' '$RepoWslPath/scripts/setup_windows_wsl.sh' && chmod +x '$RepoWslPath/scripts/setup_windows_wsl.sh' && '$RepoWslPath/scripts/setup_windows_wsl.sh'"
& wsl.exe bash -lc $Cmd

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host ""
Write-Host "To start Frappe inside WSL2 anytime, run:" -ForegroundColor Cyan
Write-Host "  wsl bash -lc 'cd ~/frappe-bench-autoqms && bench start'"
Write-Host "Then open http://localhost:8000/desk/autoqms-executive-dashboard in your Windows browser."
