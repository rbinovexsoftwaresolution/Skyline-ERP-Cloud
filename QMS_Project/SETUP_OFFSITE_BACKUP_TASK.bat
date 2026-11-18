@echo off
setlocal
cd /d "%~dp0"
echo Enter a synced cloud folder or external NAS / USB backup path.
echo Example: C:\Users\YourName\Google Drive\Skyline ERP Backups
set /p DEST=Backup destination: 
if "%DEST%"=="" (
  echo No destination entered. Nothing changed.
  pause
  exit /b 1
)
echo %DEST%>"OFFSITE_BACKUP_DEST.txt"
if not exist "%DEST%" mkdir "%DEST%"
schtasks /Create /SC DAILY /ST 01:00 /TN "Skyline ERP Offsite Backup" /TR "\"%~dp0RUN_OFFSITE_BACKUP.bat\"" /F
if errorlevel 1 (
  echo Could not create scheduled task. Run this file as the same Windows user with Task Scheduler permission.
  pause
  exit /b 1
)
echo Scheduled daily off-site backup at 1:00 AM.
echo Keep the Google Drive / OneDrive sync client signed in and running.
pause
