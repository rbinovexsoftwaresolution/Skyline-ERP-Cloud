param(
  [Parameter(Mandatory=$true)][string]$UpdateZip,
  [string]$InstallDir = "C:\SkylineERP\QMS_Project"
)
$ErrorActionPreference = "Stop"
$InstallDir = [IO.Path]::GetFullPath($InstallDir)
$UpdateZip = [IO.Path]::GetFullPath($UpdateZip)
if (!(Test-Path $UpdateZip)) { throw "Update ZIP not found: $UpdateZip" }
if (!(Test-Path (Join-Path $InstallDir "server.py"))) { throw "InstallDir is not a Skyline QMS_Project folder." }
Write-Host "STOP the Skyline ERP server on this PC and all EXE instances before continuing."
$answer = Read-Host "Type STOPPED when all server instances are stopped"
if ($answer -ne "STOPPED") { throw "Upgrade cancelled." }
$savedConfig = Join-Path $InstallDir "web\config.json"
$configText = if (Test-Path $savedConfig) { Get-Content -LiteralPath $savedConfig -Raw } else { $null }
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = Join-Path (Split-Path $InstallDir -Parent) ("Skyline_PreUpgrade_" + $stamp)
New-Item -ItemType Directory -Path $backupDir | Out-Null
Copy-Item (Join-Path $InstallDir "data") $backupDir -Recurse -ErrorAction SilentlyContinue
Copy-Item (Join-Path $InstallDir "backups") $backupDir -Recurse -ErrorAction SilentlyContinue
Copy-Item (Join-Path $InstallDir "web\config.json") $backupDir -ErrorAction SilentlyContinue
$stage = Join-Path $env:TEMP ("SkylineUpdate_" + $stamp)
New-Item -ItemType Directory -Path $stage | Out-Null
Expand-Archive -LiteralPath $UpdateZip -DestinationPath $stage -Force
$project = Get-ChildItem $stage -Directory | Select-Object -First 1
$source = Join-Path $project.FullName "QMS_Project"
if (!(Test-Path (Join-Path $source "server.py"))) { throw "ZIP does not contain QMS_Project/server.py." }
# Replace app code only. Never overwrite live database, backups, or company-specific config.
foreach ($name in @("server.py","server_production.py","erp_core.py","vendor","web")) {
  $src = Join-Path $source $name
  $dst = Join-Path $InstallDir $name
  if (Test-Path $src) {
    if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
    Copy-Item $src $dst -Recurse -Force
  }
}
if ($null -ne $configText) { Set-Content -LiteralPath (Join-Path $InstallDir "web\config.json") -Value $configText -Encoding UTF8 }
Write-Host "Upgrade files installed."
Write-Host "Pre-upgrade safety copy: $backupDir"
Write-Host "Start Skyline and verify login, records, uploads, and TV displays."
Write-Host "If anything fails, stop Skyline and restore the saved data and app files manually."
Remove-Item $stage -Recurse -Force
