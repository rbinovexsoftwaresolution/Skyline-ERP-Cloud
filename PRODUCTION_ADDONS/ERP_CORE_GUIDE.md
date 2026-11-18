# Skyline ERP — Finance & Operations Core

## Open from the existing app
1. Start Skyline ERP on the same server.
2. Sign in using the existing owner account.
3. Expand **Accounts** in the sidebar and select **Finance & Operations Core**.
4. The new tab reuses the current owner session. If opened directly, the page asks for owner sign-in.

The core is owner-only. Employee roles are denied at both the page/API boundary and the server API.

## Modules
- **Dashboard:** account, journal, item and low-stock counts.
- **Accounts:** chart of accounts and balances from opening balances plus posted journals.
- **Journals:** balanced debit/credit posting, unique references and immutable posted entries in this screen.
- **Inventory:** SKU master, opening quantity/cost, moving-average valuation, stock value and reorder alerts.
- **Stock ledger:** explicit movement types; direction is automatic. Backdated issues cannot use receipts dated later than the issue.
- **BOM / MRP:** single-level BOM and gross/net requirement based on current on-hand stock.
- **Bank reconciliation:** manual statement entry and one-to-one exact matching to a posted journal using the selected bank/cash account.
- **GST:** sales/purchase management register and date-bounded period summary.

## Important operating controls
- Take and verify a backup before entering real data.
- Set up chart of accounts and verify opening balances with the accountant.
- Enter stock opening balances only once; do not duplicate them in the legacy Store & Inventory register.
- Use movement types that match the physical transaction. Inward/outward direction is assigned automatically.
- An issue/adjustment decrease is rejected if available stock on that transaction date is insufficient.
- Post a journal only after checking that debit equals credit.
- Bank statement amount is positive for money received (debit to bank asset) and negative for money paid (credit to bank asset).
- A bank statement line matches only when its amount equals the posted journal's net amount for the selected bank/cash account. One journal can be matched once.
- MRP currently calculates one BOM level only.
- GST data must be reconciled with books and the official GST portal by a qualified tax professional.

## Not a statutory or certified ERP module
This extension does not connect to GSTN, IRP/e-invoice, e-way bill, bank APIs or external accounting platforms. It does not include a full sales/purchase invoice lifecycle, vendor/customer subledgers, payroll accounting, depreciation schedules, multi-level MRP, production capacity scheduling, period closing, audit-grade ledger locking or statutory return generation. Existing legacy registers are not migrated automatically. Configure and test on a copy before production use.
