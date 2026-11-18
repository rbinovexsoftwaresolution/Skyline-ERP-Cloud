@echo off
cd /d "%~dp0"
set /p URL=<url.txt
if /I "%URL%"=="LOCAL" (echo Set url.txt to your office server or HTTPS cloud URL first.& pause & exit /b 1)
start "" "%URL%"
