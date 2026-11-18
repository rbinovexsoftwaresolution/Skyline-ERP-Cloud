# Skyline ERP v1.3.0 — Hybrid / 10+ Device Deployment Pack

## What this package actually supports

- One authoritative local Windows server using SQLite and the threaded HTTP server.
- Browser clients on the same trusted LAN; no client installation is required.
- TV-role accounts and read-only TV display endpoints.
- Browser shell caching and per-device offline write queueing in `web/offline.js`.
- Daily ZIP backup of the SQLite database, files and photos; optional copy to a synced folder, USB or NAS.
- A Windows EXE build recipe. The EXE must be built on Windows; this Linux build environment cannot produce or validate a native Windows executable. The corrected packaging script copies the required browser/vendor assets and existing data/backup folders beside the EXE.

## Important architecture boundary — do not mistake backup for live hybrid sync

This release does **not** implement bidirectional, multi-master synchronization between a local server database and a separate cloud server database. The GCP guide in this archive is a legacy deployment recipe and refers to an older `Skyline_ERP_V5_GCP.zip`; do not use it as the v1.3.0 cloud installer.

Recommended safe topology for this release:
1. Local Windows server is the single source of truth for all staff and TVs.
2. All 10+ laptops and 10+ TV browsers connect to that server over a private LAN.
3. Configure `OFFSITE_BACKUP_DEST.txt` to a folder maintained by OneDrive/Google Drive/Dropbox desktop sync, or to a NAS/USB path. `RUN_OFFSITE_BACKUP.bat` copies a complete backup ZIP there.
4. For remote locations, use a private VPN such as Tailscale between the server and client PCs/Android TV boxes. Do not expose TCP 8765 directly to the public internet.
5. A cloud VM can be used as a separate hosted deployment, but it is not automatically synchronized with the local server.

If the local server is offline, browsers may show cached pages/data and queue supported writes on each device. Those queued writes replay when that browser can reach its original server again. This is not a guarantee that all devices can continue shared operations while the central server is down. Keep the server on a UPS.

## 10+ laptops and 10+ TVs

The HTTP server uses `ThreadingMixIn`, so requests are handled concurrently. There is no hard-coded 5-TV or 10-laptop licensing limit in the reviewed launcher. Actual performance depends on server CPU/RAM, Wi-Fi, browser refresh frequency, database size and network quality. This package has not been load-tested on 20 real devices. Before go-live:
- use a wired Gigabit connection for the server;
- use business-grade Wi-Fi / access points and separate guest Wi-Fi;
- assign a DHCP reservation to the server;
- use a UPS and disable sleep;
- create a unique TV account for each screen, role `tv`;
- test all screens simultaneously for at least one full working shift.

## Windows EXE build

1. On a Windows 10/11 build PC, install 64-bit Python 3.11 or 3.12 and tick **Add Python to PATH**.
2. Extract this ZIP.
3. Open `Skyline_ERP_v1.3.0/QMS_Project`.
4. Run `BUILD_WINDOWS_APP.bat`. It builds `dist\SkylineERP\SkylineERP.exe` as an onedir package.
5. Copy the entire `dist\SkylineERP` folder to `C:\SkylineERP\` (keep it writable; do not place writable database data under `C:\Program Files`).
6. The revised build script copies `web`, `vendor`, `data`, `backups` and both RUN scripts beside the EXE. Keep the entire `SkylineERP` folder together; do not distribute only the EXE.
7. The build checks `data/qms.db` with SQLite `integrity_check` before packaging. It copies the source data folder into the output; stop the source server before building so the database is not changing during the copy.
7. The production EXE refuses the factory password `admin123`. First run the Python server, change the owner password in Security, stop it, then launch the EXE with `RUN_SKYLINE_EXE_LAN.bat`.
8. Test backup and restore on a copy before using real company data.

## Offline upgrade

- Stop all server/EXE instances.
- Run PowerShell as the Windows user who owns the installation:
  `powershell -ExecutionPolicy Bypass -File .\UPGRADE_OFFLINE_WINDOWS.ps1 -UpdateZip .\Skyline_ERP_v1.3.0.zip -InstallDir C:\SkylineERP\QMS_Project`
- The script snapshots `data`, `backups` and `web/config.json`, then replaces application code only. It does not overwrite the live database, backup folder or company configuration.
- This updater does not update an already-built EXE. Rebuild the EXE on Windows after updating source.

## Security and operational warnings

- `--lan` uses plain HTTP. Use only on a trusted private LAN/VPN; do not port-forward 8765.
- For public/remote web access, deploy behind a correctly configured HTTPS reverse proxy and VPN/identity controls; do not assume the legacy GCP guide is production-safe.
- Change `admin123` immediately, create named accounts, enable 2FA where available, and keep offsite backups.
- The existing offline browser login stores a device-local credential verifier. Treat shared/public devices as sensitive; clear browser storage when decommissioning a device.
- Cloud-folder backup is one-way backup replication, not a live cloud database or conflict-resolving sync engine.

## Validation status

Validated in this work session: Python API regression suite `tests/v13_api_test.py` (58/58 passed) against `server.py`; Python compilation; source archive integrity.
Not validated here: Windows EXE build/run, Windows scheduled tasks/firewall, 20 physical devices, real TV browsers, sustained load, real cloud/VPN deployment, independent penetration test, or bidirectional cloud sync.
