@echo off
setlocal
cd /d "%~dp0"
if not exist "OFFSITE_BACKUP_DEST.txt" (
  echo Configure OFFSITE_BACKUP_DEST.txt first.
  exit /b 2
)
set /p DEST=<"OFFSITE_BACKUP_DEST.txt"
if "%DEST%"=="" (
  echo OFFSITE_BACKUP_DEST.txt is empty. Backup destination not configured.
  exit /b 2
)
if not exist "%DEST%" mkdir "%DEST%"
python backup_daily.py "%DEST%"
if errorlevel 1 exit /b %errorlevel%
echo Off-site backup copy completed.
