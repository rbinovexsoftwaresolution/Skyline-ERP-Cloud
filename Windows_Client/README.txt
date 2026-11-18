SKYLINE ERP V7 - WINDOWS HYBRID CLIENT
======================================

Keep url.txt as LOCAL to run a separate local database on this PC.
- Double-click SKYLINE_APP.bat.
- The launcher starts the local server (built EXE if present, otherwise Python) and opens Skyline as an Edge/Chrome app.
- LOCAL mode is for a single PC. It does not share data with another PC.

For a shared company database:
- On the designated office server PC, run QMS_Project\SETUP_SERVER.bat once as Administrator, or run:
  python server.py --lan --nobrowser
- Change url.txt on each client to the server URL, e.g. http://192.168.1.20:8765 or your HTTPS cloud URL.
- Double-click SKYLINE_APP.bat. All clients then use the same server database.
- For internet access, use the provided HTTPS deployment or a trusted VPN. Never expose plain HTTP port 8765 to the public internet.

Hybrid/offline behavior:
- On HTTPS or localhost, the app shell is cached by its service worker.
- After one successful sign-in on that device, the same user can reopen and work from cached data while disconnected.
- Offline record saves/edits/deletes queue locally and sync after reconnection and sign-in.
- Attachments, user management, backup/restore, password/security settings require the server.
- First-time sign-in on a new device requires a connection.
- Offline cache belongs to the browser profile. Do not clear browser data if unsynced changes are waiting.

Build a portable local Windows server app:
- Run QMS_Project\BUILD_WINDOWS_APP.bat on Windows with Python installed.
- It creates QMS_Project\dist\SkylineERP\SkylineERP.exe and its runtime files.
- Copy the complete dist\SkylineERP folder together with QMS_Project\web and the client folder, or keep the generated folder in place as the launcher expects.

Security:
- Change the default owner password immediately.
- LOCAL mode binds to localhost only. Shared LAN mode is plain HTTP; use a trusted private network or VPN.
- No independent penetration test or real Windows acceptance test has been performed in this build.

CUSTOMER QR FEEDBACK (V8)
- In ERP > Customer Feedback, set the customer-accessible URL to the server PC LAN IP, e.g. http://192.168.1.10:8765.
- Refresh QR codes, then print each department poster or copy its link.
- Allow TCP 8765 on Windows Firewall only for a trusted Private network. For external customers use HTTPS hosting.
- QR codes require the live server; the standalone HTML demo saves only local test feedback.
