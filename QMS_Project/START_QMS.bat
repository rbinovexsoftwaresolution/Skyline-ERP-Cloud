@echo off
cd /d %~dp0
where python >nul 2>nul || (echo Python is not installed. Install from python.org and tick Add to PATH. & pause & exit)
start "Skyline QMS Server" /min python server.py
