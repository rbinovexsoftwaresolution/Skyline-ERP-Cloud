# Skyline ERP v1.2.1 — MD Dashboard & Security Guide

## MD / Owner dashboard
The Owner Overview is now an MD command centre. It keeps the existing department workspace visual style and adds:

1. Company Overview — project count, active projects, revenue, expenses, profit/loss, project budget and spend.
2. Project Monitoring — progress, delayed/completed projects, budget and spend.
3. Department Performance — open work, pending approvals, meetings, and daily / weekly / monthly report counts.
4. Approval Centre — owner meeting requests plus purchase / payment approval counts from the ERP registers.
5. Business Development — CRM enquiries, quotations and won orders.
6. Problem & Risk Alerts — project delays, low stock, QC failures / holds and open risks.
7. MD's My Work — department meeting / follow-up workflow; the MD monitors and assigns priorities rather than doing department daily work.
8. Company Reports — daily / weekly / monthly report counters, open actions, approvals and audit events.

Figures are derived from existing ERP records. Missing records are shown as zero; do not treat an empty register as a confirmed business result.

## Owner security controls
- Google Authenticator 2FA can be enabled or disabled from the Owner dashboard.
- Audit Trail is stored server-side and can be reviewed from the Owner dashboard.
- Create Backup Now produces a server backup containing the SQLite database and uploaded files.
- The server also runs its configured automatic backup cycle. Keep the backup folder on a protected disk.

## Configure automatic off-site backup on Windows
1. Install and sign in to Google Drive for Desktop, OneDrive, or mount a trusted NAS / external backup folder.
2. Open `QMS_Project/SETUP_OFFSITE_BACKUP_TASK.bat` as the Windows user that runs Skyline ERP.
3. Enter the full path of the synced cloud folder or external destination.
4. The script creates a daily Windows Task Scheduler job at 1:00 AM.
5. Confirm a new ZIP appears in both `QMS_Project/backups` and the selected destination after the first run.

The scheduled copy is only off-site if the selected destination is actually synced / physically separate. No cloud account, credentials or destination is preconfigured in this package. Do not select the live application `data` folder as the destination.

## Offline behaviour and limits
- The offline ERP continues to use the browser's existing offline data queue and cached app files.
- The standalone dashboard keeps a browser-local recovery snapshot every six hours and can download it as JSON.
- Browser-local snapshots are not encrypted server backups and do not protect against loss of the computer / browser profile.
- 2FA and server audit logs require the online server. They cannot be guaranteed in browser-only mode.
- First-login greeting is already included in the department workspace. It prefers a locally installed female-sounding English voice where available. The actual voice depends on Windows / browser voice packs; no voice audio file is bundled.

## Production checklist
- Change the factory owner password before production startup; the production launcher intentionally blocks the default `admin123` password.
- Configure the off-site destination and verify the scheduled copy.
- Enable 2FA and test a successful and failed code.
- Test owner / HR / department owner / employee access on the actual Windows clients.
- Confirm all departments and department heads match the company's real organisation chart.

## v1.3.0 additions - MD = Monitor + Decide + Approve + Lead
- **Assign:** Owner dashboard > 7. MD's My Work > Assign task / Record decision / Follow-up. Pick a department (or All) and optionally one person. The department head (or the person) gets a notification and updates the status; you get a notification back.
- **Approve:** 4. Approval Centre lists pending Approvals and Purchase Orders. Approve / Reject with an optional note; the requester is notified and the audit trail records it.
- **Review department heads:** 3. Department Performance > Department head performance review > Review (1-5 stars + remarks). Open actions and MD-task counts are shown beside each head.
- **Targets:** 9. Company Targets > Set target. Choose Manual or an automatic source (revenue, expenses, profit, completed projects, won orders, reports this month). Status = Achieved / On track / Behind / Missed.
- **All features:** the Owner sidebar has All ERP Modules and Finance & Operations (same session, new tab).
- **Greeting:** every login, short, with the person's name and department, female local voice preferred. Works with no internet.
