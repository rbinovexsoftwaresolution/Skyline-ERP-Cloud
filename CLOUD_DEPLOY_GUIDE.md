# Skyline ERP v1.5.0 - FREE CLOUD DEPLOY (PC off ho jaile bi kama kare)

## Odia re sankhepa (short)
Ebe ERP tumara PC re nuhen, Render ru free re internet re chale. Employee mane nije nije login kari kama kale data **4-30 second bhitare Firebase re save** hue. PC off thile, light gale, bi data surakhita. Server restart hele bhi Firebase ru nije ru data phera aase. Email Brevo re jae. Daily backup GitHub re. Card darkar nahin.
Tumaku kebala 5 ta kama karibaku hebe: (1) Firebase (2) GitHub (3) Render (4) Brevo (5) keep-awake link. Tala re step by step achhi.

## What you get
Same app, same screens, same animations. Only the place it runs changed: Render (web server) + Firebase Firestore (live copy of the database) + Brevo (e-mail over HTTPS) + GitHub (daily backup file). All have a free plan without a card (checked Nov 2026 - free plans change, re-check before relying on them).

How data is kept safe: every save is copied to Firebase 4-30 s later (several quick edits go in one copy). When the server stops normally (deploy / restart) it makes a last copy first. When it starts it reads the newest copy back. It refuses to start if it cannot read the copy (so it can never replace your data with an empty database), and a second instance with older data is stopped instead of overwriting newer data.

## Step 1 - Firebase (10 min)
1. console.firebase.google.com -> Add project (Analytics off).
2. Build -> Firestore Database -> Create (production mode).
3. Build -> Authentication -> Get started -> Email/Password ON -> Users -> Add user `erp-sync@yourcompany.com` + a long random password.
4. Project settings -> General: copy **Project ID** and **Web API key**.
5. Firestore -> Rules: paste `firestore.rules` from this package, change the e-mail inside to your sync e-mail -> Publish.

## Step 2 - GitHub (private repo)
1. github.com -> New repository -> **Private** (e.g. `skyline-erp`).
2. Upload everything from this folder (the `.gitignore` keeps data and keys out). Use "Upload files" in the browser or git.
3. Make a SECOND private repo `skyline-backups` (empty) for daily backups (Step 6). Never use the same repo: a backup commit would restart the app.

## Step 3 - Render
1. render.com -> sign up with GitHub (no card).
2. New -> **Blueprint** -> choose `skyline-erp` repo. Fill: FIREBASE_PROJECT_ID, FIREBASE_API_KEY, FIREBASE_SYNC_EMAIL, FIREBASE_SYNC_PASSWORD. Leave the others empty for now. Deploy.
3. Service -> Settings -> Build & Deploy -> **Auto-Deploy: No** (so a code push never restarts the ERP by surprise).
4. Open `https://<name>.onrender.com`. First time you see the owner sign-up page. The setup key is in Render -> your service -> Environment -> `SKYLINE_SETUP_KEY`. Type it, create the owner account. (You hear the welcome chime.)
5. Within a minute the first copy appears in Firebase (Firestore -> `skyline_backup`).

## Step 4 - E-mail with Brevo
Render's free plan blocks the normal e-mail ports (25/465/587), so Gmail SMTP cannot work there. Brevo sends over HTTPS instead.
1. brevo.com -> free account -> Senders -> add and verify your sender address.
2. SMTP & API -> API keys -> create a key.
3. Render -> Environment: `BREVO_API_KEY` = the key, `BREVO_SENDER_EMAIL` = the verified address. Save (the service restarts itself and loads your data back).
4. In the ERP: Approvals & Security -> owner e-mail -> Send code -> turn on the owner e-mail login code. Test with a new login + owner approval.

## Step 5 - Keep it awake (important)
A free Render service sleeps after 15 minutes without a visit and takes about a minute to wake. Make a free monitor that opens `https://<name>.onrender.com/api/ping` every 10 minutes (cron-job.org or UptimeRobot, both have free plans). One service running all month fits Render's 750 free hours.
If it does sleep: first visit waits ~1 min, data comes back from Firebase, everyone signs in again.

## Step 6 - GitHub daily backup (optional, recommended)
GitHub -> Settings -> Developer settings -> fine-grained token: only repository `skyline-backups`, permission Contents = Read and write. Render -> Environment: `GITHUB_TOKEN` = token, `GITHUB_REPO` = `yourname/skyline-backups`. A file `backups/skyline_YYYYMMDD.db.gz` is added once a day (unzip it to get `qms.db`).

## Restore / disaster
- Normal restart: automatic.
- Firebase copy lost: take the newest GitHub `.db.gz`, unzip, then in the ERP use Security -> Restore with a backup ZIP made from the owner Backup button, or put `qms.db` into a ZIP together with empty `files`/`photos` folders.
- Take a full backup ZIP (Security -> Backup, downloads to your PC) now and then. It is the only copy that includes uploaded files above the limit below.

## Honest limits (read once)
- Hard crash / host failure: changes of the last few seconds (4-30 s) may be lost. Normal restarts lose nothing.
- Everyone has to sign in again after the server restarts or wakes (sessions live in memory).
- Files and employee photos: the Firebase copy holds up to 25 MB in total. Above that they are NOT copied and a restart would lose them - use the full backup ZIP, or keep attachments small.
- Firebase free plan has daily read/write limits; normal office use is far below them. Look at the Firebase usage page after the first week.
- Free hosting: Render can restart the service at any time; free plans and limits can change.
- Not load-tested on 20+ devices, no independent security test, and NOT tested here against the real Render / Firebase / Brevo / GitHub (they were simulated). Do the dry run below before real data.

## Dry run (30 min, before real use)
1. Sign up owner, create 2 department logins, create a record from each.
2. Render -> Manual Deploy -> Restart. Wait, sign in again: everything must still be there.
3. Open Firebase -> `skyline_backup` -> `meta` shows a recent time.
4. Create a login -> approve it -> the e-mail code must arrive (Brevo).
5. Wait for the monitor to run once; check GitHub backup file appears next day.

## Settings reference (environment variables)
SKYLINE_CLOUD=1 | SKYLINE_SETUP_KEY | FIREBASE_PROJECT_ID, FIREBASE_API_KEY, FIREBASE_SYNC_EMAIL, FIREBASE_SYNC_PASSWORD | BREVO_API_KEY, BREVO_SENDER_EMAIL | GITHUB_TOKEN, GITHUB_REPO, GITHUB_BRANCH(main) | optional: SKYLINE_PUSH_DELAY(4 s), SKYLINE_PUSH_MAXWAIT(20 s).
The old local / LAN / PC mode still works unchanged (START_SERVER.bat) when SKYLINE_CLOUD is not set.
