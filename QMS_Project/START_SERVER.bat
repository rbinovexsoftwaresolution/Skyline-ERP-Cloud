@echo off
cd /d "%~dp0"
where python >nul 2>nul || (echo Python is not installed. Install Python 3 and tick Add to PATH.& pause & exit /b 1)
python server.py --nobrowser
