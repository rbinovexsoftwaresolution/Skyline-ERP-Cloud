@echo off
REM TV PC: makes the TV screen open automatically when Windows starts.
copy /y "%~dp0TV_KIOSK.bat" "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\SkylineTV.bat" >nul
copy /y "%~dp0url.txt" "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\url.txt" >nul
echo Done. TV screen will open at every Windows start.
pause
