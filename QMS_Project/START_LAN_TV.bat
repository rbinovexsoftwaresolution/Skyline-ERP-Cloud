@echo off
cd /d %~dp0
start "Skyline ERP LAN" python server.py --lan
echo.
echo Server started for the whole network. Your PC address:
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do echo    This PC IP:%%a  -  other devices open  http://IP:8765  (PCs, TV, phones)
echo Customer feedback form: same address + /feedback.html
echo TV: open the address, login with a TV-role user ID.
pause
