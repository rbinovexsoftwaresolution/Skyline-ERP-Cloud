@echo off
REM Run ONCE on the SERVER PC: right-click -> Run as administrator
cd /d %~dp0
net session >nul 2>&1 || (echo Please right-click and choose "Run as administrator". & pause & exit /b)
where python >nul 2>nul || (echo Python not installed. Install from python.org, tick "Add to PATH", then run again. & pause & exit /b)
echo [1/4] Firewall: allow port 8765 only for private/Tailscale networks...
netsh advfirewall firewall delete rule name="Skyline ERP" >nul 2>&1
netsh advfirewall firewall add rule name="Skyline ERP" dir=in action=allow protocol=TCP localport=8765 profile=private,domain
echo [2/4] Auto-start server when this PC starts...
schtasks /create /f /tn "Skyline ERP Server" /tr "cmd /c cd /d %~dp0 && python server.py --lan --nobrowser" /sc onstart /ru SYSTEM >nul
echo [3/4] Daily backup at 11:30 PM...
schtasks /create /f /tn "Skyline ERP Backup" /tr "cmd /c cd /d %~dp0 && python backup_daily.py" /sc daily /st 23:30 /ru SYSTEM >nul
echo [4/4] Power: never sleep on AC...
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
echo.
echo DONE. Restart this PC once. Then other devices open:  http://SERVER-IP:8765
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do echo    LAN IP:%%a
echo If devices are in different places, install Tailscale (see SERVER_SETUP_GUIDE.txt) and use the Tailscale IP.
pause
