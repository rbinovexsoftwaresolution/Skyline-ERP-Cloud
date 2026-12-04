SKYLINE ERP V7 BUILD - read README_V7.txt first. V6 baseline is preserved; see Windows_Client/README.txt for hybrid Windows setup.

SKYLINE ERP V6  =  V5 + OFFLINE / ONLINE (hybrid)
=================================================
WHAT IS NEW IN V6
1. Works online (shared database on the server) AND keeps working when the internet or server is down:
   - Pages, lists and the TV slideshow keep showing the last saved data.
   - New / edited / deleted records made offline are saved on that device and sent to the server automatically, in order, when it is reachable. Duplicates are prevented (server ignores a repeated change id).
   - Same user can sign in offline on the same device (salted hash of the last successful login is kept on that device; owner with 2-step code needs internet).
   - TV screens: log in once; that TV signs in by itself, keeps playing offline and reconnects automatically.
   - A small badge (bottom-left) shows Offline / Syncing / Sign in to sync / Needs attention. Click it for details, Retry or Discard.
   - Installable as an app (Edge/Chrome: menu -> Apps -> Install). App files are cached so the page opens with no internet.
2. Server: /api/ping, duplicate-safe sync, runs behind HTTPS proxy (--proxy), --nobrowser for servers, daily backup script.
3. Free online deployment (Google Cloud + HTTPS) in deploy\ and own-PC server in QMS_Project\SETUP_SERVER.bat.
4. Windows_Client\ launchers for office PCs and TV PCs.

THREE WAYS TO RUN (pick one per company - all use the same files)
 A) ONLINE SERVER (recommended): deploy\ + GCP_DEPLOY_GUIDE.txt  -> https://name.duckdns.org
 B) OFFICE SERVER PC (free, LAN/Tailscale): QMS_Project\SETUP_SERVER.bat + SERVER_SETUP_GUIDE.txt
 C) SINGLE PC, no server at all: QMS_Project\START_QMS.bat  (own database on that PC only; NOT shared)
In A and B every PC/TV is a client; offline mode protects them when the link drops.

IMPORTANT LIMITS (read)
 - Offline work needs one prior online sign-in on that device (to save data + login). A brand-new device cannot start offline.
 - Attachments/photos, user management, backup/restore, passwords and settings need the server (online only).
 - If two people change the same record, the LATER sync wins; the Audit Trail shows both.
 - Offline cache lives in that browser. On shared PCs press Logout when leaving (cache and saved login are removed; unsynced changes stay until synced).
 - Over plain-HTTP LAN the browser blocks service workers unless started with the Windows_Client launchers (they add the needed flag). HTTPS or localhost works in any browser.
 - Option C (single PC) and options A/B are separate databases; there is no automatic merge between them.
 - Security: no penetration test. Change admin123 on first login. Do not expose plain HTTP to the internet - use HTTPS (option A) or Tailscale (option B).

TESTED (here, Linux + headless Chromium): tests\offlinetest.py 25/25, tests\apitest.py 67/67, tests\uitest.py all pass.
NOT TESTED: real Windows PCs, .bat files, install.sh on a real Google VM, real smart TVs, big data volumes.

Then see: CHANGELOG_V6.txt, GCP_DEPLOY_GUIDE.txt, SERVER_SETUP_GUIDE.txt, README.txt (V5 notes).
