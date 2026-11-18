@echo off
REM Run on your Windows PC (needs Google Cloud CLI "gcloud"). Edit the 3 values below first.
set VM=skyline-erp
set ZONE=us-central1-a
set DEST=%USERPROFILE%\Documents\SkylineBackups
mkdir "%DEST%" 2>nul
gcloud compute ssh %VM% --zone %ZONE% --command "sudo python3 /opt/skyline/QMS_Project/backup_daily.py && sudo cp /opt/skyline/QMS_Project/backups/auto_*.zip /tmp/ && sudo chmod 644 /tmp/auto_*.zip"
gcloud compute scp --zone %ZONE% "%VM%:/tmp/auto_*.zip" "%DEST%\"
echo Backups saved in %DEST%
pause
