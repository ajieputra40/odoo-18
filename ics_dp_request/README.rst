ICS DP Request
==============

Short Description
-----------------
ICS DP Request streamlines how sales teams collect booking fees and customer down payments while keeping accounting in sync. A dedicated `so.downpayment` record captures the payment type, requested amount, payment journal, transfer destination, transfer reference, payment date, and an optional proof attachment, all tracked with chatter and state transitions (`draft` → `to_approve` → `approved` → `done` / `rejected` / `cancel`).

Direct usage covers sales officers who initiate requests from a sales order, submit them for approval, and monitor status from the Booking Fee & DP smart button. Indirect users in finance benefit from automatic `account.payment` creation, visibility of the DP link on posted payments, and a reconciliation wizard that transfers customer advances to accounts receivable when an invoice is posted.

Typical workflow:
1. Create a Booking Fee & DP request from a sales order, fill in payment details, and submit for approval.
2. Approvers validate the request and move it to the `approved` state.
3. The Register Payment wizard (`dp.payment.register`) posts the receipt, links it to the down payment, and marks the request as `done`.
4. When the related invoice is posted, the DP Reconcile wizard (`dp.reconcile.wizard`) clears the advance balance against accounts receivable and flags the down payment as reconciled.

Table of Contents
-----------------
.. contents::
   :local:

Configuration
-------------
1. Install the module together with its dependencies: `base`, `sale`, `sale_management`, `account`, and `base_accounting_kit`.
2. Assign security groups so users can act on the records:
   - `Sales DP: Own Downpayment` for salespeople who prepare requests.
   - `Sales DP: All Downpayment` for managers who need full visibility.
   - `Sales DP: Approver` for the finance/approval team who must approve or reject requests.
3. Open `Settings > Accounting`, locate the Booking Fee & DP configuration block, and define the company-specific default `SO DP Account` (customer advance liability) and `SO DP Journal` (miscellaneous journal used for reconciliation entries).
4. Ensure bank journals and partner bank accounts exist for every transfer method you plan to expose; the form will require `Transfer To` when a non-cash journal is chosen.
5. Optional: review the automatically created `DP-#####` sequence in `Settings > Technical > Sequences` if you need company-specific numbering.

Usage
-----
- **Sales Order initiation:** From a draft or sent sales order, use the `Booking Fee & DP` button to open the pop-up form. Enter the payment type (Booking Fee or Down Payment), journal, transfer destination, reference name, date, amount, and attach supporting documents before submitting.
- **List and form views:** Access all records via `Sales > Orders > Booking Fee & DP` or `Accounting > Customers > Booking Fee & DP`. Status badges, chatter, and the smart button for registered payments help users monitor progress.
- **Approval and payment:** Approvers act from the form header. Once approved, click `Pay` to launch the Register Payment wizard, which defaults the sales order, journal, memo, currency, and advance amount and posts the corresponding customer payment.
- **Invoice linkage:** When invoices are generated from the sales order, the module links completed down payments to the draft invoice for traceability and exposes the reference on the payment form (`Booking Fee & DP` field).
- **Reconciliation:** After an invoice is posted, finance can click `DP Reconcile` on the invoice to open the wizard, pick unreconciled down payments for the same customer, and confirm—this creates a miscellaneous entry that moves the liability to the customer receivable and marks the down payments as reconciled.
