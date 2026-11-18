@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0SkylineERP.exe" (
  echo ERROR: SkylineERP.exe not found.
  echo Keep this launcher in the same folder as SkylineERP.exe.
  pause
  exit /b 1
)
"%~dp0SkylineERP.exe" --lan --nobrowser
if errorlevel 1 (
  echo.
  echo Skyline ERP exited with an error. Check the message above.
)
pause
