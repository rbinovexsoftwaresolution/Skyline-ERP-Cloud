@echo off
setlocal
cd /d "%~dp0"
title Skyline ERP - Professional Installer Builder

echo ============================================================
echo   SKYLINE ERP v1.3.0 - PROFESSIONAL SETUP BUILDER
echo ============================================================
echo.
if not exist "QMS_Project\dist\SkylineERP\SkylineERP.exe" (
  echo ERROR: Built application not found.
  echo First run QMS_Project\BUILD_WINDOWS_APP.bat on Windows.
  pause
  exit /b 1
)
set "ISCC="
where ISCC.exe >nul 2>nul
if not errorlevel 1 set "ISCC=ISCC.exe"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC (
  echo ERROR: Inno Setup 6 compiler (ISCC.exe) not found.
  echo Install Inno Setup 6, then run this file again.
  echo Official site: https://jrsoftware.org/isinfo.php
  pause
  exit /b 1
)
if not exist "installer\Output" mkdir "installer\Output"
"%ISCC%" "installer\SkylineERP.iss"
if errorlevel 1 (
  echo.
  echo SETUP BUILD FAILED. Review the compiler output above.
  pause
  exit /b 1
)
echo.
echo SUCCESS: installer\Output\SkylineERP_Setup_v1.3.0.exe
echo Test install, upgrade, uninstall and database preservation before rollout.
pause
