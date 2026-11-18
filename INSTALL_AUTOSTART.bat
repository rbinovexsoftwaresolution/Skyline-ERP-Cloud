@echo off
schtasks /create /tn "SkylineERP" /tr "\"%~dp0START_ONLINE_FREE.bat\"" /sc onlogon /rl highest /f
echo Done. Skyline ERP now starts by itself when this Windows user signs in.
echo Tip: set Windows to sign in automatically and never sleep (plugged in), so it also returns after a power cut.
pause
