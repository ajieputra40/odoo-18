ICS Fix Product Combo Pack Analytic
===================================

Short Description
-----------------
This module ensures analytic account consistency for combo-pack products by automatically syncing the analytic account of child components with that of the parent combo pack. It covers direct sales orders that include combo packs and indirect adjustments created from returns, credit notes, or manual inventory corrections. During order confirmation or stock moves, the module scans related combo pack lines, recalculates their `analytic_account_id`, and updates child move lines so posted journal entries stay aligned with the originating sale. It touches sales orders, stock moves, and account move lines—adding a computed helper field on combo packs and an automated job that keeps analytic tags and accounts synchronized across affected records.

Table of Contents
-----------------
.. contents::
   :local:

Configuration
-------------
1. Install the base sales, stock, and accounting applications that power combo products and analytic entries.
2. Activate combo pack functionality under `Sales › Configuration › Settings` by enabling product bundles/kits and ensuring analytic accounting is enabled.
3. Unarchive or configure analytic accounts and tags that should apply to combo-pack sales under `Accounting › Configuration › Analytic Accounts`.
4. Grant the “Analytic Accounting” access rights to users responsible for confirming sales orders so automatic updates can be validated.
5. If scheduled synchronization is required, review the cron job `combo.pack.analytic.fix` in `Settings › Technical › Automation › Scheduled Actions` and adjust the run frequency.

Usage
-----
- Open `Sales › Orders › Quotations`, add a combo-pack product, assign the desired analytic account, and confirm the order; the child lines inherit the same analytic account automatically.
- From `Inventory › Operations › Transfers`, validate pickings containing combo packs; newly created stock moves retain the synchronized analytic information.
- Review posted entries in `Accounting › Customers › Invoices` and `Accounting › Reporting › Analytic › Analytic Entries` using built-in filters like “By Analytic Account” to verify that bundle components share the parent analytic account.
- For indirect adjustments such as returns or credits, process them via the standard menus; the module re-applies the combo pack’s analytic account to every generated move line without manual edits.
