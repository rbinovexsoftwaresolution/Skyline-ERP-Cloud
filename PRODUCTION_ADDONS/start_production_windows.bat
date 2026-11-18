@echo off
setlocal
cd /d "%~dp0..\QMS_Project"
where python >nul 2>nul || (echo Python 3 is required.& pause & exit /b 1)
python server_production.py --proxy --nobrowser
pause
