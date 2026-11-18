@echo off
title Skyline ERP - Online (free)
cd /d "%~dp0"
echo First time only: run QMS_Project\START_SERVER.bat once and create the owner account on the sign-up page (setup key: SETUP_KEY_AND_FIRST_RUN.txt).
python online_launcher.py
pause
