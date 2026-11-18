@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "URL=LOCAL"
if exist url.txt set /p URL=<url.txt
if "%URL%"=="" set "URL=LOCAL"
if /I not "%URL%"=="LOCAL" goto openapp
set "URL=http://127.0.0.1:8765"
set /a TRY=0
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 'http://127.0.0.1:8765/api/ping'; if($r.StatusCode -eq 200){exit 0} } catch {}; exit 1" >nul 2>&1
if not errorlevel 1 goto openapp
if exist "..\QMS_Project\dist\SkylineERP\SkylineERP.exe" goto launch_exe
where python >nul 2>nul
if errorlevel 1 goto no_python
start "Skyline ERP Local Server" /min "%~dp0..\QMS_Project\START_SERVER.bat"
goto waitlocal
:launch_exe
start "Skyline ERP Local Server" /min "%~dp0..\QMS_Project\dist\SkylineERP\SkylineERP.exe" --nobrowser
goto waitlocal
:waitlocal
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 'http://127.0.0.1:8765/api/ping'; if($r.StatusCode -eq 200){exit 0} } catch {}; exit 1" >nul 2>&1
if not errorlevel 1 goto openapp
set /a TRY+=1
if %TRY% GEQ 25 goto server_failed
timeout /t 1 /nobreak >nul
goto waitlocal
:no_python
echo Python 3 is required for LOCAL mode. Install Python or build the Windows app first.
pause
exit /b 1
:server_failed
echo Skyline local server did not start. Check Python and the QMS_Project folder.
pause
exit /b 1
:openapp
if /I not "%URL%"=="http://127.0.0.1:8765" echo Using shared server: %URL%
set "BROWSER="
for %%x in ("%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" "%ProgramFiles%\Google\Chrome\Application\chrome.exe" "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe") do if exist %%x set "BROWSER=%%~x"
if defined BROWSER (
  start "" "%BROWSER%" --app=%URL% --start-maximized --force-device-scale-factor=1 --high-dpi-support=1 --user-data-dir="%LOCALAPPDATA%\SkylineERPProfile"
) else (
  start "" "%URL%"
)
endlocal
