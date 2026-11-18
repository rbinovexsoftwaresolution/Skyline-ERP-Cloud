SKYLINE ERP v1.1.1 — FINAL UI-MERGED BUILD

1. Start locally: QMS_Project\START_SERVER.bat (or QMS_Project\START_QMS.bat).
2. Sign in with the existing owner account. On a fresh database the initial password is admin123; change it immediately in Security settings and enable owner 2FA.
3. Owner: expand Accounts > Finance & Operations Core. It opens in a new tab using the existing login session.
4. The owner sidebar now shows each existing module once under its primary department. Use Find a module to locate a module quickly. Employee access remains department/role controlled.
5. For hardened operation after changing the owner password, start PRODUCTION_ADDONS\start_production_windows.bat. It blocks the factory password and listens on loopback by default.
6. For HTTPS or multi-device access, configure Caddy as a reverse proxy. Do not expose port 8765 directly; --lan is unencrypted HTTP and should only be used on a trusted isolated network.
7. The Finance & Operations Core includes basic chart of accounts, balanced journals, item/stock ledger, single-level BOM/MRP, manual bank reconciliation and GST management register. It is not GSTN/e-invoice filing or a certified statutory accounting system.
8. Back up and verify restore before live use. See FINAL_HANDOVER.md and PRODUCTION_ADDONS/PRODUCTION_DEPLOYMENT_GUIDE.md.
