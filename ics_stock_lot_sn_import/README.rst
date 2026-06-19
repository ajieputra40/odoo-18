ICS Stock Lot/SN Import
=======================

Short Description
-----------------
Direct use: inventory controllers import and link large sets of serial numbers to incoming/outgoing transfers without typing them one by one. Indirect use: quality and finance teams benefit because the generated lots/quants carry expiration dates, package references, and traceability required for downstream valuation and warranty claims.

The module introduces the `lot.sn.import` batch record (with fields such as `package_reference`, `picking`, `picking_line`, `next_serial`, `state`) and the child `lot.sn.import.detail` lines that store the individual lot numbers and expiration dates. A companion wizard (`operations.import.wizard`) reads CSV/XLS/XLSX files, populates the batch, validates quantities, creates/updates stock quants, and finally links the details to the target stock move. Users typically upload a file from a receipt’s *Detailed Operations* dialog, review the generated lines, and press *Link* to push the information into the move line and package.

.. contents::
   :local:

Configuration
-------------
1. Install the module together with its dependencies (`stock`, `product_expiry`, `web`).
2. Ensure products that will receive imported serials are tracked by *Lot/Serial Number* and, when needed, have expiration dates enabled via `Inventory → Configuration → Products`.
3. Give the operational staff the standard *Internal User* access (`base.group_user`); the module reuses that group for the new models and wizard.
4. (Optional) Pre-create stock packages if you expect to reference an existing package code in the import file; otherwise the wizard can create it for you on the fly.

Usage
-----
- From `Inventory → Operations → Receipts` (or any tracked picking), open the transfer and click *Detailed Operations*. Use the new *Import* button to launch the **Import Serial Numbers** wizard, upload a CSV/XLS/XLSX with columns `Package`, `Serial_Number`, `Quantity`, `Expiration_Date`, then press *Import*. The wizard checks that totals do not exceed the demand, prevents duplicate serials on incoming transfers, and attaches the result to the move line.
- If you need to pre-stage a batch, open the *Lot/Serial Number Import* list (accessible via the action `Lot/Serial Number Import`, with an *Import Operations* button on the toolbar). Upload a file containing `Package`, `Receipt_Number`, `Receipt_Line`, `Generate_LotSN`, `First_SN`, `Quantity`; the module creates a `lot.sn.import` record, generates serials when requested, and reports success or errors per row.
- Review the generated batch: the form shows the package, picking, product, first serial, quantity counter, and the detailed lines where you can paste serials or expiration dates line by line. Use *Assign Serial Numbers* to auto-fill based on `First_SN`, or *Clear All* to reset the detail rows.
- Click *Link* to push the imported serials to the stock move. The system creates the underlying `stock.lot` and `stock.quant` records (with expiration date, package, and reserved quantities), assigns them to the move lines, and updates the transfer quantities done. Use *Unlink* to roll back, which clears quants, move-line lots, and status.
- Every batch keeps a status (`unlink`, `linked`, `error`) and response message. Filter on **Error Response** in the list view to troubleshoot rows that failed (e.g., missing receipt, mismatched package location, or duplicate serial numbers).
