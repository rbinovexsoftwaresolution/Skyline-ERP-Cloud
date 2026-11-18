# Skyline ERP — Department Workspace (v1.2 additive update)

## What changed
This is an additive department-first workspace. Existing Skyline forms, server data tables, finance core, and original pages are retained. The normal web login now opens `QMS_Project/web/department_workspace.html`; TV display accounts continue to use the existing TV display. The old full application UI is retained at `/legacy.html` for controlled fallback/compatibility.

## Login roles and visibility

| Login role | What the login sees | What it can do |
|---|---|---|
| Owner | Company-level department overview only | Create/activate departments; create HR, employee, and Department Owner logins. Does not see department work details or approve department work. |
| HR | HR department workspace plus company department summary and setup | Create departments; create employee and Department Owner logins; work on HR records. |
| Department Owner (`dept_owner`) | Only their assigned department | See department tasks/reports/meetings/notes; approve or reject pending items and meetings for that department. Self-approval is blocked. |
| Employee (`emp`) | Only their assigned department | Create work items/reports/meetings/sticky notes; update items they created or are assigned to. Cannot approve. |
| TV (`tv`) | Existing read-only TV display | No department workspace access. |

The role and department are checked by the server, not just hidden in the browser. A user must be assigned an active department. Department names are not exposed in an employee's workspace response.

## Department workflows included

- **Safety:** daily safety inspection checklist (PPE, housekeeping, exits/fire, electrical, machine guarding, chemical labels/SDS), hazard and near-miss reports, corrective actions, safety training, weekly toolbox meeting.
- **HR:** attendance review, leave requests, onboarding/training, employee helpdesk, weekly HR review.
- **Quality:** daily quality report, incoming/in-process checks, NCR/CAPA follow-up, calibration and weekly quality review.
- **Production:** shift output report, plan/work-order follow-up, downtime/rejection, shift handover and weekly production review.
- **Stores:** stock movement report, material shortage/reorder request, cycle count/bin verification and handover.
- **Purchase:** requisition/RFQ, supplier delivery follow-up, supplier review and weekly procurement meeting.
- **Accounts:** payable/receivable report, expense/payment request, invoice/collection follow-up and weekly finance review.
- **Design:** drawing revision/ECO, engineering query, drawing release report and design review.
- **Dispatch:** dispatch readiness checklist, packing/documents/vehicle/POD follow-up and logistics review.
- **Sales:** enquiry/quotation/customer follow-up, pipeline report, order follow-up and weekly sales review.
- **Maintenance:** preventive maintenance, breakdown/downtime log, spare/repair task and weekly maintenance review.
- **Common:** daily handover, cross-department action, weekly coordination, Kaizen/5S improvement.

Every work item can have a priority, due date, assignee, details and status. The creator can request Department Owner approval. Only that department's Department Owner can approve/reject, and cannot approve their own item. Meeting approvals follow the same rule.

## Sticky notes and meetings
Sticky notes are visible only to the same department. Employees can remove their own notes; Department Owners can remove notes in their department. Meetings support Daily, Weekly, Monthly, Review and Toolbox types, date/time, agenda/minutes and attendees.

## Department creation and logins
1. Sign in as Owner or HR and open **Department Setup**.
2. Create the department name.
3. Open **Department Logins** and create a login with role **Department Owner**, assigning the exact same department name.
4. Create employee logins for that department.
5. Creating the Department Owner login automatically links that user as the department head. The Department Owner can now review and approve that department's pending items.

Owner and HR can create departments. HR can create Employee and Department Owner accounts, but cannot create another HR/Owner account. Owner can create HR accounts.

## Demo/sample feed
The package seeds clearly labelled `DEMO SAMPLE` work items, meetings and `DEMO NOTE` sticky notes for all default departments. New departments receive sample daily/weekly items, a sample meeting and a sample sticky note. These records are read-only and cannot be approved or deleted from the workspace. They are not actual company records. Delete demo rows from the database only after taking a backup and only if an administrator is comfortable with SQLite.

## 30-second standby and audio
The workspace displays an animated full-screen standby screen after 30 seconds of inactivity while the page remains open. **Keep screen awake** attempts to use the browser Screen Wake Lock API. **Enable standby sound** must be clicked once because browsers block unsolicited audio. It plays a small chime while the page is active.

A browser page cannot keep executing after its tab/window is closed, nor play sound while Windows/macOS/Linux is asleep. Screen Wake Lock does not override system sleep. For a wall display, keep the workspace open in a dedicated browser/kiosk window, enable screen wake lock, enable sound, and configure the computer's plugged-in power plan so display/system sleep is disabled according to company IT policy. Wake Lock support requires a secure browser context (localhost/HTTPS) and may be denied by browser/OS policy.

## Data, backups and operating notes
- All new workspace records are stored in the existing `QMS_Project/data/qms.db` SQLite database and included in the normal backup archive.
- Take a backup before first use and test restore on a separate copy.
- The old `/legacy.html` is retained for fallback. New users are routed to the department workspace after web login.
- Existing TV display accounts are not redirected.
- The workspace does not claim statutory compliance or replace formal EHS/HR/quality/accounting approvals. Adapt checklists to actual machines, materials, site hazards, local Indian rules and company procedures.

## Safety workflow references used for the starter checklist
- OSHA, Hazard Identification and Assessment: https://www.osha.gov/safety-management/hazard-identification
- OSHA, Recommended Practices for Safety and Health Programs: https://www.osha.gov/sites/default/files/publications/OSHA3885.pdf
- CDC/NIOSH, Updated OSHA-NIOSH Small Business Safety and Health Handbook: https://www.cdc.gov/niosh/bulletin/2021/small-business-handbook.html

These are used as general workflow design references, not as a statement that U.S. OSHA requirements automatically apply to the user's workplace in India.


## v1.1 additions
- Login greeting (name + department, short voice), notification bell with iPhone-style tone.
- Meeting requests: employee/Department Owner -> another department or Owner; Owner -> department. The receiving Department Owner (or Owner) approves; requester is notified.
- Owner dashboard stays overview-only (plus approval of requests addressed to the Owner).
- Every department dashboard has notes; Production has a snapshot card.
- Idle screen/sound runs only while the page is visible and focused (never after the app is closed).
