SKYLINE ERP v1.5.0 - FREE CLOUD VERSION: read CLOUD_DEPLOY_GUIDE.md first (Render + Firebase + Brevo + GitHub, no card, PC can be OFF, every save is copied to Firebase within seconds). Same screens and animations as before. Local PC / LAN mode still works as before (START_SERVER.bat).

v1.3.2: READ FIREBASE_SETUP.md - owner email login code, owner-approved new logins, free Firebase database copy.

HYBRID DEPLOYMENT ADD-ON: Read START_HERE_HYBRID.txt and HYBRID_DEPLOYMENT_AND_UPGRADE_GUIDE.md. Important: true bidirectional local/cloud database sync is not implemented in v1.3.0; cloud-folder offsite backup is supported.

SKYLINE ERP v1.3.0 - MD COMMAND CENTRE COMPLETED: read CHANGELOG_v1.3.0.txt first (assign tasks, record decisions, approve purchase / payment requests, review department heads, monitor company targets, short female-voice greeting on every login, fully offline - no internet).

SKYLINE ERP v1.1.1 (PRODUCTION RELEASE) - read RELEASE_NOTES_v1.1.1.txt first: personal pad on every dashboard, cute daily greeting, real approvals, permissions and validation.

SKYLINE ERP v1.1 — read CHANGELOG_v1.1.txt first (greeting + voice, notifications, meeting requests, sound/idle bug fix).


LATEST UPDATE — DEPARTMENT WORKSPACE
After starting the web server, all non-TV logins open the department-first workspace. Owner sees department overview and setup only; HR can create departments and logins; Department Owners approve their own department's requests; Employees see only their assigned department. See DEPARTMENT_WORKSPACE_GUIDE.md and DEPARTMENT_WORKSPACE_TEST_REPORT.txt. Demo rows are clearly labelled DEMO SAMPLE.

SKYLINE ERP v1.1.1 — FINAL UI-MERGED UPDATE

- Owner sidebar reorganised into 13 departments; each existing module appears once in its primary department.
- Employee menus remain permission-based; department module lists are not broadened.
- Owner opens Finance & Operations Core from Accounts; active login session is reused.
- Finance Core provides basic accounts, balanced journals, stock ledger, single-level BOM/MRP, manual bank reconciliation and GST management register.
- Existing server.py launchers now support the Finance Core API; server_production.py is the hardened option after changing the factory password.
- See FINAL_HANDOVER.md and PRODUCTION_ADDONS/PRODUCTION_DEPLOYMENT_GUIDE.md for current setup, tests and limitations.

V8 UPDATE: See README_V8.txt for Customer QR Feedback setup, department-wise rating summary, and V8 test report.

SKYLINE ERP V7 - read README_V7.txt and TEST_REPORT_V7.txt first. V6 source and notes are preserved below.

SKYLINE ERP V6 - read README_V6.txt first (offline + online).

SKYLINE ERP - V5 (V4 UI + full review, bug fixes, Audit Trail)  - see CHANGELOG_V5.txt first

FILES
- 1_DEMO_double_click.html : standalone browser demo with the V4 employee dashboard, top notification centre and connection indicator. It uses browser local storage only; it is NOT connected to the real database/server.
- QMS_Project\START_QMS.bat : start the real application on this PC.
- QMS_Project\START_LAN_TV.bat : start for PCs / phones / TVs on the same trusted private network.
- QMS_Project\BUILD_EXE.bat : build the Windows executable (Python/PyInstaller required as described in the batch file).
- QMS_Project\web\index.html : main application UI with the V4 employee dashboard, top notification centre and connection indicator.
- QMS_Project\web\config.json : company name, director, logo path and TV slide settings.

FIRST LOGIN
Owner ID: leave blank
Password: (you choose it on the first-run sign-up page - see SETUP_KEY_AND_FIRST_RUN.txt)
Change this password immediately in Security. Employee IDs are created by the owner / authorized HR account.

DEMO LOGIN
Departments (password demo123): qc1 Quality, pr1 Production, hr1 HR, st1 Stores,
sf1 Safety, ac1 Accounts, sl1 Sales, tv1 TV screen.

IMPORTANT SECURITY NOTES
- This is a reviewed local/LAN application, not a hosted public-cloud ERP. Do not port-forward it or expose port 8765 to the public internet.
- LAN mode uses plain HTTP. Use only on a trusted, password-protected private network; do not use on public Wi-Fi. For remote access, use a properly configured VPN and firewall.
- Passwords are now stored with salted PBKDF2. Existing legacy SHA-256 password hashes are upgraded after a successful login.
- TV accounts are read-only and are blocked from general records, employee/payroll data, files, uploads and photos.
- Backups include database + uploaded files + employee photos. Keep an additional copy on a separate drive.
- Test restore using a copy of your data before relying on it for business-critical records.
- No software can guarantee complete security. Before production use, have a qualified IT person review the network, backups, Windows account permissions and data-retention requirements.

V3 REVIEW CHANGES
1. Salted PBKDF2 password hashing for new and changed passwords, with legacy-hash migration on login.
2. TV account restrictions tightened for records, photos, files and uploads.
3. Photo access requires login and self / owner / HR authorization.
4. Request body size limit and safer response headers.
5. Backup uses SQLite's online backup API and includes the complete data directory.
6. HR-only restriction for employee, payroll, attendance, leave and department master records.
7. Reset-password utilities updated to use PBKDF2 hashes.

BEFORE REAL USE
- Add your actual company logo file under QMS_Project\web and set its relative filename in config.json.
- Verify every department's permissions with test accounts.
- Set up a daily external backup (USB / NAS / secure cloud) in addition to the built-in local backup.
- Configure email with an app password if your mail provider requires it.


V4 UI UPDATE
- Notification Centre is at the top-right of the application. Existing meeting alerts and toast notifications appear there.
- Connection indicator shows Not connected, Connected, or Connected · Slow, with an estimated Mbps reading when available. The internet speed sample is 250 KB and is checked at sign-in and every 60 seconds.
- Employee dashboard has been redesigned with personal work summary, department workspace, quick actions, meetings, announcements and shared updates.
- Open 1_DEMO_double_click.html to preview the standalone demo. The demo uses local browser storage and is not linked to the live server database.
- See CHANGELOG_V4.txt for details and TEST_REPORT.txt for validation notes.


V5 SUMMARY
- TV screen data fixed, restore made safe, errors now shown instead of silent failure, per-computer login lock, 12-hour owner session.
- New: Audit Trail (owner), CAPA Root Cause + Effectiveness Check, Document Control Approved By + Effective Date.
- tests\ folder has the automated tests (python tests\apitest.py needs the server running on a fresh data folder).
- Full details: CHANGELOG_V5.txt and TEST_REPORT.txt

=== v1.4.0 NEW: owner sign-up, onboarding, live dashboard ===
Read SETUP_KEY_AND_FIRST_RUN.txt first. See CHANGELOG_v1.4.0.txt.
