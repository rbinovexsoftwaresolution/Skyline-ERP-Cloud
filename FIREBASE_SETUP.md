# Skyline ERP v1.3.2 - Free Firebase copy + owner email code + owner-approved logins

Nothing old was removed. Same app, same database, same screens. Three things were added.

## 1. What is new

| Feature | How it works |
|---|---|
| Owner email code | Owner logs in online -> password OK -> a 6-digit code goes to the owner's email -> owner types it -> in. Valid 10 min, 5 tries. |
| Owner-approved onboarding | HR creates a login (email is required) -> status **pending**, the person cannot sign in and gets NO code -> owner gets a mail -> owner presses **Approve** in *Approvals & Security* -> only then the code is mailed to the new person. First sign-in needs password + that code (valid 48 h). Owner can Reject or Resend. A login the owner creates himself is approved automatically. TV logins need no email. |
| Firebase copy | Every 15 minutes the database is copied to your free Firebase (Firestore). `RESTORE_FROM_FIREBASE.py` brings it back. |

Safety net: if the owner is on the server PC itself (http://127.0.0.1:8765, not through the internet address) the email code is skipped, so a broken mail setting can never lock you out. Emergency off: set environment variable `SKYLINE_DISABLE_EMAIL_OTP=1` and restart.

## 2. Turn it on (owner, 10 minutes)

1. Sign in -> **Approvals & Security**.
2. Box 2: save email sending. Free way = Gmail App Password (Google Account -> Security -> 2-Step Verification -> App passwords). Host `smtp.gmail.com`, port `587`.
3. Box 1: type owner email -> *Send verification code* -> type the code -> *Confirm*. From now on online owner login needs the email code.
4. Existing users keep working (they are marked active). Only NEW logins go through approval.

## 3. Firebase (free Spark plan, no card)

1. console.firebase.google.com -> Add project (disable Analytics).
2. Build -> **Firestore Database** -> Create (production mode, any region).
3. Build -> **Authentication** -> Get started -> Email/Password -> enable. Users tab -> Add user: `erp-sync@yourcompany.com` + a long random password.
4. Project settings -> General -> copy **Project ID** and **Web API key**.
5. Firestore -> Rules: paste `firestore.rules` (change the email inside to your sync email) -> Publish.
6. Copy `QMS_Project/firebase_config.example.json` to `QMS_Project/firebase_config.json` and fill the 4 values. Restart the server. Approvals & Security box 4 shows "Connected".
7. Restore when needed: stop the server, `python RESTORE_FROM_FIREBASE.py`, rename `data/qms.db.restored` to `qms.db`.

Free-plan facts (checked Nov 2026): Spark has no card, but **Cloud Functions cannot be deployed and Cloud Storage needs a billing account (Blaze)**. That is why the Python server cannot live on Firebase for free, and why the copy uses Firestore (a 120 KB database = ~1 write set per 15 min, far below the free daily limits).
Only the database is copied (records, users, audit). Uploaded files/photos stay in the normal local backup.

## 4. Online for free + fixed address (v1.3.3)

1. First time: run `QMS_Project\START_SERVER.bat`, sign in, change the owner password, close it.
2. Download `cloudflared` for Windows from Cloudflare, rename to `cloudflared.exe`, put it in the main folder.
3. Double-click `START_ONLINE_FREE.bat`. It runs the server and a free tunnel; both restart by themselves if they stop. The https link is printed, saved in `CURRENT_LINK.txt`, emailed to the owner (if email settings are saved) and sent to Firebase.
4. **Fixed address:** edit `FIREBASE_HOSTING\index.html` (project id + web API key), publish `firestore.rules` (change the sync email), run `firebase deploy`. Your `https://PROJECT.web.app` now always forwards to the current link, even though the tunnel link changes.
5. **Auto-start:** double-click `INSTALL_AUTOSTART.bat` (removes with `REMOVE_AUTOSTART.bat`). Set Windows to sign in automatically and never sleep when plugged in.
6. Phones/PCs/TVs keep working from browser cache when the PC or link is down and replay saved entries when it returns (existing `offline.js`). The PC must be on for NEW shared data.

## 4b. Automatic restore + files backup
- If `data/qms.db` is missing or damaged at start-up and Firebase is configured, the server restores the last copy by itself (damaged file kept as `qms.db.corrupt-...`).
- Uploaded files and employee photos are copied too (only when changed, max 25 MB total on the free plan; larger sets are skipped and still need the normal local backup). They are restored automatically only when the files folders are empty.
- Manual restore: `python QMS_Project\RESTORE_FROM_FIREBASE.py`.
- `FIREBASE_NO_PYTHON_PREVIEW/` is an early, untested, plain-design prototype; ignore it.

## 5. Tested / not tested (honest)
- Tested here with simulated Firebase: DB+files copy, no re-send when unchanged, auto-restore after deleting data, auto-restore after corrupting the DB, restored user can log in, link announce (12/12). 32/32 login/approval checks (email code right/wrong, HR cannot approve, no code before approval, wrong/right activation code, reject, TV, recovery, gate off) using a local mail sink; old `apitest.py` 67/67; Firebase push/checksum against a simulated Firestore.
- NOT tested: real Gmail sending, real Firebase project, real Cloudflare tunnel, Windows scheduled task, the new screens in a real browser. Cloudflare quick-tunnel links are offered as a test feature and may change. Do one full dry run (owner login, HR creates a test user, approve, activate) before real use.
- `department_workspacetest.py` shows 25/27 - the same 2 "demo sample" checks fail on the original v1.3.0 server too, so this is not from the new code.
- `PACKAGE_SHA256_MANIFEST.json` was not regenerated.
