SKYLINE ERP V7 - V6 PRESERVED + HYBRID WINDOWS CLIENT + OPERATIONAL REGISTERS
=============================================================================

This build preserves the supplied V6 application UI, existing module keys, server APIs,
QMS functions, employee dashboard, TV display, and offline-first layer.

Added operational registers (record capture, not automated posting):
- Purchase Requisition (PRQ)
- Goods Receipt Register (GRN)
- Material Issue / Return (MIV)
- Fixed Asset Register (AST)

These new registers use the existing generic record storage and existing role-based UI
visibility. They do NOT yet implement automatic stock ledger posting, accounting double
entry, GST return filing, e-invoice API calls, bank reconciliation, or MRP calculations.
Those need a separate transactional database/workflow implementation and acceptance tests.

Hybrid Windows operation:
- Windows_Client\SKYLINE_APP.bat with url.txt=LOCAL starts a local server and opens the desktop app.
- Set url.txt to a shared LAN/HTTPS URL to use the central company server.
- Offline-first behavior requires a prior successful sign-in and a supported browser profile.
- Use the entire dist\SkylineERP folder after building with QMS_Project\BUILD_WINDOWS_APP.bat.

Demo:
- 1_DEMO_double_click.html is a standalone browser demo using local browser storage only.
- It is not connected to the real server/database and should not be used as production data.

Validation performed in this environment:
- API tests: 67/67 passed against the supplied server code before the V7 UI additions.
- UI/offline browser tests are included and should be run with Playwright + Chromium.
- Real Windows, Windows EXE build, mobile devices, smart TVs, large-volume performance,
  cloud deployment and independent penetration testing are not verified here.

First login owner password remains admin123; change it immediately before real use.
