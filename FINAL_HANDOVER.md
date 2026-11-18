# Skyline ERP v1.2.0 — Department-First Handover

## What this release does

This is an additive department-first update to the existing Skyline ERP. Existing legacy modules, finance core, database, files, backups, server launchers and original records are retained. The normal web login now routes Owner, HR, Department Owner and Employee users to `QMS_Project/web/department_workspace.html`. TV display accounts continue to use the existing TV display. The previous full UI is retained at `/legacy.html` for fallback/compatibility.

## Login roles

| Role | View | Permissions |
|---|---|---|
| Owner | Company-wide department overview only | Create departments and department logins in separate admin pages. Cannot inspect department work detail or approve work. |
| HR | HR department workspace plus high-level department overview | Create departments; create Employee and Department Owner logins; work in HR department. Cannot approve other departments. |
| Department Owner (`dept_owner`) | Only assigned department | View own department work, reports, meetings and sticky notes; approve/reject own department's pending items/meetings. Self-approval blocked. |
| Employee (`emp`) | Only assigned department | Create work items/reports/meetings/sticky notes; update own or assigned items. Cannot approve. |
| TV (`tv`) | Existing read-only TV display | No department workspace access. |

Access is checked by the server. Employee and Department Owner workspace responses contain only their assigned department's records, not the company department list or other departments' details.

## Department workflows

Default departments: Quality, Production, Stores, Purchase, Accounts, HR, Design, Safety, Dispatch, Sales, Maintenance and Common. Owner and HR can create additional departments.

- **Safety:** daily inspection checklist (PPE, housekeeping, exits/fire, electrical, machine guarding, chemical labels/SDS), hazard/near-miss report, corrective actions, training and weekly toolbox meeting.
- **HR:** attendance review, leave requests, onboarding/training, employee helpdesk and weekly HR review.
- **Quality:** daily quality report, inspections, NCR/CAPA follow-up, calibration and weekly review.
- **Production:** shift production report, work-order follow-up, output/rejection/downtime, handover and weekly review.
- **Stores:** stock movement report, material shortage/reorder request, cycle count/bin check and handover.
- **Purchase:** requisition/RFQ, supplier delivery follow-up, supplier review and weekly meeting.
- **Accounts:** payable/receivable report, expense/payment request, invoice/collection follow-up and weekly review.
- **Design:** drawing revision/ECO, engineering query, drawing release report and design review.
- **Dispatch:** dispatch readiness, packing/documents/vehicle/POD follow-up and logistics review.
- **Sales:** enquiry/quotation/customer follow-up, pipeline report, order follow-up and weekly review.
- **Maintenance:** preventive maintenance, breakdown/downtime log, spares/repair task and weekly review.
- **Common:** daily handover, cross-department action, weekly coordination and Kaizen/5S improvement.

Work items support priority, due date, assignee, details and status. Users may request Department Owner approval. Meetings support Daily, Weekly, Monthly, Review and Toolbox types, with date/time, agenda/minutes and attendees. Sticky notes are department-scoped; employees can delete their own notes and Department Owners can delete notes within their department.

## Setup instructions

1. Extract the ZIP.
2. First-time setup: start `QMS_Project/START_SERVER.bat` (or `START_QMS.bat`) locally.
3. Sign in with the current Owner account and immediately change the factory password `admin123`; enable 2FA if available.
4. Owner or HR opens **Department Setup** and creates any required department.
5. Open **Department Logins** and create a login with role **Department Owner**, assigning the exact same department name. Create Employee logins for that department.
6. The Department Owner is automatically linked as the department head, then signs in and manages that department's approvals. Employees see only their own department workspace.
7. After password change, use `PRODUCTION_ADDONS/start_production_windows.bat` or the Linux launcher for the hardened server. For shared access, use HTTPS reverse proxy; do not expose port 8765 directly to the public internet.

## Demo feed

Clearly labelled `DEMO SAMPLE` items, `DEMO NOTE` sticky notes and sample meetings are seeded for all default departments. New departments receive demo daily/weekly items, a meeting and a sticky note. These are read-only placeholders, not actual company data. Replace them with real records through the workspace; never treat sample values as live operational figures.

## Standby / sound

The animated standby screen starts after 30 seconds of inactivity while the workspace page remains open. **Keep screen awake** requests the browser Screen Wake Lock API. **Enable standby sound** must be clicked once because browsers block unsolicited audio. This is best-effort and depends on browser/security-context support.

A browser page cannot execute after the app/window is closed or while the operating system is asleep. For a wall display, keep the workspace open in a dedicated kiosk window, enable wake lock and sound, and configure the computer's plugged-in sleep/display policy according to company IT policy.

## Data and safety notes

- Workspace data is stored in the existing `QMS_Project/data/qms.db` SQLite database and included in the existing backup process.
- Take a backup before first use and test restore on a separate copy.
- The previous full UI remains at `/legacy.html`; TV display is unchanged.
- The Safety checklist is a starter template, not a legal compliance certification. Adapt it to the actual factory, equipment, chemicals, tasks, hazards and applicable Indian requirements. References used for general workflow design: OSHA hazard identification (https://www.osha.gov/safety-management/hazard-identification), OSHA recommended practices (https://www.osha.gov/sites/default/files/publications/OSHA3885.pdf), and CDC/NIOSH small-business handbook (https://www.cdc.gov/niosh/bulletin/2021/small-business-handbook.html). U.S. OSHA guidance is not a statement of Indian legal applicability.
- Finance & Operations Core remains a management extension: GSTN/e-invoice/e-way bill filing, bank feeds, full statutory accounting, multi-level MRP and other limitations are described in `PRODUCTION_ADDONS/ERP_CORE_GUIDE.md`.

## Test results and limitations

See `DEPARTMENT_WORKSPACE_TEST_REPORT.txt` for the current release's scope. Current isolated test totals: API 67/67; module CRUD 196/196; V7 and V8 compatibility 20/20 each; Finance & Operations unit 12/12; Finance HTTP 25/25; feedback 11/11; Department Workspace API 27/27. Python compilation and JavaScript syntax checks passed. The hardened production server served the new workspace after the owner password was changed.

A browser navigation test was attempted but the managed Chromium environment blocked localhost and file navigation with `ERR_BLOCKED_BY_ADMINISTRATOR`; visual browser acceptance is not claimed. Physical Windows, TV, mobile, kiosk audio/sleep, live HTTPS, load/concurrency, independent penetration testing and offsite restore drills remain to be performed in the actual deployment environment.
