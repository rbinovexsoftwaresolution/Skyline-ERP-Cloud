@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "URL=LOCAL"
if exist url.txt set /p URL=<url.txt
if "%URL%"=="" set "URL=LOCAL"
if /I not "%URL%"=="LOCAL" goto open_tv
set "URL=http://127.0.0.1:8765"
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 'http://127.0.0.1:8765/api/ping'; if($r.StatusCode -eq 200){exit 0} } catch {}; exit 1" >nul 2>&1
if not errorlevel 1 goto open_tv
if exist "..\QMS_Project\dist\SkylineERP\SkylineERP.exe" (
  start "Skyline ERP Local Server" /min "..\QMS_Project\dist\SkylineERP\SkylineERP.exe" --nobrowser
) else (
  where python >nul 2>nul || (echo Python 3 is required for LOCAL mode.& pause & exit /b 1)
  start "Skyline ERP Local Server" /min "%~dp0..\QMS_Project\START_SERVER.bat"
)
set /a TRY=0
:wait_server
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 'http://127.0.0.1:8765/api/ping'; if($r.StatusCode -eq 200){exit 0} } catch {}; exit 1" >nul 2>&1
if not errorlevel 1 goto open_tv
set /a TRY+=1
if %TRY% GEQ 25 (echo Skyline server did not start.& pause & exit /b 1)
timeout /t 1 /nobreak >nul
goto wait_server
:open_tv
set "BROWSER="
for %%x in ("%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" "%ProgramFiles%\Google\Chrome\Application\chrome.exe" "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe") do if exist %%x set "BROWSER=%%~x"
if not defined BROWSER (echo Install Microsoft Edge or Google Chrome first.& pause & exit /b 1)
start "" "%BROWSER%" --kiosk %URL% --edge-kiosk-type=fullscreen --user-data-dir="%LOCALAPPDATA%\SkylineTV" --autoplay-policy=no-user-gesture-required
endlocal
