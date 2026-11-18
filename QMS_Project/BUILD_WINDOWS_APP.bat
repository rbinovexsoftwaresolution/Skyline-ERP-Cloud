@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Skyline ERP - Windows EXE Builder

echo ============================================================
echo   SKYLINE ERP v1.3.0 - WINDOWS EXE BUILD
echo ============================================================
echo.
where python >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python was not found in PATH.
  echo Install 64-bit Python 3.11 or 3.12 and select "Add Python to PATH".
  pause
  exit /b 1
)

python -c "import sys; print('Python:',sys.version); raise SystemExit(0 if sys.version_info[:2] in ((3,11),(3,12)) else 1)"
if errorlevel 1 (
  echo ERROR: Use 64-bit Python 3.11 or 3.12 for this supported build recipe.
  pause
  exit /b 1
)

if not exist "server_production.py" (
  echo ERROR: server_production.py missing.
  pause
  exit /b 1
)
if not exist "erp_core.py" (
  echo ERROR: erp_core.py missing.
  pause
  exit /b 1
)
if not exist "web\index.html" (
  echo ERROR: web\index.html missing.
  pause
  exit /b 1
)
if not exist "vendor\qrcode\__init__.py" (
  echo ERROR: bundled QR library missing from vendor.
  pause
  exit /b 1
)

echo.
echo [1/6] Checking source database...
if exist "data\qms.db" (
  python -c "import sqlite3,sys; c=sqlite3.connect(r'data\qms.db'); r=c.execute('PRAGMA integrity_check').fetchone()[0]; c.close(); print('SQLite:',r); sys.exit(0 if r=='ok' else 1)"
  if errorlevel 1 (
    echo ERROR: data\qms.db failed SQLite integrity_check. Stop and repair/restore from backup.
    pause
    exit /b 1
  )
) else (
  echo No source database found. A fresh database will be created on first run.
)

echo.
echo [2/6] Installing PyInstaller...
python -m pip install --upgrade pip
if errorlevel 1 goto :failed
python -m pip install --upgrade pyinstaller
if errorlevel 1 goto :failed

echo.
echo [3/6] Cleaning previous build output...
if exist "build" rmdir /s /q "build"
if exist "dist\SkylineERP" rmdir /s /q "dist\SkylineERP"
if not exist "dist" mkdir "dist"

echo.
echo [4/6] Building onedir EXE...
python -m PyInstaller --noconfirm --clean --onedir --console --name SkylineERP ^
  --paths "." --paths "vendor" --collect-all qrcode --hidden-import erp_core --hidden-import setup_live --hidden-import cloud --hidden-import fb_sync ^
  --distpath "dist" --workpath "build" "server_production.py"
if errorlevel 1 goto :failed
if not exist "dist\SkylineERP\SkylineERP.exe" (
  echo ERROR: PyInstaller did not create SkylineERP.exe.
  goto :failed
)

echo.
echo [5/6] Copying required runtime assets and persistent data...
if exist "dist\SkylineERP\web" rmdir /s /q "dist\SkylineERP\web"
xcopy "web" "dist\SkylineERP\web\" /E /I /H /Y >nul
if errorlevel 1 goto :failed

if exist "dist\SkylineERP\vendor" rmdir /s /q "dist\SkylineERP\vendor"
xcopy "vendor" "dist\SkylineERP\vendor\" /E /I /H /Y >nul
if errorlevel 1 goto :failed

if exist "data" (
  xcopy "data" "dist\SkylineERP\data\" /E /I /H /Y >nul
  if errorlevel 1 goto :failed
) else (
  mkdir "dist\SkylineERP\data"
)

if exist "backups" (
  xcopy "backups" "dist\SkylineERP\backups\" /E /I /H /Y >nul
  if errorlevel 1 goto :failed
) else (
  mkdir "dist\SkylineERP\backups"
)

copy /Y "RUN_SKYLINE_EXE_LAN.bat" "dist\SkylineERP\RUN_SKYLINE_EXE_LAN.bat" >nul
if errorlevel 1 goto :failed
copy /Y "RUN_SKYLINE_EXE_LOCAL.bat" "dist\SkylineERP\RUN_SKYLINE_EXE_LOCAL.bat" >nul
if errorlevel 1 goto :failed

echo.
echo [6/6] Writing build notes...
(
  echo Skyline ERP v1.3.0 - Windows EXE package
  echo.
  echo Run RUN_SKYLINE_EXE_LOCAL.bat for this PC only.
  echo Run RUN_SKYLINE_EXE_LAN.bat on the central server for trusted LAN clients.
  echo Keep this entire folder together. Do not copy only SkylineERP.exe.
  echo Database and uploaded files are stored in the data folder beside the EXE.
  echo Backups are stored in the backups folder beside the EXE.
  echo.
  echo NOTE: The first start shows the owner sign-up page (setup key in setup_key.txt beside the EXE).
  echo Change the owner password in the source app before building, or use the existing
  echo migrated database with its already-changed password.
  echo.
  echo This package must be built and tested on Windows. This script does not certify
  echo compatibility with every Windows PC or antivirus product.
) > "dist\SkylineERP\WINDOWS_EXE_README.txt"

echo.
echo BUILD COMPLETED.
echo Output folder: %CD%\dist\SkylineERP
echo.
echo IMPORTANT:
echo - Copy the ENTIRE SkylineERP folder to C:\SkylineERP.
echo - Keep data, backups, web and vendor beside SkylineERP.exe.
echo - Test with a COPY of your live database before company rollout.
echo - Create the owner account on first open; there is no default password.
echo.
pause
exit /b 0

:failed
echo.
echo BUILD FAILED. Read the error above; no successful EXE is confirmed.
pause
exit /b 1
