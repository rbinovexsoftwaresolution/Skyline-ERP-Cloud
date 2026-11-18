SKYLINE ERP v1.3.0 — PROFESSIONAL WINDOWS INSTALLER
===================================================

WHAT WAS ADDED
- installer\SkylineERP.iss: Inno Setup 6 wizard definition.
- BUILD_PROFESSIONAL_INSTALLER.bat: builds the Windows setup executable.
- Default installation folder: C:\SkylineERP (writable; intentionally not Program Files).
- Desktop and Start Menu shortcuts.
- Windows uninstall entry.
- App/runtime files are updated during reinstall/upgrade while existing data\ and
  backups\ files are excluded from overwrite.
- Seed database/backup files are copied only when the destination file does not exist.
- Data and backup directories are granted Users modify permissions for the app's
  local SQLite database and backup workflow.

HOW TO BUILD THE REAL SETUP.EXE (must be done on Windows)
1. Extract this ZIP.
2. Open QMS_Project and run BUILD_WINDOWS_APP.bat using 64-bit Python 3.11 or 3.12.
3. Install Inno Setup 6 on that Windows PC: https://jrsoftware.org/isinfo.php
4. Return to this package root and run BUILD_PROFESSIONAL_INSTALLER.bat.
5. Output: installer\Output\SkylineERP_Setup_v1.3.0.exe
6. Test on a clean Windows 10/11 64-bit PC and separately test upgrade with a COPY
   of the production database before deploying to company computers.

INSTALL / UPGRADE BEHAVIOUR
- Setup defaults to C:\SkylineERP; the wizard allows changing the folder.
- On reinstall/upgrade, application files are replaced with the new build.
- Existing data and backups files are not overwritten by the installer.
- Uninstall removes installed application files and shortcuts but does not explicitly
  delete user database/backups. Keep an independent backup before uninstalling.
- Do not manually delete C:\SkylineERP\data or C:\SkylineERP\backups if records matter.

IMPORTANT LIMITATIONS
- This ZIP contains the installer source and build script, not a compiled Setup.exe.
  A Windows EXE build and Inno Setup compilation cannot be verified in this Linux
  packaging environment. The final Setup.exe must be compiled and tested on Windows.
- The app's local SQLite data is local to each computer. This installer does not
  create cloud hosting, central synchronization, HTTPS, or multi-PC shared database.
- Configure and secure the central server separately for LAN/cloud use.
- Change the factory owner password before production. Never expose the built-in
  development server directly to the public internet.

FIXES IN THIS BUILD (v1.3.1 patch)
- Installer now reads the EXE build from QMS_Project\dist\SkylineERP (where BUILD_WINDOWS_APP.bat creates it).
- Personal pad empty-state no longer splits into 3 columns.
- Department cards: smaller, wrapping-safe numbers at 125%/150% Windows scaling.
- Logo: put your logo as QMS_Project\web\logo.png (transparent PNG). It shows at top of sidebar. Tab/window icon uses icon-192.png.

CLEAN BUILD NOTES (v1.3.1)
- Skyline logo added: web\logo.png (sidebar, TV/screensaver via config.json), icon-192/512, installer icon (installer\SkylineERP.ico).
- Demo/sample data removed from data\qms.db and it will NOT be re-created (DEMO_ON=False in server.py and server_production.py). Backups folder is empty.
- The 12 standard departments are kept. No users exist yet: log in as Owner (ID blank), password admin123, then CHANGE IT immediately.
- IMPORTANT: server_production.py / the built EXE refuses to start while the owner password is admin123.
  Run QMS_Project\START_SERVER.bat once, log in as Owner, change the password in Security, close it, THEN run BUILD_WINDOWS_APP.bat.
- 1_DEMO_double_click.html is the browser-only demo and is left unchanged.

SAME LOOK AS HTML PREVIEW
- The app window (Edge/Chrome --app) now opens with --force-device-scale-factor=1, so it ignores Windows 125%/150% display scaling and renders exactly like the HTML at 100%.
- To make it bigger, change the 1 to 1.1 / 1.25 in Windows_Client\SKYLINE_APP.bat (and in server.py / server_production.py, search "force-device-scale-factor") and rebuild.
