# Skyline ERP — deployment and operations guide

## Included in this revision
- Updated owner sidebar: one primary department home per module, no repeated module links, and module search retained.
- Owner-only Finance & Operations Core integrated under Accounts with existing-session handoff.
- Finance & Operations API supported by both `server.py` and `server_production.py`.
- `server_production.py` adds a factory-password startup block, loopback-by-default binding and warnings for unencrypted `--lan` mode.
- Both server entry points validate backup ZIP contents before extraction.
- Caddy HTTPS reverse-proxy example, launch helpers and read-only preflight script.

## First-time setup
1. Extract the complete project to a protected location.
2. Run `QMS_Project/START_QMS.bat` or `QMS_Project/START_SERVER.bat` for the first local setup.
3. Open the app. On a fresh database the owner sign-up page appears; enter the one-time setup key (`setup_key.txt`) and create the owner account. There is no default password.
4. Enable owner 2FA and create named employee accounts. 
5. Stop the compatibility server.
6. Run `python3 PRODUCTION_ADDONS/preflight.py` (or the Windows Python equivalent) and fix every FAIL.
7. Start `server_production.py` using the included production launcher.

## Linux / public HTTPS deployment
1. Use a supported Linux host and a DNS name pointing to it.
2. Install Python 3.9+ and Caddy from the official package repository.
3. Copy the complete project folder to a protected location. Keep `QMS_Project/data` and `QMS_Project/backups` on persistent storage.
4. Complete the first-time setup above before enabling the production server; it refuses the factory password.
5. Configure Caddy from `PRODUCTION_ADDONS/Caddyfile.example` with the real DNS name. Caddy must proxy to `127.0.0.1:8765` and set `X-Real-IP`.
6. Run `server_production.py --proxy --nobrowser` under a dedicated unprivileged service account (systemd recommended).
7. Restrict inbound firewall access to TCP 80/443 only. Do not expose port 8765.
8. Configure encrypted off-host backups, retention, restore drills, monitoring and alerting.

## Windows / private LAN
- Existing launchers continue to run `server.py`, which now supports the merged core and validates restore ZIPs.
- For hardened local operation, change the owner password first and run `PRODUCTION_ADDONS/start_production_windows.bat`.
- The production launcher binds to loopback by default. For multi-device use, configure Caddy as a Windows service and publish only HTTPS. Do not expose port 8765 directly.
- `--lan` enables unencrypted HTTP. Use only on an isolated trusted network; never publish that port to the public internet.

## Verification
Run `python3 PRODUCTION_ADDONS/preflight.py` after changing the owner password. Run tests only against a disposable copy with a fresh data folder:
- `python tests/apitest.py`
- `python tests/module_smoketest.py`
- `python tests/feedbacktest.py`
- `python tests/erp_coretest.py`
- `python tests/erp_core_http_test.py`

The HTTP tests require the server running on `127.0.0.1:8765`. Never run destructive restore tests against live business data.

## Known limits — not production certification
- The new transactional core is owner-only. Legacy registers are not automatically migrated.
- GST is a manual management register, not GSTN/IRP/e-invoice/e-way-bill filing.
- MRP is single-level; bank reconciliation is manual exact matching.
- No complete invoice lifecycle, customer/vendor subledgers, payroll accounting, depreciation, financial statements, period closing or audit-grade ledger lock.
- No independent penetration test, Windows EXE packaging test, physical TV/mobile acceptance test, load test, live domain deployment or offsite restore drill has been performed in this handover.

Company-specific chart of accounts, opening balances, inventory valuation, GSTIN/tax rules, access matrix, backups, domain/TLS and accountant/IT acceptance must be completed before live business use.
